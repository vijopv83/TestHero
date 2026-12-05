import copy,json,sys,tempfile,unittest,time
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import app as m
from advanced import hypotheses, locator_proposals, variants, oracle, triage
from business_analysis import normalize
from discovery import observe,auto_tabs
from webqa import validate
from ci_run import junit

def report():
    raw={'controls':[{'tag':'h1','role':'','type':'','required':False,'disabled':False,'selector':'#title','label':'Review request','href':None},{'tag':'button','role':'','type':'','required':False,'disabled':True,'selector':'#approve','label':'Approve','href':None},{'tag':'input','role':'','type':'text','required':True,'disabled':False,'selector':'#amount','label':'Amount','href':None}], 'forms':1,'tables':0}
    return {'screens':[observe(raw,'http://127.0.0.1:8765/dashboard','staff','maker',True)[0]],'issues':[],'pending':[]}
class AdvancedTests(unittest.TestCase):
    def test_dataset_variants(self):
        x={'automation':'automated','variables':{'amount':'10'},'datasets':[{'id':'zero','variables':{'amount':'0'}},{'id':'max','variables':{'amount':'100'}}]}
        rows=variants(x); self.assertEqual([r[1]['variables']['amount'] for r in rows],['0','100']); self.assertEqual(x['variables']['amount'],'10')
        x['datasets'][1]['variables']['unknown']='1'
        with self.assertRaises(ValueError):variants(x)
    def test_oracles(self):
        self.assertEqual(oracle('net_weight',{'gross':'20.5','deduction':'0.75'}),'19.75');self.assertEqual(oracle('remaining_commitment',{'commitment':'100','called':'60'}),'40');self.assertEqual(oracle('percentage_allocation',{'base':'10.05','percentage':'10'}),'1.01')
        with self.assertRaises(ValueError):oracle('net_weight',{'gross':'1','deduction':'2'})
    def test_hypotheses_stable_and_unapproved(self):
        h=hypotheses(report());self.assertGreaterEqual(len(h),4);self.assertEqual(h,hypotheses(report()));self.assertTrue(all(x['classification']=='inferred' for x in h));self.assertIn('manual',[x['action'] for x in h])
    def test_normalize_evidence(self):
        r=report();sid=r['screens'][0]['id']; raw={'hypotheses':[{'screen_id':sid,'selector':'#approve','title':'Permission','expected':'Independent checker','question':'Which role?','action':'click'}]}
        h=normalize(r,raw)[0];self.assertEqual(h['action'],'manual');raw['hypotheses'][0]['selector']='#unknown'
        with self.assertRaises(ValueError):normalize(r,raw)
    def test_external_model_adapter_removed(self):
        import business_analysis
        self.assertFalse(hasattr(business_analysis,'local_model'))
        self.assertFalse(hasattr(business_analysis,'http'))
    def test_repair_only_unique_label(self):
        old=report();new=copy.deepcopy(old);new['screens'][0]['controls'][1]['selector']='#approveNew';sid=old['screens'][0]['id'];case={'id':'TC','revision':1,'status':'active','screen_ids':[sid],'steps':[{'account':'maker','action':'assert_disabled','selector':'#approve'}]}; h=locator_proposals(old,new,[case]);self.assertEqual(h[0]['new_selector'],'#approveNew');self.assertEqual(case['steps'][0]['selector'],'#approve');new['screens'][0]['controls'].append({**new['screens'][0]['controls'][1],'selector':'#ambiguous'});self.assertEqual(locator_proposals(old,new,[case]),[])
    def test_auto_tab_filter(self):
        self.assertEqual(auto_tabs({'controls':[{'role':'tab','selector':'#safe','disabled':False},{'role':'tab','selector':'#disabled','disabled':True},{'role':'button','selector':'#delete','disabled':False}]}),['#safe'])
    def test_triage_not_confirmed(self):
        self.assertEqual(triage({'status':'BLOCKED','reason':'Browser policy blocked navigation'})['category'],'environment');self.assertFalse(triage({'status':'FAIL'})['confirmed'])
    def test_junit_nonpass(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'junit.xml';junit([{'id':'T','dataset':'a','status':'PASS'},{'id':'T','dataset':'b','status':'FAIL'},{'id':'B','status':'BLOCKED'},{'id':'M','status':'NOT RUN'}],p);s=p.read_text();self.assertIn('tests="4"',s);self.assertIn('failures="1"',s);self.assertIn('errors="1"',s);self.assertIn('skipped="1"',s)
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.tmp.name)/'qa.sqlite3';self.c=TestClient(m.app);self.headers={'x-testhero-token':m.TOKEN};s=self.c.post('/api/projects',json={'name':'Demo','demo':True},headers=self.headers).json();self.pid=s['id'];self.path='/api/projects/'+self.pid
    def tearDown(self):self.c.close();m.DB=self.old;self.tmp.cleanup()
    def get(self):return self.c.get(self.path).json()
    def post(self,path,body):return self.c.post(self.path+path,json={**body,'version':self.get()['version']},headers=self.headers)
    def approve(self,ids):return self.post('/approve-cases',{'ids':ids,'reviewer':'QA','confirm':True})
    def test_individual_approval_and_selective_invalidation(self):
        a=self.get()['catalog']['cases'][0]; b=copy.deepcopy(a);b['id']='TC-OTHER';self.post('/cases',{'cases':[b]});self.assertEqual(self.approve([a['id'],b['id']]).status_code,200);self.assertEqual(set(self.get()['approved_ids']),{a['id'],b['id']});b['title']='Changed';self.post('/cases',{'cases':[b]});self.assertEqual(self.get()['approved_ids'],[a['id']]);self.assertEqual(self.post('/runs',{'ids':[b['id']],'build':'1','confirm':True}).status_code,422);self.assertEqual(self.c.get(self.path+'/ci-export').status_code,409)
    def test_selected_run_preserves_review_record(self):
        a=self.get()['catalog']['cases'][0];b=copy.deepcopy(a);b.update(id='TC-MANUAL',automation='manual',steps=[]);self.post('/cases',{'cases':[b]});self.approve([b['id']]);r=self.post('/runs',{'build':'1','confirm':True,'ids':[b['id']]});self.assertEqual(r.status_code,200);rid=r.json()['id']
        for _ in range(100):
            data=self.c.get(self.path+'/runs/'+rid).json()
            if data['status']=='completed':break
            time.sleep(.02)
        self.assertEqual(data['results'][0]['status'],'NOT RUN');self.assertEqual(len(data['snapshot']['catalog']['cases']),2);self.assertEqual(len(data['execution_snapshot']['catalog']['cases']),1)
    def test_manual_result_requires_review(self):
        a=self.get()['catalog']['cases'][0];a.update(automation='manual',steps=[]);self.post('/cases',{'cases':[a]});body={'id':a['id'],'build':'b','reviewer':'QA','status':'PASS','note':'Manually verified synthetic output','confirm':True};self.assertEqual(self.post('/manual-result',body).status_code,409);self.approve([a['id']]);r=self.post('/manual-result',body);self.assertEqual(r.status_code,200);data=self.c.get(self.path+'/runs/'+r.json()['id']).json();self.assertEqual(data['results'][0]['method'],'manual')
    def test_ci_export_valid_and_evidence_requires_consent(self):
        a=self.get()['catalog']['cases'][0];self.approve([a['id']]);r=self.c.get(self.path+'/ci-export');self.assertEqual(r.status_code,200);bundle=r.json();validate(bundle['project'],bundle['catalog']);self.assertEqual(bundle['approval']['digest'],m.digest(bundle['project'],bundle['catalog']));self.assertEqual(self.post('/runs',{'build':'b','confirm':True,'evidence':True}).status_code,422)
    def test_semantic_to_candidate_and_duplicate_gate(self):
        r=report();rid=m.uid();r.update(id=rid,configuration_digest=m.scope_digest(self.get()['project']),hypotheses=hypotheses(r));
        with m.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',(rid,self.pid,m.now(),'completed',m.dump(r)))
        h=r['hypotheses'][0]; raw={'hypotheses':[{'screen_id':h['screen_id'],'selector':h['selector'],'title':'Role boundary','expected':'Approved only by checker','question':'Which role?'}]}; self.assertEqual(self.post('/discovery/'+rid+'/analyse',{'confirm':True,'proposals':raw}).status_code,200)
        h=next(x for x in r['hypotheses'] if x['action']=='assert_text');b={'hypothesis_id':h['id'],'screen_id':h['screen_id'],'title':h['title'],'expected':'Review request','selector':h['selector'],'oracle_source':'Synthetic SME approval','confirm':True,'automate':True,'assertion':'assert_text'};self.assertEqual(self.post('/discovery/'+rid+'/candidate',b).status_code,200);self.assertEqual(self.post('/discovery/'+rid+'/candidate',b).status_code,409);self.assertEqual(self.get()['approved_ids'],[]);self.assertEqual(self.get()['catalog']['cases'][-1]['steps'][-1]['action'],'assert_text')
    def test_workflow_draft_requires_observed_selector_and_independent_rule(self):
        r=report();rid=m.uid();r.update(id=rid,configuration_digest=m.scope_digest(self.get()['project']))
        with m.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',(rid,self.pid,m.now(),'completed',m.dump(r)))
        case={'id':'TC-WF','title':'Review title','expected':'Review request','automation':'automated','screen_ids':[r['screens'][0]['id']],'steps':[{'account':'maker','action':'login'},{'account':'maker','action':'goto','path':'/dashboard'},{'account':'maker','action':'assert_text','selector':'#unknown','expected':'Review request'}]}; body={'rule':{'title':'Expected title','source':'Synthetic approved rule'},'case':case,'confirm':True}
        self.assertEqual(self.post('/discovery/'+rid+'/workflow-draft',body).status_code,422);case['steps'][-1]['selector']='#title';self.assertEqual(self.post('/discovery/'+rid+'/workflow-draft',body).status_code,200);self.assertNotIn('TC-WF',self.get()['approved_ids']);self.assertEqual(self.post('/discovery/'+rid+'/workflow-draft',body).status_code,409)
    def test_evidence_access_scope(self):
        rid=m.uid();name='a'*32+'-'+'b'*32+'.png';path=m.DB.parent/'evidence'/rid;path.mkdir(parents=True);(path/name).write_bytes(b'test');data={'id':rid,'results':[{'id':'x','evidence':[name]}]}
        with m.db() as c:c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,self.pid,m.now(),'completed',m.dump(data)))
        self.assertEqual(self.c.get(self.path+'/runs/'+rid+'/evidence/'+name).content,b'test');self.assertEqual(self.c.get('/api/projects/other/runs/'+rid+'/evidence/'+name).status_code,404)
if __name__=='__main__':unittest.main()
