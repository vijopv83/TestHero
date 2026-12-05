import json,sys,tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core as m
from run_report import render,summary,write_report
from ui_probes import validate_probe,audit,AuditUnknown
from fastapi.testclient import TestClient
import app
class RunReport(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.t.name)/'test.sqlite3';self.s=m.create({'name':'Example','demo':True});self.pid=self.s['id'];self.c=self.s['catalog']['cases'][0]
 def tearDown(self):m.DB=self.old;self.t.cleanup()
 def manual(self):
  c={**self.c,'automation':'manual','steps':[]};m.cases(self.pid,{'version':self.s['version'],'cases':[c]});s=m.get(self.pid);m.approve_cases(self.pid,{'version':s['version'],'ids':[c['id']],'reviewer':'QA','confirm':True});return m.get(self.pid)
 def test_auto_manual_report_and_download(self):
  s=self.manual();r=m.manual_result(self.pid,{'id':self.c['id'],'version':s['version'],'build':'R1','status':'PASS','reviewer':'Tester','note':'Verified fixture','confirm':True});d=m.run_detail(self.pid,r['id']);self.assertEqual(d['html_report']['status'],'READY');path=m.run_report_file(self.pid,r['id']);self.assertIn('Verified fixture',path.read_text());self.assertEqual(path.stat().st_mode&0o777,0o600)
  with TestClient(app.app) as client:
   resp=client.get(f'/api/projects/{self.pid}/runs/{r["id"]}/report');self.assertEqual(resp.status_code,200);self.assertIn('attachment',resp.headers['content-disposition']);self.assertIn('TestHero',resp.text)
 def test_auto_blocked_report(self):
  s=m.get(self.pid);m.approve_cases(self.pid,{'version':s['version'],'ids':[self.c['id']],'reviewer':'QA','confirm':True});s=m.get(self.pid)
  with patch.object(m.subprocess,'run',return_value=type('P',(),{'returncode':1})()):r=m.start_run(self.pid,{'version':s['version'],'build':'B','confirm':True},synchronous=True)
  d=m.run_detail(self.pid,r['id']);self.assertEqual(d['results'][0]['status'],'BLOCKED');self.assertEqual(d['html_report']['status'],'READY');self.assertIn('BLOCKED',m.run_report_file(self.pid,r['id']).read_text())
 def test_missing_dataset_and_escaped_content(self):
  c={**self.c,'title':'<script>alert(1)</script>','variables':{'x':'fixture'},'datasets':[{'id':'a','variables':{'x':'one'}},{'id':'b','variables':{'x':'two'}}]};d={'selected':[c['id']],'status':'completed','results':[{'id':c['id'],'dataset':'a','revision':1,'status':'PASS'}]};r=summary(d,[c]);self.assertFalse(r['all_selected_pass']);self.assertEqual(r['status_counts'],{'PASS':1,'NOT RUN':1});h=render(d,[c]);self.assertIn('&lt;script&gt;',h);self.assertNotIn('<script>alert(1)</script>',h);self.assertIn('No recorded result',h)
 def test_public_report_no_private_payload(self):
  c={**self.c,'title':'PERSONAL_SECRET','expected':'BANK_SECRET'};d={'selected':[c['id']],'build':'SECRET_BUILD','results':[{'id':c['id'],'status':'FAIL','reason':'PRIVATE_REASON','evidence':['a'*32+'-'+'b'*32+'.png']}]};h=render(d,[c],public=True);self.assertNotIn('SECRET',h);self.assertNotIn('PRIVATE_REASON',h);self.assertNotIn(c['id'],h);self.assertIn('Aggregate-only',h)
 def test_recovery_keeps_prior_results(self):
  s=self.manual();rid=m.uid();d={'id':rid,'build':'B','environment':'qa','snapshot':s,'selected':[self.c['id']],'results':[{'id':self.c['id'],'revision':2,'status':'PASS'}]}
  with m.db() as conn:conn.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,self.pid,m.now(),'running',m.dump(d)))
  m.recover_jobs(self.pid,True);r=m.run_detail(self.pid,rid);self.assertEqual(r['status'],'interrupted');self.assertEqual(r['results'][0]['status'],'PASS');self.assertIn('Selected run not fully passed',m.run_report_file(self.pid,rid).read_text())
 def test_report_failure_not_overwrite_result(self):
  s=self.manual()
  with patch('run_report.write_report',side_effect=OSError):r=m.manual_result(self.pid,{'id':self.c['id'],'version':s['version'],'build':'B','status':'PASS','reviewer':'Tester','note':'Verified','confirm':True})
  d=m.run_detail(self.pid,r['id']);self.assertEqual(d['results'][0]['status'],'PASS');self.assertEqual(d['html_report']['status'],'ERROR')
 def test_axe_missing_and_invalid_hash(self):
  st={'probe':'axe_scan','axe_sha256':'a'*64,'axe_tags':['wcag2a']};validate_probe(st)
  with patch.dict(os.environ,{'TESTHERO_AXE_JS':''}):self.assertRaises(AuditUnknown,audit,None,st)
  p=Path(self.t.name)/'stub.js';p.write_text('test')
  with patch.dict(os.environ,{'TESTHERO_AXE_JS':str(p)}):self.assertRaises(AuditUnknown,audit,None,st)
  self.assertRaises(ValueError,validate_probe,{**st,'axe_tags':['unknown']})
class CoverageV16(unittest.TestCase):
 def test_preference_and_coverage_gaps(self):
  from test_ui_v15 import V15
  import ui_extensions as x
  f=V15();f.setUp()
  try:
   f.screen['controls'][0]['label']='Dark mode';f.discovery('D2',[f.screen]);import ui_audit as a;a.generate(f.pid,'D2',True)
   g=x.coverage_gaps(f.pid);self.assertEqual(g['screens'][0]['observed_components'],2);self.assertEqual(g['screens'][0]['components_with_manual_cases'],0);self.assertIn('disabled',g['screens'][0]['state_applicability_review_pending']);self.assertEqual(x.preference_candidates(f.pid)['candidates'][0]['kind'],'theme')
   x.state_obligations(f.pid,[f.obligation()],True);g=x.coverage_gaps(f.pid);self.assertIn('disabled',g['screens'][0]['required_states']);self.assertNotIn('disabled',g['screens'][0]['state_applicability_review_pending'])
  finally:f.tearDown()
 def test_axe_adapter_schema_without_real_scanner(self):
  from ui_probes import AuditFailure
  import hashlib
  from unittest.mock import Mock
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'synthetic-stub.js';p.write_text('synthetic test stub');s={'probe':'axe_scan','axe_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'axe_tags':['wcag2a']}
   mock=Mock();good={'version':'4.10.0','violations':[],'incomplete':0,'passes':1,'frames':0};mock.evaluate.side_effect=[None,good]
   with patch.dict(os.environ,{'TESTHERO_AXE_JS':str(p)}):
    self.assertEqual(audit(mock,s)['passes'],1)
    mock.evaluate.side_effect=[None,{**good,'violations':[{'id':'button-name','nodes':1}]}];self.assertRaises(AuditFailure,audit,mock,s)
    mock.evaluate.side_effect=[None,{**good,'incomplete':1}];self.assertRaises(AuditUnknown,audit,mock,s)
if __name__=='__main__':unittest.main()
