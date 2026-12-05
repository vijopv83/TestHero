"""Real in-memory Chromium seed checks using the production action and result engine."""
import os,sys,json,tempfile,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from ui_probes import SCAN
from execution import run_element_step
from webqa import run_case
rows=[('contrast','<p style="color:#000;background:#fff">Readable</p>','<p style="color:#bbb;background:#fff">Low contrast</p>'),('form_labels','<label for="name">Name</label><input id="name">','<input id="name">'),('image_alt','<img style="width:30px;height:30px" alt="Product">','<img style="width:30px;height:30px">'),('heading_order','<h1>Title</h1><h2>Section</h2>','<h1>Title</h1><h4>Section</h4>'),('overflow','<div style="width:100%">Fits</div>','<div style="width:800px">Overflow</div>')]
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));p=b.new_page(viewport={'width':390,'height':844});counts={'valid':0,'seeded':0,'unknown':0}
 try:
  for probe,good,bad in rows:
   case={'id':probe,'revision':1,'automation':'automated','steps':[{'account':'test','action':'assert_ui_audit','probe':probe}]}
   for markup,want in [(good,'PASS'),(good,'PASS'),(bad,'FAIL')]:
    p.set_content('<html><body style="background:white;color:black">'+markup+'</body></html>');r=run_case(case,lambda s,v:run_element_step(p,s,v,expect),{});assert r['status']==want,(probe,r);assert 'audit_metrics' in r['step_results'][0];counts['valid' if want=='PASS' else 'seeded']+=1
  p.set_content('<p style="color:black;background:linear-gradient(white,gray)">Unknown</p>');r=run_case({'id':'unknown','revision':1,'automation':'automated','steps':[{'account':'test','action':'assert_ui_audit','probe':'contrast'}]},lambda s,v:run_element_step(p,s,v,expect),{});assert r['status']=='BLOCKED',r;counts['unknown']+=1
  data=p.evaluate(SCAN);assert data['inventory']['fontSize']
  from ui_visual import normalize,sha
  with tempfile.TemporaryDirectory() as t:
   os.environ['TESTHERO_VISUAL_DIR']=t;bid=uuid.uuid4().hex
   p.set_content('<div style="width:100px;height:100px;background:blue"></div>');raw,_=normalize(p.screenshot(animations='disabled',caret='hide',scale='css'));(Path(t)/(bid+'.png')).write_bytes(raw)
   case={'id':'visual','revision':1,'automation':'automated','steps':[{'account':'test','action':'assert_ui_visual','baseline_id':bid,'baseline_sha256':sha(raw),'capture_kind':'viewport','tolerance':0}]}
   for color,want in [('blue','PASS'),('blue','PASS'),('red','FAIL')]:
    p.set_content(f'<div style="width:100px;height:100px;background:{color}"></div>');r=run_case(case,lambda s,v:run_element_step(p,s,v,expect),{});assert r['status']==want,r;assert 'audit_metrics' in r['step_results'][0];counts['valid' if want=='PASS' else 'seeded']+=1
   (Path(t)/(bid+'.png')).write_bytes(b'wrong');r=run_case(case,lambda s,v:run_element_step(p,s,v,expect),{});assert r['status']=='BLOCKED',r;counts['unknown']+=1
  print(json.dumps(counts))
 finally:b.close()
