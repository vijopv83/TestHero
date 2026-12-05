"""Actual offline Chromium report and APIRequestContext contract checks on synthetic data."""
import json,os,sys,tempfile,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
import core,qa_manager as m,qa_release_report as report,quality_actions as qa
class Fixture(BaseHTTPRequestHandler):
 def do_GET(self):
  b={'/good':b'{"amount":10,"currency":"INR"}','/bad-type':b'{"amount":true,"currency":"INR"}','/bad-key':b'{"amount":10,"amount":11,"currency":"INR"}','/missing':b'{"amount":10}'}[self.path]
  self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
 def log_message(self,*a):pass
with tempfile.TemporaryDirectory() as t,sync_playwright() as pw:
 core.DB=Path(t)/'fixture.sqlite3';s=core.create({'name':'Aurelia Studio QA fixture','demo':True});pid=s['id'];case=s['catalog']['cases'][0];case.update(automation='manual',steps=[]);core.cases(pid,{'version':s['version'],'cases':[case]});s=core.get(pid);core.approve_cases(pid,{'version':s['version'],'ids':[case['id']],'reviewer':'Fixture reviewer','confirm':True});s=core.get(pid)
 r=m.create(pid,{'project_version':s['version'],'name':'Synthetic release evidence','owner':'QA Lead','target_date':'2026-12-20','reviewer':'Fixture reviewer','confirm':True,'required_gates':['security','performance']})
 c=m.add_cycle(pid,r['id'],{'version':r['version'],'target_version':s['version'],'name':'SIT — checkout and approval','kind':'sit','owner':'QA Lead','reviewer':'Fixture reviewer','confirm':True,'case_ids':[case['id']],'build':'SYNTHETIC-BUILD-001','provenance':{'deployment_id':'fixture-001','artifact_sha256':'a'*64,'source':'Illustrative fixture artifact identifier, not actual deployment','observed_at':core.now(),'reviewer':'Fixture reviewer'}})
 run=core.manual_result(pid,{'version':s['version'],'id':case['id'],'build':c['build'],'status':'FAIL','reviewer':'Fixture operator','note':'Deliberately failing manual result fixture for report verification; not live app testing','confirm':True})['id'];r=m.get(pid,r['id']);m.attach(pid,r['id'],c['id'],{'version':r['version'],'run_id':run,'deployment_id':'fixture-001','artifact_sha256':'a'*64,'source':'Synthetic report fixture','reviewer':'Fixture reviewer','confirm':True});r=m.get(pid,r['id']);m.defect(pid,r['id'],{'version':r['version'],'cycle_id':c['id'],'case_id':case['id'],'run_id':run,'severity':'High','title':'Synthetic seeded mismatch','owner':'Engineering','note':'Fixture only','reviewer':'Fixture reviewer','confirm':True});d=m.report(pid,r['id']);out=[]
 b=pw.chromium.launch(headless=True,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}));page=b.new_page()
 try:
  for public in (False,True):
   markup=report.render(d,public);page.set_content(markup)
   for width in (320,390,768,1440):
    page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth===innerWidth'),width;assert page.locator('h1').count()==1
   assert page.locator('th:not([scope])').count()==0
   if public:assert 'Aurelia Studio' not in markup and case['id'] not in markup
   out.append({'check':'aggregate release report' if public else 'private release report','widths':[320,390,768,1440],'status':'PASS'})
 finally:b.close()
 server=ThreadingHTTPServer(('127.0.0.1',0),Fixture);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();req=pw.request.new_context();app={'url':f'http://127.0.0.1:{server.server_port}/'};ctx=type('Context',(),{'request':req})();schema={'type':'object','properties':{'amount':{'type':'number','minimum':0},'currency':{'type':'string','enum':['INR']}},'required':['amount','currency'],'additionalProperties':False}
 try:
  for route in ('/good','/bad-type','/bad-key','/missing'):
   step={'action':'api_assert','path':route,'expected_status':200,'expected_schema':schema};qa.validate_step(step)
   try:qa.run(None,ctx,step,{},None,app,core.origin,{},'fixture',{});observed='PASS'
   except AssertionError:observed='FAIL'
   expected='PASS' if route=='/good' else 'FAIL';assert observed==expected,(route,observed);out.append({'check':'API contract '+route,'expected':expected,'observed':observed,'status':'PASS'})
 finally:req.dispose();server.shutdown();server.server_close();thread.join(2)
 if len(sys.argv)>1:Path(sys.argv[1]).write_text(report.render(d))
 print(json.dumps({'checks':out,'scope':'Offline Chromium report, actual local APIRequestContext, synthetic manual release fixture. No live authenticated website or actual agent evaluation.'},indent=2))
