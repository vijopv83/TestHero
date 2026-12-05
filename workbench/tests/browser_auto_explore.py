"""Actual Chromium two-role synthetic fixture: bounded form POST, handoff, findings and UI."""
import html
import json
import os
import sys
import tempfile
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from threading import Thread,Lock
from urllib.parse import parse_qs,urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_auto_explore import plan_example,project_config
import core
import auto_explore as ex
from auto_explore_browser import run

class Fixture:
    def __init__(self):
        self.lock=Lock();self.reset();self.servers=[]
    def reset(self):
        self.status="New";self.reference="";self.posts=[];self.mismatch=False;self.redirect=False
    def start(self,role):
        shared=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,body,code=200):
                self.send_response(code);self.send_header("Content-Type","text/html");self.end_headers();self.wfile.write(body.encode())
            def do_GET(self):
                if self.path=="/help":return self.send('<h1 id="role">'+role+'</h1><p id="status">Help</p>')
                if self.path!="/dashboard":return self.send("",404)
                with shared.lock:
                    form='<form method="POST" action="/submit"><input id="referenceInput" name="reference"><input id="amountInput" name="amount" type="number"><button id="submit">Submit</button></form>' if role=="Maker" else '<form method="POST" action="/approve"><button id="approve">Approve</button></form>'
                    self.send('<h1 id="role">'+role+'</h1><p id="status">'+shared.status+'</p><p id="reference">'+html.escape(shared.reference)+'</p>'+form)
            def do_POST(self):
                data=parse_qs(self.rfile.read(int(self.headers.get("Content-Length",0))).decode())
                with shared.lock:
                    shared.posts.append((role,self.path))
                    if role=="Maker" and self.path=="/submit" and shared.status=="New":
                        shared.reference=data.get("reference",[""])[0];shared.status="Unexpected" if shared.mismatch else "Pending"
                    elif role=="Checker" and self.path=="/approve" and shared.status=="Pending":shared.status="Approved"
                    else:return self.send("Forbidden",403)
                self.send_response(307 if shared.redirect else 303);self.send_header("Location","/unexpected" if shared.redirect else "/dashboard");self.end_headers()
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.servers.append(server);Thread(target=server.serve_forever,daemon=True).start()
        return "http://127.0.0.1:"+str(server.server_port)
    def close(self):
        for s in self.servers:s.shutdown();s.server_close()

def main():
    old=core.DB;fixture=Fixture()
    try:
        maker,checker=fixture.start("Maker"),fixture.start("Checker")
        with tempfile.TemporaryDirectory() as temp:
            core.DB=Path(temp)/"fixture.sqlite3";pid=core.create({"name":"Auto Explore fixture","demo":True})["id"];project_config(pid,maker,checker)
            p=plan_example();r=run(pid,p,ex.preview(pid,p)["token"],True,True,_synthetic_fixture=True)
            d=ex.detail(pid,r["id"])
            assert r["status"]=="completed",d
            assert [x["action"] for x in d["events"]]==[None,"Submit","ToChecker","Approve","ToMaker"],d
            assert fixture.posts==[("Maker","/submit"),("Checker","/approve")],fixture.posts
            assert fixture.reference==r["data"]["Reference"] and fixture.status=="Approved"
            assert d["counts"]=={"observed-path":4,"unexplored":1},d
            # Deliberate wrong state: stop after first mutation, no retry or approval.
            fixture.reset();fixture.mismatch=True
            p={**p,"fixture":"SyntheticFixtureB","seed":43}
            r2=run(pid,p,ex.preview(pid,p)["token"],True,True,_synthetic_fixture=True)
            d2=ex.detail(pid,r2["id"])
            assert r2["status"]=="blocked" and d2["counts"].get("candidate-defect")==1,d2
            assert fixture.posts==[("Maker","/submit")],fixture.posts
            # A reviewed endpoint different from actual form action is blocked before POST.
            fixture.reset()
            p={**p,"fixture":"SyntheticFixtureC","seed":44};p["actions"][0]["write_path"]="/other"
            r3=run(pid,p,ex.preview(pid,p)["token"],True,True,_synthetic_fixture=True)
            assert r3["status"]=="blocked" and not fixture.posts,ex.detail(pid,r3["id"])
            # A form POST that attempts a 307 redirect is not replayed.
            fixture.reset();fixture.redirect=True
            p=plan_example();p.update(fixture="SyntheticFixtureD",seed=45)
            r4=run(pid,p,ex.preview(pid,p)["token"],True,True,_synthetic_fixture=True)
            assert r4["status"]=="blocked" and fixture.posts==[("Maker","/submit")],ex.detail(pid,r4["id"])
            # Workbench reads the real exploration result via synthetic API transport.
            from fastapi.testclient import TestClient
            from playwright.sync_api import sync_playwright
            import app as wb
            with TestClient(wb.app) as client,sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
                page=browser.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
                def route(rt):
                    req=rt.request;u=urlsplit(req.url)
                    res=client.request(req.method,u.path+("?" +u.query if u.query else ""),headers={"x-testhero-token":req.headers.get("x-testhero-token",""),"content-type":req.headers.get("content-type","application/json")},content=req.post_data or "")
                    rt.fulfill(status=res.status_code,headers={k:v for k,v in res.headers.items() if k not in ("content-length","content-encoding","transfer-encoding")},body=res.content)
                page.route("http://testserver/**",route);page.goto("http://testserver/")
                page.get_by_role("button",name="Intelligent auto explore",exact=True).click()
                page.get_by_role("heading",name="Reviewable findings",exact=True).wait_for()
                page.locator('[data-exp-run="'+r["id"]+'"]').click()
                page.locator("#expResult").get_by_text("ToChecker",exact=True).first.wait_for()
                page.locator("#expResult").wait_for(state="visible")
                for width in (320,390,768,1440):
                    page.set_viewport_size({"width":width,"height":900});assert page.locator("#expResult").is_visible()
                assert not errors,errors;browser.close()
        print(json.dumps({"status":"PASS","scope":"Actual Chromium synthetic two-portal workflow, mismatch stop, wrong endpoint guard and Workbench; no live target or AI agent","transitions":4,"write_attempts":2,"viewports":[320,390,768,1440]}))
    finally:fixture.close();core.DB=old

if __name__=="__main__":main()
