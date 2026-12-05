"""Synthetic Chromium: real same-context endurance, diagnostic masking, report keyboard/reflow."""
import os,sys,json,tempfile
from pathlib import Path
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from PIL import Image
from ui_privacy_capture import capture
from execution import run_element_step
from webqa import run_case
from run_report import render

with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));p=b.new_page(viewport={'width':500,'height':400});out={}
 try:
  st={'account':'test','action':'assert_ui_audit','probe':'workflow_endurance','open_selector':'#open','close_selector':'#close','panel_selector':'#panel','cycles':5,'settle_ms':20,'max_growth_bytes':50_000_000,'max_node_growth':1000,'max_listener_growth':25,'interaction_authorized':True,'synthetic_only':True}
  for name,bad,want in [('good',False,'PASS'),('good_repeat',False,'PASS'),('seeded_listener_growth',True,'FAIL')]:
   p.close();p=b.new_page(viewport={"width":500,"height":400})
   p.set_content('<button id="open">Open</button><div hidden id="panel"><button id="close">Close</button></div><script>document.querySelector("#open").onclick=()=>{document.querySelector("#panel").hidden=false;'+('for(let i=0;i<10;i++){document.addEventListener("fixture",()=>i)}' if bad else '')+'};document.querySelector("#close").onclick=()=>document.querySelector("#panel").hidden=true;</script>')
   case={'id':name,'revision':1,'automation':'automated','steps':[st]};r=run_case(case,lambda s,v:run_element_step(p,s,v,expect),{});assert r['status']==want,(name,r);out[name]=r['step_results'][0]['audit_metrics']
  p.set_content('''<body style="margin:0;background:white"><div style="position:absolute;left:10px;top:10px;width:150px;height:40px;background:red" id="email">qa@example.test</div><div style="position:absolute;left:10px;top:70px;width:150px;height:40px;background:green">Public label</div><div style="position:absolute;left:10px;top:130px;width:150px;height:40px;background:red" data-private>Fixture</div></body>''');raw,n=capture(p);im=Image.open(BytesIO(raw));assert im.getpixel((20,35))==(0,0,0);assert im.getpixel((20,95))==(0,128,0);assert im.getpixel((20,155))==(0,0,0);out['privacy']={'masked_regions':n,'sensitive_fixture_pixels_black':True,'public_fixture_pixel_preserved':True}
  c={'id':'TC-A11Y','revision':1,'title':'Report fixture','expected':'Test expectation','automation':'manual','steps':[],'requirements':{}};h=render({'selected':[c['id']],'status':'completed','results':[{'id':c['id'],'status':'PASS','revision':1}]},[c]);p.set_viewport_size({'width':320,'height':640});p.set_content(h);assert p.evaluate('document.documentElement.scrollWidth===innerWidth');p.keyboard.press('Tab');assert p.locator('.skip').evaluate('e=>document.activeElement===e');p.keyboard.press('Enter');assert p.locator('#main-content').evaluate('e=>document.activeElement===e');assert p.get_by_label('Search case details').count()==1;assert p.get_by_label('Status',exact=True).count()==1;assert p.get_by_role('status').count()==1;p.get_by_label('Status',exact=True).select_option('FAIL');assert p.get_by_role('status').inner_text()=='0 visible';p.get_by_label('Status',exact=True).select_option('PASS');assert p.get_by_role('status').inner_text()=='1 visible';assert p.locator('th:not([scope])').count()==0;out['report']={'reflow_320':True,'keyboard_skip':True,'form_labels':True,'status_live_region':True,'table_headers':True,'scope':'bounded DOM/keyboard checks; not actual assistive technology or WCAG conformance'}
  print(json.dumps(out,indent=2))
 finally:b.close()
