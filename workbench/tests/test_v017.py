import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import test_ui_v15
import core,ui_audit as a,ui_extensions as x,ui_applicability as ap
from ui_probes import validate_probe

class V17(unittest.TestCase):
 def setUp(self):self.f=test_ui_v15.V15();self.f.setUp();self.pid=self.f.pid
 def tearDown(self):self.f.tearDown()
 def test_applicability_state_review_and_stale(self):
  x.state_obligations(self.pid,[self.f.obligation()],True);s=core.get(self.pid);tid=next(c['id'] for c in s['catalog']['cases'] if c.get('audit',{}).get('method')=='state-obligation');inv=ap.inspect(self.pid);r=next(y for y in inv['rows'] if y['selector']=='#one');base={'signature':inv['signature'],'reviewer':'QA'}
  self.assertEqual(len(inv['rows']),3)
  self.assertRaises(ValueError,ap.save,self.pid,{**base,'decisions':{r['id']:{'disabled':{'status':'not-applicable','reason':'No'}}}},True)
  self.assertRaises(ValueError,ap.save,self.pid,{**base,'decisions':{r['id']:{'disabled':{'status':'required','reason':'Rule','case_ids':['INVALID']}}}},True)
  d={**base,'decisions':{r['id']:{'disabled':{'status':'required','reason':'Rule','case_ids':[tid]},'hover':{'status':'not-applicable','reason':'Approved exception for this fixture'}}}}
  z=ap.save(self.pid,d,True);self.assertEqual(z['required'],1);self.assertEqual(z['not_applicable'],1);self.assertEqual(z['pending'],94);self.assertFalse(z['complete']);self.assertEqual(a.score(self.pid,'B')['score'],0)
  self.f.discovery('D2',[self.f.screen]);a.generate(self.pid,'D2',True);self.assertFalse(ap.inspect(self.pid)['saved_current']);self.assertRaises(ValueError,ap.save,self.pid,d,True)
 def test_manual_platform_attestation(self):
  ctx={'kind':'assistive-technology','device':'Mac test workstation','os':'macOS','browser':'Safari','version':'fixture version','input_method':'keyboard','assistive_technology':'VoiceOver'}
  x.state_obligations(self.pid,[{**self.f.obligation(),'verification_context':ctx}],True);s=core.get(self.pid);c=next(c for c in s['catalog']['cases'] if c.get('audit',{}).get('verification_context'));core.approve_cases(self.pid,{'version':s['version'],'ids':[c['id']],'reviewer':'QA','confirm':True});s=core.get(self.pid);b={'id':c['id'],'version':s['version'],'build':'B','status':'PASS','reviewer':'Tester','note':'Synthetic attestation unit test; not an actual AT execution','confirm':True}
  with self.assertRaises(core.HTTPException):core.manual_result(self.pid,b)
  r=core.manual_result(self.pid,{**b,'actual_context':ctx,'human_execution_confirm':True});self.assertEqual(core.run_detail(self.pid,r['id'])['results'][0]['actual_context'],ctx)
 def test_endurance_validation_and_draft(self):
  b={'check_id':'QA-03-05','screen_id':self.f.screen['id'],'profile':self.f.prof,'probe':'workflow_endurance','open_selector':'#one','close_selector':'#two','panel_selector':'#panel','cycles':4,'settle_ms':10,'max_growth_bytes':10000000,'max_node_growth':50,'max_listener_growth':10,'interaction_authorized':True,'synthetic_only':True,'oracle_source':'Approved synthetic UI policy'}
  validate_probe(b);self.assertRaises(ValueError,validate_probe,{**b,'cycles':51});self.assertRaises(ValueError,validate_probe,{**b,'synthetic_only':False});self.assertRaises(ValueError,x.draft,self.pid,b,True)
  self.f.screen['controls'].append({'tag':'div','selector':'#panel'});self.f.discovery('D3',[self.f.screen]);a.generate(self.pid,'D3',True);c=x.draft(self.pid,b,True);s=core.get(self.pid);self.assertNotIn(c['id'],s['approved_ids']);core.approve_cases(self.pid,{'version':s['version'],'ids':[c['id']],'reviewer':'QA','confirm':True});s=core.get(self.pid)
  with self.assertRaises(core.HTTPException):core.start_run(self.pid,{'version':s['version'],'ids':[c['id']],'build':'B','confirm':True},True)
 def test_domain_workflow_reuses_source(self):
  s=core.get(self.pid);src=s['catalog']['cases'][0];src.update(screen_ids=[self.f.screen['id']],steps=[{'account':'maker','action':'goto','path':self.f.url},{'account':'maker','action':'assert_visible','selector':'#one'}]);core.cases(self.pid,{'version':s['version'],'cases':[src]});s=core.get(self.pid);core.approve_cases(self.pid,{'version':s['version'],'ids':[src['id']],'reviewer':'QA','confirm':True});b={'check_id':'UX-04-05','source_case':src['id'],'profile':self.f.prof,'domain_contract':'banking-nbfc','oracle_source':'Approved maker-checker rule','post_probe':{'probe':'control_state','account':'maker','screen_id':self.f.screen['id'],'selector':'#one','expected_state':'disabled'}};c=x.workflow_draft(self.pid,b,True);self.assertEqual(c['audit']['domain_contract'],'banking-nbfc');self.assertNotIn(c['id'],core.get(self.pid)['approved_ids']);self.assertEqual(c['steps'][-1]['expected_state'],'disabled')
 def test_complete_matrix_still_no_pass(self):
  inv=ap.inspect(self.pid);d={r['id']:{st:{'status':'not-applicable','reason':'Synthetic review test only'} for st in inv['states']} for r in inv['rows']};z=ap.save(self.pid,{'signature':inv['signature'],'reviewer':'QA','decisions':d},True);self.assertTrue(z['complete']);self.assertEqual(a.score(self.pid,'B')['score'],0)
if __name__=='__main__':unittest.main()
