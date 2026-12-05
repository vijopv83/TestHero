import copy, json, os, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as m
from discovery import observe, graph, compare, safe_url, DOM_SCRIPT
from webqa import validate

RAW={'controls':[{'tag':'h1','role':'','type':'','required':False,'disabled':False,'selector':'#heading','label':'Accounts','href':None},{'tag':'a','role':'','type':'','required':False,'disabled':False,'selector':'#link','label':'Details','href':'https://qa.example.test/details'}],'forms':0,'tables':0}
BASE='https://qa.example.test/'
def fixture(raw=RAW):
    s,_=observe(raw,BASE,'app','public:app',False); report={'screens':[s],'issues':[],'pending':[]}; report['graph']=graph(report); return report
class DiscoveryUnitTests(unittest.TestCase):
    def test_scope_and_redaction(self):
        for href in ['https://evil.example/a','/logout','/approve','/records/1234567','/x?secret=abc','/x#section']:
            self.assertIsNone(safe_url(href,BASE),href)
        self.assertEqual(safe_url('/details',BASE),BASE+'details')
        r=copy.deepcopy(RAW);r['controls'][0]['label']='secret@example.test';r['controls'][0]['value']='private'; s,_=observe(r,BASE,'app','public:app',False)
        self.assertNotIn('secret@example.test',json.dumps(s));self.assertNotIn('private',json.dumps(s))
        s,_=observe(r,BASE,'app','public:app',True); self.assertEqual(s['controls'][0]['label'],'[redacted]')
    def test_stable_identity_diff_graph(self):
        a=fixture();r=copy.deepcopy(RAW);r['controls'][0]['disabled']=True;b=fixture(r)
        self.assertEqual(a['screens'][0]['id'],b['screens'][0]['id']);self.assertEqual(compare(a,b)['changed'],[a['screens'][0]['id']]);self.assertEqual(compare(a,{'screens':[]})['not_reobserved'],[a['screens'][0]['id']]);self.assertTrue(any(x['kind']=='unvisited_route' for x in a['graph']['nodes']))
    def test_weak_assertion_rejected(self):
        p=json.loads((m.RUNNER.parent/'project.json').read_text()); c=json.loads((m.RUNNER.parent/'catalog.json').read_text());validate(p,c)
        c['cases'][0]['steps']=[{'account':'maker','action':'assert_visible','selector':'body'}]
        with self.assertRaisesRegex(ValueError,'specific business element'): validate(p,c)

class DiscoveryIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.tmp.name)/'db.sqlite';self.client=TestClient(m.app);self.headers={'x-testhero-token':m.TOKEN};self.s=self.client.post('/api/projects',json={'name':'URL only'},headers=self.headers).json();self.path='/api/projects/'+self.s['id'];p=self.s['project'];p['applications']=[{'id':'app','url':BASE,'roles':[]}];self.assertEqual(self.client.put(self.path+'/configuration',json={'project':p,'version':1},headers=self.headers).status_code,200)
    def tearDown(self): self.client.close();m.DB=self.old;self.tmp.cleanup()
    def get(self):return self.client.get(self.path).json()
    def post(self,path,**body):return self.client.post(self.path+path,json={'version':self.get()['version'],**body},headers=self.headers)
    def discover(self,report):
        with patch.object(m,'discover',return_value=report):
            r=self.post('/discovery',confirm=True);self.assertEqual(r.status_code,200);rid=r.json()['id']
            for _ in range(100):
                result=self.client.get(self.path+'/discovery/'+rid).json()
                if result['status']!='running':return result
                time.sleep(.02)
        self.fail('Discovery did not finish')
    def test_url_only_review_approval_change(self):
        self.assertEqual(self.post('/discovery',confirm=False).status_code,422);d=self.discover(fixture());self.assertEqual(d['status'],'completed'); self.assertEqual(self.get()['project']['accounts'][0]['anonymous'],True);sid=d['screens'][0]['id'];url='/discovery/'+d['id']+'/candidate';body=dict(screen_id=sid,title='Heading identifies account module',expected='Accounts',selector='#heading',oracle_source='SME-approved label',automate=True)
        self.assertEqual(self.post(url,**body,confirm=False).status_code,422)
        self.assertEqual(self.post(url,**{**body,'selector':'body'},confirm=True).status_code,422)
        self.assertEqual(self.post(url,**body,confirm=True).status_code,200);self.assertFalse(self.get()['approved']);self.assertEqual(self.post('/runs',build='1',confirm=True).status_code,409)
        # Additional requirement may be created from the same observation without scope change.
        self.assertEqual(self.post(url,**{**body,'title':'Second reviewed expectation'},confirm=True).status_code,200)
        self.assertEqual(self.post('/approve',reviewer='QA',confirm=True).status_code,200);self.assertTrue(self.get()['approved']);ids=[x['id'] for x in self.get()['catalog']['cases']]
        raw=copy.deepcopy(RAW);raw['controls'][0]['disabled']=True;new=self.discover(fixture(raw));self.assertEqual(new['diff']['changed'],[sid]);self.assertCountEqual(new['affected_cases'],ids);self.assertTrue(self.get()['approved']) # discovery reports impact; no silent mutation
        self.assertEqual([x['id'] for x in self.get()['catalog']['cases']],ids)
    def test_blocked_discovery_is_persisted(self):
        d=self.discover({'screens':[],'issues':[{'reason':'browser blocked'}],'pending':[]});self.assertEqual(d['status'],'blocked');self.assertNotIn('diff',d)
    def test_changed_scope_rejects_candidate(self):
        d=self.discover(fixture());s=self.get();p=s['project'];p['applications'][0]['url']='https://other.example.test/';self.assertEqual(self.client.put(self.path+'/configuration',json={'project':p,'version':s['version']},headers=self.headers).status_code,200)
        self.assertEqual(self.post('/discovery/'+d['id']+'/candidate',screen_id=d['screens'][0]['id'],title='Rule',expected='Text',oracle_source='SME',confirm=True).status_code,409)

if __name__=='__main__':unittest.main()
