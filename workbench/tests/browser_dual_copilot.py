"""Actual Chromium navigation and discussion UI with synthetic local API transport.
No live application or model is invoked; authored assistant fixture is not an AI score.
"""
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
import app as wb
import core
import observation as ob
import dual_agent as d

def main():
    old=core.DB
    with tempfile.TemporaryDirectory() as temp:
        core.DB=Path(temp)/"fixture.sqlite3"
        try:
            pid=core.create({"name":"SYNTHETIC_DUAL_FIXTURE","demo":True})["id"]
            plan={"schema_version":1,"account":"maker","mode":"dual","build":"B1","operator":"QA01","minutes":10,"max_events":50,
                  "routes":[{"id":"Dashboard","path":"/dashboard"}],
                  "controls":[{"id":"Submit","route":"Dashboard","selector":"#submit","semantic":"submit","event":"click"}],"endpoints":[]}
            sid=ob.begin(pid,plan,ob.preview(pid,plan)["token"],True)["id"]
            ob.append(pid,sid,[{"kind":"navigation","tab":1,"route":"Dashboard"},{"kind":"action","tab":1,"route":"Dashboard","control":"Submit","event":"click"}])
            tid=d.start(pid,{"session":sid,"operator":"QA01","interaction":"guided"},True)["id"]
            with TestClient(wb.app) as client,sync_playwright() as p:
                browser=p.chromium.launch(headless=True,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
                page=browser.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
                def route(r):
                    req=r.request;url=urlsplit(req.url)
                    response=client.request(req.method,url.path+("?" +url.query if url.query else ""),headers={"x-testhero-token":req.headers.get("x-testhero-token",""),"content-type":req.headers.get("content-type","application/json")},content=req.post_data or "")
                    headers={k:v for k,v in response.headers.items() if k not in ("content-length","content-encoding","transfer-encoding")}
                    r.fulfill(status=response.status_code,headers=headers,body=response.content)
                page.route("http://testserver/**",route)
                page.goto("http://testserver/")
                page.get_by_role("button",name="Dual QA copilot",exact=True).click()
                page.get_by_role("heading",name="Discussion",exact=True).wait_for()
                page.locator("#dualIntent").select_option("explain")
                page.locator("#dualText").fill("Reject duplicate synthetic submission")
                page.locator("#dualTextConsent").check()
                page.get_by_role("button",name="Record message",exact=True).click()
                page.locator(".dual-human").get_by_text("Reject duplicate synthetic submission",exact=True).wait_for()
                v=d.show(pid,tid);turn=v["turns"][0]
                cp=d.checkpoint(pid,tid,v["thread"]["version"],True);ref="turn:"+turn["id"]
                # Explicit authored synthetic reply; no model or target action.
                result=d.respond(pid,tid,{"version":cp["version"],"checkpoint_id":cp["checkpoint_id"],"digest":cp["digest"],
                    "text":"Which independent policy defines duplicate handling?","references":[ref,"event:2"],
                    "claims":[{"rule_key":"DuplicateSubmit","statement":"Reject duplicate submission","risk":"high","operator_refs":[ref],"independent_source_hint":None}]})
                page.get_by_role("button",name="Refresh context",exact=True).click()
                page.locator(".dual-assistant").get_by_text("Which independent policy defines duplicate handling?",exact=True).wait_for()
                for label,heading in [("Business knowledge","Business rule candidates"),("Next best tests","Next best tests and review actions"),("Draft tests","Incremental test design"),("Conversation","Discussion")]:
                    page.get_by_role("group",name="Dual views").get_by_role("button",name=label,exact=True).click()
                    page.get_by_role("heading",name=heading,exact=True).wait_for()
                for width in (320,390,768,1440):
                    page.set_viewport_size({"width":width,"height":900})
                    assert page.locator("#dualView").is_visible()
                assert not errors,errors
                assert len(d.show(pid,tid)["turns"])==2
                browser.close()
            print(json.dumps({"status":"PASS","views":4,"viewports":[320,390,768,1440],"scope":"Actual Chromium UI and synthetic authored reply, not a live agent or application evaluation"}))
        finally:
            core.DB=old

if __name__=="__main__":main()
