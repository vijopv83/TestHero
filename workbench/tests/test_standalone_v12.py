import copy, json, os, subprocess, sys, tempfile, unittest, sqlite3
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import core as m
from knowledge import build_graph, affected
from discovery import observe

class Standalone(unittest.TestCase):
    def setUp(self):self.old=m.DB;self.tmp=tempfile.TemporaryDirectory();m.DB=Path(self.tmp.name)/'legacy.sqlite3'
    def tearDown(self):m.DB=self.old;self.tmp.cleanup()
    def test_cli_no_workbench_import(self):
        # Deny UI and AI dependencies even when installed, and use the real CLI entry point.
        code='''import sys,runpy,importlib.abc
class Deny(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,*args):
  if fullname.split('.')[0] in {'fastapi','uvicorn','app','ollama','graphify','mcp','openai','anthropic'}:raise ImportError('Unavailable: '+fullname)
sys.meta_path.insert(0,Deny());sys.path.insert(0,sys.argv[1]);sys.argv=[sys.argv[1]+'/codex_cli.py']+sys.argv[2:];runpy.run_path(sys.argv[0],run_name='__main__')'''
        env={**os.environ,'TESTHERO_DB':str(m.DB)}
        def cli(*args):
            r=subprocess.run([sys.executable,'-c',code,str(ROOT),*args],env=env,capture_output=True,text=True,timeout=10);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
        s=cli('init','Headless','--demo');pid=s['id'];self.assertEqual(cli('projects')[0]['id'],pid);self.assertEqual(cli('project',pid)['approved_ids'],[])
        s=cli('approve',pid,'TC-WEB-001','--reviewer','Synthetic fixture reviewer','--confirm');self.assertEqual(cli('project',pid)['approved_ids'],['TC-WEB-001']);self.assertTrue(cli('ci-export',pid)['approval']['digest']);self.assertGreaterEqual(len(cli('history',pid)),2)
    def test_legacy_store_unchanged(self):
        s=m.create({'name':'Legacy','demo':True});pid=s['id'];s=m.approve(pid,{'version':s['version'],'reviewer':'Fixture','confirm':True});s.pop('case_approvals',None)
        with m.db() as c:
            c.execute('UPDATE projects SET state=? WHERE id=?',(m.dump(s),pid));c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',('run1',pid,m.now(),'completed',m.dump({'build':'old','selected':['TC-WEB-001'],'results':[{'id':'TC-WEB-001','status':'PASS'}]})))
        state=m.get(pid);self.assertEqual(state['approved_ids'],['TC-WEB-001']);self.assertEqual(m.runs(pid)[0]['id'],'run1');self.assertEqual(m.runs(pid)[0]['results'][0]['status'],'PASS')
        with m.db() as c:self.assertEqual(json.loads(c.execute('SELECT state FROM projects WHERE id=?',(pid,)).fetchone()[0]),s)
    def test_ui_and_cli_share_core(self):
        import app
        from fastapi.testclient import TestClient
        s=m.create({'name':'Shared','demo':True});pid=s['id']
        with TestClient(app.app) as client:
            self.assertEqual(client.get('/api/projects/'+pid).json()['id'],pid)
            result=client.post('/api/projects/'+pid+'/approve-cases',json={'version':s['version'],'reviewer':'Fixture','confirm':True,'ids':['TC-WEB-001']},headers={'x-testhero-token':app.TOKEN});self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(m.get(pid)['approved_ids'],['TC-WEB-001'])
    def test_native_graph_traceability_and_impact(self):
        s=m.create({'name':'Graph','demo':True});raw={'controls':[{'selector':'#approve','tag':'button','role':'','type':'','required':False,'disabled':False,'label':'Approve','href':None}], 'forms':0,'tables':0}
        screen=observe(raw,'http://127.0.0.1:8766/dashboard','review','checker',True)[0];sid=screen['id'];s['catalog']['cases'][0]['screen_ids']=[sid];s['project']['requirements'][0]['screen_ids']=[sid]
        report={'id':'D1','screens':[screen],'pending':[{}],'issues':[]};g=build_graph(s,report)
        self.assertEqual(g,build_graph(s,report));self.assertTrue(all(e['discovery_id']=='D1' for e in g['edges']));self.assertEqual(affected(g,['requirement:REQ-01'])['selected_cases'],['TC-WEB-001']);self.assertEqual(affected(g,['screen:'+sid])['selected_cases'],['TC-WEB-001']);self.assertEqual(affected(g,['missing'])['unknown_seeds'],['missing']);self.assertEqual(g['gaps']['pending'],1)
        control=next(x['id'] for x in g['nodes'] if x['kind']=='control');self.assertEqual(affected(g,[control])['selected_cases'],['TC-WEB-001'])
    def test_reject_retired_model_route(self):
        s=m.create({'name':'Model','demo':True});pid=s['id'];rid='D1';report={'configuration_digest':m.scope_digest(s['project']),'screens':[],'pending':[],'issues':[]}
        with m.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',(rid,pid,m.now(),'completed',m.dump(report)))
        with self.assertRaises(m.CoreError) as err:m.analyse_discovery(pid,rid,{'version':s['version'],'confirm':True,'model':'anything'})
        self.assertEqual(err.exception.status_code,422)
    def test_runner_bundle_includes_components(self):
        s=m.create({'name':'Bundle','demo':True});pid=s['id'];s=m.approve(pid,{'version':s['version'],'reviewer':'Fixture','confirm':True})
        actual=subprocess.run;verified=[]
        def verify(cmd,**kwargs):
            # Validate the exact copied package imports in an isolated process without a network test.
            path=Path(cmd[1]);r=actual([sys.executable,str(path),'--help'],capture_output=True,text=True,timeout=10);self.assertEqual(r.returncode,0,r.stderr);self.assertTrue((path.parent/'components.py').is_file());verified.append(True);return subprocess.CompletedProcess(cmd,2)
        with patch.object(m.subprocess,'run',side_effect=verify):rid=m.start_run(pid,{'version':s['version'],'build':'bundle-check','confirm':True},synchronous=True)['id']
        self.assertEqual(verified,[True]);self.assertEqual(m.run_detail(pid,rid)['results'][0]['status'],'BLOCKED')
    def test_explicit_recovery(self):
        s=m.create({'name':'Recover','demo':True});pid=s['id'];rid='oldrun'
        with m.db() as c:c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,pid,m.now(),'running',m.dump({'build':'old','selected':['TC-WEB-001'],'results':[]})))
        with self.assertRaises(m.CoreError):m.recover_jobs(pid)
        self.assertEqual(m.runs(pid)[0]['status'],'running');self.assertEqual(m.recover_jobs(pid,True)['recovered_jobs'],1);self.assertEqual(m.runs(pid)[0]['status'],'interrupted');self.assertEqual(m.runs(pid)[0]['results'][0]['status'],'BLOCKED')
    def test_installer_preserves_existing_data(self):
        sys.path.insert(0,str(ROOT.parent/'scripts'));from install import install
        dest=Path(self.tmp.name)/'installed';p,b=install(dest);self.assertIsNone(b);self.assertTrue((dest/'SKILL.md').exists());self.assertTrue((dest/'starter/qa/data/calls.json').is_file());(dest/'old-note.txt').write_text('old');p,b=install(dest,True);self.assertEqual((b/'old-note.txt').read_text(),'old');(dest/'legacy.sqlite3').touch()
        with self.assertRaises(ValueError):install(dest,True)
        self.assertTrue((dest/'legacy.sqlite3').exists())
if __name__=='__main__':unittest.main()
