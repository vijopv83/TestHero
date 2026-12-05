import copy,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core,quality_report as q
from run_report import render,summary

class Reports(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.old=core.DB;core.DB=Path(self.t.name)/'report.sqlite3';self.s=core.create({'name':'PRIVATE_PROJECT_SENTINEL','demo':True});self.pid=self.s['id'];self.c=self.s['catalog']['cases'][0]
 def tearDown(self):core.DB=self.old;self.t.cleanup()
 def approve_manual(self):
  c={**self.c,'automation':'manual','steps':[]};core.cases(self.pid,{'version':self.s['version'],'cases':[c]});s=core.get(self.pid);core.approve_cases(self.pid,{'version':s['version'],'ids':[c['id']],'reviewer':'Tester','confirm':True});self.s=core.get(self.pid)
 def test_current_build_and_private_public(self):
  self.approve_manual();core.manual_result(self.pid,{'id':self.c['id'],'version':self.s['version'],'build':'PRIVATE_BUILD','status':'PASS','reviewer':'Tester','note':'PRIVATE_EVIDENCE','confirm':True});d=q.collect(self.pid,'PRIVATE_BUILD');self.assertEqual(d['counts'],{'PASS':1});self.assertTrue(d['attention']);self.assertEqual(q.collect(self.pid,'OTHER')['counts'],{'NOT RUN':1})
  priv=q.render(d);pub=q.render(d,True);self.assertIn('PRIVATE_PROJECT_SENTINEL',priv);self.assertIn('PRIVATE_BUILD',priv);self.assertNotIn('PRIVATE_',pub);self.assertNotIn(self.c['id'],pub);self.assertIn('Aggregate-only',pub);self.assertIn('NOT RUN — no current audit plan',priv)
 def test_stale_approval(self):
  self.approve_manual();core.manual_result(self.pid,{'id':self.c['id'],'version':self.s['version'],'build':'B','status':'PASS','reviewer':'QA','note':'Fixture','confirm':True});s=core.get(self.pid);c=s['catalog']['cases'][0];core.cases(self.pid,{'version':s['version'],'cases':[{**c,'title':'Changed'}]});self.assertEqual(q.collect(self.pid,'B')['counts'],{'REVIEW REQUIRED':1})
 def test_interrupted_latest_attempt(self):
  self.approve_manual();core.manual_result(self.pid,{'id':self.c['id'],'version':self.s['version'],'build':'B','status':'PASS','reviewer':'QA','note':'Fixture','confirm':True});s=core.get(self.pid);rid=core.uid();d={'id':rid,'build':'B','environment':'demo','snapshot':s,'selected':[self.c['id']],'results':[]}
  with core.db() as conn:conn.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,self.pid,'9999-01-01T00:00:00Z','interrupted',core.dump(d)))
  self.assertEqual(q.collect(self.pid,'B')['counts'],{'BLOCKED':1})
 def test_export_and_permissions(self):
  p=Path(self.t.name)/'report.html';q.export(self.pid,'B',p,True);self.assertEqual(p.stat().st_mode&0o777,0o600);self.assertRaises(ValueError,q.export,self.pid,'B',p,True)
 def test_outcome_chart_escapes_labels(self):
  data={'selected':[self.c['id']],'status':'completed','results':[{'id':self.c['id'],'status':'<script>bad</script>'}]};h=render(data,[self.c],public=True);self.assertNotIn('<script>bad</script>',h);self.assertIn('Pass / planned instances',h);self.assertFalse(summary(data,[self.c])['all_selected_pass'])
 def test_workbench_report_endpoint(self):
  from fastapi.testclient import TestClient
  import app
  with TestClient(app.app) as client:
   r=client.get(f'/api/projects/{self.pid}/quality-report',params={'build':'B','public':True});self.assertEqual(r.status_code,200);self.assertIn('attachment',r.headers['content-disposition']);self.assertNotIn('PRIVATE_PROJECT_SENTINEL',r.text)
 def test_dwell_validation_and_manual_zoom_context(self):
  from ui_probes import validate_probe
  import ui_extensions as x
  import test_ui_v15
  st={'probe':'workflow_endurance','open_selector':'#one','close_selector':'#two','panel_selector':'#panel','cycles':5,'settle_ms':10,'closed_dwell_ms':500,'max_growth_bytes':1000000,'max_node_growth':50,'max_listener_growth':10,'interaction_authorized':True,'synthetic_only':True}
  validate_probe(st);self.assertRaises(ValueError,validate_probe,{**st,'closed_dwell_ms':10001});self.assertRaises(ValueError,validate_probe,{**st,'cycles':50,'closed_dwell_ms':1000})
  f=test_ui_v15.V15();f.setUp()
  try:
   context={'kind':'browser-zoom','device':'Fixture workstation','os':'Linux','browser':'Chromium','version':'test version','input_method':'browser zoom UI','zoom_percent':200};ob={**f.obligation(),'verification_context':context}
   self.assertRaises(ValueError,x.state_obligations,f.pid,[{**ob,'verification_context':{**context,'zoom_percent':0}}],True)
   x.state_obligations(f.pid,[ob],True);s=core.get(f.pid);c=next(c for c in s['catalog']['cases'] if c.get('audit',{}).get('verification_context')==context);core.approve_cases(f.pid,{'version':s['version'],'ids':[c['id']],'reviewer':'QA','confirm':True});s=core.get(f.pid)
   b={'id':c['id'],'version':s['version'],'build':'B','status':'PASS','reviewer':'Tester','note':'Synthetic attestation validation only','confirm':True};self.assertRaises(core.HTTPException,core.manual_result,f.pid,b)
   r=core.manual_result(f.pid,{**b,'actual_context':context,'human_execution_confirm':True});self.assertEqual(core.run_detail(f.pid,r['id'])['results'][0]['actual_context'],context)
  finally:f.tearDown()
 def test_audit_report_shared_theme(self):
  import test_ui_v15,ui_audit
  f=test_ui_v15.V15();f.setUp()
  try:
   out=Path(f.t.name)/'audit-v20' if hasattr(f,'t') else Path(self.t.name)/'audit-v20';ui_audit.export_report(f.pid,'B',out);h=(out/'audit.html').read_text();self.assertIn('UI/UX quality audit',h);self.assertIn('Screen quality heatmap',h);self.assertIn('Release gates',h);self.assertIn('Content-Security-Policy',h)
  finally:f.tearDown()
if __name__=='__main__':unittest.main()
