import copy, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as m
import guided
from discovery import guided_target, guided_key, interactive_candidates, validate_guided
from advanced import oracle

P={'environment':'qa','applications':[{'id':'a','url':'https://qa.example.test/','roles':['Public']}],'accounts':[{'id':'public','application':'a','role':'Public','anonymous':True}],'requirements':[]}
class Guided(unittest.TestCase):
    def setUp(self):self.old=m.DB;self.temp=tempfile.TemporaryDirectory()
    def tearDown(self):m.DB=self.old;self.temp.cleanup()
    def test_first_run_cancel_resume_no_browser_or_approval(self):
        path=self.temp.name
        with patch.object(m,'begin_discovery') as disc,patch.object(m,'start_run') as run,patch.object(m,'approve_cases') as approve:
            self.assertEqual(guided.start(path,lambda:('Project',copy.deepcopy(P)),lambda _:False)['status'],'CANCELLED');self.assertEqual(m.projects(),[])
            result=guided.start(path,lambda:('Project',copy.deepcopy(P)),lambda _:True);self.assertEqual(result['status'],'CONFIGURED');pid=result['project_id'];state=m.get(pid)
            self.assertEqual(state['approved_ids'],[]);self.assertEqual(m.runs(pid),[]);self.assertEqual(m.discovery_list(pid),[])
            self.assertEqual(guided.start(path,lambda:self.fail('Should resume'),lambda _:True)['status'],'RESUME');self.assertEqual(len(m.projects()),1)
            self.assertEqual(m.DB.stat().st_mode & 0o777,0o600);disc.assert_not_called();run.assert_not_called();approve.assert_not_called()
    def test_interactive_multiple_apps(self):
        answers=['Project','uat','https://one.example.test/','form','Maker','yes','/','#user','#pw','#submit','#welcome','yes','form','Checker','yes','/','#u','#p','#s','#ok','no','yes','https://two.example.test/','public','Public','no','no','yes']
        with patch('builtins.input',side_effect=answers):name,p=guided.collect()
        self.assertEqual(len(p['applications']),2);self.assertEqual(len(p['accounts']),3);self.assertTrue(p['auto_interactive']);self.assertEqual(p['accounts'][0]['password_env'],'TH_ACCOUNT1_PASSWORD');self.assertNotIn('password',p['accounts'][0])
    def test_reject_bad_url(self):
        for u in ('https://a.test/x?token=secret','https://u:p@a.test/','https://a.test/delete','https://a.test/#secret','http://a.test/'):
            with self.assertRaises(ValueError):guided.url(u)
    def test_readiness_never_reveals_secret(self):
        p=copy.deepcopy(P);p['accounts'][0].pop('anonymous');p['accounts'][0].update(username_env='U',password_env='P',login={'path':'/'});s={'id':'p','project':p}
        with patch.dict(os.environ,{'U':'secretuser','P':'secretpass'},clear=True):r=guided.readiness(s)
        self.assertNotIn('secret',str(r));self.assertFalse(r['accounts'][0]['missing_references'])
    def test_next_stage(self):
        s={'project':P,'catalog':{'cases':[]},'approved_ids':[],'impact':{}}
        self.assertEqual(guided.next_stage(s,[],[]),'DISCOVER')
        d={'status':'completed','screens':[{}],'pending':[{}]};self.assertEqual(guided.next_stage(s,[d],[]),'UNDERSTAND_AND_DESIGN_WITH_GAPS')
        s['catalog']['cases']=[{'id':'c','status':'active'}];self.assertEqual(guided.next_stage(s,[d],[]),'REVIEW_CASES');s['approved_ids']=['c'];self.assertEqual(guided.next_stage(s,[d],[]),'RUN_APPROVED')
        self.assertEqual(guided.next_stage(s,[d],[{'status':'completed','results':[{'status':'FAIL'}]}]),'TRIAGE')
        self.assertEqual(guided.next_stage(s,[d],[{'status':'completed','results':[{'status':'PASS'}],'selected':['c']}]),'REGRESSION_OR_CHANGE')
    def test_frame_guided_scope_and_legacy(self):
        target={'selector':'#tab','frame_path':['#frame']};self.assertEqual(guided_target(target),('#tab',['#frame']));self.assertNotEqual(guided_key(target),guided_key('#tab'))
        raw={'controls':[{'selector':'#tab','role':'tab','frame_path':['#frame']},{'selector':'#tab','role':'tab'}]}
        self.assertEqual(interactive_candidates(raw),['#tab']);self.assertEqual(interactive_candidates(raw,frames=True),[target,'#tab'])
        p=copy.deepcopy(P);p['discovery_plans']=[{'account':'public','path':'/','selectors':[target,'#tab']}];self.assertEqual(len(validate_guided(p)),1)
        p['discovery_plans'][0]['selectors']=[{'selector':'#tab','frame_path':['iframe']}]
        with self.assertRaises(ValueError):validate_guided(p)
    def test_oracles(self):
        for kind,inputs,expected in [('fixed_monthly_installment',{'principal':'10000','annual_percent':'12','months':'12'},'888.49'),('fixed_monthly_installment',{'principal':'1200','annual_percent':'0','months':'12'},'100.00'),('equalization_principal_share',{'historical_contribution':'20000','new_commitment':'25000','post_close_total_commitment':'100000'},'5000.00'),('simple_residual_carry',{'residual_after_priority_distributions':'50000','carry_percent':'20'},'10000.00')]:
            self.assertEqual(oracle(kind,inputs),expected)
        with self.assertRaises(ValueError):oracle('fixed_monthly_installment',{'principal':'10000','annual_percent':'12','months':'0'})
