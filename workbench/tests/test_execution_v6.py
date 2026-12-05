import copy, json, os, sys, unittest
from pathlib import Path
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[2]/'starter'/'webqa'
sys.path.insert(0,str(ROOT))
from execution import resolve,initial_variables,assert_decimal,validate_variables
from webqa import run_case, validate, MissingCredentials
from discovery import validate_guided,observe,graph,compare

def configs(): return json.loads((ROOT/'project.json').read_text()),json.loads((ROOT/'catalog.json').read_text())
def step(action,**kw): return {'account':'maker','action':action,**kw}
def new_case():
    _,c=configs(); x=c['cases'][0]; x.update(variables={'reference':'QA-${RUN_ID}','amount':'100.25'},setup_steps=[step('login')],steps=[step('capture_text',selector='#id',variable='record'),step('fill',selector='#lookup',value='${record}'),step('assert_decimal',selector='#amount',expected='${amount}')],cleanup_steps=[step('click',selector='#reset')]); return x
class ExecutionTests(unittest.TestCase):
    def test_variables_and_fixture_validation(self):
        p,c=configs(); c['cases']=[new_case()]; validate(p,c)
        v=initial_variables(c['cases'][0],'fixed'); self.assertEqual(v['reference'],'QA-fixed');self.assertNotEqual(initial_variables(c['cases'][0])['reference'],initial_variables(c['cases'][0])['reference'])
        self.assertEqual(resolve('${reference}',v),'QA-fixed')
        with self.assertRaises(ValueError): resolve('${missing}',v)
    def test_reject_missing_capture_and_weak_oracle(self):
        p,c=configs(); x=new_case(); c['cases']=[x]; x['steps'][1]['value']='${missing}'
        with self.assertRaises(ValueError): validate(p,c)
        x['steps'][1]['value']='${record}'; x['steps'][2]['expected']='${record}'
        with self.assertRaisesRegex(ValueError,'cannot depend'): validate(p,c)
    def test_reject_unisolated_setup(self):
        p,c=configs(); x=new_case(); x['cleanup_steps']=[]; c['cases']=[x]
        with self.assertRaisesRegex(ValueError,'cleanup or documented isolation'): validate(p,c)
        x['fixture_isolation_reason']='Disposable test tenant'; validate(p,c)
    def test_decimal_boundary_and_invalid_output(self):
        assert_decimal('100.25','100.24','0.01')
        for a,e,t in [('100.251','100.24','0.01'),('NaN','0','0'),('1,000','1000','0')]:
            with self.assertRaises(AssertionError): assert_decimal(a,e,t)
        with self.assertRaises(ValueError): assert_decimal('1','1','-1')
    def test_cleanup_after_assertion_failure(self):
        x=new_case(); seen=[]
        def execute(s,v):
            seen.append(s['action']);
            if s['action']=='assert_decimal': raise AssertionError('private actual value')
        r=run_case(x,execute,initial_variables(x)); self.assertEqual(r['status'],'FAIL');self.assertEqual(r['cleanup_status'],'PASS');self.assertEqual(seen[-1],'click'); self.assertNotIn('private actual value',str(r));self.assertEqual(r['failed_phase'],'test')
    def test_setup_failure_skips_main_and_still_cleans(self):
        x=new_case(); seen=[]
        def execute(s,v):
            seen.append(s['action'])
            if s['action']=='login': raise MissingCredentials()
        r=run_case(x,execute,initial_variables(x));self.assertEqual(seen,['login','click']);self.assertEqual(r['status'],'BLOCKED');self.assertEqual(r['steps_completed'],0)
    def test_cleanup_failure_cannot_report_pass(self):
        x=new_case()
        def execute(s,v):
            if s['action']=='click': raise RuntimeError('private data')
        r=run_case(x,execute,initial_variables(x));self.assertEqual(r['status'],'BLOCKED');self.assertEqual(r['cleanup_status'],'BLOCKED');self.assertNotIn('private data',str(r))
    def test_cleanup_continues_after_failure(self):
        x=new_case(); x['cleanup_steps'].append(step('click',selector='#other')); seen=[]
        def execute(s,v):
            seen.append(s.get('selector')); 
            if s.get('selector')=='#reset': raise AssertionError()
        r=run_case(x,execute,initial_variables(x));self.assertEqual(r['status'],'BLOCKED');self.assertEqual(seen[-1],'#other')
    def test_manual_stays_not_run(self):
        x=new_case();x['automation']='manual';m=Mock();r=run_case(x,m,{});m.assert_not_called();self.assertEqual(r['status'],'NOT RUN')
    def test_guided_plan_scope(self):
        p,_=configs();p['discovery_plans']=[{'account':'maker','path':'/dashboard','selectors':['#tab']}];validate_guided(p)
        for changes in ({'path':'https://elsewhere.test/'},{'selectors':['button']},{'account':'missing'},{'path':'/logout'}):
            q=copy.deepcopy(p);q['discovery_plans'][0].update(changes)
            with self.assertRaises(ValueError):validate_guided(q)
    def test_guided_state_identity(self):
        raw={'controls':[],'forms':0,'tables':0};url='https://qa.test/dashboard';base=observe(raw,url,'a','b')[0];guided=observe(raw,url,'a','b',False,['#tab'])[0];self.assertNotEqual(base['id'],guided['id']);self.assertEqual(compare({'screens':[base]},{'screens':[base,guided]})['added'],[guided['id']]);self.assertTrue(any(x['relation']=='guided_state' for x in graph({'screens':[base,guided]})['edges']))
if __name__=='__main__':unittest.main()
