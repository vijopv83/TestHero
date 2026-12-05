"""First-run guided tester. Human-facing local terminal; no credentials or browser actions."""
import argparse, json, os, re, sys, shutil
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import core as m
from discovery import safe_url
from auth_session import auth_mode, load_session, SessionUnavailable


def ask(label, default=None):
    while True:
        value=input(label+(f' [{default}]' if default is not None else '')+': ').strip()
        if value or default is not None: return value or default
        print('Required; enter a value.')


def choose(label, choices, default):
    while True:
        v=ask(label+' ('+'/'.join(choices)+')',default).lower()
        if v in choices:return v
        print('Choose a listed option.')


def yes(label): return choose(label,['yes','no'],'no')=='yes'


def url(value):
    if safe_url(value,value)!=m.origin(value)+(urlsplit(value).path or '/'):
        raise ValueError('Use an authorized query-free HTTP(S) entry URL without credentials or action routes')
    return value


def route(value,base):
    if not value.startswith('/') or value.startswith('//') or not safe_url(urljoin(base,value),base):
        raise ValueError('Use a same-origin, query-free path')
    return value


def collect():
    name=ask('Project name'); env=choose('Non-production environment',['development','qa','uat','staging','demo'],'qa')
    p={'environment':env,'applications':[],'accounts':[],'requirements':[],'auto_interactive':False,'auto_expand':False}
    print('Use synthetic accounts only. Never enter actual usernames, passwords, tokens or customer data here.')
    while True:
        aid='app'+str(len(p['applications'])+1)
        base=url(ask('Authorized website URL')); role_list=[]
        p['applications'].append({'id':aid,'url':base,'roles':role_list})
        while True:
            ac_id='account'+str(len(p['accounts'])+1); mode=choose('Authentication',['public','form','session'],'public')
            role=ask('Role name','Public' if mode=='public' else 'Tester')
            if role not in role_list:role_list.append(role)
            ac={'id':ac_id,'application':aid,'role':role}; prefix='TH_'+ac_id.upper()
            if mode=='public':ac['anonymous']=True
            elif mode=='form':
                ac.update(username_env=prefix+'_USER',password_env=prefix+'_PASSWORD')
                if yes('Do you know the login control selectors?'):
                    ac['login']={'path':route(ask('Login path','/'),base),'username_selector':ask('Username selector (e.g. #username)'),'password_selector':ask('Password selector (e.g. #password)'),'submit_selector':ask('Sign-in button selector'),'success_selector':ask('Post-login success selector')}
                else: print('Login mapping deferred; ask Codex to inspect the authorized public sign-in page before authenticated discovery.')
            else:
                ac.update(auth_mode='session',session_env=prefix+'_SESSION',session_check={'path':route(ask('Identity check path','/'),base),'selector':ask('Synthetic account identity selector'),'expected':ask('Expected synthetic identity label (not a secret)')})
            p['accounts'].append(ac)
            if not yes('Add another account/role for this website?'):break
        if not yes('Add another website?'):break
    p['auto_interactive']=yes('Allow bounded tab exploration? (No business submissions)')
    m.safe_project(p)
    return name,p


def readiness(state, check_browser=False):
    p=state['project']; apps={a['id']:a for a in p['applications']}; accounts=[]
    for a in p['accounts']:
        mode=auth_mode(a); missing=[]
        if mode=='form':missing=[a[k] for k in ('username_env','password_env') if not os.environ.get(a[k])]
        if mode=='session':
            try:load_session(a,apps[a['application']],m.origin)
            except SessionUnavailable:missing=[a['session_env']]
        if mode=='form' and not a.get('login'):missing.append('login mapping')
        accounts.append({'id':a['id'],'role':a['role'],'mode':mode,'missing_references':missing,'status':'NEEDS SETUP' if missing else 'READY FOR AUTHENTICATION CHECK'})
    browser='NOT RUN'
    if check_browser:
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                b=pw.chromium.launch(**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {})); b.close()
            browser='PASS (launch only)'
        except Exception:browser='BLOCKED (install browser or check sandbox)'
    return {'project_id':state['id'],'accounts':accounts,'browser_launch':browser,'codex_executable':bool(shutil.which('codex')),'note':'Readiness is not successful authentication or permission to navigate.'}


def next_stage(state, discoveries, runs):
    if not state['project']['applications']:return 'CONFIGURE'
    if any(x['status']=='running' for x in discoveries+runs):return 'WAIT_OR_INVESTIGATE_ACTIVE_JOB'
    if state.get('impact',{}).get('stale'):return 'CHANGE_REVIEW'
    if not discoveries:return 'DISCOVER'
    d=discoveries[0]
    if d.get('configuration_changed'):return 'REDISCOVER'
    if d['status']!='completed' or not d.get('screens'):return 'RESOLVE_DISCOVERY_BLOCKER'
    active=[x for x in state['catalog']['cases'] if x['status']=='active']
    if not active:return 'UNDERSTAND_AND_DESIGN_WITH_GAPS' if d.get('issues') or d.get('pending') else 'UNDERSTAND_AND_DESIGN'
    if any(x['id'] not in state.get('approved_ids',[]) for x in active):return 'REVIEW_CASES'
    if d.get('affected_cases'):return 'REVIEW_DISCOVERY_CHANGES'
    if not runs:return 'RUN_APPROVED'
    if runs[0]['status']!='completed' or any(x['status']!='PASS' for x in runs[0].get('results',[])) or not runs[0].get('results'):return 'TRIAGE'
    if set(runs[0].get('selected',[]))!=set(state.get('approved_ids',[])):return 'RUN_REMAINING_APPROVED'
    return 'REGRESSION_OR_CHANGE'


def start(workspace, read=collect, confirm=yes):
    # Use a project-local store rather than skill installation data.
    root=Path(workspace).expanduser().resolve(); private=root/'.testhero'
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    if private.is_symlink() or private.stat().st_mode & 0o077:raise ValueError('Project .testhero must be a private directory (chmod 700)')
    configured=os.getenv('TESTHERO_DB')
    candidates=[private/'workbench.sqlite3',root/'.testhero-private'/'workbench.sqlite3',m.HERE/'data'/'workbench.sqlite3']
    existing=[x for x in candidates if x.is_file()]
    if not configured and len(existing)>1:raise ValueError('Multiple project databases; set TESTHERO_DB explicitly')
    m.DB=Path(configured).expanduser().absolute() if configured else existing[0] if existing else candidates[0]
    if m.DB.is_symlink():raise ValueError('Database symlinks not allowed')
    existing=m.projects();os.chmod(m.DB,0o600)
    if existing:
        return {'status':'RESUME','projects':m.projects(),'database':str(m.DB)}
    name,p=read();m.safe_project(p)
    print(json.dumps({'name':name,'configuration':p},indent=2))
    if not confirm('Save this configuration? No discovery, approval or execution will occur'):return {'status':'CANCELLED'}
    s=m.create({'name':name});s=m.config(s['id'],{'version':s['version'],'project':p})
    os.chmod(m.DB,0o600)
    return {'status':'CONFIGURED','project_id':s['id'],'database':str(m.DB),'next':'Set local credential references; review scope and explicitly authorize discovery.','readiness':readiness(s)}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    x=sub.add_parser('start');x.add_argument('--workspace',default='.')
    for cmd in ('status','preflight'):
        x=sub.add_parser(cmd);x.add_argument('project');x.add_argument('--check-browser',action='store_true')
    a=p.parse_args()
    if a.cmd=='start':
        if not sys.stdin.isatty():p.error('Run start directly in a human terminal. Codex can instead ask onboarding questions in chat and use codex_cli configure after review.')
        result=start(a.workspace)
    else:
        s=m.get(a.project);ds=m.discovery_list(a.project);rs=m.runs(a.project)
        if ds:ds[0]=m.discovery_detail(a.project,ds[0]['id'])
        result=readiness(s,a.check_browser)
        result.update(stage=next_stage(s,ds,rs),active_cases=sum(x['status']=='active' for x in s['catalog']['cases']),approved_ids=s.get('approved_ids',[]),impact=s['impact'],discovery_issues=len(ds[0].get('issues',[])) if ds else 0,pending_routes=len(ds[0].get('pending',[])) if ds else 0,latest_run=rs[0]['id'] if rs else None)
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    try:main()
    except (ValueError, OSError, EOFError, KeyboardInterrupt) as e:print('Guided setup stopped: '+type(e).__name__,file=sys.stderr);sys.exit(2)
