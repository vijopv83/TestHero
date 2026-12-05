"""Local acceptance: run the real v0.6 CLI twice against both synthetic HTTP portals."""
import json,os,sys,subprocess,tempfile,time,urllib.request,shutil
from pathlib import Path
source=Path(__file__).resolve().parents[2]/'starter'/'webqa'
with tempfile.TemporaryDirectory() as t:
 root=Path(t); env={**os.environ,'DEMO_MAKER_USER':'maker','DEMO_MAKER_PASSWORD':'demo-only','DEMO_CHECKER_USER':'checker','DEMO_CHECKER_PASSWORD':'demo-only'}
 for name in ('webqa.py','execution.py','advanced.py','project.json'):shutil.copy(source/name,root/name)
 shutil.copy(source/'catalog.v06-example.json',root/'catalog.json')
 fixture=subprocess.Popen([sys.executable,str(source/'demo_sites.py')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  for _ in range(100):
   if fixture.poll() is not None: raise RuntimeError('Synthetic fixture failed to start; ports 8765/8766 must be free')
   try:
    urllib.request.urlopen('http://127.0.0.1:8765/',timeout=1).close(); urllib.request.urlopen('http://127.0.0.1:8766/',timeout=1).close(); break
   except OSError:time.sleep(.1)
  else: raise RuntimeError('Synthetic fixture unavailable')
  command=[sys.executable,str(root/'webqa.py')]; subprocess.run(command+['approve','--reviewer','Synthetic local acceptance','--confirm'],check=True,cwd=root,env=env)
  for i in range(2):
   cmd=command+['run','--id','TC-WEB-002','--build',f'local-v06-{i+1}']
   if env.get('TESTHERO_CHROMIUM'):cmd+=['--chromium',env['TESTHERO_CHROMIUM']]
   subprocess.run(cmd,check=True,cwd=root,env=env,timeout=120)
  manifests=[json.loads(f.read_text()) for f in (root/'runs').glob('*.json')]; assert len(manifests)==2
  assert all(m['results'][0]['status']=='PASS' and m['results'][0]['cleanup_status']=='PASS' for m in manifests)
  print('PASS: real authenticated two-portal CLI workflow, independent decimal assertion and fixture cleanup across two reruns')
 finally:
  fixture.terminate()
  try:fixture.wait(timeout=5)
  except subprocess.TimeoutExpired:fixture.kill();fixture.wait()
