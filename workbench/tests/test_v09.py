import copy,json,os,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as m
from webqa import validate,origin,run_case
from auth_session import validate_auth,save_session,load_session,SessionUnavailable,verify_session
from advanced import oracle,variants
from execution import initial_variables,validate_variables,assert_decimal
from discovery import validate_guided

class V09(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((m.RUNNER.parent/'project.json').read_text());self.c=json.loads((m.RUNNER.parent/'catalog.json').read_text());self.app=self.p['applications'][0];self.ac=self.p['accounts'][0];self.ac.pop('username_env');self.ac.pop('password_env');self.ac.pop('login');self.ac.update(auth_mode='session',session_env='TH_TEST_SESSION',session_check={'path':'/dashboard','selector':'#identity','expected':'Test Maker'})
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'session.json';self.state={'cookies':[{'domain':'127.0.0.1','name':'session','value':'synthetic'},{'domain':'example.test','name':'other','value':'ignore'}],'origins':[{'origin':origin(self.app['url']),'localStorage':[]},{'origin':'https://other.test','localStorage':[]}]}
    def tearDown(self):self.tmp.cleanup()
    def test_session_config_and_login_action(self):
        m.safe_project(self.p);validate(self.p,self.c)
    def test_scope_and_permissions(self):
        save_session(self.path,self.ac,self.app,origin,self.state)
        self.assertEqual(self.path.stat().st_mode&0o777,0o600)
        with patch.dict(os.environ,{'TH_TEST_SESSION':str(self.path)}):
            loaded=load_session(self.ac,self.app,origin)['storage_state'];self.assertEqual(len(loaded['cookies']),1);self.assertEqual(len(loaded['origins']),1)
            self.path.chmod(0o644)
            with self.assertRaises(SessionUnavailable):load_session(self.ac,self.app,origin)
    def test_account_binding_expiry_and_no_overwrite(self):
        save_session(self.path,self.ac,self.app,origin,self.state)
        with self.assertRaises(FileExistsError):save_session(self.path,self.ac,self.app,origin,self.state)
        with patch.dict(os.environ,{'TH_TEST_SESSION':str(self.path)}):
            with self.assertRaises(SessionUnavailable):load_session({**self.ac,'role':'Other'},self.app,origin)
            data=json.loads(self.path.read_text());data['expires_at']=time.time()-1;self.path.write_text(json.dumps(data))
            with self.assertRaises(SessionUnavailable):load_session(self.ac,self.app,origin)
    def test_invalid_identity_check_and_raw_state(self):
        with self.assertRaises(ValueError):validate_auth({**self.ac,'session_check':{**self.ac['session_check'],'path':'https://other.test/'}},self.app,origin)
        with self.assertRaises(ValueError):validate_auth({**self.ac,'storage_state':{}},self.app,origin)
    def test_verify_mismatch_blocks(self):
        page=Mock();page.url=self.app['url'];page.goto.return_value=None;expect=Mock();expect.return_value.to_have_text.side_effect=AssertionError()
        with self.assertRaises(SessionUnavailable):verify_session(page,self.ac,self.app,origin,expect)
    def test_oracles(self):
        cases=[('simple_interest_actual_365',{'principal':'100000','annual_percent':'12','days':'30'},'986.30'),('gold_ltv_limit',{'gross':'25','deduction':'5','purity_percent':'90','pure_gold_rate':'10000','ltv_percent':'75'},'135000.00'),('nav_per_unit',{'assets':'1100','liabilities':'100','units':'8'},'125.00'),('reconciliation_difference',{'ledger':'100','external':'101.50'},'-1.50')]
        for kind,inputs,result in cases:self.assertEqual(oracle(kind,inputs),result)
    def test_oracle_fixture_variables_and_datasets(self):
        x=self.c['cases'][0];x['variables']={'base':'100','rate':'10'};x['oracle_variables']={'amount':{'kind':'percentage_allocation','inputs':{'base':'${base}','percentage':'${rate}'},'policy_source':'Approved synthetic allocation policy'}};x['datasets']=[{'id':'twenty','variables':{'rate':'20'}}];x['steps']=[{'account':'maker','action':'assert_decimal','selector':'#amount','expected':'${amount}'}]
        validate(self.p,self.c);self.assertEqual(initial_variables(x)['amount'],'10.00');self.assertEqual(initial_variables(variants(x)[0][1])['amount'],'20.00')
        x['oracle_variables']['amount']['inputs']['base']='${captured}'
        with self.assertRaises(ValueError):validate(self.p,self.c)
    def test_oracle_source_required(self):
        x=self.c['cases'][0];x['oracle_variables']={'amount':{'kind':'net_weight','inputs':{'gross':'1','deduction':'0'}}}
        with self.assertRaises(ValueError):validate(self.p,self.c)
    def test_discovery_bounds_and_scope_digest(self):
        old=m.scope_digest(self.p);self.p['discovery_depth']=5;self.p['discovery_state_budget']=40;validate_guided(self.p);self.assertNotEqual(old,m.scope_digest(self.p))
        self.p['discovery_depth']=6
        with self.assertRaises(ValueError):validate_guided(self.p)
    def test_missing_session_is_blocked(self):
        r=run_case(self.c['cases'][0],lambda s,v:(_ for _ in ()).throw(SessionUnavailable()),{})
        self.assertEqual(r['status'],'BLOCKED');self.assertIn('Session',r['reason'])
