"""Actual Chromium offline report rendering and bounded same-page dwell fixture."""
import os,sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core
from playwright.sync_api import sync_playwright,expect
from webqa import run_case
from execution import run_element_step
from quality_report import collect,render
from run_report import render as run_html

with tempfile.TemporaryDirectory() as t,sync_playwright() as pw:
 core.DB=Path(t)/'fixture.sqlite3';s=core.create({'name':'Synthetic report fixture','demo':True});pid=s['id'];case=s['catalog']['cases'][0]
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));p=b.new_page();out=[]
 try:
  for name,h in [('build',render(collect(pid,'fixture'))),('aggregate',render(collect(pid,'fixture'),True)),('run',run_html({'selected':[case['id']],'status':'completed','results':[]},[case]))]:
   p.set_content(h)
   for width in (320,390,768,1440):
    p.set_viewport_size({'width':width,'height':900});assert p.evaluate('document.documentElement.scrollWidth===innerWidth'),(name,width);assert p.locator('h1').count()==1
   assert p.locator('th:not([scope])').count()==0;out.append({'name':name,'status':'PASS','widths':[320,390,768,1440]})
  st={'account':'fixture','action':'assert_ui_audit','probe':'workflow_endurance','open_selector':'#open','close_selector':'#close','panel_selector':'#panel','cycles':3,'settle_ms':10,'closed_dwell_ms':300,'max_growth_bytes':50000000,'max_node_growth':1000,'max_listener_growth':500,'interaction_authorized':True,'synthetic_only':True}
  for bad in (False,True):
   p.set_content('<button id="open">Open</button><div hidden id="panel"><button id="close">Close</button></div><script>document.querySelector("#open").onclick=()=>document.querySelector("#panel").hidden=false;document.querySelector("#close").onclick=()=>{document.querySelector("#panel").hidden=true;'+('setTimeout(()=>document.querySelector("#panel").hidden=false,100);' if bad else '')+'};</script>')
   c={'id':'dwell','revision':1,'automation':'automated','steps':[st]};r=run_case(c,lambda step,v:run_element_step(p,step,v,expect),{});wanted='FAIL' if bad else 'PASS';assert r['status']==wanted,r;out.append({'name':'seeded unexpected reopen' if bad else 'same-session dwell','observed':r['status'],'expected':wanted,'status':'PASS'})
 finally:b.close()
 print(json.dumps({'checks':out,'scope':'Synthetic in-memory fixture only; not browser zoom, real device or continuous load acceptance'},indent=2))
