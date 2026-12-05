"""Synthetic observation ledger, privacy and compatibility tests (no target traffic)."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
import observation as ob
import business_coverage as bc


class Observation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.old=core.DB
        core.DB=self.root/"private"/"workbench.sqlite3"
        self.project=core.create({"name":"Synthetic QA","demo":True})
        self.pid=self.project["id"]
        self.plan={"schema_version":1,"account":"maker","mode":"shadow","build":"B1","operator":"QA01","minutes":10,
                   "max_events":50,"routes":[{"id":"Dashboard","path":"/dashboard"}],
                   "controls":[{"id":"Submit","route":"Dashboard","selector":"#submit","semantic":"submit","event":"click"},
                               {"id":"Cancel","route":"Dashboard","selector":"#cancel","semantic":"cancel","event":"click"}],
                   "endpoints":[{"id":"Request","path":"/api/request","method":"POST"}]}
    def tearDown(self):
        core.DB=self.old;self.tmp.cleanup()
    def begin(self,plan=None):
        p=plan or self.plan
        return ob.begin(self.pid,p,ob.preview(self.pid,p)["token"],True)["id"]
    def events(self,ctl="Submit"):
        return [{"kind":"navigation","tab":1,"route":"Dashboard"},
                {"kind":"action","tab":1,"route":"Dashboard","control":ctl,"event":"click"},
                {"kind":"response","tab":1,"endpoint":"Request","bucket":"2xx"}]
    def completed(self,plan=None,events=None):
        sid=self.begin(plan);ob.append(self.pid,sid,events or self.events())
        ob.finish(self.pid,sid,"completed","operator_stop",identity="operator_attested")
        return sid
    def test_preview_no_session_and_explicit_confirmation(self):
        p=ob.preview(self.pid,self.plan)
        self.assertEqual(ob.sessions(self.pid),[])
        self.assertRaises(core.CoreError,ob.begin,self.pid,self.plan,p["token"],False)
        self.assertEqual(ob.sessions(self.pid),[])
    def test_static_plan_and_sensitive_selectors(self):
        for selector in ("input[type=password]","#password","#login","#username","div > span","#secret-token"):
            p=copy.deepcopy(self.plan);p["controls"][0]["selector"]=selector
            self.assertRaises(core.CoreError,ob.preview,self.pid,p)
        for path in ("/customer/123456","/dashboard?token=secret","https://example.com","/a#b"):
            p=copy.deepcopy(self.plan);p["routes"][0]["path"]=path
            self.assertRaises(core.CoreError,ob.preview,self.pid,p)
        p=copy.deepcopy(self.plan);p["raw_payloads"]=True
        self.assertRaises(core.CoreError,ob.preview,self.pid,p)
    def test_exact_preview_token_and_active_guard(self):
        p=ob.preview(self.pid,self.plan)
        modified={**self.plan,"mode":"dual"}
        self.assertRaises(core.CoreError,ob.begin,self.pid,modified,p["token"],True)
        sid=self.begin()
        self.assertRaises(core.CoreError,self.begin)
        self.assertRaises(core.CoreError,core.begin_discovery,self.pid,{"version":core.get(self.pid)["version"],"confirm":True},True)
        self.assertRaises(core.CoreError,core.start_run,self.pid,{"version":core.get(self.pid)["version"],"build":"B1","confirm":True},True)
        self.assertRaises(core.CoreError,ob.recover,self.pid,sid,False)
        ob.recover(self.pid,sid,True)
        self.assertEqual(ob.detail(self.pid,sid)["session"]["status"],"interrupted")
        self.completed()
    def test_reject_raw_event_and_atomic_batch(self):
        sid=self.begin()
        bad={**self.events()[1],"value":"SENSITIVE_SENTINEL"}
        self.assertRaises(core.CoreError,ob.append,self.pid,sid,[self.events()[0],bad])
        self.assertEqual(ob.detail(self.pid,sid)["events"],[])
        ob.append(self.pid,sid,self.events())
        ob.finish(self.pid,sid,"completed","operator_stop",identity="operator_attested")
        data=json.dumps(ob.detail(self.pid,sid))
        self.assertNotIn("SENSITIVE_SENTINEL",data)
        self.assertRaises(core.CoreError,ob.append,self.pid,sid,self.events())
    def test_limits_and_unknown_aliases(self):
        sid=self.begin({**self.plan,"max_events":1})
        self.assertRaises(core.CoreError,ob.append,self.pid,sid,self.events())
        self.assertRaises(core.CoreError,ob.append,self.pid,sid,[{"kind":"navigation","tab":1,"route":"Unknown"}])
        self.assertRaises(core.CoreError,ob.append,self.pid,sid,[{"kind":"navigation","tab":5,"route":"Dashboard"}])
        ob.append(self.pid,sid,[self.events()[0]])
        self.assertRaises(core.CoreError,ob.append,self.pid,sid,[self.events()[0]])
        ob.finish(self.pid,sid,"completed","event_limit")
    def test_shadow_and_dual_learning_without_coverage_credit(self):
        a=self.completed();b=self.completed({**self.plan,"mode":"dual"})
        result=ob.learn(self.pid,[a,b])
        self.assertEqual(len(result["candidates"]),3)
        self.assertTrue(all(x["session_count"]==2 and x["observations"]==2 for x in result["candidates"]))
        self.assertTrue(all(x["status"]=="PROPOSED" for x in result["candidates"]))
        self.assertEqual(bc.status(self.pid)["status"],"NOT ASSESSED")
        self.assertEqual(core.get(self.pid)["version"],self.project["version"])
        self.assertEqual(len(ob.handoff(self.pid,[a,b])["candidate_gap_ids"]),3)
    def test_comparison_not_reobserved_not_deleted(self):
        a=self.completed();b=self.completed({**self.plan,"build":"B2"},self.events("Cancel"))
        d=ob.compare(self.pid,a,b)
        self.assertEqual(len(d["activities"]["newly_observed"]),1)
        self.assertEqual(len(d["activities"]["not_reobserved"]),1)
        self.assertEqual(len(d["activities"]["shared"]),1)
        self.assertIn("never means removed",d["note"])
    def test_incomplete_session_excluded_and_scope_drift(self):
        a=self.completed();sid=self.begin();ob.append(self.pid,sid,self.events());ob.recover(self.pid,sid,True)
        d=ob.learn(self.pid,[a,sid]);self.assertEqual(len(d["excluded_sessions"]),1)
        self.assertTrue(all(x["session_count"]==1 for x in d["candidates"]))
        p=copy.deepcopy(self.plan);p["controls"][0]["semantic"]="create"
        b=self.completed(p)
        self.assertRaises(core.CoreError,ob.compare,self.pid,a,b)
    def test_review_is_bound_to_exact_evidence(self):
        a=self.completed();d=ob.learn(self.pid,[a]);candidate=d["candidates"][0]
        body={"session_ids":[a],"candidate_id":candidate["id"],"evidence_digest":candidate["evidence_digest"],"map_revision":None,
              "previous_review_id":None,"reviewer":"QA01","decision":"propose-new","reason":"Review independent expected outcome","scenario_id":None}
        self.assertRaises(core.CoreError,ob.review,self.pid,body,False)
        review=ob.review(self.pid,body,True)
        self.assertRaises(core.CoreError,ob.review,self.pid,body,True)
        self.assertTrue(next(x for x in ob.learn(self.pid,[a])["candidates"] if x["id"]==candidate["id"])["review_current"])
        b=self.completed();d=ob.learn(self.pid,[a,b])
        self.assertFalse(next(x for x in d["candidates"] if x["id"]==candidate["id"])["review_current"])
        self.assertEqual(bc.status(self.pid)["status"],"NOT ASSESSED")
    def test_cross_role_handoff_requires_explicit_correlation(self):
        a=self.completed();p=copy.deepcopy(self.plan);p["account"]="checker";p["controls"][0]["semantic"]="approve"
        b=self.completed(p)
        body={"alias":"SyntheticJourney","session_ids":[a,b],"reviewer":"QA01","handoffs":[{"from_session":a,"to_session":b,"synthetic_correlation_confirmed":False,"outcome":"unresolved","reason":"Separate synthetic fixture reviewed"}]}
        self.assertRaises(core.CoreError,ob.journey,self.pid,body,True)
        body["handoffs"][0]["synthetic_correlation_confirmed"]=True
        result=ob.journey(self.pid,body,True)
        self.assertEqual(len(result["roles"]),2)
        self.assertEqual(len(result["candidate_checks"]),5)
        self.assertTrue(all(x["status"]=="PROPOSED" for x in result["candidate_checks"]))
        self.assertRaises(core.CoreError,ob.compare,self.pid,a,b)
        self.assertEqual(len(ob.journeys(self.pid)),1)
        self.assertEqual(ob.handoff(self.pid,[a])["reviewed_journeys"],[])
        packet=ob.handoff(self.pid,[a,b]);self.assertEqual(packet["reviewed_journeys"][0]["id"],result["id"])
        self.assertEqual(len({x["id"] for x in packet["reviewed_journeys"][0]["candidate_checks"]}),5)
    def test_project_isolation_and_backup_guard(self):
        import qa_backup as backup
        sid=self.begin()
        other=core.create({"name":"Other"})["id"]
        self.assertRaises(core.CoreError,ob.detail,other,sid)
        self.assertRaises(ValueError,backup.backup,self.root/"backup",True)
        ob.recover(self.pid,sid,True)
        result=backup.backup(self.root/"backup",True)
        self.assertGreater(result["bytes"],0)
    def test_http_cannot_start_capture_or_ingest_events(self):
        from fastapi.testclient import TestClient
        import app as wb
        sid=self.completed();route="/api/projects/"+self.pid+"/observations"
        with TestClient(wb.app) as client:
            self.assertEqual(client.get(route).status_code,200)
            self.assertEqual(client.get(route+"/"+sid).status_code,200)
            self.assertEqual(client.post(route+"/action",json={"action":"learn","data":{"session_ids":[sid]}}).status_code,403)
            hdr={"x-testhero-token":wb.TOKEN}
            for name in ("record","append","start","recover"):
                self.assertEqual(client.post(route+"/action",headers=hdr,json={"action":name,"data":{}}).status_code,422)
            self.assertEqual(client.post(route+"/action",headers=hdr,json={"action":"learn","data":{"session_ids":[sid]}}).status_code,200)
            self.assertEqual(client.post(route+"/action",headers=hdr,json={"action":"handoff","data":{"session_ids":[sid]}}).status_code,422)

if __name__=="__main__":unittest.main()
