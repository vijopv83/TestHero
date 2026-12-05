"""Real Chromium in-memory acceptance of observation-to-compiled-draft and seeded defects.
No HTTP or Codex model calls. Synthetic proposal represents a separately reviewed model response.
"""
import os,sys,copy
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
from discovery import DOM_SCRIPT,observe,auto_tabs
from codex_flow import packet,compile_drafts
from webqa import run_case
from execution import run_element_step,initial_variables

p={'environment':'demo','applications':[{'id':'a','url':'https://a.example.test/','roles':['Maker']},{'id':'b','url':'https://b.example.test/','roles':['Checker']}],'accounts':[{'id':'maker','application':'a','role':'Maker','anonymous':True},{'id':'checker','application':'b','role':'Checker','anonymous':True}],'requirements':[]}
state={'id':'synthetic','version':1,'project':p,'catalog':{'cases':[]}}
html_a='<input name="reference"><button data-testid="submit" onclick="document.querySelector(\'#ref\').textContent=document.querySelector(\'[name=reference]\').value">Submit</button><p id="ref"></p><button role="tab" aria-label="Details tab">Details</button>'
html_b='<input name="lookup"><button data-testid="find">Find</button><p id="amount">100.25</p>'
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
    try:
        contexts=[browser.new_context(),browser.new_context()];pages=[c.new_page() for c in contexts];pages[0].set_content(html_a);pages[1].set_content(html_b)
        raw=pages[0].evaluate(DOM_SCRIPT);assert '[aria-label="Details tab"]' in auto_tabs(raw)
        a,_=observe(raw,p['applications'][0]['url'],'a','maker',True); b,_=observe(pages[1].evaluate(DOM_SCRIPT),p['applications'][1]['url'],'b','checker',True)
        report={'id':'discovery','screens':[a,b],'issues':[],'pending':[]}; req=packet(state,report); proposal={k:req[k] for k in ('format','project_id','version','discovery_id','snapshot')}
        proposal['workflows']=[{'id':'amount','title':'Reviewer sees agreed amount','expected':'100.25','question':'Confirm amount from independent fixture policy','screen_ids':[a['id'],b['id']],'case':{'title':'Cross-role amount check','automation':'automated','variables':{'reference':'T-${RUN_ID}'},'steps':[{'account':'maker','action':'fill','selector':'[name="reference"]','value':'${reference}'},{'account':'maker','action':'click','selector':'[data-testid="submit"]'},{'account':'maker','action':'capture_text','selector':'#ref','variable':'captured'},{'account':'checker','action':'fill','selector':'[name="lookup"]','value':'${captured}'},{'account':'checker','action':'assert_value','selector':'[name="lookup"]','expected':'${reference}'},{'account':'checker','action':'assert_decimal','selector':'#amount','expected':'100.25'}]}}]
        case=compile_drafts(state,report,proposal,{'amount':{'confirm':True,'expected':'100.25','source':'Synthetic fixture approved amount'}})['cases'][0]
        outcomes=[]
        for amount in ('100.25','100.25','100.26'):
            pages[0].set_content(html_a);pages[1].set_content(html_b.replace('100.25',amount));mapping=dict(zip(('maker','checker'),pages));r=run_case(case,lambda s,v:run_element_step(mapping[s['account']],s,v,expect),initial_variables(case));outcomes.append(r['status'])
        assert outcomes==['PASS','PASS','FAIL'],outcomes
        for c in contexts:c.close()
    finally:browser.close()
print('PASS: real DOM -> evidence-linked draft -> two reruns -> seeded amount defect detected; in-memory only')
