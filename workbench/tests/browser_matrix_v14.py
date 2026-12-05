"""Actual browser-engine launches and viewport probes, not real-device coverage."""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from execution import run_element_step
from webqa import run_case

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows=[]
 if a.out.exists():raise ValueError('Choose a new report file')
 with sync_playwright() as pw:
  for engine in ('chromium','firefox','webkit'):
   try:b=getattr(pw,engine).launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if engine=='chromium' and os.getenv('TESTHERO_CHROMIUM') else {}))
   except Exception as e:
    rows.append({'engine':engine,'status':'BLOCKED','reason':'Browser executable or launch unavailable','error_type':type(e).__name__});continue
   try:
    for width in (320,390,768,1440,1920):
     page=b.new_page(viewport={'width':width,'height':900});case={'id':'overflow','revision':1,'automation':'automated','steps':[{'account':'test','action':'assert_ui_audit','probe':'overflow'}]}
     try:
      for bad in (False,True):
       page.set_content(f'<body style="margin:0"><div style="width:{width+80 if bad else width}px">Fixture</div></body>');r=run_case(case,lambda s,v:run_element_step(page,s,v,expect),{});want='FAIL' if bad else 'PASS';rows.append({'engine':engine,'width':width,'fixture':'seeded overflow' if bad else 'valid','observed':r['status'],'expected':want,'status':'PASS' if r['status']==want else 'FAIL'})
     finally:page.close()
   finally:b.close()
 with a.out.open('x') as f:json.dump(rows,f,indent=2)
 print(json.dumps(rows,indent=2));return int(any(x['status']!='PASS' for x in rows))
if __name__=='__main__':sys.exit(main())
