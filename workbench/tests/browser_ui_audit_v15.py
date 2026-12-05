import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from execution import run_element_step
from webqa import run_case
rows=[
 ('keyboard_order',{'selectors':['#one','#two'],'keyboard_authorized':True},'<button id="one">One</button><button id="two">Two</button>','<button id="one">One</button><button id="two" tabindex="-1">Two</button>'),
 ('state_attribute',{'selector':'#one','attribute':'aria-expanded','expected_attribute':'true'},'<button id="one" aria-expanded="true">Menu</button>','<button id="one" aria-expanded="false">Menu</button>'),
 ('equivalent_styles',{'selectors':['#one','#two'],'properties':['borderRadius','fontSize']},'<button id="one" style="border-radius:4px">A</button><button id="two" style="border-radius:4px">B</button>','<button id="one" style="border-radius:4px">A</button><button id="two" style="border-radius:0px">B</button>'),
 ('page_language',{'expected_language':'en-IN'},'<html lang="en-IN"><body>Test</body></html>','<html lang="fr"><body>Test</body></html>'),
 ('dom_growth_budget',{'samples':4,'interval_ms':100,'max_growth':0},'<div>Stable</div>','<div>Growing</div><script>setInterval(()=>document.body.appendChild(document.createElement("div")),20)</script>')]
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));counts={'valid':0,'seeded':0}
 try:
  for probe,extra,good,bad in rows:
   for markup,want in [(good,'PASS'),(good,'PASS'),(bad,'FAIL')]:
    p=b.new_page();p.set_content(markup);case={'id':probe,'revision':1,'automation':'automated','steps':[{'account':'test','action':'assert_ui_audit','probe':probe,**extra}]};r=run_case(case,lambda s,v:run_element_step(p,s,v,expect),{});assert r['status']==want,(probe,r);counts['valid' if want=='PASS' else 'seeded']+=1;p.close()
  print(json.dumps(counts))
 finally:b.close()
