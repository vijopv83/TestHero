"""Real browser smoke test using only synthetic local fixture. Run from workbench."""
import os,sys,tempfile,subprocess,time,urllib.request,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as t:
 env={**os.environ,'TESTHERO_DB':str(Path(t)/'test.sqlite3'),'TESTHERO_PORT':'8870','DEMO_MAKER_USER':'maker','DEMO_MAKER_PASSWORD':'demo-only','DEMO_CHECKER_USER':'checker','DEMO_CHECKER_PASSWORD':'demo-only'}
 processes=[]
 try:
  processes.append(subprocess.Popen([sys.executable,str(ROOT.parent/'starter/webqa/demo_sites.py')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env))
  processes.append(subprocess.Popen([sys.executable,str(ROOT/'app.py')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env))
  for _ in range(100):
   try:
    urllib.request.urlopen('http://127.0.0.1:8870/',timeout=1); break
   except Exception: time.sleep(.1)
  with sync_playwright() as p:
   browser=p.chromium.launch(headless=True,**({'executable_path':env['TESTHERO_CHROMIUM']} if 'TESTHERO_CHROMIUM' in env else {})); page=browser.new_page(); errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
   page.goto('http://127.0.0.1:8870/'); page.get_by_role('button',name='New project').click(); page.locator('#pname').fill('Synthetic regression');page.locator('#sample').check();page.get_by_role('button',name='Create project').click();expect(page.get_by_role('heading',name='Synthetic regression')).to_be_visible();page.get_by_role('button',name='Test cases & review').click();expect(page.get_by_text('TC-WEB-001',exact=True)).to_be_visible();expect(page.locator('#runAll')).to_be_disabled();page.locator('#approve').click();page.locator('#reviewer').fill('Local demo reviewer');page.locator('#confirm').check();page.locator('#dialogSave').click();expect(page.locator('#runAll')).to_be_enabled();page.locator('#runAll').click();page.locator('#build').fill('synthetic-v1');page.locator('#runconfirm').check();page.locator('#dialogSave').click();expect(page.get_by_role('heading',name='Execution history')).to_be_visible();expect(page.get_by_text('completed',exact=True)).to_be_visible(timeout=45000);page.get_by_role('button',name='View',exact=True).click();expect(page.get_by_text('PASS',exact=True)).to_be_visible();page.locator('#dialogSave').click();page.get_by_role('button',name='Requirements',exact=True).click();page.get_by_role('button',name='Edit revision').click();page.locator('#ctitle').fill('Changed approved rule for demo');page.locator('#dialogSave').click();expect(page.get_by_text('Stale cases: TC-WEB-001',exact=False)).to_be_visible();page.get_by_role('button',name='Test cases & review').click();expect(page.locator('#runAll')).to_be_disabled();assert not errors,errors;browser.close();print('PASS: real browser review, cross-portal maker/checker execution, result persistence and requirement-change invalidation')
 finally:
  for proc in reversed(processes): proc.terminate()
  for proc in processes:
   try: proc.wait(timeout=5)
   except subprocess.TimeoutExpired: proc.kill()
