"""Real in-memory Chromium checks; loopback HTTP checks explicitly report blockers."""
import hashlib,json,os,sys,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core,quality_actions as a
from playwright.sync_api import sync_playwright

class Fixture(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path=='/api':
   body=b'{"ok":true}';self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  else:
   body=b'<html lang="en-IN"><meta name="viewport" content="width=device-width"><h1 id="ready">Ready</h1><button id="call" onclick="fetch(\'/api\').then(r=>r.json()).then(j=>document.querySelector(\'#done\').textContent=j.ok?\'yes\':\'no\').catch(()=>document.querySelector(\'#done\').textContent=\'failed\')">Call</button><span id="done"></span></html>';self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

def execute():
 out={};server=ThreadingHTTPServer(('127.0.0.1',0),Fixture);threading.Thread(target=server.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(server.server_port);app={'url':url+'/'}
 try:
  with sync_playwright() as pw:
   b=pw.chromium.launch(executable_path=os.environ.get('TESTHERO_CHROMIUM','/usr/bin/chromium'),headless=True);ctx=b.new_context(viewport={'width':390,'height':844},locale='en-IN',has_touch=True,accept_downloads=True);p=ctx.new_page();p.set_default_timeout(3000);pages={'a':p};primary={'a':p};m=a.Monitor({'steps':[]},'a',url,core.origin);p.on('console',m.console);p.on('pageerror',m.error);m.attach_performance(p)
   p.set_content('''<html lang="en-IN"><meta name="viewport" content="width=device-width"><style>body{margin:0}#box{width:100%;height:80px}#text{width:90px;height:25px;overflow:hidden;white-space:nowrap}</style><div id="box"><div id="text">Short</div></div><button id="tap" onclick="this.textContent='Tapped'">Tap</button><input id="file" type="file"><a id="dl" download="fixture.txt" href="data:text/plain,hello">Download</a></html>''')
   def st(action,**kwargs):return a.run(p,ctx,{'account':'a','action':action,**kwargs},{},m,app,core.origin,pages,'a',primary)
   def check(name,fn,want='PASS'):
    try:fn();got='PASS'
    except AssertionError:got='FAIL'
    except Exception as e:got='BLOCKED';out[name+'_reason']=type(e).__name__
    out[name]={'observed':got,'expected':want,'match':got==want}
   check('reflow_320',lambda:st('assert_reflow',width=320,height=700));check('contained',lambda:st('assert_contained',selector='#text',container='#box'));check('text_fit',lambda:st('assert_text_fit',selector='#text'));check('locale',lambda:st('assert_locale',expected_browser='en-IN',expected_document='en-IN'));check('portrait',lambda:st('assert_orientation',expected='portrait'));check('wrong_orientation',lambda:st('assert_orientation',expected='landscape'),'FAIL');p.locator('#text').evaluate("e=>e.textContent='Long long long long long long long long long'");check('seeded_text_overflow',lambda:st('assert_text_fit',selector='#text'),'FAIL');p.locator('#box').evaluate("e=>e.style.width='800px'");check('seeded_page_overflow',lambda:st('assert_reflow',width=320,height=700),'FAIL');p.locator('#box').evaluate("e=>e.style.width='100%'");check('touch_tap',lambda:(st('tap',selector='#tap'),p.locator('#tap').inner_text()=='Tapped' or (_ for _ in ()).throw(AssertionError())));check('upload_fixture',lambda:(st('upload_fixture',selector='#file',filename='fixture.txt',text='hello'),p.locator('#file').evaluate('e=>e.files[0].size')==5 or (_ for _ in ()).throw(AssertionError())));check('download_hash',lambda:st('assert_download',selector='#dl',sha256=hashlib.sha256(b'hello').hexdigest()));check('download_bad_hash',lambda:st('assert_download',selector='#dl',sha256='0'*64),'FAIL');check('console_clean',lambda:st('assert_console',max_errors=0));p.evaluate("console.error('synthetic fixture error')");p.wait_for_timeout(30);check('seeded_console_error',lambda:st('assert_console',max_errors=0),'FAIL');check('renderer_task_budget',lambda:st('assert_cpu_budget',max_task_ms=60000))
   ctx.close();ctx=b.new_context();p=ctx.new_page();pages={'a':p};primary={'a':p};m=a.Monitor({'steps':[{'account':'a','action':'assert_network','path':'/api','expected_count':1},{'account':'a','action':'assert_har_fixture','path':'/api','expected_status':200,'expected_json':{'ok':True}}]},'a',url,core.origin);ctx.on('request',m.request);ctx.on('response',m.response);ctx.on('requestfailed',m.failure)
   check('api_real_loopback',lambda:st('api_assert',path='/api',expected_status=200,expected_json={'ok':True}));check('api_wrong_json',lambda:st('api_assert',path='/api',expected_status=200,expected_json={'ok':False}),'FAIL')
   try:
    p.goto(url+'/',wait_until='domcontentloaded',timeout=5000);p.locator('#call').click(timeout=2000);p.wait_for_function("document.querySelector('#done').textContent==='yes'",timeout=3000);check('network_real',lambda:st('assert_network',path='/api',expected_count=1,expected_requests=1,expected_status=200));check('har_verified',lambda:st('assert_har_fixture',path='/api',expected_status=200,expected_json={'ok':True}));out['http_navigation']={'observed':'PASS','expected':'PASS','match':True}
   except Exception as e:out['http_navigation']={'observed':'BLOCKED','reason':type(e).__name__,'match':False};out['network_real']={'observed':'NOT RUN','match':False};out['har_verified']={'observed':'NOT RUN','match':False}
   ctx.close();b.close()
 finally:server.shutdown();server.server_close()
 return out
if __name__=='__main__':print(json.dumps(execute(),indent=2))
