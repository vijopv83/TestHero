"""Actual in-memory Chromium fixture results, plus an offline report UI acceptance."""
import os,sys,json,tempfile,uuid,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from execution import run_element_step
from webqa import run_case
from run_report import write_report,summary
from ui_visual import normalize,sha,compare_page
from advanced import triage

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);a=ap.parse_args();counts={'valid':0,'seeded':0,'blocked':0};cases=[];results=[]
 with tempfile.TemporaryDirectory() as t,sync_playwright() as pw:
  root=Path(t);os.environ['TESTHERO_VISUAL_DIR']=str(root);os.environ.pop('TESTHERO_AXE_JS',None);b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));p=b.new_page(viewport={'width':780,'height':460})
  def capture(raw,label,items):
   name=uuid.uuid4().hex+'-'+uuid.uuid4().hex+'.png';(root/name).write_bytes(raw);items[name]=label
  def execute(cid,title,markup,steps,want,expected,focus=None,visual=False):
   p.set_content(markup)
   if focus:p.locator(focus).focus()
   c={'id':cid,'title':title,'revision':1,'automation':'automated','priority':'High','requirements':{'REQ-'+cid:1},'expected':expected,'steps':steps,'ui_profile':{'browser':'chromium','width':780,'height':460,'theme':'light'}};items={}
   def step(st,v):
    if st['action']=='assert_ui_visual':return compare_page(p,st,lambda actual,diff:(capture(actual,'Actual visual capture',items),capture(diff,'Visual difference',items)))
    return run_element_step(p,st,v,expect)
   r=run_case(c,step,{});assert r['status']==want,(cid,r);counts[{'PASS':'valid','FAIL':'seeded','BLOCKED':'blocked'}[want]]+=1
   if want=='FAIL':capture(p.screenshot(),'Failure screenshot',items)
   r.update(triage=triage(r),evidence=list(items),evidence_labels=items);cases.append(c);results.append(r)
  shell=lambda x:'<!doctype html><html lang="en"><head><style>body{font:16px system-ui;margin:24px;background:#f0f4f8;color:#18354e}main{background:white;border-radius:12px;padding:20px}button{padding:12px 24px;border-radius:6px;border:1px solid #23486a}button:focus{outline:3px solid #1d4ed8}</style></head><body><main><h1>TestHero synthetic QA</h1>'+x+'</main></body></html>'
  st=lambda probe,**kw:{'account':'tester','action':'assert_ui_audit','probe':probe,**kw}
  execute('TC-001','Review action restricted for maker',shell('<p>Pending approval</p><button id="approve" disabled>Approve</button>'),[st('control_state',selector='#approve',expected_state='disabled')],'PASS','Maker must not have an enabled approval action.')
  execute('TC-002','Review action unexpectedly available',shell('<p>Pending approval</p><button id="approve">Approve</button>'),[st('control_state',selector='#approve',expected_state='disabled')],'FAIL','Maker must not have an enabled approval action.')
  dialog=shell('<div id="dialog" role="dialog"><p>Review request</p><button id="confirm">Confirm</button></div><button id="other">Other</button>')
  execute('TC-003','Dialog initial focus',dialog,[st('dialog_focus',selector='#dialog',focus_selector='#confirm')],'PASS','Focus should be inside the dialog on Confirm.',focus='#confirm')
  execute('TC-004','Dialog focus escapes',dialog,[st('dialog_focus',selector='#dialog',focus_selector='#confirm')],'FAIL','Focus should be inside the dialog on Confirm.',focus='#other')
  execute('TC-005','Heap observation',shell('<p>Stable fixture</p>'),[st('heap_growth_budget',samples=3,interval_ms=50,max_growth_bytes=10_000_000)],'PASS','Observed heap growth within the approved 10 MB sample budget.')
  execute('TC-006','Missing local accessibility runtime',shell('<p>Scanner not installed</p>'),[st('axe_scan',axe_sha256='a'*64,axe_tags=['wcag2a','wcag2aa'])],'BLOCKED','Local pinned accessibility scanner must complete without violations.')
  # True visual regression via approved synthetic reference; baseline kept private locally.
  p.set_content(shell('<p>Review request</p><button style="background:#2563eb;color:white">Submit</button>'));raw,_=normalize(p.screenshot(animations='disabled',caret='hide',scale='css'));bid=uuid.uuid4().hex;(root/(bid+'.png')).write_bytes(raw)
  v={'account':'tester','action':'assert_ui_visual','baseline_id':bid,'baseline_sha256':sha(raw),'capture_kind':'viewport','tolerance':0}
  execute('TC-007','Visual baseline unchanged',shell('<p>Review request</p><button style="background:#2563eb;color:white">Submit</button>'),[v],'PASS','Match the approved synthetic reference exactly.')
  execute('TC-008','Visual baseline regression',shell('<p>Review request</p><button style="background:#dc2626;color:white">Submit</button>'),[v],'FAIL','Match the approved synthetic reference exactly.')
  name=uuid.uuid4().hex+'-'+uuid.uuid4().hex+'.png';(root/name).write_bytes(raw);results[-1]['evidence'].insert(0,name);results[-1]['evidence_labels'][name]='Approved synthetic baseline'
  cases.append({'id':'TC-009','revision':1,'title':'Representative human usability review','expected':'Complete the workflow using representative user research.','automation':'manual','steps':[],'requirements':{'REQ-UX':1}})
  data={'id':'SYNTHETIC-V016','build':'v0.16-fixtures','environment':'demo','status':'completed','time':core.now(),'completed':core.now(),'selected':[x['id'] for x in cases],'results':results};out=a.out or root/'report.html';write_report(out,data,cases,project={'accounts':[{'id':'tester','role':'Maker'}]},include_images=True,evidence_dir=root)
  assert summary(data,cases)['status_counts']=={'PASS':4,'FAIL':3,'BLOCKED':1,'NOT RUN':1}
  p.set_viewport_size({'width':390,'height':844});p.set_content(out.read_text());assert p.get_by_role('heading',name='TestHero · Test execution report').is_visible();assert p.locator('details.case').count()==9;assert p.locator('img').count()>=4
  p.locator('#status').select_option('FAIL');assert p.locator('details.case:visible').count()==3;p.locator('#search').fill('dialog');assert p.locator('details.case:visible').count()==1;p.locator('#search').fill('');p.locator('#status').select_option('');p.locator('#collapse').click();assert p.locator('details[open]').count()==0;p.locator('#expand').click();assert p.locator('details[open]').count()==9
  assert p.evaluate('document.documentElement.scrollWidth===innerWidth'), 'Report page overflow';p.set_viewport_size({'width':1440,'height':900});assert p.evaluate('document.documentElement.scrollWidth===innerWidth')
  print(json.dumps({**counts,'report_instances':9,'report_filter':'PASS','report_responsive':'PASS','scope':'synthetic Chromium in-memory fixtures; axe missing; no live HTTP or Lighthouse'}));b.close()
if __name__=='__main__':main()
