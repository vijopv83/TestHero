"""Deterministic synthetic P9-P12 conversation, review, ranking and draft tests."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
import business_coverage as bc
import observation as ob
import dual_agent as d


class DualAgent(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=core.DB
        core.DB=Path(self.tmp.name)/"private"/"workbench.sqlite3"
        self.project=core.create({"name":"Synthetic Dual QA","demo":True});self.pid=self.project["id"]
        self.plan={"schema_version":1,"account":"maker","mode":"dual","build":"B1","operator":"QA01","minutes":10,"max_events":50,
                   "routes":[{"id":"Dashboard","path":"/dashboard"}],
                   "controls":[{"id":"Submit","route":"Dashboard","selector":"#submit","semantic":"submit","event":"click"}],
                   "endpoints":[]}
        self.sid=ob.begin(self.pid,self.plan,ob.preview(self.pid,self.plan)["token"],True)["id"]
        self.event={"kind":"action","tab":1,"route":"Dashboard","control":"Submit","event":"click"}
        ob.append(self.pid,self.sid,[{"kind":"navigation","tab":1,"route":"Dashboard"},self.event])
        self.tid=d.start(self.pid,{"session":self.sid,"operator":"QA01","interaction":"proactive"},True)["id"]

    def tearDown(self):
        core.DB=self.old;self.tmp.cleanup()

    def view(self,tid=None):return d.show(self.pid,tid or self.tid)
    def version(self,tid=None):return self.view(tid)["thread"]["version"]
    def explain(self,text="Reject duplicate submission",tid=None):
        tid=tid or self.tid
        return d.message(self.pid,tid,{"version":self.version(tid),"text":text,"intent":"explain"},True)
    def cp(self,tid=None):
        tid=tid or self.tid
        return d.checkpoint(self.pid,tid,self.version(tid),True)
    def reply(self,cp,turn,statement="Duplicate submission is rejected",tid=None,rule="DuplicateSubmit"):
        tid=tid or self.tid
        ref="turn:"+turn["id"]
        return d.respond(self.pid,tid,{"version":cp["version"],"checkpoint_id":cp["checkpoint_id"],"digest":cp["digest"],
                 "text":"Confirm the independent policy and negative checks.","references":[ref,"event:2"],
                 "claims":[{"rule_key":rule,"statement":statement,"risk":"high","operator_refs":[ref],"independent_source_hint":None}]})
    def candidate(self,statement="Duplicate submission is rejected",tid=None):
        turn=self.explain(statement,tid);return self.reply(self.cp(tid),turn,statement,tid)["claims"][0]
    def review(self,x,decision="accept-for-design",tid=None,scenario=None):
        tid=tid or self.tid
        latest=next(y for y in self.view(tid)["claims"] if y["id"]==x["id"])
        return d.review_claim(self.pid,tid,{"version":self.version(tid),"claim_id":x["id"],"previous_review_id":latest["review"]["id"] if latest["review"] else None,
                  "reviewer":"QA01","decision":decision,"reason":"Independent synthetic policy reviewed",
                  "independent_source":"Approved synthetic policy P1 v1" if decision=="accept-for-design" else None,
                  "scenario_id":scenario},True)
    def draft(self,x):
        return {"version":self.version(),"claim_id":x["id"],"case":{"id":"TC-DUAL-01","title":"Reject duplicate submission","priority":"High",
                    "requirements":{"REQ-01":1},"expected":"No second request created"},
                "procedure":{"preconditions":["Use synthetic request"],"steps":["Submit once","Submit same request again","Check request count"],"cleanup":["Reset synthetic fixture"]}}

    def test_running_conversation_and_explicit_consent(self):
        self.assertEqual(self.view()["session_status"],"running")
        b={"session":self.sid,"operator":"QA01","interaction":"guided"}
        self.assertRaises(core.CoreError,d.start,self.pid,b,False)
        self.assertRaises(core.CoreError,d.start,self.pid,{**b,"operator":"Other"},True)
        self.assertRaises(core.CoreError,d.message,self.pid,self.tid,{"version":0,"text":"Question","intent":"ask"},False)
        self.assertEqual(len(self.view()["turns"]),0)
        self.assertEqual(self.view()["event_count"],2)
        self.assertIsNone(self.view()["coverage"])

    def test_checkpoint_grounded_reply_and_live_event_cursor(self):
        turn=self.explain();cp=self.cp()
        self.assertIn("event:2",cp["reference_ids"])
        self.assertNotIn("accounts",cp)
        ob.append(self.pid,self.sid,[self.event])
        result=self.reply(cp,turn)
        self.assertEqual(result["turn"]["new_events_since_checkpoint"],1)
        self.assertEqual(result["claims"][0]["status"],"proposed")
        self.assertEqual(len(self.view()["turns"]),2)
        self.assertEqual(bc.status(self.pid)["status"],"NOT ASSESSED")
        self.assertEqual(core.get(self.pid)["version"],self.project["version"])
        self.assertRaises(core.CoreError,self.reply,cp,turn)

    def test_reject_unknown_reference_and_stale_checkpoint(self):
        turn=self.explain();cp=self.cp()
        body={"version":cp["version"],"checkpoint_id":cp["checkpoint_id"],"digest":cp["digest"],
              "text":"Draft","references":["event:9999"],"claims":[]}
        self.assertRaises(core.CoreError,d.respond,self.pid,self.tid,body)
        self.assertEqual(self.version(),cp["version"])
        body["references"]=[];body["digest"]="bad"
        self.assertRaises(core.CoreError,d.respond,self.pid,self.tid,body)
        self.explain("New answer")
        self.assertRaises(core.CoreError,self.reply,cp,turn)

    def test_sensitive_text_rejected(self):
        for value in ("password: secret-value","qa@example.test","123456789012","Bearer abcdefghijklmnop"):
            self.assertRaises(core.CoreError,self.explain,value)
        self.assertEqual(self.view()["turns"],[])

    def test_human_review_required_and_no_canonical_credit(self):
        x=self.candidate();before=self.version()
        self.assertRaises(core.CoreError,d.preview_design,self.pid,self.tid,self.draft(x))
        self.assertEqual(self.version(),before)
        r=self.review(x)
        self.assertEqual(r["decision"],"accept-for-design")
        y=next(v for v in self.view()["claims"] if v["id"]==x["id"])
        self.assertTrue(y["review_current"])
        self.assertEqual(bc.status(self.pid)["status"],"NOT ASSESSED")
        self.assertEqual(core.get(self.pid)["version"],self.project["version"])

    def test_conflicting_statements_block_acceptance_and_design(self):
        a=self.candidate();self.review(a)
        b=self.candidate("Duplicate submission is allowed")
        self.assertTrue(all(v["possible_conflict"] for v in self.view()["claims"]))
        self.assertRaises(core.CoreError,self.review,b)
        self.assertRaises(core.CoreError,d.preview_design,self.pid,self.tid,self.draft(a))
        self.review(b,"reject")
        self.assertFalse(next(v for v in self.view()["claims"] if v["id"]==a["id"])["possible_conflict"])
        self.assertEqual(d.preview_design(self.pid,self.tid,self.draft(a))["status"],"UNAPPROVED DRAFT")

    def test_scoped_cross_thread_memory(self):
        x=self.candidate();self.review(x)
        t=d.start(self.pid,{"session":self.sid,"operator":"QA01","interaction":"guided"},True)["id"]
        v=self.view(t)
        self.assertEqual(v["claims"][0]["id"],x["id"])
        self.assertTrue(v["claims"][0]["review_current"])
        self.assertEqual(v["turns"],[])

    def test_context_change_blocks_reply_review_and_export(self):
        x=self.candidate();self.review(x)
        draft=self.draft(x);p=d.preview_design(self.pid,self.tid,draft)
        saved=d.save_design(self.pid,self.tid,draft,p["token"],True)
        turn=self.explain();cp=self.cp()
        # A new case changes canonical context even though browser configuration is unchanged.
        case={**self.project["catalog"]["cases"][0],"id":"NEW-CASE","title":"New independent case"}
        core.cases(self.pid,{"version":core.get(self.pid)["version"],"cases":[case]})
        self.assertRaises(core.CoreError,self.reply,cp,turn)
        self.assertRaises(core.CoreError,d.export_design,self.pid,self.tid,saved["id"],True)
        self.assertRaises(core.CoreError,self.review,x)
        self.assertTrue(self.view()["state"]["scope_current"])

    def test_draft_preview_save_export_and_case_collision(self):
        x=self.candidate();self.review(x)
        b=self.draft(x);p=d.preview_design(self.pid,self.tid,b)
        self.assertRaises(core.CoreError,d.save_design,self.pid,self.tid,b,p["token"],False)
        self.assertRaises(core.CoreError,d.save_design,self.pid,self.tid,b,"bad",True)
        saved=d.save_design(self.pid,self.tid,b,p["token"],True)
        self.assertRaises(core.CoreError,d.export_design,self.pid,self.tid,saved["id"],False)
        pack=d.export_design(self.pid,self.tid,saved["id"],True)
        self.assertEqual(pack["cases"][0]["automation"],"manual")
        self.assertEqual(pack["cases"][0]["manual_procedure"],b["procedure"])
        self.assertEqual(pack["status"],"UNAPPROVED DRAFT")
        self.assertNotIn("TC-DUAL-01",{v["id"] for v in core.get(self.pid)["catalog"]["cases"]})
        core.cases(self.pid,{"version":core.get(self.pid)["version"],"cases":pack["cases"]})
        self.assertNotIn("TC-DUAL-01",core.get(self.pid)["approved_ids"])
        self.assertRaises(core.CoreError,d.export_design,self.pid,self.tid,saved["id"],True)

    def test_rank_canonical_gaps_separate_from_observations(self):
        doc=json.loads((Path(__file__).resolve().parents[2]/"templates"/"business-coverage-example.json").read_text())
        bc.import_map(self.pid,doc,bc.preview(self.pid,doc)["token"],True)
        recs=self.view()["recommendations"]
        self.assertEqual(recs[0]["kind"],"resolve-scope")
        self.assertTrue(any(v["id"].startswith("gap:") for v in recs))
        self.assertTrue(any(v["id"].startswith("candidate:") for v in recs))
        self.assertTrue(all(v["action"]=="review-only" for v in recs))
        self.assertEqual([d.RISKS[v["risk"]] for v in recs],sorted(d.RISKS[v["risk"]] for v in recs))

    def test_interrupted_scope_is_historical_only(self):
        ob.recover(self.pid,self.sid,True)
        self.assertFalse(self.view()["state"]["scope_current"])
        self.assertRaises(core.CoreError,self.explain)
        self.assertRaises(core.CoreError,self.cp)

    def test_project_isolation_and_http_guard(self):
        from fastapi.testclient import TestClient
        import app as wb
        other=core.create({"name":"Other"})["id"]
        self.assertRaises(core.CoreError,d.show,other,self.tid)
        route="/api/projects/"+self.pid+"/dual/"+self.tid
        with TestClient(wb.app) as client:
            self.assertEqual(client.get(route).status_code,200)
            self.assertEqual(client.post(route+"/action",json={"action":"message","data":{}}).status_code,403)
            hdr={"x-testhero-token":wb.TOKEN}
            for action in ("run","approve","navigate","invoke-model"):
                self.assertEqual(client.post(route+"/action",headers=hdr,json={"action":action,"data":{}}).status_code,422)
            self.assertEqual(client.post(route+"/action",headers=hdr,json={"action":"message","confirm":True,"data":{"version":0,"text":"Synthetic question","intent":"ask"}}).status_code,200)

if __name__=="__main__":unittest.main()
