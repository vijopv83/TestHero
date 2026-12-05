"""Opt-in actual Chromium Workbench coverage navigation via in-process API transport.

The browser routes requests to FastAPI TestClient; no live target navigation.
"""
import json
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
import app as wb
import core
import business_coverage as bc


def main():
    old=core.DB
    with tempfile.TemporaryDirectory() as temp:
        core.DB=Path(temp)/"fixture.sqlite3"
        try:
            s=core.create({"name":"PRIVATE_BROWSER_FIXTURE","demo":True});pid=s["id"]
            doc=json.loads((Path(__file__).resolve().parents[2]/"templates"/"business-coverage-example.json").read_text())
            bc.import_map(pid,doc,bc.preview(pid,doc)["token"],True)
            with TestClient(wb.app) as client,sync_playwright() as p:
                browser=p.chromium.launch(headless=True,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
                page=browser.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
                def route(r):
                    req=r.request
                    from urllib.parse import urlsplit
                    url=urlsplit(req.url)
                    response=client.request(req.method,url.path+("?" +url.query if url.query else ""),headers={"x-testhero-token":req.headers.get("x-testhero-token","")},content=req.post_data or "")
                    headers={k:v for k,v in response.headers.items() if k not in ("content-length","content-encoding","transfer-encoding")}
                    r.fulfill(status=response.status_code,headers=headers,body=response.content)
                page.route("http://testserver/**",route)
                page.goto("http://testserver/")
                page.get_by_role("button",name="Business coverage",exact=True).click()
                page.get_by_text("Business hierarchy",exact=True).wait_for()
                for label,heading in [("Traceability","Assertion traceability"),("Coverage gaps","Risk-ranked coverage gaps"),("Review","Human coverage review"),("History","Map revisions"),("Business map","Business hierarchy")]:
                    page.get_by_role("group",name="Coverage views").get_by_role("button",name=label,exact=True).click()
                    page.get_by_role("heading",name=heading,exact=True).wait_for()
                for width in (320,390,768,1440):
                    page.set_viewport_size({"width":width,"height":900})
                    assert page.locator("#bcDetail").is_visible()
                assert not errors,errors
                browser.close()
            print(json.dumps({"status":"PASS","views":5,"viewports":[320,390,768,1440],"scope":"Actual Chromium UI with in-process synthetic API; not live application acceptance"}))
        finally:
            core.DB=old


if __name__=="__main__":
    main()
