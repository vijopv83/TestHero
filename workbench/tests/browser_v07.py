"""Real Chromium in-memory acceptance for datasets, guided tab and local evidence primitives."""
import os,sys,tempfile,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'starter'/'webqa'))
from advanced import variants
from webqa import run_case
from execution import run_element_step,initial_variables
from discovery import DOM_SCRIPT,auto_tabs
case={'id':'TC-V7','revision':1,'automation':'automated','variables':{'amount':'1'},'datasets':[{'id':'correct','variables':{'amount':'12.50'}},{'id':'seeded_wrong','variables':{'amount':'12.51'}}],'steps':[{'account':'a','action':'click','selector':'#tab'},{'account':'a','action':'assert_decimal','selector':'#amount','expected':'${amount}'}]}
with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
    browser=p.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {})); outcomes=[]
    try:
        for dataset,x in variants(case):
            ctx=browser.new_context();page=ctx.new_page();page.set_content('<button role="tab" type="button" id="tab" onclick="document.querySelector(\'#amount\').hidden=false">Review</button><span id="amount" hidden>12.50</span>');assert auto_tabs(page.evaluate(DOM_SCRIPT))==['#tab'];ctx.tracing.start(screenshots=True,snapshots=True,sources=False)
            r=run_case(x,lambda s,v:run_element_step(page,s,v,expect),initial_variables(x));outcomes.append(r['status']);page.screenshot(path=str(Path(d)/(dataset+'.png')));ctx.tracing.stop(path=str(Path(d)/(dataset+'.zip')));ctx.close();assert (Path(d)/(dataset+'.png')).read_bytes().startswith(b'\x89PNG');assert zipfile.is_zipfile(Path(d)/(dataset+'.zip'))
        assert outcomes==['PASS','FAIL'],outcomes
    finally:browser.close()
print('PASS: real Chromium two datasets, seeded decimal defect, automatic tab candidate and PNG/trace creation (in-memory; no HTTP)')
