"""Synthetic intelligence fixtures; no target traffic."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
import business_coverage as bc
import auto_explore as ex
import test_intelligence as ti
from test_auto_explore import plan_example,project_config

ROOT=Path(__file__).resolve().parents[2]
SOURCE="Synthetic fixture contract independently reviewed"
def seed_discovery(pid):
    """Synthetic stored discovery; separate browser fixture uses actual discovery."""
    s=core.get(pid);sid=core.uid();screens=[]
    for ac in s["project"]["accounts"]:
        app=next(a for a in s["project"]["applications"] if a["id"]==ac["application"])
        for path in ("/dashboard","/help"):
            controls=[]
            for selector,tag,kind in [("#role","h1",""),("#status","p",""),("#reference","p",""),("#amount","p",""),("#submit","button",""),("#approve","button",""),("#referenceInput","input","text"),("#amountInput","input","number"),("#password","input","password")]:
                controls.append({"selector":selector,"tag":tag,"type":kind,"required":tag=="input","disabled":False,"label":"","role":"","target":None})
            screen={"id":bc.hash_obj([ac["id"],path])[:20],"account":ac["id"],"application":app["id"],"url":app["url"]+path,"controls":controls,"forms":1,"tables":0}
            screen["fingerprint"]=bc.hash_obj(screen);screens.append(screen)
    d={"id":sid,"configuration_digest":core.scope_digest(s["project"]),"screens":screens,"issues":[],"pending":[]}
    with core.db() as c:c.execute("INSERT INTO discoveries VALUES(?,?,?,?,?)",(sid,pid,core.now(),"completed",core.dump(d)))
    return sid

def reviewed_map(pid):
    doc=json.loads((ROOT/"templates"/"business-coverage-example.json").read_text())
    doc["sources"][0]["reference"]=SOURCE
    doc["obligations"][0]["expected"]="Synthetic approved state and independently calculated amount"
    doc["obligations"][0]["components"]=["state","amount"]
    doc["mappings"]=[];doc["unknown_scope"]=[]
    bc.import_map(pid,doc,bc.preview(pid,doc)["token"],True)
    r=bc.status(pid);decision=lambda v:{"decision":v,"reason":"Independent synthetic fixture specification"}
    body={"revision":r["revision"],"fingerprint":r["fingerprint"],"previous_review_id":r["review_id"],"reviewer":"Human fixture reviewer","scope_confirmed":True,"scope_reason":"Synthetic fixture scope",
          "scenarios":{"SC-01":decision("applicable")},"rules":{"BR-01":decision("verified")},"oracles":{"OB-01":decision("confirmed")},"mappings":{},"exclusions":{}}
    bc.review(pid,body,True);return doc

def literal(v):return {"kind":"literal","literal":v,"model":None,"inputs":{},"source":SOURCE}
def field(name):return {"field":name,"literal":None}
def constant(v):return {"field":None,"literal":v}
def numeric():return {"kind":"decimal-model","literal":None,"model":"remaining_commitment","inputs":{"commitment":field("Commitment"),"called":field("Called")},"source":SOURCE}
def generation(did,mutating=False):
    plan=plan_example()
    # Use the original state plan for a manual mutation; read-only navigation
    # to Help for the automated fixture, with independent amount calculation.
    if not mutating:plan=ti.branch_plan(plan,["Help"],"ReadOnlyFixture",42)
    target="MakerPending" if mutating else "MakerHelp"
    return {"discovery":did,"plan":plan,"fields":[{"id":"Commitment","levels":["100"]},{"id":"Called","levels":["25"]}],"constraints":[],"max_datasets":10,
            "scenarios":[{"id":"ReviewScenario","title":"Verify synthetic amount and state","dimension":"reconciliation","path":["Submit"] if mutating else ["Help"],
                "preconditions":["Use isolated synthetic fixture"],"cleanup":["Operator independently resets fixture"],
                "assertions":[{"obligation":"OB-01","component":"state","state":target,"selector":"#status","kind":"text","expected":literal("Pending" if mutating else "Help"),"tolerance":None,"source_id":"SRC-01"},
                              {"obligation":"OB-01","component":"amount","state":target,"selector":"#amount","kind":"decimal","expected":numeric(),"tolerance":"0","source_id":"SRC-01"}]}]}

class Intelligence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=core.DB;core.DB=Path(self.tmp.name)/"private"/"db.sqlite3"
        self.pid=core.create({"name":"Synthetic Intelligence","demo":True})["id"];project_config(self.pid)
        self.did=seed_discovery(self.pid)
    def tearDown(self):core.DB=self.old;self.tmp.cleanup()
    def test_classification_and_scenario_candidates(self):
        r=ti.inspect(self.pid,self.did,True);a=r["actions"]
        self.assertTrue(any(x["semantic"]=="approve" for x in a))
        self.assertFalse(any(x["selector"]=="#password" for x in a))
        self.assertTrue(any(x["dimension"]=="self-approval" for x in r["scenario_candidates"]))
        self.assertTrue(all(x["confidence"]=="inferred" for x in a))
        self.assertRaises(core.CoreError,ti.inspect,self.pid,self.did,False)
    def test_pairwise_feasible_denominator_and_budget(self):
        fields=[{"id":"A","levels":["0","1"]},{"id":"B","levels":["0","1"]},{"id":"C","levels":["X","Y"]}]
        rules=[{"left":field("A"),"op":"le","right":field("B")}]
        m=ti.matrix(fields,rules,50)
        self.assertEqual(m["enumerated_combinations"],8);self.assertEqual(m["feasible_combinations"],6)
        self.assertTrue(m["complete"]);self.assertTrue(all(int(x["values"]["A"])<=int(x["values"]["B"]) for x in m["rows"]))
        self.assertFalse(ti.matrix(fields,rules,1)["complete"])
        self.assertRaises(core.CoreError,ti.matrix,fields,[{"left":field("A"),"op":"gt","right":constant("2")}])
        self.assertRaises(core.CoreError,ti.matrix,[{"id":"F"+str(i),"levels":[str(x) for x in range(8)]} for i in range(6)],[])
    def test_independent_oracle_and_comparator(self):
        self.assertEqual(ti.expected(numeric(),{"Commitment":"100","Called":"25"}),"75")
        self.assertRaises(ValueError,ti.expected,numeric(),{"Commitment":"10","Called":"25"})
        self.assertRaises(core.CoreError,ti.expected,numeric(),{"Commitment":"100"})
        p=ti.mutation_probe("decimal","75","0.01");self.assertEqual(p["mutants"],2);self.assertEqual(p["killed"],2)
        self.assertTrue(ti.mutation_probe("text","Approved",None)["baseline_matches"])
    def test_campaign_paths_and_fixture_lifecycle(self):
        b={"discovery":self.did,"plan":plan_example()};p=ti.campaign_preview(self.pid,b)
        self.assertEqual(p["branches"][0]["target"],"Submit");self.assertTrue(p["state_graph"]["entities"])
        self.assertRaises(core.CoreError,ti.campaign_save,self.pid,b,p["token"],False)
        c=ti.campaign_save(self.pid,b,p["token"],True);cid=c["id"]
        request={"target":"Help","fixture":"FreshA","seed":100,"variant":"nominal","reviewer":"QA","isolation_reason":"Fresh isolated fixture"}
        f=ti.reserve_branch(self.pid,cid,request,True)
        self.assertEqual([x["id"] for x in f["plan"]["actions"]],["Help"]);self.assertFalse(f["plan"]["allow_writes"])
        self.assertRaises(core.CoreError,ti.reserve_branch,self.pid,cid,{**request,"target":"Submit","fixture":"FreshB","seed":101},True)
        r=ex.begin(self.pid,f["plan"],f["preview_token"],True)
        ex.record(self.pid,r["id"],{"kind":"initial","action":None,"expected_state":"MakerNew","observed_state":"MakerNew","outcome":"matched","reason":"predicate-match","writes":0})
        ex.start_transition(self.pid,r["id"],"Help")
        ex.record(self.pid,r["id"],{"kind":"transition","action":"Help","expected_state":"MakerHelp","observed_state":"MakerHelp","outcome":"matched","reason":"predicate-match","writes":0})
        ex.finish(self.pid,r["id"],"completed","step-limit")
        ti.resolve_branch(self.pid,cid,f["id"],{"run":r["id"],"decision":"attach","reviewer":"QA","cleanup_reason":"Fixture reset verified"},True)
        v=ti.campaign_show(self.pid,cid)
        self.assertNotIn("Help",[x["target"] for x in v["next_branches"]])
        self.assertRaises(core.CoreError,ti.reserve_branch,self.pid,cid,{**request,"target":"Submit"},True)
    def test_no_generation_without_reviewed_map(self):
        self.assertRaises(core.CoreError,ti.generate_preview,self.pid,generation(self.did))
    def test_complete_read_only_draft_and_exact_mapping(self):
        reviewed_map(self.pid);spec=generation(self.did);p=ti.generate_preview(self.pid,spec)
        self.assertEqual(len(p["drafts"]),1);draft=p["drafts"][0];case=draft["case"]
        self.assertTrue(case["intelligence_read_only"]);self.assertEqual(case["automation"],"automated")
        self.assertEqual(case["generation_data"]["Called"],"25");self.assertEqual(len(draft["links"]),2)
        for link in draft["links"]:self.assertTrue(case["steps"][link["assertion"]-1]["action"].startswith("assert_"))
        self.assertFalse(p["remaining_components"]);self.assertEqual(bc.status(self.pid)["metrics"]["obligations"]["design"]["covered"],0)
        changed=copy.deepcopy(case);changed["steps"].append({"account":"maker","action":"click","selector":"#submit"})
        self.assertRaises(ValueError,core.validate,core.get(self.pid)["project"],{"cases":[changed]})
    def test_mutating_path_and_unobserved_selector_stay_manual(self):
        reviewed_map(self.pid);p=ti.generate_preview(self.pid,generation(self.did,True));c=p["drafts"][0]["case"]
        self.assertEqual(c["automation"],"manual");self.assertEqual(c["steps"],[])
        manual=c["manual_procedure"]["steps"]
        self.assertLess(next(i for i,v in enumerate(manual) if v.startswith("Set #referenceInput")),next(i for i,v in enumerate(manual) if "perform reviewed submit" in v))
        spec=generation(self.did);spec["scenarios"][0]["assertions"][0]["selector"]="#unobserved"
        self.assertEqual(ti.generate_preview(self.pid,spec)["drafts"][0]["case"]["automation"],"manual")
    def test_source_and_data_are_independent(self):
        reviewed_map(self.pid);spec=generation(self.did)
        spec["scenarios"][0]["assertions"][0]["expected"]["source"]="Copied from UI"
        self.assertRaises(core.CoreError,ti.generate_preview,self.pid,spec)
        spec=generation(self.did);spec["fields"].append({"id":"Reference","levels":["A"]})
        self.assertRaises(core.CoreError,ti.generate_preview,self.pid,spec)
    def test_preview_review_export_and_stale_context(self):
        reviewed_map(self.pid);spec=generation(self.did);p=ti.generate_preview(self.pid,spec)
        self.assertRaises(core.CoreError,ti.generate_save,self.pid,spec,"bad",True)
        b=ti.generate_save(self.pid,spec,p["token"],True);bid=b["id"]
        self.assertRaises(core.CoreError,ti.export_batch,self.pid,bid,True)
        decision={"previous_review_id":None,"reviewer":"QA","decisions":{x["case"]["id"]:{"decision":"accept-draft","reason":"Independent expected outcomes reviewed"} for x in b["drafts"]}}
        ti.batch_review(self.pid,bid,decision,True)
        self.assertRaises(core.CoreError,ti.batch_review,self.pid,bid,decision,True)
        self.assertRaises(core.CoreError,ti.export_batch,self.pid,bid,False)
        pack=ti.export_batch(self.pid,bid,True)
        self.assertEqual(pack["status"],"UNAPPROVED DRAFTS")
        core.cases(self.pid,{"version":core.get(self.pid)["version"],"cases":pack["cases"]})
        self.assertNotIn(pack["cases"][0]["id"],core.get(self.pid)["approved_ids"])
        self.assertRaises(core.CoreError,ti.export_batch,self.pid,bid,True)
    def test_exact_duplicate_and_project_isolation(self):
        reviewed_map(self.pid);spec=generation(self.did)
        second={**copy.deepcopy(spec["scenarios"][0]),"id":"OtherScenario"};spec["scenarios"].append(second)
        p=ti.generate_preview(self.pid,spec)
        self.assertEqual(len(p["drafts"]),1);self.assertEqual(len(p["duplicates"]),1)
        b=ti.generate_save(self.pid,spec,p["token"],True)
        other=core.create({"name":"Other"})["id"]
        self.assertRaises(core.CoreError,ti.batch_show,other,b["id"])
    def test_http_guard(self):
        import app as wb
        from fastapi.testclient import TestClient
        path="/api/projects/"+self.pid+"/intelligence"
        with TestClient(wb.app) as client:
            self.assertEqual(client.get(path).status_code,200)
            self.assertEqual(client.post(path+"/action",json={"action":"inspect","data":{"discovery":self.did}}).status_code,403)
            hdr={"x-testhero-token":wb.TOKEN}
            for action in ("run","approve","invoke-model","execute"):
                self.assertEqual(client.post(path+"/action",headers=hdr,json={"action":action,"data":{}}).status_code,422)

if __name__=="__main__":unittest.main()
