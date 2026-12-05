"""Deterministic checks for quality orchestration; no live app/AI."""
import copy,hashlib,json,sys,tempfile,unittest,threading,time,subprocess
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core,quality_cli as q,quality_performance as perf,quality_actions as a
from ui_probes import profile
from webqa import validate

class Quality(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.old=core.DB;core.DB=Path(self.t.name)/'quality.sqlite3'
        self.s=core.create({'name':'Quality fixture','demo':True});self.pid=self.s['id'];p=copy.deepcopy(self.s['project'])
        p['accounts'][0]={'id':'maker','application':'staff','role':'Maker','anonymous':True};core.config(self.pid,{'version':self.s['version'],'project':p})
        x=copy.deepcopy(self.s['catalog']['cases'][0]);x.update(steps=[{'account':'maker','action':'goto','path':'/'},{'account':'maker','action':'assert_text','selector':'#welcome','expected':'Ready'}],parallel_safe=True,synthetic_fixture=True,fixture_isolation_reason='Isolated anonymous read-only fixture')
        core.cases(self.pid,{'version':core.get(self.pid)['version'],'cases':[x]});self.case=core.get(self.pid)['catalog']['cases'][0]
    def tearDown(self):core.DB=self.old;self.t.cleanup()
    def approve(self,ids):core.approve_cases(self.pid,{'version':core.get(self.pid)['version'],'ids':ids,'reviewer':'Fixture reviewer','confirm':True})
    def test_profile_validation(self):
        p={'width':390,'height':844,'browser':'chromium','theme':'dark','mobile':True,'touch':True,'locale':'ml-IN','scale':2,'forced_colors':'active','network':{'latency_ms':100,'download_kbps':1000,'upload_kbps':500}}
        self.assertEqual(a.context_options(profile({'ui_profile':p}))['locale'],'ml-IN');self.assertRaises(ValueError,profile,{'ui_profile':{**p,'browser':'firefox'}});self.assertRaises(ValueError,profile,{'ui_profile':{**p,'network':{'latency_ms':9000,'download_kbps':1000,'upload_kbps':500}}})
    def test_matrix_draft_and_source_change(self):
        data={'selections':[{'case_id':self.case['id'],'profile':{'width':390,'height':844,'browser':'chromium','theme':'dark'}}]};draft=q.matrix(self.pid,data)['cases'][0];self.assertNotIn(draft['id'],core.get(self.pid)['approved_ids']);core.cases(self.pid,{'version':core.get(self.pid)['version'],'cases':[draft]});self.approve([draft['id']]);self.assertIn(draft['id'],core.get(self.pid)['approved_ids']);self.assertEqual(q.matrix(self.pid,data)['cases'][0]['id'],draft['id']);core.cases(self.pid,{'version':core.get(self.pid)['version'],'cases':[{**self.case,'title':'Revised'}]});self.assertNotIn(draft['id'],core.get(self.pid)['approved_ids']);self.assertRaises(core.CoreError,self.approve,[draft['id']])
    def test_matrix_reject_duplicate(self):
        row={'case_id':self.case['id'],'profile':{'width':320,'height':700,'browser':'chromium','theme':'default'}};self.assertRaises(ValueError,q.matrix,self.pid,{'selections':[row,row]})
    def test_shard_disjoint_complete(self):
        ids=['Z','A','B','C','D'];parts=[q.shard(ids,i,3) for i in range(1,4)];self.assertEqual(sorted(x for p in parts for x in p),sorted(ids));self.assertEqual(len(set(x for p in parts for x in p)),5);self.assertRaises(ValueError,q.shard,ids,0,3)
    def test_parallel_requires_explicit_isolation(self):
        self.approve([self.case['id']]);s=core.get(self.pid);b={'version':s['version'],'ids':[self.case['id']],'build':'B','confirm':True,'workers':2};self.assertRaises(core.CoreError,core.start_run,self.pid,b,True)
        unsafe=copy.deepcopy(self.case);unsafe['steps'].insert(1,{'account':'maker','action':'click','selector':'#x'});core.cases(self.pid,{'version':s['version'],'cases':[unsafe]});self.approve([unsafe['id']]);self.assertRaises(core.CoreError,core.start_run,self.pid,{**b,'version':core.get(self.pid)['version'],'synthetic_confirm':True},True)
    def test_parallel_workers_distinct_dirs_and_report(self):
        x=copy.deepcopy(self.case);x['id']='TC-PAR-2';core.cases(self.pid,{'version':core.get(self.pid)['version'],'cases':[x]});ids=[self.case['id'],x['id']];self.approve(ids);bar=threading.Barrier(2);dirs=[]
        def worker(cmd,cwd,**kwargs):
            dirs.append(str(cwd));self.assertIn('--read-only',cmd);self.assertIn('--synthetic-confirm',cmd);bar.wait(5);cid=cmd[cmd.index('--id')+1];c=next(v for v in json.loads((cwd/'catalog.json').read_text())['cases'] if v['id']==cid);(cwd/'runs').mkdir();(cwd/'runs'/'fake.json').write_text(json.dumps({'status':'completed','results':[{'id':cid,'revision':c['revision'],'dataset':None,'status':'PASS'}]}));return subprocess.CompletedProcess(cmd,0)
        with patch.object(core.subprocess,'run',side_effect=worker):r=core.start_run(self.pid,{'version':core.get(self.pid)['version'],'ids':ids,'build':'B','confirm':True,'workers':2,'synthetic_confirm':True},True)
        self.assertEqual(len(set(dirs)),2);d=core.run_detail(self.pid,r['id']);self.assertEqual([v['status'] for v in d['results']],['PASS','PASS']);self.assertEqual(d['html_report']['status'],'READY');self.assertEqual(d['execution_snapshot']['parallel_workers'],2)
    def test_api_contract_and_path_validation(self):
        st={'action':'api_assert','account':'maker','path':'/status','expected_status':200,'expected_json':{'ok':True}};a.validate_step(st)
        for path in ['https://other.test/x','//other.test/x','/a/../b','/a?q=x','/%2e%2e/x']:
            self.assertRaises(ValueError,a.validate_step,{**st,'path':path})
        self.assertRaises(ValueError,a.validate_step,{**st,'expected_headers':{'set-cookie':'bad'}});self.assertRaises(ValueError,a.validate_step,{**st,'json_body':{}})
        p=core.get(self.pid)['project'];validate(p,{'cases':[{**self.case,'steps':[st]}]});self.assertRaises(ValueError,validate,p,{'cases':[{**self.case,'steps':[{**st,'method':'POST'}]}]})
    def test_api_exact_types_disposal_and_redirect_guard(self):
        st={'action':'api_assert','account':'maker','path':'/status','expected_status':200,'expected_json':{'ok':True}};resp=Mock(status=200,headers={});resp.body.return_value=b'{"ok":1}';ctx=Mock();ctx.request.fetch.return_value=resp;app={'url':'http://127.0.0.1:8765/'}
        with self.assertRaises(AssertionError):a.run(None,ctx,st,{},None,app,core.origin,{},'maker',{})
        resp.dispose.assert_called_once();self.assertEqual(ctx.request.fetch.call_args.kwargs['max_redirects'],0);resp.body.return_value=b'{"ok":true}';self.assertEqual(a.run(None,ctx,st,{},None,app,core.origin,{},'maker',{})['status'],200)
    def test_network_monitor_count_and_failure(self):
        st={'action':'assert_network','account':'maker','path':'/status','expected_count':1,'expected_requests':2,'expected_failed':1,'expected_status':200};m=a.Monitor({'steps':[st]},'maker','http://127.0.0.1:8765',core.origin);r=Mock(url='http://127.0.0.1:8765/status',method='GET');m.request(r);m.request(r);m.failure(r);m.response(Mock(url=r.url,status=200,request=r));self.assertEqual(m.assert_network(st)['failed_count'],1);self.assertRaises(AssertionError,m.assert_network,{**st,'expected_count':2});m.request(Mock(url=r.url+'?secret=1',method='GET'));self.assertEqual(m.assert_network(st)['request_count'],2)
    def test_har_import_strict_and_hash(self):
        target='http://127.0.0.1:8765';entry=a.har_entry(target+'/status',200,{'fixture':True});data={'log':{'entries':[entry]}};self.assertEqual(a.har_rules(data,target,'maker',core.origin)[0]['json_body'],{'fixture':True});bad=copy.deepcopy(data);bad['log']['entries'][0]['request']['headers']=[{'name':'Authorization','value':'fake'}];self.assertRaises(ValueError,a.har_rules,bad,target,'maker',core.origin);self.assertRaises(ValueError,a.har_rules,data,'http://127.0.0.1:8766','maker',core.origin)
    def test_synthetic_guard_and_mock_policy(self):
        x=copy.deepcopy(self.case);x['network_rules']=[{'account':'maker','path':'/status','kind':'mock','status':200,'json_body':{'ok':True}}];self.assertTrue(a.validate_case(x));self.assertRaises(ValueError,a.validate_case,{**x,'synthetic_fixture':False});self.assertRaises(ValueError,a.validate_case,{**x,'audit':{'check_id':'X'}});self.assertRaises(ValueError,a.validate_case,{**x,'network_rules':[{**x['network_rules'][0],'status':302}]})
    def test_performance_budget_missing_fail_and_import(self):
        s=core.get(self.pid);dg=core.scope_digest(s['project']);s['ui_audit']={'plan':{'scope_digest':dg,'discovery':'D'}};s['quality_budgets']={'scope_digest':dg,'discovery':'D','rows':[{'screen_id':'S','device':'mobile','min_scores':{'performance':90},'max_metrics':{'largest-contentful-paint':2500},'required':True}]};self.assertEqual(perf.evaluate(s,'B')['rows'][0]['status'],'NOT RUN');obs={'id':'L','build':'B','screen_id':'S','device':'mobile','scope_digest':dg,'discovery':'D','status':'MEASURED','source':'local_cli','scores':{'performance':95},'lab_metrics':{'largest-contentful-paint':2000}};s['ui_lighthouse']=[obs];self.assertEqual(perf.evaluate(s,'B')['rows'][0]['status'],'PASS');obs['lab_metrics']['largest-contentful-paint']=3000;self.assertEqual(perf.evaluate(s,'B')['rows'][0]['status'],'FAIL');obs['lab_metrics']['largest-contentful-paint']=2000;obs['source']='operator_import_unverified_provenance';self.assertEqual(perf.evaluate(s,'B')['rows'][0]['status'],'REVIEW REQUIRED');s['ui_audit']['plan']['discovery']='D2';self.assertEqual(perf.evaluate(s,'B')['rows'][0]['status'],'REVIEW REQUIRED')
    def test_compare_performance_provenance(self):
        s=core.get(self.pid);r={'id':'1','build':'B1','screen_id':'S','device':'mobile','status':'MEASURED','scope_digest':'D','lighthouse_version':'12.8.0','source':'local_cli','measurement_profile':{'complete':True},'scores':{'performance':90},'lab_metrics':{'largest-contentful-paint':2000}};s['ui_lighthouse']=[r,{**r,'id':'2','build':'B2','scores':{'performance':85}}];self.assertEqual(perf.compare(s,'B1','B2')['rows'][0]['delta']['performance'],-5);s['ui_lighthouse'][1]['scope_digest']='other';self.assertFalse(perf.compare(s,'B1','B2')['rows'][0]['comparable'])
if __name__=='__main__':unittest.main()
