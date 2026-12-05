"""Synthetic persistence and integration checks; no remote target or AI."""
import copy,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import core as c
import environments as e
import ui_baselines as v

class Environments(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.previous=c.DB;c.DB=Path(self.temp.name)/'qa.sqlite3'
        self.source=c.create({'name':'Synthetic master','demo':True});self.pid=self.source['id'];self.g=e.create_group(self.pid,'QA',True)['id']
    def tearDown(self): c.DB=self.previous;self.temp.cleanup()
    def definition(self,name,port):
        p=copy.deepcopy(self.source['project']);p.pop('requirements');p['environment']='uat' if name.startswith('uat') else 'qa'
        for i,a in enumerate(p['applications']):a['url']=f'http://127.0.0.1:{port+i}/'
        for a in p['accounts']:
            for k in ('username_env','password_env'): a[k]=name.upper()+'_'+a[k]
        return {'configuration':p}
    def add(self,name='qa',port=8765,definition=None): return e.update_profile(self.g,name,definition or self.definition(name,port),'QA',True)['project_id']
    def approve(self,name,pid):
        e.approve_profile(self.g,name,'Env owner',True)
        c.approve_cases(pid,{'version':c.get(pid)['version'],'ids':['TC-WEB-001'],'reviewer':'QA','confirm':True})
    def test_master_shared_and_profile_approvals_separate(self):
        qa=self.add();uat=self.add('uat',8870)
        self.assertEqual(c.get(qa)['catalog'],c.get(uat)['catalog']);self.assertNotEqual(qa,uat)
        self.assertEqual(c.get(qa)['approved_ids'],[])
        with self.assertRaises(c.CoreError):c.approve_cases(qa,{'version':1,'ids':['TC-WEB-001'],'reviewer':'QA','confirm':True})
        self.approve('qa',qa);self.assertEqual(c.get(qa)['approved_ids'],['TC-WEB-001']);self.assertEqual(c.get(uat)['approved_ids'],[])
        self.assertEqual(c.get(self.pid)['approved_ids'],[])
    def test_reject_production_shared_origins_and_credential_refs(self):
        self.add(); d=self.definition('uat',8870);d['configuration']['environment']='production'
        with self.assertRaises(ValueError):self.add('uat',definition=d)
        with self.assertRaises(c.CoreError):self.add('uat',8765)
        d=self.definition('uat',8870);d['configuration']['accounts'][0]['username_env']='QA_DEMO_MAKER_USER'
        with self.assertRaises(c.CoreError):self.add('uat',definition=d)
        d=self.definition('uat',8870);d['configuration']['accounts'][0]['password']='not-a-real-secret'
        with self.assertRaises(c.CoreError):self.add('uat',definition=d)
    def test_master_edit_blocks_core_until_sync(self):
        qa=self.add();uat=self.add('uat',8870);self.approve('qa',qa);self.approve('uat',uat)
        master=c.get(self.pid);x=copy.deepcopy(master['catalog']['cases'][0]);x['title']='Updated shared title';c.cases(self.pid,{'version':master['version'],'cases':[x]})
        self.assertTrue(c.get(qa)['environment_issues']);self.assertEqual(c.get(qa)['approved_ids'],[])
        with self.assertRaises(c.CoreError):c.start_run(qa,{'version':c.get(qa)['version'],'confirm':True,'build':'Q1'})
        e.sync(self.g,'qa','QA',True);self.assertEqual(c.get(qa)['catalog']['cases'][0]['revision'],2);self.assertEqual(c.get(qa)['approved_ids'],[])
        self.assertTrue(c.get(uat)['environment_issues']);self.assertEqual(c.get(uat)['catalog']['cases'][0]['revision'],1)
        c.approve_cases(qa,{'version':c.get(qa)['version'],'ids':['TC-WEB-001'],'reviewer':'QA','confirm':True});self.assertEqual(c.get(qa)['approved_ids'],['TC-WEB-001'])
    def test_profile_update_only_affects_one_target(self):
        qa=self.add();uat=self.add('uat',8870);self.approve('qa',qa);self.approve('uat',uat)
        e.update_profile(self.g,'qa',self.definition('qa',8890),'QA',True)
        with self.assertRaises(c.CoreError):c.ci_export(qa)
        self.assertEqual(c.get(uat)['approved_ids'],['TC-WEB-001'])
        e.sync(self.g,'qa','QA',True);self.assertTrue(c.get(qa)['environment_issues']);e.approve_profile(self.g,'qa','QA',True);self.assertEqual(c.get(qa)['approved_ids'],[])
    def test_local_drift_requires_explicit_discard(self):
        qa=self.add();self.approve('qa',qa);s=c.get(qa);x=copy.deepcopy(s['catalog']['cases'][0]);x['expected']='Unreviewed local change';c.cases(qa,{'version':s['version'],'cases':[x]})
        self.assertTrue(c.get(qa)['environment_issues'])
        with self.assertRaises(c.CoreError):e.sync(self.g,'qa','QA',True)
        e.sync(self.g,'qa','QA',True,True);self.assertEqual(c.get(qa)['catalog']['cases'][0]['expected'],self.source['catalog']['cases'][0]['expected']);self.assertGreater(len(c.history(qa)),2)
    def test_clone_no_inherited_approval_and_config_compare(self):
        qa=self.add();self.approve('qa',qa);uat=e.update_profile(self.g,'uat',self.definition('uat',8870),'QA',True,clone_from='qa')['project_id'];self.assertEqual(c.get(uat)['approved_ids'],[])
        self.assertIn('applications',e.compare_profiles(self.g,'qa','uat')['different_configuration_sections'])
    def test_dataset_and_policy_review(self):
        x=copy.deepcopy(self.source['catalog']['cases'][0]);x['variables']={'status_expected':'Approved'};x['steps'][-1]['expected']='${status_expected}'
        c.cases(self.pid,{'version':c.get(self.pid)['version'],'cases':[x]});d=self.definition('qa',8765)
        d['overrides']={'TC-WEB-001':{'variables':{'status_expected':'Verified'}}}
        with self.assertRaises(c.CoreError):self.add(definition=d)
        d['overrides']['TC-WEB-001']['policy']={'source':'Synthetic approved policy Q1','expected':'Verified status','reason':'QA fixture'}
        qa=self.add(definition=d);s=c.get(qa);self.assertEqual(s['catalog']['cases'][0]['variables']['status_expected'],'Verified');self.assertEqual(s['catalog']['cases'][0]['revision'],2);self.assertEqual(c.get(self.pid)['catalog']['cases'][0]['variables']['status_expected'],'Approved')
    def test_visual_baseline_isolated_by_profile_and_revision(self):
        from PIL import Image
        qa=self.add();uat=self.add('uat',8870);e.approve_profile(self.g,'qa','QA',True);e.approve_profile(self.g,'uat','QA',True)
        path=Path(self.temp.name)/'fixture.png';Image.new('RGB',(10,10),'white').save(path)
        meta={'application':'staff','environment':'qa','build':'Q1','screen_id':'s1','role':'Maker','profile':{'width':390,'height':844,'browser':'chromium','theme':'default'},'density':'default','language':'default','data_profile':'synthetic','state':'base','capture_kind':'viewport'}
        rec=v.candidate(qa,path,meta,True);v.approve(qa,rec['id'],'QA','Synthetic baseline',True)
        with self.assertRaises(ValueError):v.compare(uat,rec['id'],path,meta,confirm=True)
        e.update_profile(self.g,'qa',self.definition('qa',8890),'QA',True);e.sync(self.g,'qa','QA',True);e.approve_profile(self.g,'qa','QA',True)
        with self.assertRaises(ValueError):v.compare(qa,rec['id'],path,meta,confirm=True)
    def test_manual_results_history_and_comparison(self):
        x=copy.deepcopy(self.source['catalog']['cases'][0]);x.update(automation='manual',steps=[]);c.cases(self.pid,{'version':c.get(self.pid)['version'],'cases':[x]})
        qa=self.add();uat=self.add('uat',8870);self.approve('qa',qa);self.approve('uat',uat)
        def manual(pid,status):return c.manual_result(pid,{'version':c.get(pid)['version'],'id':'TC-WEB-001','status':status,'note':'Synthetic review','reviewer':'QA','build':'B1','confirm':True})['id']
        a,b=manual(qa,'PASS'),manual(uat,'FAIL');report=e.compare_runs(self.g,{'qa':a,'uat':b});self.assertEqual(report['rows'][0]['profiles']['uat']['status'],'FAIL');self.assertTrue(report['rows'][0]['same_case_definition']);self.assertEqual(e.history(self.g,'qa')['runs'][0]['environment_profile'],'qa')
        with self.assertRaises(c.CoreError):e.compare_runs(self.g,{'qa':b,'uat':a})
    def test_campaign_records_blocked_actual_runner(self):
        qa=self.add();uat=self.add('uat',8870);self.approve('qa',qa);self.approve('uat',uat)
        # A deterministic missing-browser/runner fixture; this is not live application acceptance.
        import subprocess
        with patch.object(c.subprocess,'run',return_value=subprocess.CompletedProcess([],2)):
            result=e.campaign(self.g,{'qa':'B1','uat':'B1'},['TC-WEB-001'],True)
        self.assertEqual(result['status'],'COMPLETED');self.assertEqual({x['status'] for x in result['results'].values()},{'NONPASS'});self.assertEqual(len(e.campaign_history(self.g)),1)
        comp=e.compare_runs(self.g,{n:r['run_id'] for n,r in result['results'].items()});self.assertEqual({v['status'] for v in comp['rows'][0]['profiles'].values()},{'BLOCKED'})
    def test_explicit_profile_and_campaign_preflight(self):
        qa=self.add();self.add('uat',8870);self.approve('qa',qa)
        with self.assertRaises(c.CoreError):e.execute(self.g,'qa','B1',None,False)
        with self.assertRaises(c.CoreError):e.campaign(self.g,{'qa':'B1','uat':'B1'},None,True)
        self.assertEqual(c.runs(qa),[])
    def test_session_file_reuse_blocks_execution(self):
        def session_definition(name,port):
            d=self.definition(name,port)
            for a in d['configuration']['accounts']:
                a.pop('username_env');a.pop('password_env');a.pop('login');a.update(auth_mode='session',session_env=name.upper()+'_'+a['id'].upper()+'_STATE',session_check={'path':'/dashboard','selector':'#welcome','expected':a['role']})
            return d
        qa=self.add(definition=session_definition('qa',8765));uat=self.add('uat',definition=session_definition('uat',8870));self.approve('qa',qa);self.approve('uat',uat)
        with patch.dict(os.environ,{'QA_MAKER_STATE':str(Path(self.temp.name)/'same.json'),'UAT_MAKER_STATE':str(Path(self.temp.name)/'same.json')}):
            with self.assertRaises(c.CoreError):c.start_run(qa,{'version':c.get(qa)['version'],'build':'B1','confirm':True},synchronous=True)
        self.assertEqual(c.runs(qa),[])
    def test_cli_without_model(self):
        import subprocess
        qa=self.add();self.approve('qa',qa)
        r=subprocess.run([sys.executable,str(ROOT/'codex_cli.py'),'env','status',self.g],env={**os.environ,'TESTHERO_DB':str(c.DB)},capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['profiles'][0]['project_id'],qa)
    def test_ci_export_requires_current_profile(self):
        qa=self.add();self.approve('qa',qa);self.assertEqual(c.ci_export(qa)['project']['applications'][0]['url'],'http://127.0.0.1:8765/')
        e.update_profile(self.g,'qa',self.definition('qa',8890),'QA',True)
        with self.assertRaises(c.CoreError):c.ci_export(qa)

if __name__=='__main__':unittest.main()
