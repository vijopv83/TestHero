"""Local account-bound Playwright session reuse. Human performs SSO/MFA; no bypass."""
import json, os, re, stat, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

class SessionUnavailable(Exception): pass

def auth_mode(account):
    return 'anonymous' if account.get('anonymous') else account.get('auth_mode','form')

def validate_auth(account, app, origin):
    mode=auth_mode(account)
    if mode not in ('anonymous','form','session'): raise ValueError('Unknown authentication mode')
    if mode=='session':
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*',account.get('session_env','')): raise ValueError('Session must reference a local environment variable')
        check=account.get('session_check',{})
        if not all(isinstance(check.get(k),str) and check[k].strip() for k in ('path','selector','expected')): raise ValueError('Session requires a role/account-specific identity check')
        if origin(urljoin(app['url'],check['path']))!=origin(app['url']): raise ValueError('Session check outside account origin')
    elif mode=='form':
        for key in ('username_env','password_env'):
            if not re.fullmatch(r'[A-Z][A-Z0-9_]*',account.get(key,'')): raise ValueError('Credentials must be environment variable names')
    if any(k in account for k in ('username','password','token','secret','storage_state','session_state')): raise ValueError('Do not store credentials or session state in project configuration')

def identity(account,app,origin):
    return {'account':account['id'],'application':app['id'],'origin':origin(app['url']),'role':account['role'],'check':account['session_check']}

def scoped_state(data, app, origin):
    target=origin(app['url']); host=urlsplit(target).hostname
    if not isinstance(data,dict) or not isinstance(data.get('cookies'),list) or not isinstance(data.get('origins'),list): raise ValueError('Invalid browser storage state')
    # Keep only exact host cookies and app-origin storage. Parent-domain/IdP sessions unsupported.
    return {'cookies':[x for x in data['cookies'] if x.get('domain')==host], 'origins':[x for x in data['origins'] if x.get('origin')==target]}

def load_session(account,app,origin):
    if auth_mode(account)!='session': return {}
    try:
        path=Path(os.environ[account['session_env']]).expanduser()
        if path.is_symlink(): raise ValueError('Symlink prohibited')
        info=path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_size>5_000_000: raise ValueError('Private regular session file required')
        if hasattr(os,'getuid') and info.st_uid!=os.getuid(): raise ValueError('Wrong file owner')
        data=json.loads(path.read_text()); expiry=data['expires_at']
        if type(expiry) not in (int,float) or not time.time()<expiry<=time.time()+43200: raise ValueError('Expired or invalid session')
        if data['identity']!=identity(account,app,origin): raise ValueError('Account binding mismatch')
        return {'storage_state':scoped_state(data['state'],app,origin)}
    except (OSError,KeyError,ValueError,TypeError,AttributeError) as exc: raise SessionUnavailable('Session missing, expired, invalid or not bound to account') from exc

def verify_session(page,account,app,origin,expect):
    check=account['session_check']; target=urljoin(app['url'],check['path'])
    response=page.goto(target,wait_until='domcontentloaded',timeout=8000)
    if origin(page.url)!=origin(app['url']) or (response and response.status>=400): raise SessionUnavailable('Session identity check failed')
    try: expect(page.locator(check['selector'])).to_have_text(check['expected'],timeout=5000)
    except AssertionError as exc: raise SessionUnavailable('Session identity check failed') from exc

def save_session(path,account,app,origin,state,hours=4):
    if not 0<hours<=12: raise ValueError('Session lifetime must be at most 12 hours')
    path=Path(path).expanduser(); payload={'identity':identity(account,app,origin),'expires_at':time.time()+hours*3600,'state':scoped_state(state,app,origin)}
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f: json.dump(payload,f)
