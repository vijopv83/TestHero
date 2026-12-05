"""Real browser steps on two isolated in-memory pages, no live navigation or authentication."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'starter'/'webqa'))
from execution import run_element_step,initial_variables
from webqa import run_case
from discovery import DOM_SCRIPT,observe

def step(account,action,**kw):return {'account':account,'action':action,**kw}
case={'id':'TC-INMEMORY','revision':1,'automation':'automated','variables':{'amount':'100.25'},'steps':[
 step('maker','fill',selector='#reference',value='QA-${RUN_ID}'),step('maker','capture_value',selector='#reference',variable='reference'),step('checker','fill',selector='#lookup',value='${reference}'),step('checker','assert_value',selector='#lookup',expected='${reference}'),step('checker','assert_decimal',selector='#amount',expected='${amount}'),step('checker','click',selector='#tab'),step('checker','assert_text',selector='#status',expected='Approved')], 'cleanup_steps':[step('checker','click',selector='#reset'),step('checker','assert_value',selector='#lookup',expected='')]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
 try:
  maker=b.new_context();checker=b.new_context();pages={'maker':maker.new_page(),'checker':checker.new_page()}
  pages['maker'].set_content('<input id="reference">')
  pages['checker'].set_content('''<input id="lookup"><span id="amount">100.25</span><button id="tab" role="tab" type="button" onclick="document.getElementById('status').hidden=false">Review</button><p id="status" hidden>Approved</p><button id="reset" onclick="document.getElementById('lookup').value=''">Reset</button>''')
  def run(s,v):run_element_step(pages[s['account']],s,v,expect)
  for _ in range(2):
   pages['checker'].locator('#status').evaluate('(e)=>e.hidden=true');r=run_case(case,run,initial_variables(case));assert r['status']=='PASS',r;assert r['cleanup_status']=='PASS',r
  pages['checker'].locator('#amount').evaluate('(e)=>e.textContent="100.24"');r=run_case(case,run,initial_variables(case));assert r['status']=='FAIL' and r['cleanup_status']=='PASS',r
  # State extraction with real DOM before/after explicit tab click; actual guided navigation still requires HTTP.
  pages['checker'].locator('#status').evaluate('(e)=>e.hidden=true');raw=pages['checker'].evaluate(DOM_SCRIPT);a=observe(raw,'https://qa.test/','review','checker')[0];pages['checker'].locator('#tab').click();raw=pages['checker'].evaluate(DOM_SCRIPT);z=observe(raw,'https://qa.test/','review','checker',state_path=['#tab'])[0];assert a['id']!=z['id'];
  print('PASS: real Chromium element actions, cross-context variable reuse, two reruns, decimal defect detection, cleanup and same-URL state identity (in-memory fixture)')
 finally:b.close()
