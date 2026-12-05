"""Synthetic P13-P18 contract tests: never connect to a target."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
import auto_explore as ex
import observation as ob
import business_coverage as bc

ROOT=Path(__file__).resolve().parents[2]
def plan_example():return json.loads((ROOT/"templates"/"auto-explore-plan-example.json").read_text())
def project_config(pid,maker="http://127.0.0.1:18765",checker="http://127.0.0.1:18766"):
    s=core.get(pid);p=copy.deepcopy(s["project"])
    p["applications"]=[{"id":"staff","url":maker,"roles":["Maker"]},{"id":"review","url":checker,"roles":["Checker"]}]
    p["accounts"]=[{"id":"maker","application":"staff","role":"Maker","anonymous":True},{"id":"checker","application":"review","role":"Checker","anonymous":True}]
    # Preserve the demo requirement and revision; only portal/account fixtures change.
    return core.config(pid,{"version":s["version"],"project":p})

class Explore(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=core.DB;core.DB=Path(self.tmp.name)/"private"/"workbench.sqlite3"
        self.pid=core.create({"name":"Synthetic Explore","demo":True})["id"]
        self.project=project_config(self.pid);self.plan=plan_example()
    def tearDown(self):
        core.DB=self.old;self.tmp.cleanup()
    def begin(self,plan=None):
        p=plan or self.plan
        return ex.begin(self.pid,p,ex.preview(self.pid,p)["token"],True,True)
    def event(self,run,action=None,expected="MakerNew",observed="MakerNew",outcome="matched",writes=0):
        if action:ex.start_transition(self.pid,run["id"],action)
        return ex.record(self.pid,run["id"],{"kind":"transition" if action else "initial","action":action,"expected_state":expected,"observed_state":observed,
                 "outcome":outcome,"reason":"predicate-match" if outcome=="matched" else "predicate-mismatch","writes":writes})
    def test_seeded_data_and_boundaries(self):
        p=self.plan
        a=ex.synthetic(p["fields"],p["seed"],"nominal")
        self.assertEqual(a,ex.synthetic(p["fields"],p["seed"],"nominal"))
        self.assertNotEqual(a["Reference"],ex.synthetic(p["fields"],43,"nominal")["Reference"])
        for variant,amount in [("minimum","1"),("maximum","100"),("below-minimum","0"),("above-maximum","101")]:
            b=ex.synthetic(p["fields"],42,variant);self.assertEqual(b["Amount"],amount);self.assertEqual(b["Reference"],a["Reference"])
    def test_preview_requires_no_navigation_and_explicit_write_consent(self):
        p=ex.preview(self.pid,self.plan)
        self.assertEqual(ex.listing(self.pid),[])
        self.assertRaises(core.CoreError,ex.begin,self.pid,self.plan,p["token"],False,True)
        self.assertRaises(core.CoreError,ex.begin,self.pid,self.plan,p["token"],True,False)
        self.assertEqual(ex.listing(self.pid),[])
    def test_invalid_plan_fields_and_scope(self):
        for key,value in [("minutes",31),("max_steps",41),("allow_writes",False),("initial","Unknown")]:
            p={**self.plan,key:value};self.assertRaises(core.CoreError,ex.preview,self.pid,p)
        for path in ("/delete","/login","/payment","/submit?x=1","https://example.com/submit"):
            p=copy.deepcopy(self.plan);p["actions"][0]["write_path"]=path;self.assertRaises(core.CoreError,ex.preview,self.pid,p)
        p=copy.deepcopy(self.plan);p["actions"][0]["fills"][0]["selector"]="#password";self.assertRaises(core.CoreError,ex.preview,self.pid,p)
        p=copy.deepcopy(self.plan);p["actions"][0]["requirements"]={"REQ-01":999};self.assertRaises(core.CoreError,ex.preview,self.pid,p)
    def test_handoff_requires_common_synthetic_reference(self):
        p=copy.deepcopy(self.plan);p["states"][2]["probes"]=p["states"][2]["probes"][:1]
        self.assertRaises(core.CoreError,ex.preview,self.pid,p)
        p=copy.deepcopy(self.plan);p["actions"][1]["kind"]="navigate";self.assertRaises(core.CoreError,ex.preview,self.pid,p)
    def test_stale_plan_and_browser_job_exclusion(self):
        p=ex.preview(self.pid,self.plan)
        changed={**self.plan,"seed":43}
        self.assertRaises(core.CoreError,ex.begin,self.pid,changed,p["token"],True,True)
        r=self.begin()
        self.assertRaises(core.CoreError,self.begin)
        self.assertRaises(core.CoreError,core.begin_discovery,self.pid,{"version":core.get(self.pid)["version"],"confirm":True},True)
        self.assertRaises(core.CoreError,core.config,self.pid,{"version":core.get(self.pid)["version"],"project":self.project["project"]})
        with core.db() as c:
            self.assertRaises(core.CoreError,ob.no_active,c)
        self.assertRaises(core.CoreError,ex.recover,self.pid,r["id"],False)
        ex.recover(self.pid,r["id"],True)
        self.assertRaises(core.CoreError,self.begin)
        p={**self.plan,"fixture":"NewFixture"};self.begin(p)
    def test_scheduler_prioritizes_and_does_not_replay(self):
        r=self.begin();h=[self.event(r)]
        self.assertEqual(ex.pick(r,h,"MakerNew")["id"],"Submit")
        self.assertRaises(core.CoreError,self.event,r,"Help","MakerHelp","MakerHelp")
        h.append(self.event(r,"Submit","MakerPending","MakerPending",writes=1))
        self.assertEqual(ex.pick(r,h,"MakerPending")["id"],"ToChecker")
        self.assertEqual(ex.pick(r,h,"MakerNew")["id"],"Help")
    def test_state_mismatch_stops_and_draft_is_reviewed_only(self):
        r=self.begin();self.event(r)
        self.event(r,"Submit","MakerPending",None,"mismatch",writes=1)
        self.assertRaises(core.CoreError,self.event,r,"Submit","MakerPending","MakerPending",writes=1)
        ex.finish(self.pid,r["id"],"blocked","unexpected-state")
        d=ex.detail(self.pid,r["id"]);f=next(x for x in d["findings"] if x["kind"]=="candidate-defect")
        self.assertEqual(d["counts"]["unexplored"],4)
        self.assertEqual(ex.handoff(self.pid,r["id"],True)["draft_candidates"],[])
        review={"finding_id":f["id"],"previous_review_id":None,"reviewer":"QA01","decision":"propose-test","reason":"Review independent fixture contract"}
        self.assertRaises(core.CoreError,ex.review,self.pid,r["id"],review,False)
        ex.review(self.pid,r["id"],review,True)
        self.assertRaises(core.CoreError,ex.review,self.pid,r["id"],review,True)
        pack=ex.handoff(self.pid,r["id"],True)
        self.assertEqual(len(pack["draft_candidates"]),1)
        self.assertEqual(pack["draft_candidates"][0]["status"],"UNAPPROVED DESIGN CANDIDATE")
        self.assertEqual(bc.status(self.pid)["status"],"NOT ASSESSED")
        self.assertEqual(core.get(self.pid)["version"],self.project["version"])
    def test_coverage_priority_uses_explicit_obligation(self):
        doc=json.loads((ROOT/"templates"/"business-coverage-example.json").read_text())
        bc.import_map(self.pid,doc,bc.preview(self.pid,doc)["token"],True)
        oid=doc["obligations"][0]["id"];p=copy.deepcopy(self.plan)
        p["actions"][0]["risk"]="low";p["actions"][4]["risk"]="low";p["actions"][4]["obligation_ids"]=[oid]
        d=ex.preview(self.pid,p)
        self.assertEqual(d["priorities"]["Help"]["uncovered"],[oid])
        self.assertEqual(ex.pick(d,[],"MakerNew")["id"],"Help")
    def test_context_changes_invalidate_plan_and_handoff(self):
        r=self.begin();self.event(r);self.event(r,"Submit","MakerPending","MakerPending",writes=1)
        ex.finish(self.pid,r["id"],"completed","frontier-exhausted")
        f=next(x for x in ex.detail(self.pid,r["id"])["findings"] if x["kind"]=="observed-path")
        ex.review(self.pid,r["id"],{"finding_id":f["id"],"previous_review_id":None,"reviewer":"QA01","decision":"propose-test","reason":"Independent fixture contract"},True)
        self.assertTrue(ex.handoff(self.pid,r["id"],True)["draft_candidates"])
        core.cases(self.pid,{"version":core.get(self.pid)["version"],"cases":[{"id":"TC-NEW","title":"New case","expected":"Correct","oracle_source":"Synthetic contract","requirements":{"REQ-01":1},"automation":"manual","steps":[]}]})
        self.assertFalse(ex.handoff(self.pid,r["id"],True)["context_current"])
        self.assertEqual(ex.handoff(self.pid,r["id"],True)["draft_candidates"],[])
    def test_private_project_and_api_no_start_or_ingestion(self):
        from fastapi.testclient import TestClient
        import app as wb
        r=self.begin();other=core.create({"name":"Other"})["id"]
        self.assertRaises(core.CoreError,ex.detail,other,r["id"])
        path="/api/projects/"+self.pid+"/exploration"
        with TestClient(wb.app) as client:
            self.assertEqual(client.get(path).status_code,200)
            self.assertEqual(client.get(path+"/"+r["id"]).status_code,200)
            self.assertEqual(client.post(path+"/action",json={"action":"preview","data":{"plan":self.plan}}).status_code,403)
            hdr={"x-testhero-token":wb.TOKEN}
            for name in ("run","record","recover","execute"):
                self.assertEqual(client.post(path+"/action",headers=hdr,json={"action":name,"data":{}}).status_code,422)
            self.assertEqual(client.post(path+"/action",headers=hdr,json={"action":"preview","data":{"plan":self.plan}}).status_code,200)
    def test_durable_intent_and_context_drift_preserve_uncertainty(self):
        r=self.begin();self.event(r)
        ex.start_transition(self.pid,r["id"],"Submit")
        self.assertEqual(ex.detail(self.pid,r["id"])["run"]["in_flight"]["action"],"Submit")
        self.assertRaises(core.CoreError,ex.start_transition,self.pid,r["id"],"Submit")
        core.cases(self.pid,{"version":core.get(self.pid)["version"],"cases":[{"id":"TC-DRIFT","title":"New case","expected":"Correct","oracle_source":"Synthetic contract","requirements":{"REQ-01":1},"automation":"manual","steps":[]}]})
        item=ex.record(self.pid,r["id"],{"kind":"transition","action":"Submit","expected_state":"MakerPending","observed_state":"MakerPending","outcome":"matched","reason":"predicate-match","writes":1})
        self.assertFalse(item["context_current"])
        self.assertRaises(core.CoreError,ex.start_transition,self.pid,r["id"],"ToChecker")
        ex.finish(self.pid,r["id"],"interrupted","scope-changed")
        self.assertEqual(ex.handoff(self.pid,r["id"],True)["draft_candidates"],[])
    def test_recovery_retains_uncertain_intent(self):
        r=self.begin();self.event(r);ex.start_transition(self.pid,r["id"],"Submit")
        ex.recover(self.pid,r["id"],True)
        self.assertEqual(ex.detail(self.pid,r["id"])["run"]["in_flight"]["action"],"Submit")
        self.assertRaises(core.CoreError,self.begin)
    def test_backup_guard(self):
        import qa_backup as backup
        r=self.begin();dest=Path(self.tmp.name)/"backup"
        self.assertRaises(ValueError,backup.backup,dest,True)
        ex.recover(self.pid,r["id"],True)
        self.assertGreater(backup.backup(dest,True)["bytes"],0)

if __name__=="__main__":unittest.main()
