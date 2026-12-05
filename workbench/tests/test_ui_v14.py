import datetime as dt, json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core as m, ui_audit as a, ui_extensions as x, ui_governance as g, ui_lighthouse as lh
from discovery import observe

class Extensions(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.tmp.name)/'db.sqlite3';s=m.create({'name':'Private name','demo':True});self.pid=s['id'];p=s['project'];p['accounts'][0]['anonymous']=True;p['accounts'][0].pop('login',None);p['accounts'][0].pop('username_env',None);p['accounts'][0].pop('password_env',None);m.config(self.pid,{'version':s['version'],'project':p});self.prof={'width':390,'height':844,'browser':'chromium','theme':'default'};self.url='http://127.0.0.1:8765/';self.screen=observe({'controls':[{'tag':'BUTTON','role':'button','type':'button','selector':'#save','label':'Save'}],'forms':0,'tables':0},self.url,'staff','maker')[0];s=m.get(self.pid);self.rid='D1';r={'configuration_digest':m.scope_digest(s['project']),'screens':[self.screen],'issues':[],'pending':[]}
  with m.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',(self.rid,self.pid,m.now(),'completed',m.dump(r)))
  a.configure(self.pid,{'mode':'custom','checks':['UI-05-01','QA-02-04'],'profiles':[self.prof],'confirm':True});a.generate(self.pid,self.rid,True)
 def tearDown(self):m.DB=self.old;self.tmp.cleanup()
 def definition(self):return {'check_id':'UI-05-01','probe':'component_style','selector':'#save','oracle_source':'Approved button dimensions','expected_styles':{'borderRadius':'4px'},'screen_id':self.screen['id'],'profile':self.prof}
 def report(self):return {'lighthouseVersion':'12.8.0','requestedUrl':self.url,'finalDisplayedUrl':self.url,'configSettings':{'formFactor':'mobile'},'categories':{k:{'score':.9} for k in lh.CATEGORIES},'audits':{'largest-contentful-paint':{'numericValue':1500,'details':{'secret':'Private name'}}},'secret':'Private name'}
 def test_component_draft(self):
  d=self.definition();c=x.draft(self.pid,d,True);self.assertNotIn(c['id'],m.get(self.pid)['approved_ids']);self.assertRaises(ValueError,x.draft,self.pid,d,True);self.assertRaises(ValueError,x.draft,self.pid,{**d,'selector':'#invented'},True);self.assertIn(c['id'],a.generate(self.pid,self.rid,True)['plan']['ids'])
 def test_component_manual_expansion(self):
  self.assertEqual(x.manual_components(self.pid,True)['created'],2);self.assertEqual(x.manual_components(self.pid,True)['created'],0);self.assertEqual(len([c for c in m.get(self.pid)['catalog']['cases'] if c.get('audit',{}).get('method')=='component-manual']),2)
 def test_lighthouse_import_and_scope(self):
  data=self.report();p=Path(self.tmp.name)/'report.json';p.write_text(json.dumps(data));r=lh.run(self.pid,self.screen['id'],'B','mobile',True,p);self.assertEqual(r['scores']['performance'],90);self.assertEqual(r['lab_metrics']['largest-contentful-paint'],1500);self.assertNotIn('Private name',json.dumps(r));self.assertEqual(a.score(self.pid,'B')['score'],0);self.assertRaises(ValueError,lh.summarize,{**data,'finalDisplayedUrl':self.url+'login'},self.url,'mobile');self.assertRaises(ValueError,lh.summarize,data,self.url,'desktop')
 def test_lighthouse_missing_and_mocked_cli(self):
  with patch.object(lh.shutil,'which',return_value=None):self.assertEqual(lh.run(self.pid,self.screen['id'],'B','mobile',True)['status'],'BLOCKED')
  def execute(args,**kwargs):
   self.assertIn('--only-categories=performance,accessibility,best-practices,seo',args);p=Path(next(v.split('=',1)[1] for v in args if v.startswith('--output-path=')));p.write_text(json.dumps(self.report()));return type('Result',(),{'returncode':0})()
  with patch.object(lh.shutil,'which',return_value='/fake/lighthouse'),patch.object(lh.subprocess,'run',side_effect=execute):self.assertEqual(lh.run(self.pid,self.screen['id'],'B','mobile',True)['status'],'MEASURED')
 def test_exception_and_expiry(self):
  b={k:'Synthetic' for k in ('scope','description','justification','risk_acceptance','owner','approver','mitigation')};b.update(build='B',owner='Owner',approver='Reviewer',expiry=(dt.date.today()+dt.timedelta(days=5)).isoformat(),mandatory=False,legal_or_regulatory=False)
  self.assertRaises(ValueError,g.exception,self.pid,{**b,'mandatory':True},True);self.assertRaises(ValueError,g.exception,self.pid,{**b,'expiry':'2000-01-01'},True);rec=g.exception(self.pid,b,True);self.assertTrue(g.exceptions(m.get(self.pid),'B')[0]['effective']);self.assertFalse(g.exceptions(m.get(self.pid),'C')[0]['effective']);self.assertNotEqual(a.score(self.pid,'B')['verdict'],'Ready for release approval')
 def test_confirmed_finding_retest_history(self):
  s=m.get(self.pid);case=next(c for c in s['catalog']['cases'] if c.get('audit'));b={k:'Synthetic' for k in ('title','expected','actual','impact','evidence','reviewer','owner')};b.update(build='B',case=case['id'],severity='Critical',release_blocking=True);r=g.finding(self.pid,b,True);self.assertEqual(g.finding(self.pid,b,True)['id'],r['id']);self.assertEqual(a.score(self.pid,'B')['gates']['critical_defects'],'FAIL');s=m.get(self.pid);m.approve_cases(self.pid,{'version':s['version'],'ids':[case['id']],'reviewer':'R','confirm':True});s=m.get(self.pid);m.manual_result(self.pid,{'version':s['version'],'id':case['id'],'status':'PASS','note':'Verified fix','reviewer':'R','build':'C','confirm':True});rid=m.runs(self.pid)[0]['id'];self.assertEqual(g.close(self.pid,r['id'],rid,'Independent',True)['status'],'closed');g.snapshot(self.pid,'B',True);g.snapshot(self.pid,'C',True);self.assertTrue(g.compare_history(m.get(self.pid))[1]['comparable_to_previous'])
 def test_approved_visual_masks_and_raw_difference(self):
  from ui_visual import comparison_metrics,validate_masks
  a1=Image.new('RGB',(100,100),'white');b1=a1.copy();b1.putpixel((1,1),(0,0,0));r,_=comparison_metrics(a1,b1,[[0,0,3,3]]);self.assertEqual(r['changed_fraction'],0);self.assertEqual(r['raw_changed_fraction'],.0001);self.assertRaises(ValueError,validate_masks,[[0,0,80,80]],a1.size)
 def test_measurement_rollup(self):
  from ui_measurements import measurements
  r=measurements({'instances':[{'id':'t','check_id':'UX-02-01','profile':self.prof,'screen_id':'S','role':'Maker','status':'Pass','results':[{'status':'PASS','step_results':[{'phase':'test','action':'click','elapsed_ms':20},{'phase':'test','action':'goto','elapsed_ms':40}]}]}]});self.assertEqual(r['workflow_observations'][0]['elapsed_ms'],60);self.assertEqual(r['workflow_observations'][0]['clicks'],1);self.assertEqual(r['responsive_role_matrix'][0]['conclusive'],1)
 def test_workflow_draft_invalidation(self):
  s=m.get(self.pid);source=s['catalog']['cases'][0];source.update(screen_ids=[self.screen['id']],steps=[{'account':'maker','action':'goto','path':self.url},{'account':'maker','action':'assert_visible','selector':'#save'}]);m.cases(self.pid,{'version':s['version'],'cases':[source]});s=m.get(self.pid);m.approve_cases(self.pid,{'version':s['version'],'ids':[source['id']],'reviewer':'R','confirm':True});a.configure(self.pid,{'mode':'custom','checks':['UX-02-01'],'profiles':[self.prof],'confirm':True});a.generate(self.pid,self.rid,True);case=x.workflow_draft(self.pid,{'check_id':'UX-02-01','source_case':source['id'],'profile':self.prof},True);s=m.get(self.pid);m.approve_cases(self.pid,{'version':s['version'],'ids':[case['id']],'reviewer':'R','confirm':True});s=m.get(self.pid);self.assertIn(case['id'],s['approved_ids']);source=next(c for c in s['catalog']['cases'] if c['id']==source['id']);source['title']+=' updated';m.cases(self.pid,{'version':s['version'],'cases':[source]});self.assertNotIn(case['id'],m.get(self.pid)['approved_ids'])
 def test_feature_compare(self):
  s=m.get(self.pid);new={**self.screen,'controls':[]};r={'configuration_digest':m.scope_digest(s['project']),'screens':[new],'issues':[],'pending':[]}
  with m.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',('D2',self.pid,m.now(),'completed',m.dump(r)))
  out=x.feature_candidates(self.pid,self.rid,'D2');self.assertEqual(out['candidates'][0]['kind'],'control_not_reobserved');self.assertEqual(out['candidates'][0]['status'],'Review Required')
 def test_privacy_safe_exports(self):
  out=Path(self.tmp.name)/'safe.json';x.safe_summary(self.pid,'B',out);self.assertNotIn('Private name',out.read_text());self.assertNotIn('http://',out.read_text());self.assertNotIn('instances',json.loads(out.read_text()));src=Path(self.tmp.name)/'src.png';dst=Path(self.tmp.name)/'dst.png';Image.new('RGB',(4,4),'white').save(src);x.redact_png(src,dst,[[0,0,2,2]],True);im=Image.open(dst);self.assertEqual(im.getpixel((1,1)),(0,0,0));self.assertEqual(im.getpixel((2,2)),(255,255,255));self.assertRaises(ValueError,x.redact_png,src,dst,[[0,0,5,5]],True)
if __name__=='__main__':unittest.main()
