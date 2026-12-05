"""API tests: URL-only discovery -> Codex packet -> draft -> human review -> approval.
Model output and browser reports here are synthetic fixtures, not real model or HTTP runs.
"""
import copy,json,sys,tempfile,unittest,time
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as m
from discovery import observe
from codex_flow import compile_drafts

class CodexTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.tmp.name)/'test.sqlite';self.client=TestClient(m.app);self.h={'x-testhero-token':m.TOKEN}
        self.pid=self.client.post('/api/projects',json={'name':'URL only'},headers=self.h).json()['id'];self.base='/api/projects/'+self.pid
        p=self.state()['project'];p['applications']=[{'id':'app','url':'https://qa.example.test/','roles':[]}]
        self.assertEqual(self.client.put(self.base+'/configuration',json={'version':1,'project':p},headers=self.h).status_code,200)
        raw={'controls':[{'tag':'h1','role':'','type':'','selector':'#title','label':'Accounts','required':False,'disabled':False,'href':None}], 'forms':0,'tables':0}
        s,_=observe(raw,'https://qa.example.test/','app','public:app',True);self.sid=s['id']
        with patch.object(m,'discover',return_value={'screens':[s],'issues':[],'pending':[]}):
            self.rid=m.begin_discovery(self.pid,{'version':self.state()['version'],'confirm':True},synchronous=True)['id']
        self.route='/discovery/'+self.rid
        self.packet=self.post('/codex-packet',confirm=True).json();self.proposal={k:self.packet[k] for k in ('format','project_id','version','discovery_id','snapshot')}
        self.proposal['workflows']=[{'id':'account-heading','title':'Account module name','expected':'Accounts','question':'Is Accounts the approved label?','screen_ids':[self.sid],'case':{'title':'Verify account title','automation':'automated','steps':[{'account':'public:app','action':'goto','path':'/'},{'account':'public:app','action':'assert_text','selector':'#title','expected':'Accounts'}]}}]
    def tearDown(self): self.client.close();m.DB=self.old;self.tmp.cleanup()
    def state(self): return self.client.get(self.base).json()
    def post(self,suffix,**b): return self.client.post(self.base+self.route+suffix,json={'version':self.state()['version'],**b},headers=self.h)
    def preview(self,p=None): return self.post('/codex-preview',proposal=self.proposal if p is None else p)
    def commit(self,**override):
        data={'proposal':self.proposal,'proposal_digest':self.preview().json()['proposal_digest'],'reviewer':'Human QA','confirm':True,'decisions':{'account-heading':{'confirm':True,'expected':'Accounts','source':'Approved synthetic business rule'}}};data.update(override);return self.post('/codex-commit',**data)
    def test_packet_permission_and_projection(self):
        self.assertEqual(self.post('/codex-packet',confirm=False).status_code,422);self.assertNotIn('password_env',json.dumps(self.packet));self.assertNotIn('login',self.packet['accounts'][0]);self.assertEqual(self.packet['requirements'],[])
    def test_preview_does_not_persist(self):
        r=self.preview();self.assertEqual(r.status_code,200,r.text);self.assertEqual(len(r.json()['cases']),1);self.assertEqual(self.state()['catalog']['cases'],[])
    def test_approval_separation_and_graph(self):
        r=self.commit();self.assertEqual(r.status_code,200,r.text);s=self.state();cid=s['catalog']['cases'][0]['id'];self.assertEqual(s['approved_ids'],[]);self.assertEqual(len(s['project']['requirements']),1)
        graph=self.client.get(self.base+self.route+'/business-graph').json();self.assertTrue(any(e['relation']=='covered_by' for e in graph['edges']))
        self.assertEqual(self.client.post(self.base+'/runs',json={'version':s['version'],'confirm':True,'build':'1'},headers=self.h).status_code,409)
        self.assertEqual(self.client.post(self.base+'/approve-cases',json={'version':s['version'],'confirm':True,'ids':[cid],'reviewer':'QA'},headers=self.h).status_code,200);self.assertEqual(self.state()['approved_ids'],[cid]);self.assertEqual(self.preview().status_code,422)
    def test_requires_decisions_and_exact_expected(self):
        for kwargs in ({'confirm':False},{'decisions':None},{'decisions':{}},{'proposal_digest':'wrong'},{'decisions':{'account-heading':{'confirm':True,'expected':'Other','source':'Approved rule'}}}):
            self.assertIn(self.commit(**kwargs).status_code,(409,422));self.assertEqual(self.state()['catalog']['cases'],[])
    def test_unobserved_selector_route_account_rejected(self):
        for step in ({'account':'public:app','action':'assert_text','selector':'#missing','expected':'Accounts'},{'account':'public:app','action':'goto','path':'/not-observed'},{'account':'different','action':'assert_text','selector':'#title','expected':'Accounts'}):
            p=copy.deepcopy(self.proposal);p['workflows'][0]['case']['steps'].append(step);self.assertEqual(self.preview(p).status_code,422)
    def test_privileged_fields_and_stale_packet(self):
        p=copy.deepcopy(self.proposal);p['workflows'][0]['case']['approved']=True;self.assertEqual(self.preview(p).status_code,422)
        p=copy.deepcopy(self.proposal);p['version']-=1;self.assertEqual(self.preview(p).status_code,422)
    def test_atomic_batch_and_duplicate_ids(self):
        p=copy.deepcopy(self.proposal);p['workflows'].append(copy.deepcopy(p['workflows'][0]));self.assertEqual(self.preview(p).status_code,422);self.assertEqual(self.state()['catalog']['cases'],[])
    def test_requirement_change_preserves_id_and_invalidates(self):
        self.assertEqual(self.commit().status_code,200);s=self.state();cid=s['catalog']['cases'][0]['id'];self.client.post(self.base+'/approve-cases',json={'version':s['version'],'confirm':True,'ids':[cid],'reviewer':'QA'},headers=self.h);s=self.state();p=s['project'];p['requirements'][0]['revision']=2;p['requirements'][0]['title']='New rule';self.assertEqual(self.client.put(self.base+'/configuration',json={'version':s['version'],'project':p},headers=self.h).status_code,200);s=self.state();self.assertEqual(s['approved_ids'],[]);self.assertEqual(s['impact']['stale'],[cid]);self.assertEqual(s['catalog']['cases'][0]['id'],cid)

if __name__=='__main__': unittest.main()
