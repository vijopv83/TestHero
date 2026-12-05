"""Actual Chromium component-policy benchmark, independent synthetic expected results."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core
from playwright.sync_api import sync_playwright,expect
from execution import run_element_step
from webqa import run_case
rows=[('component_style',{'expected_styles':{'borderRadius':'4px'}},'<button id="control" style="border-radius:4px">Save</button>','<button id="control" style="border-radius:0px">Save</button>','FAIL'),('component_geometry',{'min_width':40,'min_height':30},'<button id="control" style="width:50px;height:35px">Save</button>','<button id="control" style="width:20px;height:20px">X</button>','FAIL'),('target_geometry',{'min_width':48,'min_height':48},'<button id="control" style="width:50px;height:50px">Save</button>','<button id="control" style="width:20px;height:20px">X</button>','FAIL'),('control_name',{},'<button id="control" aria-label="Save"></button>','<button id="control"></button>','BLOCKED'),('focus_style',{'focus_authorized':True},'<style>button:focus{outline:3px solid blue}</style><button id="control">Save</button>','<style>button{outline:none;box-shadow:none}button:focus{outline:none;box-shadow:none}</style><button id="control">Save</button>','BLOCKED')]
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));page=b.new_page(viewport={'width':390,'height':844});counts={'valid':0,'seeded_mismatch':0,'unresolved':0}
 try:
  for probe,extra,good,bad,bad_status in rows:
   case={'id':probe,'revision':1,'automation':'automated','steps':[{'account':'test','action':'assert_ui_audit','probe':probe,'selector':'#control',**extra}]}
   for markup,want in [(good,'PASS'),(good,'PASS'),(bad,bad_status)]:
    page.set_content(markup);r=run_case(case,lambda s,v:run_element_step(page,s,v,expect),{});assert r['status']==want,(probe,r);counts['valid' if want=='PASS' else 'seeded_mismatch' if want=='FAIL' else 'unresolved']+=1
  print(json.dumps(counts))
 finally:b.close()
