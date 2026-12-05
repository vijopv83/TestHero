"""Synthetic local two-portal fixture, not a security implementation."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from threading import Thread,Lock
from urllib.parse import parse_qs
import time, html
state='New'; reference=''; lock=Lock()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def role(self): return 'Maker' if self.server.server_port==8765 else 'Checker'
    def authorized(self): return f'demo_role={self.role()}' in self.headers.get('Cookie','').split('; ')
    def send(self,body,code=200,cookie=None):
        self.send_response(code); self.send_header('Content-Type','text/html');
        if cookie: self.send_header('Set-Cookie',cookie)
        self.end_headers(); self.wfile.write(body.encode())
    def dashboard(self):
        button='<form method="POST" action="/submit"><label for="referenceInput">Test reference</label><input id="referenceInput" name="reference"><button id="submit">Submit</button></form><form method="POST" action="/reset"><button id="reset">Reset synthetic fixture</button></form>' if self.role()=='Maker' else '<form method="POST" action="/approve"><button id="approve">Approve</button></form>'
        self.send(f'<h1 id="welcome">{self.role()}</h1><p id="status">{state}</p><p id="reference">{html.escape(reference)}</p><p id="amount">100.25</p>{button}')
    def do_GET(self):
        if self.path=='/dashboard' and self.authorized(): self.dashboard(); return
        self.send('<form method="POST" action="/login"><input id="username" name="username"><input id="password" name="password" type="password"><button id="login">Login</button></form>')
    def do_POST(self):
        global state, reference
        data=parse_qs(self.rfile.read(int(self.headers.get('Content-Length',0))).decode())
        if self.path=='/login' and data.get('username')==[self.role().lower()] and data.get('password')==['demo-only']:
            self.send_response(303); self.send_header('Set-Cookie',f'demo_role={self.role()}; Path=/; HttpOnly'); self.send_header('Location','/dashboard'); self.end_headers(); return
        if not self.authorized(): self.send('Forbidden',403); return
        with lock:
            if self.path=='/submit' and self.role()=='Maker': state='Pending'; reference=data.get('reference',[''])[0][:100]
            elif self.path=='/reset' and self.role()=='Maker': state='New'; reference=''
            elif self.path=='/approve' and self.role()=='Checker' and state=='Pending': state='Approved'
            else: self.send('Forbidden',403); return
        self.dashboard()
if __name__=='__main__':
    for port in (8765,8766):
        server=ThreadingHTTPServer(('127.0.0.1',port),Handler); Thread(target=server.serve_forever,daemon=True).start()
    print('Synthetic demo portals on 8765 and 8766',flush=True)
    while True: time.sleep(1)
