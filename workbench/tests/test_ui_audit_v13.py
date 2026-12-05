import json,sys,tempfile,unittest,copy
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import core as m, ui_audit as a, ui_baselines as v
from discovery import observe
from webqa import validate

class UIAudit(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.tmp.name)/'db.sqlite3';s=m.create({'name':'Audit','demo':True});self.pid=s['id'];m.approve(self.pid,{'version':s['version'],'reviewer':'Fixture','confirm':True});self.profile={'width':390,'height':844,'browser':'chromium','theme':'default'}
  self.screen=observe({'controls':[],'forms':0,'tables':0},'http://127.0.0.1:8765/','staff','maker')[0];self.rid='D1';self.discovery()
 def tearDown(self):m.DB=self.old;self.tmp.cleanup()
 def discovery(self):
  s=m.get(self.pid);r={'configuration_digest':m.scope_digest(s['project']),'screens':[self.screen],'issues':[],'pending':[]}
  with m.db() as c:c.execute('INSERT OR REPLACE INTO discoveries VALUES(?,?,?,?,?)',(self.rid,self.pid,m.now(),'completed',m.dump(r)))
 def setup_audit(self,checks=['QA-01-05']):
  a.configure(self.pid,{'mode':'custom','checks':checks,'profiles':[self.profile],'confirm':True});return a.generate(self.pid,self.rid,True)
 def test_catalog(self):
  self.assertEqual(len(a.CHECKS),100);self.assertEqual(len(set(x['id'] for x in a.CHECKS)),100);self.assertEqual([sum(x['id'].startswith(k) for x in a.CHECKS) for k in ('UI','UX','QA')],[40,35,25]);self.assertEqual(len({x['category'] for x in a.CHECKS}),20)
 def test_generate_preserves_approvals(self):
  r=self.setup_audit();s=m.get(self.pid);self.assertEqual(r['created'],2);self.assertIn('TC-WEB-001',s['approved_ids']);self.assertEqual(len(s['approved_ids']),1);validate(s['project'],s['catalog']);self.assertEqual(a.generate(self.pid,self.rid,True)['created'],0)
  auto=next(x for x in s['catalog']['cases'] if x.get('audit') and x['automation']=='automated');self.assertEqual(auto['screen_ids'],[self.screen['id']]);self.assertEqual(auto['steps'][-1]['action'],'assert_ui_audit')
  with self.assertRaises(m.CoreError):m.start_run(self.pid,{'version':s['version'],'ids':[auto['id']],'confirm':True,'build':'B'},True)
 def test_review_and_scores(self):
  self.setup_audit(['UI-01-01']);s=m.get(self.pid);case=next(x for x in s['catalog']['cases'] if x.get('audit'));tid=case['id'];self.assertEqual(a.score(self.pid,'B')['score'],0);self.assertEqual(a.score(self.pid,'B')['verdict'],'Audit incomplete');m.approve_cases(self.pid,{'version':s['version'],'ids':[tid],'reviewer':'Fixture','confirm':True});s=m.get(self.pid)
  m.manual_result(self.pid,{'version':s['version'],'id':tid,'status':'PARTIAL','note':'Reviewed non-critical deviation','reviewer':'Fixture','build':'B','confirm':True});r=a.score(self.pid,'B');self.assertEqual((r['score'],r['verification_coverage']),(50,100));self.assertEqual(r['verdict'],'Audit incomplete');self.assertEqual(a.score(self.pid,'other')['score'],0)
  a.gate(self.pid,'critical_defects','FAIL','B','Fixture','Known critical defect',True);self.assertEqual(a.score(self.pid,'B')['verdict'],'Release blocked')
  out=Path(self.tmp.name)/'report';a.export_report(self.pid,'B',out);self.assertTrue((out/'audit.html').is_file());self.assertEqual(len(json.loads((out/'audit.json').read_text())['checks']),100)
  s=m.get(self.pid);case=copy.deepcopy(case);case['title']+=' changed';m.cases(self.pid,{'version':s['version'],'cases':[case]});self.assertEqual(a.score(self.pid,'B')['score'],0)
 def test_aggregation(self):
  for status,expected in [(['Pass','Not Tested'],'Not Tested'),(['Pass','Fail','Blocked'],'Fail'),(['Pass','Partial'],'Partial'),(['Pass','Review Required'],'Review Required')]:self.assertEqual(a.aggregate(status),expected)
 def test_exclusion_no_auto_approval(self):
  self.setup_audit(['UI-01-01']);self.assertRaises(ValueError,a.exclude,self.pid,'UI-01-01','','reason',True);a.exclude(self.pid,'UI-01-01','Fixture','Not applicable in agreed scope',True);r=a.score(self.pid,'B');self.assertIsNone(r['score']);self.assertEqual(r['excluded'],1);self.assertEqual(r['verdict'],'Audit incomplete')
 def test_stale_discovery(self):
  s=m.get(self.pid);p=s['project'];p['auto_interactive']=True;m.config(self.pid,{'version':s['version'],'project':p});a.configure(self.pid,{'mode':'quick','confirm':True});self.assertRaises(ValueError,a.generate,self.pid,self.rid,True)
 def test_baseline_integrity_and_diff(self):
  p=Path(self.tmp.name);good=p/'good.png';bad=p/'bad.png';Image.new('RGB',(4,4),'white').save(good);im=Image.new('RGB',(4,4),'white');im.putpixel((0,0),(0,0,0));im.save(bad);meta={'application':'staff','environment':'demo','build':'A','screen_id':self.screen['id'],'role':'Maker','profile':self.profile,'density':'default','language':'en','data_profile':'synthetic','state':'listing','capture_kind':'viewport'}
  rec=v.candidate(self.pid,good,meta,True);bid=rec['id'];self.assertRaises(ValueError,v.compare,self.pid,bid,good,meta,0,True);v.approve(self.pid,bid,'Fixture','Reviewed',True);meta['build']='B';self.assertEqual(v.compare(self.pid,bid,good,meta,0,True)['status'],'PASS');r=v.compare(self.pid,bid,bad,meta,0,True);self.assertEqual(r['status'],'FAIL');self.assertEqual(r['changed_fraction'],1/16);self.assertTrue((v.folder(self.pid)/r['diff']).is_file());self.assertEqual(v.compare(self.pid,bid,bad,meta,.1,True)['status'],'PASS');(v.folder(self.pid)/(bid+'.png')).write_bytes(b'bad');self.assertRaises(ValueError,v.compare,self.pid,bid,bad,meta,0,True)
 def test_visual_draft_and_approval(self):
  self.setup_audit(['QA-05-02']);p=Path(self.tmp.name)/'baseline.png';Image.new('RGB',(390,844),'white').save(p);meta={'application':'staff','environment':'demo','build':'A','screen_id':self.screen['id'],'role':'Maker','profile':self.profile,'density':'default','language':'en','data_profile':'synthetic','state':'base','capture_kind':'viewport'}
  rec=v.candidate(self.pid,p,meta,True);bid=rec['id'];self.assertRaises(ValueError,v.draft,self.pid,bid,0,'',True);v.approve(self.pid,bid,'Fixture','Reviewed',True);case=v.draft(self.pid,bid,0,'',True);s=m.get(self.pid);self.assertNotIn(case['id'],s['approved_ids']);validate(s['project'],s['catalog']);m.approve_cases(self.pid,{'version':s['version'],'ids':[case['id']],'reviewer':'Fixture','confirm':True});self.assertIn(case['id'],m.get(self.pid)['approved_ids']);self.assertIn(case['id'],a.generate(self.pid,self.rid,True)['plan']['ids']);self.assertRaises(ValueError,v.draft,self.pid,bid,0,'',True)
 def test_full_expansion(self):
  a.configure(self.pid,{'mode':'comprehensive','profiles':[self.profile],'confirm':True});r=a.generate(self.pid,self.rid,True);self.assertEqual(r['created'],106);s=m.get(self.pid);self.assertEqual(len(s['catalog']['cases']),107);validate(s['project'],s['catalog']);self.assertEqual(a.score(self.pid,'B')['applicable'],100)

if __name__=='__main__':unittest.main()
