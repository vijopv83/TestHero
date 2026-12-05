import os, sys, tempfile, unittest, json, time
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as m
class WorkbenchTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.old=m.DB; m.DB=Path(self.temp.name)/'qa.sqlite3'; self.client=TestClient(m.app); self.headers={'x-testhero-token':m.TOKEN}; self.s=self.client.post('/api/projects',json={'name':'Demo','demo':True},headers=self.headers).json(); self.path='/api/projects/'+self.s['id']
 def tearDown(self): self.client.close(); m.DB=self.old; self.temp.cleanup()
 def get(self): return self.client.get(self.path).json()
 def post(self,path,body): return self.client.post(self.path+path,json={**body,'version':self.get()['version']},headers=self.headers)
 def approve(self): return self.post('/approve',{'reviewer':'QA reviewer','confirm':True})
 def test_approval_and_revision(self):
  self.assertEqual(self.post('/runs',{'build':'1','confirm':True}).status_code,409); self.assertEqual(self.approve().status_code,200); self.assertTrue(self.get()['approved']); x=self.get()['catalog']['cases'][0]; x['title']='Revised title'; self.assertEqual(self.post('/cases',{'cases':[x]}).status_code,200); self.assertFalse(self.get()['approved']); self.assertEqual(self.get()['catalog']['cases'][0]['revision'],2); self.assertEqual(self.approve().status_code,200)
 def test_requirement_change(self):
  self.approve(); p=self.get()['project']; p['requirements'][0]['title']='New rule'; self.assertEqual(self.client.put(self.path+'/configuration',json={'project':p,'version':self.get()['version']},headers=self.headers).status_code,422); p['requirements'][0]['revision']=2; self.assertEqual(self.client.put(self.path+'/configuration',json={'project':p,'version':self.get()['version']},headers=self.headers).status_code,200); self.assertEqual(self.get()['impact']['stale'],['TC-WEB-001']); self.assertEqual(self.approve().status_code,422)
 def test_retirement(self):
  self.approve(); old=self.get()['catalog']['cases'][0]; self.assertEqual(self.post('/retire',{'id':old['id'],'reason':'Superseded'}).status_code,200); self.assertFalse(self.get()['approved']); self.assertEqual(self.post('/cases',{'cases':[old]}).status_code,422); self.assertGreaterEqual(len(self.client.get(self.path+'/history').json()),3)
 def test_guard_and_conflict(self):
  self.assertEqual(self.client.post('/api/projects',json={'name':'X'}).status_code,403); self.assertEqual(self.client.get('/api/projects',headers={'host':'evil.example'}).status_code,403); self.assertEqual(self.client.post(self.path+'/approve',json={'version':0,'reviewer':'QA','confirm':True},headers=self.headers).status_code,409)
 def test_manual_result_persisted(self):
  x=self.get()['catalog']['cases'][0]; x.update(automation='manual',steps=[]); self.post('/cases',{'cases':[x]}); self.approve(); r=self.post('/runs',{'build':'demo','confirm':True}); self.assertEqual(r.status_code,200); rid=r.json()['id'];
  for _ in range(100):
   result=self.client.get(self.path+'/runs/'+rid).json()
   if result['status']=='completed': break
   time.sleep(.02)
  self.assertEqual(result['status'],'completed'); self.assertEqual(result['results'][0]['status'],'NOT RUN'); self.assertTrue(result['snapshot']['approval']); self.assertEqual(result['snapshot']['catalog']['cases'][0]['revision'],2)
 def test_automated_launch_failure_persisted(self):
  self.approve();
  with patch.object(m.subprocess,'run',return_value=type('P',(),{'returncode':1})()):
   r=self.post('/runs',{'build':'demo','confirm':True}); self.assertEqual(r.status_code,200); rid=r.json()['id']
   for _ in range(100):
    result=self.client.get(self.path+'/runs/'+rid).json()
    if result['status']=='completed': break
    time.sleep(.02)
   self.assertEqual(result['results'][0]['status'],'BLOCKED'); self.assertEqual(result['results'][0]['exit_code'],1)
 def test_home(self):
  r=self.client.get('/'); self.assertEqual(r.status_code,200); self.assertIn(m.TOKEN,r.text); self.assertIn('no-store',r.headers['Cache-Control']); self.assertEqual(self.client.get('/static/app.js').status_code,200)
if __name__=='__main__': unittest.main()
