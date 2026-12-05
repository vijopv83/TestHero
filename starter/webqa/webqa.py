"""Local, human-reviewed web test catalog and deterministic Playwright runner."""
import argparse, datetime as dt, hashlib, json, os, re, sys, uuid, time
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from advanced import variants, triage
from ui_probes import profile, AuditFailure, AuditUnknown
from auth_session import auth_mode, validate_auth, load_session, verify_session, SessionUnavailable
from execution import ACTIONS, ASSERTIONS, validate_variables, initial_variables, resolve, run_element_step
import quality_actions as quality
ROOT=Path(__file__).resolve().parent

def read(name): return json.loads((ROOT/name).read_text())
def write(name,obj):
    p=ROOT/name; p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp'); tmp.write_text(json.dumps(obj,indent=2)+'\n'); tmp.replace(p)
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def digest(project,catalog): return hashlib.sha256(json.dumps([project,catalog],sort_keys=True,separators=(',',':')).encode()).hexdigest()
def origin(url):
    u=urlsplit(url)
    if u.scheme not in ('http','https') or not u.hostname or u.username or u.password: raise ValueError('Invalid HTTP(S) URL')
    if u.scheme=='http' and u.hostname not in ('localhost','127.0.0.1','::1'): raise ValueError('HTTPS required except localhost')
    return f'{u.scheme}://{u.netloc.lower()}'
def index(rows):
    d={x['id']:x for x in rows}
    if len(d)!=len(rows): raise ValueError('Duplicate IDs')
    return d

def validate(p,c):
    if p['environment'].lower() not in ('development','qa','uat','staging','demo'): raise ValueError('Only non-production environments permitted by this runner')
    apps=index(p['applications']); accounts=index(p['accounts']); cases=index(c['cases']); req=index(p['requirements'])
    if not apps: raise ValueError('At least one application required')
    for app in apps.values(): origin(app['url'])
    for ac in accounts.values():
        if ac['application'] not in apps or ac['role'] not in apps[ac['application']]['roles']: raise ValueError('Invalid account mapping')
        validate_auth(ac,apps[ac['application']],origin)
    for case in cases.values():
        if case['status']=='retired':
            if not case.get('retirement_reason'): raise ValueError('Retirement reason required')
            continue
        if case['status']!='active' or not case.get('title') or not case.get('expected') or not case.get('requirements') or not case.get('oracle_source'): raise ValueError(f'{case["id"]}: missing test definition or oracle')
        if any(r not in req or req[r]['revision']!=rev for r,rev in case['requirements'].items()): raise ValueError(f'{case["id"]}: stale requirement mapping')
        if case['automation'] not in ('manual','automated'): raise ValueError('Invalid automation type')
        if case['automation']=='manual': continue
        profile(case)
        if 'intelligence_read_only' in case:
            if case['intelligence_read_only'] is not True:raise ValueError('Generated read-only guard must be true')
            if any(st.get('action') not in {'goto','assert_url','assert_text','assert_value','assert_decimal','assert_count','assert_visible','assert_hidden'} for st in case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[])) or case.get('network_rules'):raise ValueError('Generated read-only cases prohibit mutation and network simulation')
        quality.validate_case(case)
        if any(r["account"] not in accounts for r in case.get("network_rules",[])):raise ValueError("Unknown network rule account")
        if any(not accounts[r["account"]].get("anonymous") for r in case.get("network_rules",[])):raise ValueError("Network simulations require anonymous synthetic accounts")
        allsteps=case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[])
        if any(st['action']=='assert_har_fixture' for st in allsteps) and (case.get('network_rules') or any(not accounts[st['account']].get('anonymous') for st in allsteps)):raise ValueError('HAR recording requires anonymous synthetic live fixtures, not mocked responses')
        for _,variant in variants(case): validate_variables(variant)
        validate_variables(case)
        if not any(s['action'] in ASSERTIONS for s in case['steps']): raise ValueError(f'{case["id"]}: no assertion')
        for s in case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[]):
            if s['account'] not in accounts or s['action'] not in ACTIONS: raise ValueError('Invalid step/account')
            if s['action'].startswith('assert_') and s['action'] not in {'assert_url','assert_ui_audit','assert_ui_visual'}|quality.NO_SELECTOR and (not s.get('selector','').strip() or s['selector'].strip().lower() in ('body','html','*',':root','html body')): raise ValueError('Assertion must target a specific business element')
            if s['action'] not in {'goto','login','assert_url','assert_ui_audit','assert_ui_visual'}|quality.NO_SELECTOR and (not isinstance(s.get('selector'),str) or not s['selector'].strip()): raise ValueError('Step needs a selector')
            if s['action'] in ('fill','select') and not isinstance(s.get('value'),str): raise ValueError('Input step needs a string value')
            if s['action'] in ('assert_text','assert_value') and not isinstance(s.get('expected'),str): raise ValueError('Text/value assertion needs a string expectation')
            if s['action']=='assert_count' and (type(s.get('expected')) is not int or s['expected']<0): raise ValueError('Count assertion needs a non-negative integer')
            if s['action']=='login' and (auth_mode(accounts[s['account']])=='anonymous' or (auth_mode(accounts[s['account']])=='form' and 'login' not in accounts[s['account']])): raise ValueError('Login mapping missing')
            if s['action']=='goto' or s['action']=='assert_url':
                app=apps[accounts[s['account']]['application']]; u=urljoin(app['url'],re.sub(r'\$\{[A-Za-z][A-Za-z0-9_]*\}', 'test-value', s['path']))
                if origin(u)!=origin(app['url']): raise ValueError('Cross-origin step requires separate account mapping')
    return apps,accounts,cases

def main():
    cli=argparse.ArgumentParser(description=__doc__); sub=cli.add_subparsers(dest='cmd',required=True)
    sub.add_parser('list'); sub.add_parser('validate'); a=sub.add_parser('add'); a.add_argument('file'); a=sub.add_parser('edit'); a.add_argument('id'); a.add_argument('file'); a=sub.add_parser('retire'); a.add_argument('id'); a.add_argument('--reason',required=True); a=sub.add_parser('approve'); a.add_argument('--reviewer',required=True); a.add_argument('--confirm',action='store_true'); a=sub.add_parser('run'); a.add_argument('--id'); a.add_argument('--build',required=True); a.add_argument('--chromium'); a.add_argument('--evidence-dir'); a.add_argument('--synthetic-confirm',action='store_true'); a.add_argument('--read-only',action='store_true'); args=cli.parse_args()
    p,c=read('project.json'),read('catalog.json'); cases=index(c['cases'])
    if args.cmd=='list':
        for x in cases.values(): print(x['id'],x['status'],x['automation'],x['title'])
        return 0
    if args.cmd in ('add','edit','retire'):
        if args.cmd=='retire':
            old=cases[args.id]; old.update(status='retired',retirement_reason=args.reason,revision=old['revision']+1)
        else:
            item=json.loads(Path(args.file).read_text()); id=item['id']
            if args.cmd=='add':
                if id in cases: raise ValueError('ID already exists (including retired cases)')
                item['revision']=1; c['cases'].append(item)
            else:
                if id!=args.id or cases[id]['status']=='retired': raise ValueError('Cannot rename or revive retired case')
                item['revision']=cases[id]['revision']+1; c['cases'][c['cases'].index(cases[id])]=item
        write('review-history/'+uuid.uuid4().hex+'.json',{'time':now(),'previous':read('catalog.json'),'change':args.cmd})
        write('catalog.json',c); print('Draft saved; approval is required again.'); return 0
    apps,accounts,cases=validate(p,c)
    if args.cmd=='validate': print('Catalog and project configuration valid'); return 0
    h=digest(p,c)
    if args.cmd=='approve':
        if not args.confirm or not args.reviewer.strip(): raise ValueError('Human review confirmation and reviewer required')
        active=[x['id'] for x in cases.values() if x['status']=='active']
        if not active: raise ValueError('No active tests')
        record={'reviewer':args.reviewer,'time':now(),'digest':h,'approved_ids':active}
        write('approval-history/'+uuid.uuid4().hex+'.json',record); write('approval.json',record); print('Approved snapshot:',h); return 0
    if args.cmd=='run':
        if not (ROOT/'approval.json').exists(): raise ValueError('No approved test snapshot; human review required')
        approval=read('approval.json')
        if approval['digest']!=h or approval['approved_ids']!=[x['id'] for x in cases.values() if x['status']=='active']: raise ValueError('Configuration or catalog changed; review and approve again')
        if args.id and args.id not in approval['approved_ids']: raise ValueError('Case not approved')
        selected=[cases[x] for x in approval['approved_ids'] if not args.id or x==args.id]
        if args.evidence_dir and not args.synthetic_confirm:raise ValueError('Confirm private synthetic data before evidence capture')
        if any(st.get('probe')=='workflow_endurance' for c in selected for st in c.get('setup_steps',[])+c.get('steps',[])+c.get('cleanup_steps',[])) and not args.synthetic_confirm:raise ValueError('Confirm isolated synthetic fixture for repeated UI interactions')
        if args.read_only and (not args.synthetic_confirm or any(not quality.parallel_eligible(c,accounts) for c in selected)):raise ValueError('Read-only parallel workers require approved isolated anonymous cases')
        if any(quality.validate_case(c) for c in selected if c['automation']=='automated') and not args.synthetic_confirm:raise ValueError('Confirm isolated synthetic fixtures for advanced actions')
        return run(p,apps,accounts,selected,args,approval)

def run_case(case, step, variables):
    """Execute setup, main steps, always-attempt cleanup. Keep phase outcomes distinct."""
    result={'id':case['id'],'revision':case['revision'],'status':'NOT RUN','steps_completed':0,'step_results':[],'cleanup_status':'NOT REQUIRED'}
    if case['automation']=='manual': return result
    for phase,steps in [('setup',case.get('setup_steps',[])),('test',case['steps']),('cleanup',case.get('cleanup_steps',[]))]:
        if phase=='test' and result['status']=='BLOCKED': continue
        if phase=='cleanup' and steps: result['cleanup_status']='PASS'
        for n,s in enumerate(steps,1):
            started=time.monotonic(); status='PASS'; reason=None
            metrics=None
            try: metrics=step(s,variables)
            except AuditFailure as exc: status='FAIL'; reason='UI audit assertion mismatch'; metrics=exc.metrics
            except AuditUnknown as exc: status='BLOCKED'; reason='UI audit evidence insufficient'; metrics=exc.metrics
            except MissingCredentials: status='BLOCKED'; reason='Missing credentials'
            except SessionUnavailable: status='BLOCKED'; reason='Session missing, expired or identity check failed'
            except AssertionError: status='FAIL'; reason='Assertion mismatch; investigate app, data or harness'
            except Exception as exc: status='BLOCKED'; reason='Browser policy blocked navigation' if 'ERR_BLOCKED_BY_ADMINISTRATOR' in str(exc) else 'Action/setup failure: '+type(exc).__name__
            record={'phase':phase,'step':n,'account':s['account'],'action':s['action'],'status':status,'elapsed_ms':round((time.monotonic()-started)*1000)}
            if reason: record['reason']=reason
            if s['action'] in ({'assert_ui_audit','assert_ui_visual'}|quality.ACTIONS) and isinstance(metrics,dict): record['audit_metrics']=metrics
            # Do not persist captured values, actual strings, selectors or browser errors.
            result['step_results'].append(record)
            if phase=='test' and status=='PASS': result['steps_completed']=n
            if status!='PASS':
                if phase=='cleanup':
                    if result['cleanup_status']!='BLOCKED': result['cleanup_status']=status
                    if result['status']=='PASS': result.update(status='BLOCKED',reason='Test passed but cleanup failed')
                    continue  # attempt remaining explicitly approved cleanup actions
                result.update(status='BLOCKED' if phase=='setup' else status,reason=reason,failed_step=n,failed_phase=phase)
                break
        else:
            if phase=='test': result['status']='PASS'
    return result

def run(p,apps,accounts,selected,args,approval):
    from playwright.sync_api import sync_playwright, expect
    results=[]; allowed={origin(a['url']) for a in apps.values()}; allowed.update(origin(u) for u in p.get('allowed_origins',[])); run_id=uuid.uuid4().hex
    started=now()
    def checkpoint():write('runs/'+run_id+'.json',{'run_id':run_id,'time':started,'build':args.build,'environment':p['environment'],'approval':approval,'results':results,'status':'running'})
    checkpoint()
    if getattr(args,'evidence_dir',None): Path(args.evidence_dir).mkdir(parents=True,exist_ok=True,mode=0o700)
    with sync_playwright() as pw:
        browsers={} 
        try:
            for dataset,case in [(dataset,variant) for original in selected for dataset,variant in variants(original)]:
                prof=profile(case); engine=prof.get('browser','chromium')
                if engine not in browsers:
                    try:browsers[engine]=getattr(pw,engine).launch(headless=True,**({'executable_path':args.chromium} if args.chromium and engine=='chromium' else {}))
                    except Exception:
                        results.append({'id':case['id'],'revision':case['revision'],'dataset':dataset,'status':'BLOCKED','reason':'Browser installation or launch unavailable','ui_profile':prof});checkpoint();continue
                browser=browsers[engine]
                contexts={}; pages={}; primary={}; monitors={}; tracing=set(); evidence=[]
                evidence_dir=getattr(args,'evidence_dir',None)
                prefix=uuid.uuid4().hex; evidence_labels={}
                audit_read_only=case.get('intelligence_read_only') is True or getattr(args,'read_only',False) or (bool(case.get('audit')) and all(st['action'] in ('login','goto','assert_ui_audit','assert_ui_visual','assert_url') for st in case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[])))
                login_accounts=set()
                def step(s,variables):
                    aid=s['account']; ac=accounts[aid]; app=apps[ac['application']]
                    if aid not in pages:
                        ctx=browser.new_context(accept_downloads=any(st['action']=='assert_download' for st in case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[])),service_workers='block',**quality.context_options(prof),**load_session(ac,app,origin)); contexts[aid]=ctx
                        if prof.get('permissions'):ctx.grant_permissions(prof['permissions'],origin=origin(app['url']))
                        monitor=quality.Monitor(case,aid,origin(app['url']),origin);monitors[aid]=monitor
                        ctx.on('response',monitor.response);ctx.on('request',monitor.request);ctx.on('requestfailed',monitor.failure)
                        def route(r):
                            try: ok=origin(r.request.url) in ({origin(app['url'])} if case.get('intelligence_read_only') is True else allowed) and (not audit_read_only or r.request.method in ('GET','HEAD','OPTIONS') or aid in login_accounts)
                            except ValueError: ok=False
                            if not ok:r.abort()
                            elif not monitor.route(r):r.continue_()
                        ctx.route('**/*',route)
                        if hasattr(ctx,'route_web_socket'): ctx.route_web_socket('**/*',lambda ws: ws.close())
                        pages[aid]=ctx.new_page(); primary[aid]=pages[aid]; monitor.network_session=quality.apply_network(pages[aid],prof)
                        if any(st['action']=='assert_cpu_budget' and st['account']==aid for st in case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[])):monitor.attach_performance(pages[aid])
                        pages[aid].on('console',monitor.console);pages[aid].on('pageerror',monitor.error);pages[aid].set_default_timeout(5000); pages[aid].set_default_navigation_timeout(8000)
                        if auth_mode(ac)=='session':
                            try: verify_session(pages[aid],ac,app,origin,expect)
                            except Exception:
                                ctx.close(); del contexts[aid]; del pages[aid]; raise
                    page=pages[aid]; action=s['action']
                    if action in ('goto','assert_url'):
                        target=urljoin(app['url'],resolve(s['path'],variables))
                        if origin(target)!=origin(app['url']): raise ValueError('Resolved path outside account origin')
                        if action=='goto':
                            response=page.goto(target,wait_until='domcontentloaded')
                            if origin(page.url)!=origin(app['url']):raise ValueError('Unexpected navigation origin')
                            if response and response.status>=400: raise ValueError('Unexpected HTTP error')
                        else: expect(page).to_have_url(target,timeout=5000)
                    elif action=='login':
                        if auth_mode(ac)=='session':
                            verify_session(page,ac,app,origin,expect); return
                        user=os.environ.get(ac['username_env']); password=os.environ.get(ac['password_env'])
                        if not user or not password: raise MissingCredentials()
                        login=ac['login']; target=urljoin(app['url'],login['path'])
                        if origin(target)!=origin(app['url']): raise ValueError('Login outside account origin')
                        page.goto(target,wait_until='domcontentloaded')
                        if origin(page.url)!=origin(app['url']): raise ValueError('Unexpected login redirect; custom SSO adapter required')
                        login_accounts.add(aid)
                        try:
                            page.locator(login['username_selector']).fill(user); page.locator(login['password_selector']).fill(password); page.locator(login['submit_selector']).click(); expect(page.locator(login['success_selector'])).to_be_visible(timeout=5000)
                        finally:login_accounts.discard(aid)
                        if origin(page.url)!=origin(app['url']): raise ValueError('Unexpected post-login origin')
                    elif action=='api_assert':
                        if audit_read_only and s.get('method','GET') not in quality.READ:raise ValueError('Read-only run prohibits mutating API')
                        return quality.run(page,contexts[aid],s,variables,monitors[aid],app,origin,pages,aid,primary)
                    else:
                        if origin(page.url)!=origin(app['url']): raise ValueError('Unexpected page origin')
                        if evidence_dir and aid not in tracing:
                            contexts[aid].tracing.start(screenshots=True,snapshots=True,sources=False); tracing.add(aid)
                        try:
                            if action=='assert_ui_visual':
                                from ui_visual import compare_page
                                if not case.get('visual_synthetic_confirm'):raise ValueError('Visual case requires synthetic/sanitized capture approval')
                                def visual_evidence(actual,diff):
                                    images=[('Actual visual capture',actual),('Visual difference',diff)]
                                    try:
                                        from ui_visual import sha
                                        base=Path(os.environ['TESTHERO_VISUAL_DIR'])/(s['baseline_id']+'.png');raw=base.read_bytes()
                                        if sha(raw)==s['baseline_sha256']:images.insert(0,('Approved baseline',raw))
                                    except (OSError,KeyError):pass
                                    for kind,raw in images:
                                        name=prefix+'-'+uuid.uuid4().hex+'.png'
                                        fd=os.open(Path(evidence_dir)/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                                        with os.fdopen(fd,'wb') as f:f.write(raw)
                                        evidence.append(name);evidence_labels[name]=kind
                                return compare_page(page,s,visual_evidence if evidence_dir else None)
                            if action in quality.ACTIONS:
                                if action=='open_popup' and prof.get('network'):raise ValueError('Popup with emulated network not supported')
                                return quality.run(page,contexts[aid],s,variables,monitors[aid],app,origin,pages,aid,primary)
                            return run_element_step(page,s,variables,expect)
                        except Exception:
                            if evidence_dir:
                                try:
                                    from ui_privacy_capture import capture
                                    raw,masked=capture(page);name=prefix+'-'+uuid.uuid4().hex+'.png';fd=os.open(Path(evidence_dir)/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                                    with os.fdopen(fd,'wb') as f:f.write(raw)
                                    evidence.append(name);evidence_labels[name]='Private diagnostic screenshot; heuristic masks: '+str(masked)
                                except Exception: pass
                            raise
                try:
                    result=run_case(case,step,initial_variables(case)); result['dataset']=dataset;
                    if prof: result['ui_profile']=prof
                    result['triage']=triage(result); results.append(result)
                finally:
                    for aid,ctx in contexts.items():
                        if aid in tracing:
                            try:
                                name=prefix+'-'+uuid.uuid4().hex+'.zip'; ctx.tracing.stop(path=str(Path(evidence_dir)/name)); evidence.append(name)
                            except Exception: pass
                        ctx.close()
                if evidence_dir: result['evidence']=evidence;result['evidence_labels']=evidence_labels
                checkpoint()
        finally:
            for browser in browsers.values(): browser.close()
    data={'run_id':run_id,'time':started,'completed':now(),'build':args.build,'environment':p['environment'],'approval':approval,'results':results,'selected':[x['id'] for x in selected],'status':'completed'}
    write('runs/'+run_id+'.json',data)
    try:
        from run_report import write_report
        path=write_report(ROOT/'runs'/run_id/'report.html',data,selected,project=p)
        print('Private HTML report:',path)
    except Exception as e: print('HTML report failed:',type(e).__name__,file=sys.stderr);return 2
    print(json.dumps(results,indent=2)); print('Run manifest:',run_id); return int(any(x['status']!='PASS' for x in results))
class MissingCredentials(Exception): pass
if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,KeyError,OSError) as e: print('Cannot proceed:',type(e).__name__,str(e) if isinstance(e,ValueError) else 'Missing or invalid local configuration',file=sys.stderr); sys.exit(2)
