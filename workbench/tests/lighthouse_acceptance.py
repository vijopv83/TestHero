"""Actual local Lighthouse fixture, using a manually seeded known route (not live discovery)."""
import argparse,json,sys,tempfile,threading,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import core,ui_audit,ui_lighthouse
from discovery import observe
class Page(BaseHTTPRequestHandler):
 def do_GET(self):
  body=b'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TestHero synthetic audit</title></head><body><main><h1>Quality audit fixture</h1><p>Static synthetic page for a local Lighthouse run.</p><button>Continue</button></main></body></html>'
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def log_message(self,*args):pass

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);a=p.parse_args();rows=[]
 if a.out.exists():raise ValueError('Choose a new output')
 if not shutil.which('lighthouse'):
  rows=[{'device':d,'status':'BLOCKED','reason':'Lighthouse executable unavailable; no scores measured'} for d in ('mobile','desktop')]
 else:
  try:server=ThreadingHTTPServer(('127.0.0.1',0),Page)
  except OSError:rows=[{'device':d,'status':'BLOCKED','reason':'Local fixture HTTP server unavailable'} for d in ('mobile','desktop')]
  else:
   thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
   try:
    with tempfile.TemporaryDirectory() as t:
     core.DB=Path(t)/'test.sqlite3';s=core.create({'name':'Lighthouse fixture'});pid=s['id'];url=f'http://127.0.0.1:{server.server_port}/';project={'environment':'demo','applications':[{'id':'fixture','url':url,'roles':['Public']}],'accounts':[{'id':'public','application':'fixture','role':'Public','anonymous':True}],'requirements':[]};core.config(pid,{'version':s['version'],'project':project});s=core.get(pid);screen=observe({'controls':[],'forms':0,'tables':0},url,'fixture','public')[0];d={'configuration_digest':core.scope_digest(project),'screens':[screen],'issues':[],'pending':[]}
     with core.db() as c:c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',('FIXTURE',pid,core.now(),'completed',core.dump(d)))
     ui_audit.configure(pid,{'mode':'custom','checks':['QA-03-01'],'confirm':True});ui_audit.generate(pid,'FIXTURE',True)
     for device in ('mobile','desktop'):rows.append(ui_lighthouse.run(pid,screen['id'],'synthetic',device,True))
   finally:server.shutdown();server.server_close();thread.join(timeout=3)
 with a.out.open('x') as f:json.dump({'scope':'Synthetic local page only, no actual customer target or score substitution','results':rows},f,indent=2)
 print(json.dumps(rows,indent=2));return int(any(x['status']!='MEASURED' for x in rows))
if __name__=='__main__':sys.exit(main())
