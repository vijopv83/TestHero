"""Actual Chromium injection fixture; synthetic DOM, no authenticated/live target or operator session."""
import json
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from observation_recorder import SCRIPT

def main():
    controls=[{"id":"Submit","route":"Dashboard","selector":"#submit","event":"click","semantic":"submit"},
              {"id":"SyntheticField","route":"Dashboard","selector":"#field","event":"change","semantic":"edit"},
              {"id":"Secret","route":"Dashboard","selector":"#secret","event":"change","semantic":"edit"}]
    received=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,**({"executable_path":os.environ["TESTHERO_CHROMIUM"]} if os.getenv("TESTHERO_CHROMIUM") else {}))
        try:
            ctx=browser.new_context();page=ctx.new_page()
            ctx.expose_binding("__testheroObserve",lambda source,data:received.append(data))
            page.set_content('<button id="submit"><span>PRIVATE_LABEL</span></button><input id="field"><input id="secret" type="password"><button id="unknown">Other</button>')
            page.evaluate(SCRIPT.replace("CONTROL_JSON",json.dumps(controls)))
            page.locator("#submit span").click()
            page.locator("#field").fill("PRIVATE_VALUE");page.locator("#field").press("Tab")
            page.locator("#secret").fill("PRIVATE_PASSWORD");page.locator("#secret").press("Tab")
            page.locator("#submit").dispatch_event("click")
            page.locator("#unknown").click()
            page.wait_for_timeout(200)
            assert sum(x=={"event":"click","ids":["Submit"]} for x in received)==1,received
            assert {"event":"change","ids":["SyntheticField"]} in received,received
            assert not any("Secret" in x["ids"] for x in received),received
            assert all(set(x)=={"event","ids"} for x in received)
            assert all(v not in json.dumps(received) for v in ("PRIVATE_LABEL","PRIVATE_VALUE","PRIVATE_PASSWORD"))
            assert any(x["ids"]==[] for x in received)
        finally:browser.close()
    print(json.dumps({"status":"PASS","scope":"Chromium synthetic trusted-event alias capture and exclusion of raw values; not full observer acceptance","events":len(received)}))

if __name__=="__main__":main()
