"""Real axe-core acceptance only; requires a locally provisioned, operator-pinned JS bundle."""
import os,sys,re,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from execution import run_element_step
from webqa import run_case
raw=os.environ.get('TESTHERO_AXE_JS','');pin=os.environ.get('TESTHERO_AXE_SHA256','')
if not raw or not Path(raw).is_file() or not re.fullmatch('[a-f0-9]{64}',pin) or hashlib.sha256(Path(raw).read_bytes()).hexdigest()!=pin:
 print('Local axe-core executable bundle unavailable or not independently hash-pinned');sys.exit(2)
rows=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
 try:
  for bad in (False,True):
   p=b.new_page();p.set_content('<!doctype html><html lang="en"><head><title>Fixture</title></head><body><main><h1>Fixture</h1>'+('<button></button>' if bad else '<button>Continue</button>')+'</main></body></html>')
   st={'account':'test','action':'assert_ui_audit','probe':'axe_scan','axe_sha256':pin,'axe_tags':['wcag2a']};c={'id':'axe-bad' if bad else 'axe-good','revision':1,'automation':'automated','steps':[st]};r=run_case(c,lambda s,v:run_element_step(p,s,v,expect),{});rows.append({'fixture':c['id'],'expected':'FAIL' if bad else 'PASS','actual':r['status'],'metrics':r['step_results'][0].get('audit_metrics')});p.close()
 finally:b.close()
print(json.dumps(rows,indent=2));sys.exit(int(any(x['expected']!=x['actual'] for x in rows)))
