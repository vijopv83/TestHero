"""Actual Chromium in-memory framed discovery and non-financial seeded defect checks."""
import json, os, sys, html
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
from discovery import observe_guided,interactive_candidates,DOM_SCRIPT
from components import collect_components
from execution import run_element_step,initial_variables
from webqa import run_case
with sync_playwright() as pw:
    b=pw.chromium.launch(**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
    try:
        p=b.new_page();base='https://qa.example.test/'
        class PageProxy:
            url=base
            def __getattr__(self,k):return getattr(p,k)
        inner='''<button id="tab" role="tab" onclick="document.getElementById('out').hidden=false">Details</button><h2 id="out" hidden>Loan details</h2>'''
        p.set_content('<iframe id="panel" srcdoc="'+html.escape(inner,quote=True)+'"></iframe>');p.frame_locator('#panel').locator('#tab').wait_for()
        raw=collect_components(p,DOM_SCRIPT,base);target={'selector':'#tab','frame_path':['#panel']};assert target in interactive_candidates(raw,frames=True)
        state=observe_guided(PageProxy(),{'url':base,'id':'app'},{'id':'tester'},[target],True);assert state['state_path']==[target];assert any(x.get('selector')=='#out' for x in state['controls'])
        scenarios=[('maker restriction','<button id="approve" disabled>Approve</button>','<button id="approve">Approve</button>',{'action':'assert_disabled','selector':'#approve'}),('tenant visibility','<span id="own">Tenant A</span>','<span id="own">Tenant B</span>',{'action':'assert_text','selector':'#own','expected':'Tenant A'}),('workflow status','<output id="state">Pending review</output>','<output id="state">Approved</output>',{'action':'assert_text','selector':'#state','expected':'Pending review'}),('duplicate transaction','<li class="record">TX1</li>','<li class="record">TX1</li><li class="record">TX1</li>',{'action':'assert_count','selector':'.record','expected':1})]
        results=[]
        for title,good,bad,step in scenarios:
            case={'id':title,'revision':1,'automation':'automated','steps':[{'account':'qa',**step}]}
            for markup,want in [(good,'PASS'),(good,'PASS'),(bad,'FAIL')]:
                p.set_content(markup);result=run_case(case,lambda s,v:run_element_step(p,s,v,expect),initial_variables(case));assert result['status']==want,(title,result);results.append(want)
        print(json.dumps({'framed_interaction':'PASS','known_good_reruns':results.count('PASS'),'seeded_ui_defects_detected':results.count('FAIL'),'scope':'in-memory synthetic UI; no real tenant isolation claim'}))
    finally:b.close()
