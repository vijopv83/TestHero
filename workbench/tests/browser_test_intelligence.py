"""Actual Chromium fixture: generated read-only case, seeded target fault, UI."""
import copy
import json
import os
import sys
import tempfile
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_intelligence import reviewed_map,generation
from test_auto_explore import project_config
import core
import test_intelligence as ti
import webqa
from discovery import discover
from playwright.sync_api import sync_playwright,expect
from execution import run_element_step
from types import SimpleNamespace

class Fixture:
    amount="75"
    posts=0
    def __init__(self):self.servers=[]
    def start(self,role):
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                if self.path not in ("/","/dashboard","/help"):self.send_response(404);self.end_headers();return
                state="Help" if self.path=="/help" else "New"
                body=f'<h1 id="role">{role}</h1><p id="status">{state}</p><p id="amount">{owner.amount}</p><a id="help" href="/help">Help</a><a id="dashboard" href="/dashboard">Dashboard</a>'
                self.send_response(200);self.send_header("Content-Type","text/html");self.end_headers();self.wfile.write(body.encode())
            def do_POST(self):owner.posts+=1;self.send_response(200);self.end_headers()
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.servers.append(server);Thread(target=server.serve_forever,daemon=True).start()
        return "http://127.0.0.1:"+str(server.server_port)
    def close(self):
        for server in self.servers:server.shutdown();server.server_close()

def main():
    fixture=Fixture();old_db=core.DB;old_root=webqa.ROOT
    try:
        a,b=fixture.start("Maker"),fixture.start("Checker")
        with tempfile.TemporaryDirectory() as temp:
            core.DB=Path(temp)/"fixture.sqlite3";webqa.ROOT=Path(temp)/"runner";webqa.ROOT.mkdir()
            pid=core.create({"name":"Intelligence fixture","demo":True})["id"];project_config(pid,a,b)
            s=core.get(pid)
            # Actual browser discovery with stored evidence.
            did=core.begin_discovery(pid,{"version":s["version"],"confirm":True,"max_pages":8},True)["id"]
            reviewed_map(pid);spec=generation(did);p=ti.generate_preview(pid,spec)
            assert len(p["drafts"])==1,p
            case=p["drafts"][0]["case"];assert case["automation"]=="automated",p
            batch=ti.generate_save(pid,spec,p["token"],True)
            ti.batch_review(pid,batch["id"],{"previous_review_id":None,"reviewer":"SyntheticQA","decisions":{case["id"]:{"decision":"accept-draft","reason":"Independent synthetic expected values reviewed"}}},True)
            pack=ti.export_batch(pid,batch["id"],True)
            s=core.cases(pid,{"version":core.get(pid)["version"],"cases":pack["cases"]})
            assert case["id"] not in core.get(pid)["approved_ids"]
            # Test-only human fixture approval record; use actual canonical execution code.
            core.approve_cases(pid,{"version":s["version"],"ids":[case["id"]],"reviewer":"SyntheticQA","confirm":True})
            s=core.get(pid);assert case["id"] in s["approved_ids"]
            chosen=next(x for x in s["catalog"]["cases"] if x["id"]==case["id"])
            apps,accounts,_=webqa.validate(s["project"],{"cases":[chosen]})
            args=SimpleNamespace(build="BASELINE",chromium=os.getenv("TESTHERO_CHROMIUM"),evidence_dir=None,read_only=False)
            approval={"approved_ids":[case["id"]],"digest":webqa.digest(s["project"],{"cases":[chosen]})}
            webqa.run(s["project"],apps,accounts,[chosen],args,approval)
            def latest(build):
                return next(json.loads(x.read_text()) for x in (webqa.ROOT/"runs").glob("*.json") if json.loads(x.read_text())["build"]==build)
            baseline=latest("BASELINE");assert baseline["results"][0]["status"]=="PASS",baseline
            fixture.amount="76";args.build="MUTANT";webqa.run(s["project"],apps,accounts,[chosen],args,approval)
            mutant=latest("MUTANT");assert mutant["results"][0]["status"]=="FAIL",mutant
            assert fixture.posts==0
            # Actual local Workbench view navigation; historical batch stays visible.
            from fastapi.testclient import TestClient
            import app as wb
            with TestClient(wb.app) as client,sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
                page=browser.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
                def route(rt):
                    req=rt.request;u=urlsplit(req.url)
                    res=client.request(req.method,u.path+("?" +u.query if u.query else ""),headers={"x-testhero-token":req.headers.get("x-testhero-token",""),"content-type":req.headers.get("content-type","application/json")},content=req.post_data or "")
                    rt.fulfill(status=res.status_code,headers={k:v for k,v in res.headers.items() if k not in ("content-length","content-encoding","transfer-encoding")},body=res.content)
                page.route("http://testserver/**",route);page.goto("http://testserver/")
                page.get_by_role("button",name="Test intelligence",exact=True).click()
                page.get_by_role("heading",name="Application intelligence",exact=True).wait_for()
                for label,heading in [("Adaptive campaigns","Adaptive exploration campaigns"),("Oracle & data","Independent oracle & constrained data"),("Generate & review tests","Generate and review test cases")]:
                    page.get_by_role("group",name="Intelligence views").get_by_role("button",name=label,exact=True).click();page.get_by_role("heading",name=heading,exact=True).wait_for()
                page.locator('[data-int-batch="'+batch["id"]+'"]').click();page.get_by_role("heading",name="Draft batch",exact=True).wait_for()
                assert page.get_by_text("Historical/stale context",exact=False).is_visible()
                for width in (320,390,768,1440):page.set_viewport_size({"width":width,"height":900});assert page.locator("#intResult").is_visible()
                assert not errors,errors;browser.close()
        print(json.dumps({"status":"PASS","scope":"Actual synthetic Chromium discovery-to-generated-case execution and one seeded numeric target fault, four Workbench views; not real-project or agent acceptance","baseline":"PASS","mutant":"FAIL","writes":fixture.posts}))
    finally:fixture.close();core.DB=old_db;webqa.ROOT=old_root

if __name__=="__main__":main()
