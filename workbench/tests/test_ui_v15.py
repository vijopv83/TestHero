import json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core as m,ui_audit as a,ui_extensions as x,ui_lighthouse as lh
from ui_privacy import trace_summary
from ui_probes import validate_probe
from discovery import observe
class V15(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=m.DB;m.DB=Path(self.tmp.name)/'db.sqlite3';s=m.create({'name':'QA','demo':True});self.pid=s['id'];self.prof={'width':390,'height':844,'browser':'chromium','theme':'default'};self.url='http://127.0.0.1:8765/';self.screen=observe({'controls':[{'tag':'button','role':'button','selector':'#one'},{'tag':'button','role':'button','selector':'#two'}],'forms':0,'tables':0},self.url,'staff','maker')[0];self.discovery('D1',[self.screen]);a.configure(self.pid,{'mode':'custom','checks':['UX-04-05','QA-02-01','QA-03-05','UI-05-05','QA-02-05','UX-07-04'],'profiles':[self.prof],'confirm':True});a.generate(self.pid,'D1',True)
 def tearDown(self):m.DB=self.old;self.tmp.cleanup()
 def discovery(self,rid,screens):
  s=m.get(self.pid);r={'configuration_digest':m.scope_digest(s['project']),'screens':screens,'issues':[],'pending':[]}
  with m.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',(rid,self.pid,m.now(),'completed',m.dump(r)))
 def obligation(self):return {'check_id':'UX-04-05','screen_id':self.screen['id'],'profile':self.prof,'state':'disabled','selector':'#one','expected':'Button cannot be used while awaiting approval','procedure':'Use seeded pending record; verify disabled state','oracle_source':'Approved workflow rule'}
 def test_required_state_idempotent_and_unapproved(self):
  self.assertEqual(x.state_obligations(self.pid,[self.obligation()],True)['created'],1);self.assertEqual(x.state_obligations(self.pid,[self.obligation()],True)['created'],0);s=m.get(self.pid);c=next(c for c in s['catalog']['cases'] if c.get('audit',{}).get('method')=='state-obligation');self.assertNotIn(c['id'],s['approved_ids']);self.assertRaises(ValueError,x.state_obligations,self.pid,[{**self.obligation(),'expected':'changed'}],True);self.assertIn(c['id'],a.generate(self.pid,'D1',True)['plan']['ids'])
 def test_required_state_missing_screen_retained(self):
  x.state_obligations(self.pid,[self.obligation()],True);s=m.get(self.pid);tid=next(c['id'] for c in s['catalog']['cases'] if c.get('audit',{}).get('method')=='state-obligation');other=observe({'controls':[],'forms':0,'tables':0},self.url+'other','staff','maker')[0];self.discovery('D2',[other]);r=a.generate(self.pid,'D2',True);self.assertIn(tid,r['plan']['ids']);self.assertTrue(any(y['id']==tid for y in r['review_gaps']));self.assertNotEqual(a.score(self.pid,'B')['verdict'],'Ready for release approval')
 def test_keyboard_draft_and_validation(self):
  b={'check_id':'QA-02-01','screen_id':self.screen['id'],'profile':self.prof,'probe':'keyboard_order','selectors':['#one','#two'],'keyboard_authorized':True,'oracle_source':'Approved keyboard order'};c=x.draft(self.pid,b,True);self.assertNotIn(c['id'],m.get(self.pid)['approved_ids']);self.assertIn(c['id'],a.generate(self.pid,'D1',True)['plan']['ids']);self.assertRaises(ValueError,x.draft,self.pid,{**b,'selectors':['#one','#missing']},True);self.assertRaises(ValueError,validate_probe,{**b,'keyboard_authorized':False})
 def test_probes_contract(self):
  for p in ({'probe':'page_language','expected_language':'en-IN'},{'probe':'dom_growth_budget','samples':3,'interval_ms':50,'max_growth':2},{'probe':'state_attribute','selector':'#one','attribute':'aria-expanded','expected_attribute':'true'},{'probe':'equivalent_styles','selectors':['#one','#two'],'properties':['fontSize']}):validate_probe(p)
  self.assertRaises(ValueError,validate_probe,{'probe':'state_attribute','selector':'#one','attribute':'value','expected_attribute':'secret'})
  self.assertRaises(ValueError,validate_probe,{'probe':'dom_growth_budget','samples':10000,'interval_ms':50,'max_growth':2})
 def test_trace_counts_only(self):
  p=Path(self.tmp.name)/'raw.zip';o=Path(self.tmp.name)/'counts.json'
  with zipfile.ZipFile(p,'w') as z:
   z.writestr('0.trace','\n'.join(json.dumps(x) for x in [{'type':'before','params':{'password':'private-secret'}},{'type':'private-secret','url':'https://private.example'},{'type':'after','result':'private-secret'}]));z.writestr('resources/private-secret.png',b'private-secret')
  r=trace_summary(p,o,True);self.assertEqual(r['total_events'],3);self.assertEqual(r['unrecognized_events'],1);self.assertNotIn('private',o.read_text());self.assertRaises(FileExistsError,trace_summary,p,o,True)
 def test_authenticated_lighthouse_import_not_direct(self):
  self.assertRaises(ValueError,lh.scope,self.pid,self.screen['id']);self.assertEqual(lh.scope(self.pid,self.screen['id'],True)[0],self.url)
  report={'requestedUrl':self.url,'finalDisplayedUrl':self.url,'configSettings':{'formFactor':'desktop'},'lighthouseVersion':'12.8.0','categories':{k:{'score':.8} for k in lh.CATEGORIES}};p=Path(self.tmp.name)/'lhr.json';p.write_text(json.dumps(report));r=lh.run(self.pid,self.screen['id'],'B','desktop',True,p);self.assertEqual(r['source'],'operator_import_unverified_provenance');self.assertEqual(a.score(self.pid,'B')['score'],0)
 def test_safe_png_default_deny(self):
  from PIL import Image,PngImagePlugin
  from ui_privacy import safe_png
  src=Path(self.tmp.name)/'raw.png';out=Path(self.tmp.name)/'safe.png';meta=PngImagePlugin.PngInfo();meta.add_text('private','secret');Image.new('RGB',(8,8),'white').save(src,pnginfo=meta);safe_png(src,out,[[0,0,2,2]],True);im=Image.open(out);self.assertEqual(im.getpixel((1,1)),(255,255,255));self.assertEqual(im.getpixel((3,3)),(0,0,0));self.assertNotIn('private',im.info)
 def test_workflow_preference_postcondition(self):
  s=m.get(self.pid);src=s['catalog']['cases'][0];src.update(screen_ids=[self.screen['id']],steps=[{'account':'maker','action':'goto','path':self.url},{'account':'maker','action':'assert_visible','selector':'#one'}]);m.cases(self.pid,{'version':s['version'],'cases':[src]});s=m.get(self.pid);m.approve_cases(self.pid,{'version':s['version'],'ids':[src['id']],'reviewer':'R','confirm':True});b={'check_id':'UX-07-04','source_case':src['id'],'profile':self.prof,'oracle_source':'Approved compact preference','post_probe':{'probe':'state_attribute','account':'maker','screen_id':self.screen['id'],'selector':'#one','attribute':'data-density','expected_attribute':'compact'}};c=x.workflow_draft(self.pid,b,True);self.assertEqual(c['steps'][-1]['probe'],'state_attribute');self.assertNotIn(c['id'],m.get(self.pid)['approved_ids']);self.assertEqual(m.get(self.pid)['catalog']['cases'][0]['steps'],src['steps'])
 def test_heatmap_and_state_matrix(self):
  x.state_obligations(self.pid,[self.obligation()],True);out=Path(self.tmp.name)/'report';a.export_report(self.pid,'B',out);self.assertIn('Screen quality heatmap',(out/'audit.html').read_text());r=json.loads((out/'audit.json').read_text());self.assertTrue(any('disabled' in row['state_path'] for row in r['measurements']['observed_state_matrix']))
if __name__=='__main__':unittest.main()
