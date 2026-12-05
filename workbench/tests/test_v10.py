import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as m
from components import validate_frame_path,same_scope,target_key
from codex_flow import packet,compile_drafts
from execution import parse_decimal,validate_variables
from oracles import compute

ORACLES=[
('catchup_principal_percentage',{'new_commitment':'250000','historical_called_percent':'20'},'50000.00','49999.99'),
('catchup_interest_actual_365',{'catchup_principal':'50000','annual_percent':'8','days':'90'},'986.30','1000.00'),
('reducing_balance_period_interest',{'opening_principal':'80000','annual_percent':'12','days':'30','day_basis':'360'},'800.00','1000.00'),
('loan_payment_principal_component',{'payment':'10000','interest':'800','fees':'200'},'9000.00','9200.00'),
('pro_rata_distribution',{'distributable_amount':'100000','eligible_units':'125','total_eligible_units':'500'},'25000.00','25001.00'),
('journal_imbalance',{'debits':'100.00','credits':'99.50'},'0.50','0.00')]
class V10(unittest.TestCase):
    def test_financial_oracles(self):
        for name,inputs,good,bad in ORACLES:
            with self.subTest(name=name):self.assertEqual(compute(name,inputs,parse_decimal),good)
    def test_oracle_invalid_policy(self):
        for name,inputs in [('catchup_principal_percentage',{'new_commitment':'100','historical_called_percent':'101'}),('pro_rata_distribution',{'distributable_amount':'1','eligible_units':'0','total_eligible_units':'0'}),('reducing_balance_period_interest',{'opening_principal':'100','annual_percent':'1','days':'1','day_basis':'0'})]:
            with self.assertRaises(ValueError):compute(name,inputs,parse_decimal)
    def test_scope(self):
        self.assertTrue(same_scope('https://qa.example.test/a','https://qa.example.test/'));self.assertTrue(same_scope('about:srcdoc','https://qa.example.test/'));self.assertFalse(same_scope('https://elsewhere.test/','https://qa.example.test/'))
    def test_frame_path_validation(self):
        self.assertEqual(validate_frame_path(['#outer','[name="inner"]']),['#outer','[name="inner"]'])
        for x in ('#outer',['iframe'],['#a']*5,['#x, #y'],[1]):
            with self.assertRaises(ValueError):validate_frame_path(x)
        with self.assertRaises(ValueError):validate_variables({'steps':[{'action':'goto','path':'/','frame_path':['#outer']}]})
    def test_compiler_frame_provenance(self):
        url='https://qa.example.test/';state={'id':'p','version':1,'project':{'environment':'qa','applications':[{'id':'app','url':url,'roles':['Public']}],'accounts':[{'id':'a','application':'app','role':'Public','anonymous':True}],'requirements':[]},'catalog':{'cases':[]}}
        report={'id':'d','screens':[{'id':'s','account':'a','url':url,'controls':[{'selector':'#amount','frame_path':['#outer']}]}]};p=packet(state,report)
        proposal={k:p[k] for k in ('format','project_id','version','discovery_id','snapshot')};proposal['workflows']=[{'id':'one','title':'Amount','expected':'100','question':'Confirm amount','screen_ids':['s'],'case':{'title':'Amount','automation':'automated','steps':[{'account':'a','action':'assert_decimal','selector':'#amount','frame_path':['#outer'],'expected':'100'}]}}]
        self.assertEqual(compile_drafts(state,report,proposal)['cases'][0]['steps'][0]['frame_path'],['#outer'])
        for bad in ([],['#other']):
            x=copy.deepcopy(proposal);x['workflows'][0]['case']['steps'][0]['frame_path']=bad
            with self.assertRaises(ValueError):compile_drafts(state,report,x)
    def test_codex_capture_mock_not_pass(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evals'))
        import run_codex
        def fake(cmd,**kwargs):
            from types import SimpleNamespace
            Path(cmd[cmd.index('--output-last-message')+1]).write_text('Synthetic response')
            self.assertEqual(kwargs['env'].get('DEMO_MAKER_PASSWORD'),None)
            return SimpleNamespace(returncode=0)
        with tempfile.TemporaryDirectory() as d,patch.object(run_codex.subprocess,'run',side_effect=fake):
            result=run_codex.execute_case('codex',{'id':'E1','prompt':'Synthetic prompt'},Path(d));self.assertEqual(result['status'],'AWAITING REVIEW');self.assertTrue((Path(d)/'E1.response.txt').exists())
