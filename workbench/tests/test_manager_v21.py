import copy,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evals'))
import core,qa_manager as m,qa_release_report as rr,qa_backup as backup,benchmark_lab as lab

class Manager(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.old=core.DB;core.DB=self.root/'active'/'workbench.sqlite3';self.s=core.create({'name':'PRIVATE_PROJECT','demo':True});self.pid=self.s['id'];self.cid=self.s['catalog']['cases'][0]['id'];x={**self.s['catalog']['cases'][0],'automation':'manual','steps':[]};core.cases(self.pid,{'version':self.s['version'],'cases':[x]});self.approve();self.r=self.create()
 def tearDown(self):core.DB=self.old;self.tmp.cleanup()
 def approve(self):core.approve_cases(self.pid,{'version':core.get(self.pid)['version'],'ids':[self.cid],'reviewer':'Human QA','confirm':True})
 def create(self,**extra):return m.create(self.pid,{'project_version':core.get(self.pid)['version'],'name':'PRIVATE_RELEASE','owner':'PRIVATE_OWNER','target_date':'2026-12-20','required_gates':[],'reviewer':'Human QA','confirm':True,**extra})
 def b(self,**kw):return {'version':m.get(self.pid,self.r['id'])['version'],'reviewer':'Human QA','confirm':True,**kw}
 def cycle(self,build='B1',sha='a',**kw):return m.add_cycle(self.pid,self.r['id'],self.b(name='SIT '+build,kind='sit',owner='QA',target_version=core.get(self.pid)['version'],build=build,case_ids=[self.cid],provenance={'deployment_id':'deployment-'+build,'artifact_sha256':sha*64,'source':'Synthetic artifact manifest','observed_at':core.now(),'reviewer':'Operator'},**kw))
 def manual(self,build,status):return core.manual_result(self.pid,{'version':core.get(self.pid)['version'],'id':self.cid,'status':status,'note':'Synthetic scenario observed','reviewer':'Tester','build':build,'confirm':True})['id']
 def attach(self,cy,run,**kw):return m.attach(self.pid,self.r['id'],cy['id'],self.b(run_id=run,deployment_id=cy['provenance']['deployment_id'],artifact_sha256=cy['provenance']['artifact_sha256'],source='Synthetic reviewed deployment record',**kw))
 def summary(self):return m.report(self.pid,self.r['id'])
 def test_scope_and_actual_run_binding(self):
  self.assertEqual(self.summary()['requirements'][0]['status'],'UNCOVERED');cy=self.cycle();self.assertEqual(self.summary()['counts'],{'NOT RUN':1});wrong=self.manual('OTHER','PASS');self.assertRaises(core.CoreError,self.attach,cy,wrong);rid=self.manual('B1','PASS');self.attach(cy,rid);self.assertEqual(self.summary()['assessment'],'READY FOR HUMAN REVIEW');self.assertEqual(self.summary()['requirements'][0]['status'],'VERIFIED');self.assertRaises(core.CoreError,self.attach,cy,rid)
 def test_stale_case_or_new_requirement_blocks(self):
  cy=self.cycle();self.attach(cy,self.manual('B1','PASS'));s=core.get(self.pid);x=s['catalog']['cases'][0];x['title']='Changed title';core.cases(self.pid,{'version':s['version'],'cases':[x]});self.assertEqual(self.summary()['counts'],{'REVIEW REQUIRED':1});s=core.get(self.pid);p=copy.deepcopy(s['project']);p['requirements'].append({'id':'NEW','title':'New untested policy','revision':1});core.config(self.pid,{'version':s['version'],'project':p});self.assertIn('Release requirement scope stale',self.summary()['blockers'])
 def test_defect_lifecycle_and_supersession(self):
  cy=self.cycle();run=self.manual('B1','FAIL');self.attach(cy,run);d=m.defect(self.pid,self.r['id'],self.b(cycle_id=cy['id'],case_id=self.cid,run_id=run,severity='High',title='Synthetic observed mismatch',owner='Dev',note='Confirmed in fixture'))
  def transition(status,**kw):return m.transition(self.pid,self.r['id'],d['id'],self.b(status=status,note='Human reviewed',**kw))
  self.assertRaises(core.CoreError,transition,'CLOSED');transition('CONFIRMED');transition('IN PROGRESS');transition('READY FOR RETEST');new=self.cycle('B2','b');run2=self.manual('B2','PASS');self.attach(new,run2);self.assertRaises(core.CoreError,transition,'CLOSED',cycle_id=cy['id'],run_id=run);transition('CLOSED',cycle_id=new['id'],run_id=run2);self.assertEqual(self.summary()['assessment'],'NO-GO');m.supersede(self.pid,self.r['id'],cy['id'],self.b(replacement=new['id'],note='New deployment, exact scope preserved'));self.assertEqual(self.summary()['assessment'],'READY FOR HUMAN REVIEW');self.assertEqual(len(self.summary()['superseded_cycles']),1);self.assertGreater(len(m.history(self.pid,self.r['id'])),5)
 def test_gate_risk_and_review_guards(self):
  self.r=self.create(required_gates=['security']);cy=self.cycle();self.attach(cy,self.manual('B1','PASS'));self.assertRaises(core.CoreError,m.assess,self.pid,self.r['id'],self.b(decision='GO',rationale='No'));m.gate(self.pid,self.r['id'],self.b(cycle_id=cy['id'],gate='security',status='PASS',source='Synthetic reviewed artifact'));self.assertEqual(self.summary()['assessment'],'READY FOR HUMAN REVIEW');self.assertRaises(core.CoreError,m.risk,self.pid,self.r['id'],self.b(severity='High',status='ACCEPTED',title='Unsafe',owner='QA',mitigation='None',expiry='2099-01-01'));risk=m.risk(self.pid,self.r['id'],self.b(severity='High',title='Known risk',owner='QA',mitigation='Fix pending'));self.assertIn('Open critical/high or expired accepted risks',self.summary()['blockers']);m.risk(self.pid,self.r['id'],self.b(id=risk['id'],severity='High',status='MITIGATED',title='Known risk',owner='QA',mitigation='Reviewed mitigation'));a=m.assess(self.pid,self.r['id'],self.b(decision='GO',rationale='Human reviewed synthetic evidence'));self.assertEqual(a['decision'],'GO')
 def test_privacy_and_mixed_attempts(self):
  cy=self.cycle();self.attach(cy,self.manual('B1','FAIL'));self.attach(cy,self.manual('B1','PASS'));d=self.summary();self.assertEqual(len(d['instability']),1);self.assertIn('PRIVATE_RELEASE',rr.render(d));self.assertNotIn('PRIVATE_',rr.render(d,True));self.assertNotIn(self.cid,rr.render(d,True));self.assertEqual(d['counts'],{'PASS':1})
 def test_integrity_tamper_and_stale_version(self):
  cy=self.cycle();run=self.manual('B1','PASS');self.attach(cy,run);self.assertRaises(core.CoreError,m.add_cycle,self.pid,self.r['id'],{'version':0,'reviewer':'QA','confirm':True});
  with core.db() as c:
   row=c.execute('SELECT data FROM runs WHERE id=?',(run,)).fetchone();d=json.loads(row['data']);d['results'][0]['status']='FAIL';c.execute('UPDATE runs SET data=? WHERE id=?',(core.dump(d),run))
  self.assertIn('Attached evidence integrity issue',self.summary()['blockers']);self.assertNotEqual(self.summary()['assessment'],'READY FOR HUMAN REVIEW')
 def test_backup_restore_with_artifacts_and_history(self):
  cy=self.cycle();self.attach(cy,self.manual('B1','PASS'));out=self.root/'backup';restored=self.root/'restored';backup.backup(out,True);result=backup.restore(out,restored,True);old=core.DB;core.DB=Path(result['database'])
  try:self.assertEqual(self.summary()['requirements'][0]['status'],'VERIFIED');self.assertTrue(core.get(self.pid)['approved_ids']);self.assertGreater(len(core.history(self.pid)),0);self.assertTrue(list((restored/'reports').rglob('*.html')))
  finally:core.DB=old
  with (out/'workbench.sqlite3').open('ab') as f:f.write(b'tamper')
  self.assertRaises(ValueError,backup.restore,out,self.root/'new',True)
 def test_cancel_keeps_original_state(self):
  # Hold worker startup; request a cooperative stop before the first case.
  with patch.object(core,'execute') as e:
   run=core.start_run(self.pid,{'version':core.get(self.pid)['version'],'build':'B1','confirm':True},synchronous=True)['id'];args=e.call_args.args
  self.assertRaises(core.CoreError,core.request_cancel,self.pid,run,'QA',False);core.request_cancel(self.pid,run,'QA',True);core.execute(*args);d=core.run_detail(self.pid,run);self.assertEqual(d['status'],'interrupted');self.assertEqual(d['results'][0]['status'],'BLOCKED');self.assertEqual(d['cancel_request']['reviewer'],'QA');self.assertRaises(core.CoreError,core.request_cancel,self.pid,run,'QA',True)
 def test_late_worker_cannot_resurrect_recovered_run(self):
  with patch.object(core,'execute') as e:
   run=core.start_run(self.pid,{'version':core.get(self.pid)['version'],'build':'B1','confirm':True},synchronous=True)['id'];args=e.call_args.args
  core.recover_jobs(self.pid,True);before=core.run_detail(self.pid,run);core.execute(*args);self.assertEqual(core.run_detail(self.pid,run),before)
 def test_benchmark_fixture_key_separate(self):
  p,a=lab.packet();self.assertEqual(len(p['cases']),18);self.assertEqual(sum(x['fault'] is not None for x in a['answers']),12);self.assertTrue(all('fault' not in x and 'expected' not in x for x in p['cases']));self.assertEqual(sum(not x['violated_fields'] for x in a['answers']),6)
 def test_bound_cycle_execution_and_review(self):
  cy=self.cycle();b=self.b(deployment_id=cy['provenance']['deployment_id'],artifact_sha256=cy['provenance']['artifact_sha256']);r=m.run_cycle(self.pid,self.r['id'],cy['id'],b);d=core.run_detail(self.pid,r['run_id']);self.assertEqual(d['release_context']['cycle_id'],cy['id']);self.assertEqual(d['release_context']['provenance']['artifact_sha256'],'a'*64);self.attach(cy,r['run_id']);self.assertEqual(self.summary()['counts'],{'NOT RUN':1});self.assertRaises(core.CoreError,m.run_cycle,self.pid,self.r['id'],cy['id'],b)
 def test_mixed_attempts_require_review(self):
  cy=self.cycle();self.attach(cy,self.manual('B1','FAIL'));self.attach(cy,self.manual('B1','PASS'));self.assertIn('Mixed pass/fail attempts require independent investigation',self.summary()['blockers']);m.review_instability(self.pid,self.r['id'],self.b(cycle_id=cy['id'],case_id=self.cid,cause='fixture',note='Fixture mismatch independently investigated',source='Synthetic diagnosis'));self.assertEqual(self.summary()['assessment'],'READY FOR HUMAN REVIEW');self.attach(cy,self.manual('B1','PASS'));self.assertIn('Mixed pass/fail attempts require independent investigation',self.summary()['blockers'])
 def test_ui_gate_cannot_pass_without_audit(self):
  self.r=self.create(required_gates=['ui-ux']);cy=self.cycle();self.attach(cy,self.manual('B1','PASS'));m.gate(self.pid,self.r['id'],self.b(cycle_id=cy['id'],gate='ui-ux',status='PASS',source='Unverified note'));self.assertEqual(self.summary()['gates'][0]['status'],'NOT RUN');self.assertNotEqual(self.summary()['assessment'],'READY FOR HUMAN REVIEW')
 def test_effort_review_is_not_roi(self):
  cy=self.cycle();self.attach(cy,self.manual('B1','PASS'));r=m.effort(self.pid,self.r['id'],self.b(cycle_id=cy['id'],manual_baseline_minutes=100,setup_minutes=5,automation_wall_minutes=10,maintenance_minutes=10,manual_review_minutes=5,source='Synthetic time log'));self.assertEqual(r['difference_vs_manual_baseline'],70);self.assertEqual(len(self.summary()['effort_records']),1)
 def test_runtime_requirements_match(self):
  root=Path(__file__).resolve().parents[2];a=dict(x.split('==') for x in (root/'starter/webqa/requirements.txt').read_text().splitlines());b=dict(x.split('==') for x in (root/'workbench/requirements.txt').read_text().splitlines());self.assertTrue(all(b[k]==v for k,v in a.items()))

class ExtraManager(unittest.TestCase):
 def test_api_schema_strict_subset(self):
  import quality_actions as a
  s={'type':'object','properties':{'items':{'type':'array','items':{'type':'object','properties':{'amount':{'type':'number','minimum':0},'id':{'type':'string','minLength':1}},'required':['amount','id'],'additionalProperties':False},'minItems':1}},'required':['items'],'additionalProperties':False}
  a.validate_schema(s);a.check_schema({'items':[{'amount':12,'id':'synthetic'}]},s)
  for bad in ({'items':[]},{'items':[{'amount':True,'id':'x'}]},{'items':[{'amount':-1,'id':'x'}]},{'items':[{'amount':1,'id':'x','extra':1}]}):self.assertRaises(AssertionError,a.check_schema,bad,s)
  self.assertRaises(ValueError,a.validate_schema,{'type':'object','$ref':'https://example.com/schema'})
 def test_latest_interrupted_audit_does_not_resurrect_pass(self):
  import test_ui_v15,ui_audit
  f=test_ui_v15.V15();f.setUp()
  try:
   st=core.get(f.pid);case=next(x for x in st['catalog']['cases'] if x.get('audit') and x['automation']=='manual');core.approve_cases(f.pid,{'version':st['version'],'ids':[case['id']],'reviewer':'QA','confirm':True});st=core.get(f.pid);core.manual_result(f.pid,{'version':st['version'],'id':case['id'],'build':'B','status':'PASS','note':'Synthetic fixture','reviewer':'QA','confirm':True});self.assertEqual(next(x for x in ui_audit.score(f.pid,'B')['instances'] if x['id']==case['id'])['status'],'Pass')
   rid=core.uid();d={'id':rid,'build':'B','snapshot':st,'selected':[case['id']],'results':[],'time':core.now()}
   with core.db() as c:c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,f.pid,'9999-01-01T00:00:00Z','interrupted',core.dump(d)))
   self.assertEqual(next(x for x in ui_audit.score(f.pid,'B')['instances'] if x['id']==case['id'])['status'],'Blocked')
  finally:f.tearDown()
 def test_environment_ui_stale_review_and_release_api(self):
  import app, environments as env
  from fastapi.testclient import TestClient
  with tempfile.TemporaryDirectory() as t:
   old=core.DB;core.DB=Path(t)/'fixture.db'
   try:
    with TestClient(app.app) as client:
     s=core.create({'name':'QA','demo':True});pid=s['id'];path='/api/projects/'+pid;headers={'x-testhero-token':app.TOKEN};g=env.create_group(pid,'QA',True);gid=g['id'];snap=env.inspect(gid);definition={'configuration':{k:v for k,v in s['project'].items() if k!='requirements'},'overrides':{}}
     body={'action':'set','name':'qa','definition':definition,'review_token':snap['review_token'],'reviewer':'QA','confirm':True};res=client.post(path+'/environment-groups/'+gid+'/action',headers=headers,json=body);self.assertEqual(res.status_code,200,res.text);self.assertNotEqual(env.inspect(gid)['review_token'],snap['review_token']);self.assertEqual(client.post(path+'/environment-groups/'+gid+'/action',headers=headers,json=body).status_code,422)
     b={'name':'Private release','owner':'QA','target_date':'2026-12-20','project_version':s['version'],'reviewer':'QA','confirm':True};res=client.post(path+'/releases',json=b,headers=headers);self.assertEqual(res.status_code,200,res.text);rid=res.json()['id'];summary=client.get(path+'/releases/'+rid+'/summary');self.assertEqual(summary.status_code,200,summary.text);self.assertEqual(summary.json()['requirements'][0]['status'],'UNCOVERED');self.assertNotIn('Private release',client.get(path+'/releases/'+rid+'/report?public=true').text);self.assertEqual(client.post(path+'/releases',json=b).status_code,403)
   finally:core.DB=old

if __name__=='__main__':unittest.main()
