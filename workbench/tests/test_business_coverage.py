"""Synthetic deterministic coverage fixtures. No browser/network needed."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
import business_coverage as bc
import coverage_report as report


class Coverage(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=core.DB
        core.DB=Path(self.tmp.name)/"private"/"workbench.sqlite3"
        self.s=core.create({"name":"PRIVATE_PROJECT","demo":True})
        self.pid=self.s["id"]
        self.case=self.s["catalog"]["cases"][0]
        self.cid=self.case["id"]
        self.req=next(iter(self.case["requirements"]))
        self.doc={
            "schema_version":1,
            "sources":[{"id":"SRC","revision":1,"reference":"PRIVATE_CONTRACT","version":"1","kind":"requirement"}],
            "nodes":[{"id":i,"revision":1,"type":kind,"parent_id":parent,"title":title,"source_ids":["SRC"]} for i,kind,parent,title in
                     [("MOD","module",None,"PRIVATE_MODULE"),("PROC","process","MOD","Process"),("UC","use_case","PROC","Use case")]],
            "rules":[{"id":"RULE","revision":1,"statement":"Checker approves after maker submission","source_ids":["SRC"]}],
            "scenarios":[{"id":"SC","revision":1,"use_case_ids":["UC"],"title":"Submit and approve","risk":"critical","applicability":"applicable","source_ids":["SRC"],"dimensions":{"role":["maker","checker"]}}],
            "obligations":[{"id":"OB","revision":1,"scenario_id":"SC","expected":"PRIVATE_EXPECTED","oracle":"Contract approved expectation","source_ids":["SRC"],"rule_ids":["RULE"],"requirements":self.case["requirements"],"components":["pending","approved"]}],
            "mappings":[{"id":"MAP1","obligation_id":"OB","component":"pending","case_id":self.cid,"case_revision":self.case["revision"],"assertion":3,"datasets":[None],"rationale":"Pending assertion"},
                        {"id":"MAP2","obligation_id":"OB","component":"approved","case_id":self.cid,"case_revision":self.case["revision"],"assertion":9,"datasets":[None],"rationale":"Approved assertion"}],
            "unknown_scope":[],"requirement_exclusions":{}
        }

    def tearDown(self):
        core.DB=self.old
        self.tmp.cleanup()

    def import_doc(self):
        token=bc.preview(self.pid,self.doc)["token"]
        return bc.import_map(self.pid,self.doc,token,True)

    def decision(self,decision):
        return {"decision":decision,"reason":"Synthetic reviewed decision"}

    def body(self,**kwargs):
        status=bc.status(self.pid)
        return {"revision":status["revision"],"fingerprint":status["fingerprint"],"previous_review_id":status["review_id"],
                "reviewer":"Human fixture reviewer","scope_confirmed":True,"scope_reason":"Synthetic reviewed scope",
                "scenarios":{x["id"]:self.decision("applicable") for x in self.doc["scenarios"]},
                "rules":{x["id"]:self.decision("verified") for x in self.doc["rules"]},
                "oracles":{x["id"]:self.decision("confirmed") for x in self.doc["obligations"]},
                "mappings":{x["id"]:self.decision("adequate") for x in self.doc["mappings"]},
                "exclusions":{},**kwargs}

    def review(self,**kwargs):
        return bc.review(self.pid,self.body(**kwargs),True)

    def design(self):
        return bc.status(self.pid)["metrics"]["obligations"]["design"]

    def test_unmapped_legacy_and_draft(self):
        self.assertEqual(bc.status(self.pid)["status"],"NOT ASSESSED")
        self.import_doc()
        self.assertEqual(self.design()["covered"],0)
        self.assertFalse(bc.status(self.pid)["scope_current"])

    def test_partial_and_complete_rollups(self):
        self.import_doc()
        self.review(mappings={"MAP1":self.decision("adequate"),"MAP2":self.decision("weak")})
        self.assertEqual(bc.status(self.pid)["obligations"][0]["status"],"PARTIAL")
        self.assertEqual(self.design()["covered"],0)
        self.review()
        d=bc.status(self.pid)
        for scope in ("obligations","scenarios","use_cases","processes","modules"):
            self.assertEqual(d["metrics"][scope]["design"]["covered"],1)
        self.assertEqual(d["metrics"]["obligations"]["verified"]["covered"],None)

    def test_assertion_not_navigation_and_duplicate(self):
        self.doc["mappings"][0]["assertion"]=2
        with self.assertRaises(core.CoreError):bc.preview(self.pid,self.doc)
        self.doc["mappings"][0]["assertion"]=3
        self.doc["mappings"].append({**self.doc["mappings"][0],"id":"DUP"})
        with self.assertRaises(core.CoreError):bc.preview(self.pid,self.doc)

    def test_unconfirmed_oracle_cannot_be_adequate(self):
        self.import_doc()
        with self.assertRaises(core.CoreError):self.review(oracles={"OB":self.decision("unconfirmed")})
        self.assertEqual(bc.history(self.pid)["reviews"],[])

    def test_preview_and_review_concurrency(self):
        token=bc.preview(self.pid,self.doc)["token"]
        with self.assertRaises(core.CoreError):bc.import_map(self.pid,self.doc,"invalid",True)
        bc.import_map(self.pid,self.doc,token,True)
        with self.assertRaises(core.CoreError):bc.import_map(self.pid,self.doc,token,True)
        body=self.body()
        bc.review(self.pid,body,True)
        with self.assertRaises(core.CoreError):bc.review(self.pid,body,True)
        self.assertEqual(len(bc.history(self.pid)["reviews"]),1)

    def test_change_and_revision_history(self):
        self.import_doc();self.review()
        snapshot=bc.snapshot(self.pid,confirm=True)
        s=core.get(self.pid)
        core.cases(self.pid,{"version":s["version"],"cases":[{**self.case,"title":"Changed"}]})
        d=bc.status(self.pid)
        self.assertFalse(d["scope_current"])
        self.assertTrue(all(x["stale"] for x in d["mappings"]))
        self.assertEqual(d["metrics"]["obligations"]["design"]["covered"],0)
        self.assertEqual(bc.stored_snapshot(self.pid,snapshot["id"])["metrics"]["obligations"]["design"]["covered"],1)
        self.assertRaises(core.CoreError,bc.preview,self.pid,self.doc)

    def test_no_silent_remove_or_revision_reuse(self):
        self.import_doc()
        self.doc["nodes"][0]["title"]="Changed without revision"
        self.assertRaises(core.CoreError,bc.preview,self.pid,self.doc)
        self.doc["nodes"][0]["revision"]=2
        self.import_doc()
        self.assertEqual(len(bc.history(self.pid)["maps"]),2)
        self.assertEqual(bc.show(self.pid,1)["map"]["document"]["nodes"][0]["title"],"PRIVATE_MODULE")

    def test_unknown_and_zero_denominator(self):
        self.doc["scenarios"][0]["applicability"]="unknown"
        self.import_doc()
        d=bc.status(self.pid)
        self.assertEqual(d["unknown_scenarios"],1)
        self.assertIsNone(d["metrics"]["obligations"]["design"]["percent"])
        self.assertFalse(d["scope_complete_within_inventory"])

    def test_new_requirement_unrepresented(self):
        self.import_doc();self.review()
        s=core.get(self.pid);p=copy.deepcopy(s["project"]);p["requirements"].append({"id":"NEW","revision":1,"title":"New rule"})
        core.config(self.pid,{"version":s["version"],"project":p})
        d=bc.status(self.pid)
        self.assertIn("NEW",d["unrepresented_requirements"])
        self.assertFalse(d["scope_current"])
        self.assertEqual(d["metrics"]["obligations"]["design"]["covered"],1)

    def test_gap_disposition_never_waives_coverage(self):
        self.doc["mappings"].pop()
        self.import_doc();self.review()
        d=bc.status(self.pid);g=next(g for g in d["gaps"] if g["type"]=="missing_component")
        body={"revision":d["revision"],"fingerprint":d["fingerprint"],"coverage_review_id":d["review_id"],"gap_key":g["key"],"previous_disposition_id":None,"reviewer":"Reviewer","owner":"QA","decision":"accepted-risk","reason":"Synthetic"}
        bc.dispose_gap(self.pid,body,True)
        d=bc.status(self.pid)
        self.assertEqual(next(g for g in d["gaps"] if g["key"]==body["gap_key"])["disposition"]["decision"],"accepted-risk")
        self.assertEqual(d["metrics"]["obligations"]["design"]["covered"],0)
        self.assertEqual(d["assessment"],"INSUFFICIENT COVERAGE EVIDENCE")
        self.assertRaises(core.CoreError,bc.dispose_gap,self.pid,body,True)

    def seed_run(self,stamp,status="completed",result="PASS",build="B1",steps=(3,9)):
        """Direct synthetic stored fixture, not actual browser acceptance."""
        s=core.get(self.pid);rid=core.uid()
        data={"id":rid,"build":build,"environment":s["project"]["environment"],"snapshot":s,"selected":[self.cid],
              "results":[{"id":self.cid,"revision":self.case["revision"],"status":result,"step_results":[{"phase":"test","step":i,"action":"assert_text","status":"PASS"} for i in steps]}]}
        with core.db() as c:c.execute("INSERT INTO runs VALUES(?,?,?,?,?)",(rid,self.pid,stamp,status,core.dump(data)))
        return rid

    def test_execution_needs_steps_and_latest_run(self):
        self.import_doc();self.review()
        core.approve_cases(self.pid,{"version":core.get(self.pid)["version"],"ids":[self.cid],"reviewer":"Fixture reviewer","confirm":True})
        self.seed_run("2026-01-01T00:00:00Z",steps=(3,))
        self.assertEqual(bc.status(self.pid,"B1")["metrics"]["obligations"]["verified"]["covered"],0)
        self.seed_run("2026-01-02T00:00:00Z")
        self.assertEqual(bc.status(self.pid,"B1")["metrics"]["obligations"]["verified"]["covered"],1)
        self.seed_run("2026-01-03T00:00:00Z",status="interrupted")
        self.assertEqual(bc.status(self.pid,"B1")["metrics"]["obligations"]["verified"]["covered"],0)
        self.assertEqual(bc.status(self.pid,"B2")["metrics"]["obligations"]["verified"]["covered"],0)

    def test_one_case_maps_to_multiple_obligations_without_duplicate_counts(self):
        second={**self.doc["obligations"][0],"id":"OB2","components":["approved"]}
        self.doc["obligations"].append(second)
        self.doc["mappings"].append({**self.doc["mappings"][1],"id":"MAP3","obligation_id":"OB2"})
        self.import_doc();self.review()
        d=bc.status(self.pid)
        self.assertEqual(d["metrics"]["obligations"]["design"]["covered"],2)
        self.assertEqual(d["metrics"]["scenarios"]["design"]["covered"],1)
        self.assertEqual(d["metrics"]["use_cases"]["design"]["covered"],1)
        self.assertEqual(d["orphan_cases"],[])

    def test_reviewed_exclusion_is_not_coverage(self):
        self.doc["requirement_exclusions"]={self.req:{"revision":1,"reason":"Synthetic excluded scope"}}
        self.import_doc()
        with self.assertRaises(core.CoreError):
            self.review(exclusions={self.req:self.decision("accepted")})
        self.review(scenarios={"SC":self.decision("excluded")},
                    mappings={"MAP1":self.decision("rejected"),"MAP2":self.decision("rejected")},
                    exclusions={self.req:self.decision("accepted")})
        d=bc.status(self.pid)
        self.assertEqual(d["excluded_scenarios"],1)
        self.assertIsNone(d["metrics"]["obligations"]["design"]["percent"])
        self.assertEqual(d["unrepresented_requirements"],[])
        self.assertFalse(d["scope_complete_within_inventory"])

    def test_new_map_source_revision_needs_new_review(self):
        self.import_doc();self.review()
        self.doc["sources"][0].update(revision=2,version="2")
        self.import_doc()
        self.assertEqual(self.design()["covered"],0)
        self.assertIsNone(bc.status(self.pid)["review_id"])
        self.assertIsNotNone(bc.show(self.pid,1)["review"])

    def test_requirement_revision_drift(self):
        self.import_doc();self.review()
        s=core.get(self.pid);p=copy.deepcopy(s["project"])
        next(x for x in p["requirements"] if x["id"]==self.req)["revision"]+=1
        core.config(self.pid,{"version":s["version"],"project":p})
        d=bc.status(self.pid)
        self.assertEqual(d["obligations"][0]["status"],"STALE")
        self.assertIn(self.req,d["unrepresented_requirements"])
        self.assertEqual(d["metrics"]["obligations"]["design"]["covered"],0)

    def test_privacy_and_isolation(self):
        self.import_doc();self.review()
        d=bc.status(self.pid)
        public=report.render(d,True)
        for v in ("PRIVATE_MODULE","PRIVATE_EXPECTED",self.cid,self.pid,"PRIVATE_CONTRACT"):
            self.assertNotIn(v,public)
        self.assertIn("PRIVATE_MODULE",report.render(d))
        out=Path(self.tmp.name)/"report.html"
        self.assertRaises(ValueError,report.export,d,out)
        report.export(d,out,public=True)
        self.assertRaises(FileExistsError,report.export,d,out,"html",True)
        other=core.create({"name":"OTHER"})["id"]
        self.assertEqual(bc.status(other)["status"],"NOT ASSESSED")
        self.assertRaises(core.CoreError,bc.show,other,1)


if __name__=="__main__":
    unittest.main()
