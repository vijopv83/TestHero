"""TestHero internal service layer. No UI or model dependencies."""
import os, sys, json, sqlite3, secrets, uuid, threading, subprocess, tempfile, shutil, copy
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

HERE=Path(__file__).resolve().parent
RUNNER=HERE.parent/'starter'/'webqa'/'webqa.py'
sys.path.insert(0,str(RUNNER.parent))
from webqa import validate, digest, origin
from auth_session import validate_auth
from discovery import discover, compare, stable_id, validate_guided
from advanced import hypotheses, locator_proposals, triage, oracle, variants
from business_analysis import normalize
from codex_flow import packet, compile_drafts
def default_db():
    if os.environ.get('TESTHERO_DB'): return Path(os.environ['TESTHERO_DB']).expanduser().absolute()
    candidates=[Path.cwd()/'.testhero'/'workbench.sqlite3',Path.cwd()/'.testhero-private'/'workbench.sqlite3',HERE/'data'/'workbench.sqlite3']
    existing=[p for p in candidates if p.is_file()]
    if len(existing)>1: raise RuntimeError('Multiple project databases found; set TESTHERO_DB explicitly')
    return existing[0] if existing else candidates[0]
DB=default_db()

class CoreError(Exception):
    """Framework-neutral service error; HTTP adapter maps status codes."""
    def __init__(self,status_code,detail):
        super().__init__(detail); self.status_code=status_code; self.detail=detail

HTTPException=CoreError  # preserve service error semantics for existing callers

def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return uuid.uuid4().hex
def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True)
@contextmanager
def db():
    DB.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if DB.is_symlink(): raise CoreError(422,"Database symlinks not allowed")
    if not DB.exists():
        try:
            fd=os.open(DB,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        except FileExistsError: pass
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
    try:
        c.executescript('CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT NOT NULL,state TEXT NOT NULL); CREATE TABLE IF NOT EXISTS history(id TEXT PRIMARY KEY,project TEXT,time TEXT,event TEXT,state TEXT); CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,project TEXT,time TEXT,status TEXT,data TEXT); CREATE TABLE IF NOT EXISTS discoveries(id TEXT PRIMARY KEY,project TEXT,time TEXT,status TEXT,data TEXT);')
        yield c; c.commit()
    except: c.rollback(); raise
    finally: c.close()
def load(c,pid):
    row=c.execute('SELECT * FROM projects WHERE id=?',(pid,)).fetchone()
    if not row: raise HTTPException(404,'Project not found')
    s=json.loads(row['state'])
    if 'case_approvals' not in s and approved(s):
        a=s['approval']; s['case_approvals']={x['id']:{'reviewer':a['reviewer'],'time':a['time'],'digest':case_digest(s['project'],x)} for x in s['catalog']['cases'] if x['id'] in a['approved_ids']}
    return s
def event(c,pid,kind,s): c.execute('INSERT INTO history VALUES(?,?,?,?,?)',(uid(),pid,now(),kind,dump(s)))
def save(c,pid,s,kind):
    s['version']+=1
    c.execute('UPDATE projects SET state=? WHERE id=?',(dump(s),pid)); event(c,pid,kind,s)
def require_version(s,b):
    if s['version']!=b.get('version'): raise HTTPException(409,'Project changed; reload before saving')
def impact(s):
    req={r['id']:r['revision'] for r in s['project']['requirements']}
    active=[x for x in s['catalog']['cases'] if x.get('status')=='active']
    return {'stale':[x['id'] for x in active if any(req.get(k)!=v for k,v in x.get('requirements',{}).items())], 'uncovered':[k for k,v in req.items() if not any(x.get('requirements',{}).get(k)==v for x in active)]}
def approved(s):
    a=s.get('approval'); return bool(a and a['digest']==digest(s['project'],s['catalog']))
def case_digest(p,x):
    relevant={**p,'requirements':[r for r in p['requirements'] if r['id'] in x.get('requirements',{})]}
    return digest(relevant,{'cases':[x]})
def workflow_current(s,x):
    meta=x.get('audit',{})
    if meta.get('method')!='workflow':return True
    src=next((v for v in s['catalog']['cases'] if v['id']==meta.get('source_case') and v['status']=='active' and not v.get('audit')),None)
    return bool(src and src['revision']==x.get('source_case_revision') and x.get('source_case_digest')==case_digest(s['project'],src))
def valid_approvals(s):
    from quality_cli import matrix_current
    ids=list(s['approval']['approved_ids']) if approved(s) else [x['id'] for x in s['catalog']['cases'] if x['status']=='active' and s.get('case_approvals',{}).get(x['id'],{}).get('digest')==case_digest(s['project'],x)]
    return [x['id'] for x in s['catalog']['cases'] if x['id'] in ids and workflow_current(s,x) and matrix_current(s,x) and (x.get('audit',{}).get('method')!='workflow' or x['audit']['source_case'] in ids)]
def safe_project(p):
    if not isinstance(p,dict): raise ValueError('Project must be a JSON object')
    for k in ['applications','accounts','requirements']:
        if not isinstance(p.get(k),list): raise ValueError('Missing list: '+k)
    if p.get('environment','').lower() not in ['development','qa','uat','staging','demo']: raise ValueError('Non-production environments only')
    for group in ('applications','accounts','requirements'):
        ids=[r['id'] for r in p[group]]
        if len(ids)!=len(set(ids)) or any(not isinstance(i,str) or not i.strip() for i in ids): raise ValueError('Invalid or duplicate IDs in '+group)
    for a in p['applications']: origin(a['url']); assert isinstance(a['roles'],list)
    for a in p['accounts']:
        if any(k in a for k in ('username','password','token','secret')): raise ValueError('Use environment-variable names, not credentials')
        matching=[x for x in p['applications'] if x['id']==a['application'] and a['role'] in x['roles']]
        if not matching: raise ValueError('Invalid account mapping')
        validate_auth(a,matching[0],origin)
    for r in p['requirements']:
        if type(r['revision']) is not int or r['revision']<1 or not r.get('title'): raise ValueError('Requirement needs positive revision and title')
    for u in p.get('allowed_origins',[]): origin(u)
    validate_guided(p)
    if any(type(p.get(k,False)) is not bool for k in ('auto_interactive','auto_expand','auto_frames','ui_inventory')): raise ValueError('Discovery flags must be boolean')
def safe_case(x):
    if not isinstance(x,dict) or not all(isinstance(x.get(k),str) and x[k].strip() for k in ['id','title','expected','oracle_source']): raise ValueError('ID, title, expected result and oracle source required')
    if not isinstance(x.get('requirements'),dict) or not x['requirements']: raise ValueError('Link at least one requirement revision')
    if x.get('automation') not in ('manual','automated'): raise ValueError('Choose manual or automated')
    if not isinstance(x.get('steps'),list): raise ValueError('Steps must be an array')
    if x['automation']=='automated' and not x['steps']: raise ValueError('Automated steps required')
    if x.get('priority','Medium') not in ['Critical','High','Medium','Low']: raise ValueError('Invalid priority')
    # Never place credentials in the case; login uses account references only.
    for k in ('setup_steps','cleanup_steps'):
        if not isinstance(x.get(k,[]),list): raise ValueError(k+' must be an array')
    for st in x.get('setup_steps',[])+x['steps']+x.get('cleanup_steps',[]):
        if not isinstance(st,dict) or any(k in st for k in ('password','username','secret','token')): raise ValueError('Use login action and account reference for credentials')

def checked(fn,*args):
    try: return fn(*args)
    except (ValueError,KeyError,TypeError,AttributeError,AssertionError) as e: raise HTTPException(422,str(e) or 'Invalid configuration')

def projects():
    with db() as c: return [dict(r) for r in c.execute('SELECT id,name FROM projects ORDER BY name')]


def create(b:dict):
    name=str(b.get('name','')).strip()
    if not name: raise HTTPException(422,'Project name required')
    pid=uid(); sample=bool(b.get('demo'))
    p=json.loads((RUNNER.parent/'project.json').read_text()) if sample else {'environment':'qa','applications':[],'accounts':[],'requirements':[]}
    cat=json.loads((RUNNER.parent/'catalog.json').read_text()) if sample else {'cases':[]}
    s={'id':pid,'name':name,'version':1,'project':p,'catalog':cat,'approval':None}
    with db() as c: c.execute('INSERT INTO projects VALUES(?,?,?)',(pid,name,dump(s))); event(c,pid,'created',s)
    return s


def get(pid:str):
    with db() as c:
        s=load(c,pid); errors=[]
        if s.get('managed_environment'):
            from environments import check as check_environment
            try: check_environment(c,s)
            except CoreError as exc: errors.append(str(exc.detail))
    return {**s,'approved':approved(s) and not errors,'approved_ids':valid_approvals(s) if not errors else [],'impact':impact(s),**({'environment_issues':errors} if s.get('managed_environment') else {})}


def config(pid:str,b:dict):
    p=b.get('project'); checked(safe_project,p)
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b)
        from observation import no_active as no_observer
        no_observer(c)
        old={r['id']:r for r in s['project']['requirements']}
        for r in p['requirements']:
            prior=old.get(r['id'])
            if prior and (r['revision']<prior['revision'] or (r!=prior and r['revision']<=prior['revision'])): raise HTTPException(422,'Increment revision for changed requirement '+r['id'])
        s['project']=p; save(c,pid,s,'configuration changed')
    return {**s,'impact':impact(s)}


def cases(pid:str,b:dict):
    items=b.get('cases',[])
    if not isinstance(items,list) or not items: raise HTTPException(422,'Provide one or more cases')
    for x in items: checked(safe_case,x)
    if len({x['id'] for x in items})!=len(items): raise HTTPException(422,'Duplicate case IDs in import')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b); current={x['id']:x for x in s['catalog']['cases']}
        for x in items:
            checked(safe_case,x); x=copy.deepcopy(x); old=current.get(x['id'])
            if old and old['status']=='retired': raise HTTPException(422,'Retired IDs cannot be reused')
            x['status']='active'; x['revision']=old['revision']+1 if old else 1
            if old: s['catalog']['cases'][s['catalog']['cases'].index(old)]=x
            else: s['catalog']['cases'].append(x)
            current[x['id']]=x
        save(c,pid,s,'draft cases added/edited')
    return s


def retire(pid:str,b:dict):
    reason=str(b.get('reason','')).strip()
    if not reason: raise HTTPException(422,'Retirement reason required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b)
        x=next((x for x in s['catalog']['cases'] if x['id']==b.get('id') and x['status']=='active'),None)
        if not x: raise HTTPException(404,'Active case not found')
        x.update(status='retired',retirement_reason=reason,revision=x['revision']+1); save(c,pid,s,'case retired')
    return s


def validate_visual_cases(s,selected):
    for case in selected:
        if not workflow_current(s,case):raise CoreError(422,'Source workflow changed; review and revise derived audit case')
        for st in case.get('setup_steps',[])+case.get('steps',[])+case.get('cleanup_steps',[]):
            if st.get('action')!='assert_ui_visual':continue
            r=s.get('ui_baselines',{}).get(st.get('baseline_id'))
            if not r or r.get('status')!='approved' or r.get('sha256')!=st.get('baseline_sha256') or case.get('visual_synthetic_confirm') is not True:raise CoreError(422,'Visual assertion requires approved private baseline and synthetic/sanitized capture confirmation')
            meta=r['metadata']
            if s.get('managed_environment') and r.get('environment_profile_digest')!=s['managed_environment']['profile_digest']:raise CoreError(422,'Visual baseline belongs to a different environment profile revision; import and review new baseline')
            if any(st.get(k)!=meta.get(k) for k in ('masks','mask_justification','mask_noncritical_confirm')):raise CoreError(422,'Visual mask must match approved baseline policy')
            ac=next((a for a in s['project']['accounts'] if a['id']==st.get('account')),None)
            if not ac or ac['application']!=meta['application'] or ac['role']!=meta['role'] or case.get('ui_profile')!=meta['profile'] or s['project']['environment']!=meta['environment'] or st.get('capture_kind')!=meta['capture_kind'] or case.get('audit',{}).get('screen_id')!=meta['screen_id']:raise CoreError(422,'Visual baseline scope mismatch')

def approve(pid:str,b:dict):
    reviewer=str(b.get('reviewer','')).strip()
    if not reviewer or b.get('confirm') is not True: raise HTTPException(422,'Reviewer and explicit confirmation required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b); checked(validate,s['project'],s['catalog'])
        from environments import check as check_environment
        check_environment(c,s)
        ids=[x['id'] for x in s['catalog']['cases'] if x['status']=='active']
        if not ids: raise HTTPException(422,'No active tests')
        from quality_cli import matrix_current
        if any(not matrix_current(s,x) for x in s['catalog']['cases'] if x['id'] in ids):raise HTTPException(409,'Refresh stale matrix draft from its source case')
        validate_visual_cases(s,[x for x in s['catalog']['cases'] if x['id'] in ids])
        if impact(s)['uncovered']: raise HTTPException(422,'Requirements without current coverage: '+', '.join(impact(s)['uncovered']))
        s['approval']={'reviewer':reviewer,'time':now(),'digest':digest(s['project'],s['catalog']),'approved_ids':ids}; s['case_approvals']={x['id']:{'reviewer':reviewer,'time':now(),'digest':case_digest(s['project'],x)} for x in s['catalog']['cases'] if x['id'] in ids}; save(c,pid,s,'snapshot approved')
    return s


def history(pid:str):
    with db() as c:
        load(c,pid); return [dict(r) for r in c.execute('SELECT id,time,event FROM history WHERE project=? ORDER BY time DESC',(pid,))]


def historical(pid:str,hid:str):
    with db() as c:
        r=c.execute('SELECT state FROM history WHERE project=? AND id=?',(pid,hid)).fetchone()
        if not r: raise HTTPException(404,'Snapshot not found')
        return json.loads(r['state'])


def execute(pid,rid,s,ids,build):
    from concurrent.futures import ThreadPoolExecutor,as_completed
    selected=[x for x in s['catalog']['cases'] if x['id'] in ids]; results=[]
    workers=s.get('parallel_workers',1)
    def checkpoint():
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute("SELECT data FROM runs WHERE id=? AND status='running'",(rid,)).fetchone()
            if row:
                data=json.loads(row['data']);data['results']=[{**x,'triage':triage(x)} for x in results];c.execute('UPDATE runs SET data=? WHERE id=?',(dump(data),rid))
    def stop_requested():
        with db() as c:
            row=c.execute('SELECT status,data FROM runs WHERE id=? AND project=?',(rid,pid)).fetchone()
            return not row or row['status']!='running' or bool(json.loads(row['data']).get('cancel_request'))
    def one(x):
        if stop_requested():return [{'id':x['id'],'revision':x['revision'],'dataset':d,'status':'BLOCKED','reason':'Operator cancellation before case started; not executed'} for d,_ in variants(x)]
        if x['automation']=='manual':return [{'id':x['id'],'revision':x['revision'],'status':'NOT RUN','reason':'Manual case'}]
        def blocked(reason,exit_code=None):return [{'id':x['id'],'revision':x['revision'],'dataset':d,'status':'BLOCKED','reason':reason,'exit_code':exit_code} for d,_ in variants(x)]
        try:
            with tempfile.TemporaryDirectory(prefix='testhero-') as t:
                root=Path(t)
                for name in ('webqa.py','execution.py','advanced.py','auth_session.py','oracles.py','components.py','ui_probes.py','ui_visual.py','run_report.py','ui_privacy_capture.py','quality_actions.py'):shutil.copy(RUNNER.parent/name,root/name)
                # The exact reviewed execution snapshot is copied into each isolated worker directory.
                for name,data in [('project.json',s['project']),('catalog.json',s['catalog']),('approval.json',s['approval'])]: (root/name).write_text(dump(data))
                cmd=[sys.executable,str(root/'webqa.py'),'run','--id',x['id'],'--build',build]
                if os.environ.get('TESTHERO_CHROMIUM'):cmd+=['--chromium',os.environ['TESTHERO_CHROMIUM']]
                if s.get('synthetic_confirm'):cmd+=['--synthetic-confirm']
                if workers>1:cmd+=['--read-only']
                if s.get('capture_evidence'):
                    evidence_dir=DB.parent/'evidence'/rid; evidence_dir.mkdir(parents=True,exist_ok=True,mode=0o700);cmd+=['--evidence-dir',str(evidence_dir.resolve())]
                timed_out=False;exit_code=None
                try:
                    env={**os.environ,'TESTHERO_VISUAL_DIR':str((DB.parent/'ui-baselines'/pid).resolve())} if any(st.get('action')=='assert_ui_visual' for st in x.get('steps',[])) else None
                    kwargs={'env':env} if env is not None else {}
                    proc=subprocess.run(cmd,cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=120,**kwargs);exit_code=proc.returncode
                except subprocess.TimeoutExpired:timed_out=True
                manifests=list((root/'runs').glob('*.json'))
                if len(manifests)!=1:return blocked('Execution exceeded 120 seconds' if timed_out else 'Runner failed before producing a manifest; check local browser installation and environment',exit_code)
                manifest=json.loads(manifests[0].read_text());rows=manifest['results'];expected={d for d,_ in variants(x)}
                observed=set();out=[]
                for row in rows:
                    d=row.get('dataset')
                    if row.get('id')!=x['id'] or row.get('revision')!=x['revision'] or d not in expected or d in observed:return blocked('Invalid or duplicate runner result')
                    observed.add(d);out.append(row)
                for d in expected-observed:out.append({'id':x['id'],'revision':x['revision'],'dataset':d,'status':'BLOCKED','reason':'Runner interrupted or missing dataset; verify cleanup'})
                if (timed_out or manifest.get('status','completed')!='completed') and observed==expected:
                    # Keep all observed steps; a worker that did not finalize is not a complete pass.
                    for row in out:
                        if row['status']=='PASS':row.update(status='BLOCKED',reason='Runner finalization interrupted; verify browser cleanup')
                return out
        except Exception:return blocked('Execution setup failed')
    if workers>1:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            jobs={pool.submit(one,x):x for x in selected}
            for f in as_completed(jobs):results.extend(f.result());checkpoint()
    else:
        for x in selected:results.extend(one(x));checkpoint()
    order={x['id']:i for i,x in enumerate(selected)};results.sort(key=lambda x:(order[x['id']],x.get('dataset') or ''))
    with db() as c:
        c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT status,data FROM runs WHERE id=?',(rid,)).fetchone()
        # An operator recovery must never be overwritten by a late worker.
        if not row or row['status']!='running':return
        data=json.loads(row['data']);from run_report import instance_rows
        data.update(results=[{**x,'triage':triage(x)} for x in instance_rows({**data,'results':results},selected)],completed=now())
        status='interrupted' if data.get('cancel_request') else 'completed'
        attach_run_report(pid,rid,data,status,c)
        c.execute('UPDATE runs SET status=?,data=? WHERE id=? AND status=?',(status,dump(data),rid,'running'))


def attach_run_report(pid,rid,data,status,c):
    """Report generation never changes execution verdict; a failure remains visible."""
    from run_report import write_report
    try:
        snap=data.get('snapshot',{});cases=[x for x in snap.get('catalog',{}).get('cases',[]) if x['id'] in data.get('selected',[])];p=snap.get('project',{});previous=None
        for old in c.execute("SELECT data FROM runs WHERE project=? AND id<>? AND status='completed' ORDER BY time DESC",(pid,rid)):
            d=json.loads(old['data']);osnap=d.get('snapshot',{});oc={x['id']:x for x in osnap.get('catalog',{}).get('cases',[])}
            if set(d.get('selected',[]))==set(data.get('selected',[])) and cases and all(x['id'] in oc and case_digest(p,x)==case_digest(osnap['project'],oc[x['id']]) for x in cases):previous=d;break
        path=DB.parent/'reports'/rid/'report.html'
        images=bool(data.get('execution_snapshot',{}).get('capture_evidence'))
        write_report(path,{**data,'status':status},cases,project=p,evidence_dir=DB.parent/'evidence'/rid,include_images=images,previous=previous)
        data['html_report']={'status':'READY','relative_path':f'reports/{rid}/report.html','private':True}
    except Exception as e:
        data['html_report']={'status':'ERROR','reason':type(e).__name__,'private':True}

def export_run_report(pid,rid,out=None,public=False):
    from run_report import write_report
    d=run_detail(pid,rid);snap=d.get('snapshot',{});cases=[x for x in snap.get('catalog',{}).get('cases',[]) if x['id'] in d.get('selected',[])]
    if d['status']=='running':raise CoreError(409,'Run still active')
    if out is None:out=DB.parent/'reports'/rid/('summary.html' if public else 'report.html')
    out=Path(out)
    if out.exists():raise CoreError(409,'Choose new report export destination')
    write_report(out,d,cases,project=snap.get('project',{}),public=public)
    return {'output':str(out),'private':not public}

def run_report_file(pid,rid):
    d=run_detail(pid,rid)
    if d['status']=='running':raise CoreError(409,'Run still active')
    path=DB.parent/'reports'/rid/'report.html'
    if not path.is_file():export_run_report(pid,rid,path)
    return path

def run(pid:str,b:dict):
    return start_run(pid,b)


def start_run(pid,b,synchronous=False):
    build=str(b.get('build','')).strip()
    if not build or b.get('confirm') is not True: raise HTTPException(422,'Build and execution confirmation required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b)
        from environments import check as check_environment
        check_environment(c,s,session_check=True)
        from observation import no_active as no_observer
        no_observer(c)
        eligible=valid_approvals(s)
        if not eligible: raise HTTPException(409,'Approve current snapshot first')
        if c.execute("SELECT 1 FROM discoveries WHERE status='running'").fetchone() or c.execute("SELECT 1 FROM runs WHERE status='running'").fetchone(): raise HTTPException(409,'Another local run is active')
        ids=b.get('ids',eligible)
        if not isinstance(ids,list) or not ids or not all(isinstance(i,str) for i in ids) or len(set(ids))!=len(ids) or any(i not in eligible for i in ids): raise HTTPException(422,'Invalid selected tests')
        workers=b.get('workers',1)
        if type(workers) is not int or not 1<=workers<=4:raise HTTPException(422,'Workers must be 1–4')
        from quality_actions import parallel_eligible,validate_case
        chosen=[x for x in s['catalog']['cases'] if x['id'] in ids]
        if workers>1 and (b.get('synthetic_confirm') is not True or any(not parallel_eligible(x,{a['id']:a for a in s['project']['accounts']}) for x in chosen)):raise HTTPException(422,'Parallel execution requires reviewed isolated anonymous read-only cases and synthetic confirmation')
        if any(checked(validate_case,x) for x in chosen if x['automation']=='automated') and b.get('synthetic_confirm') is not True:raise HTTPException(422,'Confirm isolated synthetic fixtures for advanced actions')
        release_context=None
        if b.get('release_binding') is not None:
            from qa_manager import validate_run_binding
            release_context=validate_run_binding(c,pid,s,b['release_binding'],ids,build)
        original=copy.deepcopy(s)
        s['parallel_workers']=workers;s['synthetic_confirm']=b.get('synthetic_confirm') is True
        s['catalog']={'cases':[x for x in s['catalog']['cases'] if x['id'] in ids]}
        checked(validate,s['project'],s['catalog'])
        validate_visual_cases(original,s['catalog']['cases'])
        s['approval']={'reviewer':'Previously approved case snapshots','time':now(),'digest':digest(s['project'],s['catalog']),'approved_ids':[x['id'] for x in s['catalog']['cases']]}
        # The original review records are preserved in the run snapshot. Evidence requires separate opt-in.
        if any(st.get('probe')=='workflow_endurance' for x in s['catalog']['cases'] for st in x.get('setup_steps',[])+x['steps']+x.get('cleanup_steps',[])) and b.get('synthetic_confirm') is not True:raise HTTPException(422,'Confirm isolated synthetic fixture for repeated UI interactions')
        if b.get('evidence') is True and b.get('synthetic_confirm') is not True: raise HTTPException(422,'Confirm synthetic data for sensitive local evidence')
        s['capture_evidence']=b.get('evidence') is True
        rid=uid(); data={'id':rid,'time':now(),'build':build,'environment':s['project']['environment'],**({'environment_profile':s['managed_environment']['profile']} if s.get('managed_environment') else {}),'snapshot':original,'execution_snapshot':s,'selected':ids,'results':[],**({'release_context':release_context} if release_context else {})} 
        c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,pid,now(),'running',dump(data)))
    if synchronous: execute(pid,rid,s,ids,build)
    else: threading.Thread(target=execute,args=(pid,rid,s,ids,build),daemon=True).start()
    return {'id':rid}


def runs(pid:str):
    with db() as c:
        load(c,pid); out=[]
        for r in c.execute('SELECT * FROM runs WHERE project=? ORDER BY time DESC',(pid,)):
            d=json.loads(r['data']); out.append({'id':r['id'],'time':r['time'],'status':r['status'],'build':d['build'],**({'environment_profile':d['environment_profile']} if 'environment_profile' in d else {}),'selected':d['selected'],'results':d['results']})
        return out


def run_detail(pid:str,rid:str):
    with db() as c:
        r=c.execute('SELECT * FROM runs WHERE project=? AND id=?',(pid,rid)).fetchone()
        if not r: raise HTTPException(404,'Run not found')
        return {**json.loads(r['data']),'status':r['status'],'time':r['time']}


def scope_digest(p):
    scope={k:p.get(k) for k in ('environment','applications','accounts','allowed_origins','discovery_plans','auto_interactive','auto_expand','auto_frames','discovery_depth','discovery_state_budget')}
    if p.get('ui_inventory') is True:scope['ui_inventory']=True
    return digest(scope,{})


def start_discovery(pid:str,b:dict):
    return begin_discovery(pid,b)


def begin_discovery(pid,b,synchronous=False):
    if b.get('confirm') is not True: raise HTTPException(422,'Confirm authorized navigation and test accounts')
    limit=b.get('max_pages',8)
    if type(limit) is not int or not 1<=limit<=20: raise HTTPException(422,'Page limit must be 1–20 per account')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b); checked(safe_project,s['project'])
        from environments import check as check_environment
        check_environment(c,s,session_check=True)
        from observation import no_active as no_observer
        no_observer(c)
        if not s['project']['applications']: raise HTTPException(422,'Configure website URLs first')
        if c.execute("SELECT 1 FROM discoveries WHERE status='running'").fetchone() or c.execute("SELECT 1 FROM runs WHERE status='running'").fetchone(): raise HTTPException(409,'Another local browser job is active')
        p=s['project']; changed=False
        for a in p['applications']:
            if not any(ac['application']==a['id'] for ac in p['accounts']):
                if 'Public' not in a['roles']: a['roles'].append('Public')
                p['accounts'].append({'id':'public:'+a['id'],'application':a['id'],'role':'Public','anonymous':True}); changed=True
        if changed:
            if s.get('managed_environment'): raise CoreError(422,'Declare explicit public account aliases in master and profile before discovery')
            checked(safe_project,p); save(c,pid,s,'public account mapping created')
        rid=uid(); data={'id':rid,'configuration_version':s['version'],'configuration_digest':scope_digest(s['project']),'screens':[],'issues':[],'pending':[]}
        c.execute('INSERT INTO discoveries VALUES(?,?,?,?,?)',(rid,pid,now(),'running',dump(data)))
    args=(pid,rid,s['project'],limit,b.get('labels') is True)
    if synchronous: discovery_job(*args)
    else: threading.Thread(target=discovery_job,args=args,daemon=True).start()
    return {'id':rid}


def discovery_job(pid,rid,p,limit,labels):
    try: report=discover(p,limit,labels,os.getenv('TESTHERO_CHROMIUM')); status='completed' if report['screens'] else 'blocked'
    except Exception as exc: report={'screens':[],'issues':[{'reason':'Browser discovery failed: '+type(exc).__name__}],'pending':[]}; status='blocked'
    with db() as c:
        row=c.execute('SELECT data FROM discoveries WHERE id=?',(rid,)).fetchone(); data=json.loads(row['data']); data.update(report,completed=now())
        previous=c.execute("SELECT data FROM discoveries WHERE project=? AND id!=? AND status='completed' ORDER BY time DESC LIMIT 1",(pid,rid)).fetchone()
        old=json.loads(previous['data']) if previous else {}
        if status=='completed':
            data['diff']=compare(old,data); data['hypotheses']=hypotheses(data); data['locator_proposals']=locator_proposals(old,data,load(c,pid)['catalog']['cases'])
        c.execute('UPDATE discoveries SET status=?,data=? WHERE id=?',(status,dump(data),rid))


def discovery_list(pid:str):
    with db() as c:
        load(c,pid); return [{'id':r['id'],'status':r['status'],'time':r['time'],'screens':len(json.loads(r['data'])['screens'])} for r in c.execute('SELECT * FROM discoveries WHERE project=? ORDER BY time DESC',(pid,))]


def discovery_detail(pid:str,rid:str):
    with db() as c:
        s=load(c,pid); r=c.execute('SELECT * FROM discoveries WHERE project=? AND id=?',(pid,rid)).fetchone()
        if not r: raise HTTPException(404,'Discovery not found')
        data=json.loads(r['data']); diff=data.get('diff',{}); affected=set(diff.get('changed',[])+diff.get('not_reobserved',[]))
        cases=[x for x in s['catalog']['cases'] if x.get('status')=='active']
        return {**data,'status':r['status'],'time':r['time'],'affected_cases':[x['id'] for x in cases if affected.intersection(x.get('screen_ids',[]))],'unmapped_cases':[x['id'] for x in cases if not x.get('screen_ids')],'configuration_changed':data['configuration_digest']!=scope_digest(s['project'])}


def candidate(pid:str,rid:str,b:dict):
    # Human supplies intended behavior, not a copy of observed application behavior.
    expected=str(b.get('expected','')).strip(); selector=str(b.get('selector','')).strip(); title=str(b.get('title','')).strip()
    if b.get('confirm') is not True or not title or not expected: raise HTTPException(422,'Confirm an independently reviewed business expectation')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b); r=c.execute("SELECT data FROM discoveries WHERE project=? AND id=? AND status='completed'",(pid,rid)).fetchone()
        if not r: raise HTTPException(404,'Completed discovery required')
        data=json.loads(r['data']); screen=next((x for x in data['screens'] if x['id']==b.get('screen_id')),None)
        if not screen or data['configuration_digest']!=scope_digest(s['project']): raise HTTPException(409,'Screen missing or configuration changed; rediscover')
        # Stable IDs are unique per created rule; repeated discovery never overwrites existing tests.
        hypothesis_id=b.get('hypothesis_id')
        if hypothesis_id:
            h=next((x for x in data.get('hypotheses',[])+data.get('semantic_hypotheses',[]) if x['id']==hypothesis_id and x['screen_id']==screen['id']),None)
            if not h: raise HTTPException(422,'Unknown hypothesis')
            suffix=stable_id(screen['id'],hypothesis_id)
        else: suffix=uid()[:12]
        req='REQ-DISC-'+suffix; tc='TC-DISC-'+suffix;
        if any(x['id']==tc for x in s['catalog']['cases']): raise HTTPException(409,'Hypothesis already has a test; edit its existing case')
        project=s['project']; app=next(x for x in project['applications'] if x['id']==screen['application']); aid=screen['account']
        if aid.startswith('public:') and not any(a['id']==aid for a in project['accounts']):
            if 'Public' not in app['roles']: app['roles'].append('Public')
            project['accounts'].append({'id':aid,'application':app['id'],'role':'Public','anonymous':True})
        account=next((a for a in project['accounts'] if a['id']==aid),None)
        if not account: raise HTTPException(422,'Account mapping missing')
        oracle=str(b.get('oracle_source','')).strip()
        if not oracle: raise HTTPException(422,'Independent source or human decision required')
        automation='manual'; steps=[]
        if b.get('automate') is True:
            if screen.get('state_path') and b.get('include_state') is not True: raise HTTPException(422,'Explicitly confirm replay of guided state controls')
            if selector not in {x['selector'] for x in screen['controls'] if x['selector'] and not x.get('frame_path')}: raise HTTPException(422,'Select a specific observed element')
            automation='automated'; action=b.get('assertion','assert_text')
            if action not in ('assert_text','assert_visible','assert_disabled','assert_enabled','assert_decimal'): raise HTTPException(422,'Unsupported generated assertion')
            assertion={'account':aid,'action':action,'selector':selector}
            if action in ('assert_text','assert_decimal'): assertion['expected']=expected
            if action=='assert_decimal': assertion['tolerance']='0'
            steps=([{'account':aid,'action':'login'}] if not account.get('anonymous') else [])+[{'account':aid,'action':'goto','path':screen['url']}]+[{'account':aid,'action':'click','selector':sel} for sel in screen.get('state_path',[])]+[assertion]
        project['requirements'].append({'id':req,'revision':1,'title':title,'source':oracle,'discovery_id':rid})
        case={'id':tc,'revision':1,'status':'active','title':title,'expected':expected,'requirements':{req:1},'oracle_source':oracle,'automation':automation,'steps':steps,'screen_ids':[screen['id']]}
        checked(safe_case,case); checked(validate,project,{'cases':[case]}); s['catalog']['cases'].append(case); save(c,pid,s,'reviewed discovery requirement and draft test created')
    return s


def analyse_discovery(pid:str,rid:str,b:dict):
    if b.get('confirm') is not True: raise HTTPException(422,'Confirm synthetic reviewed observations and local analysis')
    with db() as c:
        s=load(c,pid); require_version(s,b); row=c.execute("SELECT data FROM discoveries WHERE id=? AND project=? AND status='completed'",(rid,pid)).fetchone()
        if not row: raise HTTPException(404,'Completed discovery required')
        report=json.loads(row['data'])
        if report['configuration_digest']!=scope_digest(s['project']): raise HTTPException(409,'Rediscover changed configuration')
    try:
        
        if 'model' in b or 'proposals' not in b: raise ValueError('Only reviewed Codex proposal import is supported')
        proposed=normalize(report,b['proposals'])
    except Exception as exc: raise HTTPException(422,'Semantic analysis blocked: '+type(exc).__name__)
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b)
        row=c.execute('SELECT data FROM discoveries WHERE id=? AND project=?',(rid,pid)).fetchone(); report=json.loads(row['data']); old=report.get('semantic_hypotheses',[])
        report['semantic_hypotheses']=list({x['id']:x for x in old+proposed}.values()); report.setdefault('semantic_history',[]).append({'time':now(),'method':'import','proposals':proposed})
        c.execute('UPDATE discoveries SET data=? WHERE id=?',(dump(report),rid))
    return {'count':len(proposed)}


def workflow_draft(pid:str,rid:str,b:dict):
    # Import one reviewed AI-authored workflow, optionally spanning multiple accounts and portals.
    x=b.get('case'); rule=b.get('rule')
    if b.get('confirm') is not True or not isinstance(rule,dict) or not isinstance(x,dict) or not all(isinstance(rule.get(k),str) and rule[k].strip() for k in ('title','source')): raise HTTPException(422,'Independent business rule and reviewed workflow required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b); row=c.execute("SELECT data FROM discoveries WHERE project=? AND id=? AND status='completed'",(pid,rid)).fetchone()
        if not row: raise HTTPException(404,'Completed discovery required')
        report=json.loads(row['data']); screens={t['id']:t for t in report['screens']}
        if report['configuration_digest']!=scope_digest(s['project']): raise HTTPException(409,'Rediscover changed configuration')
        x=copy.deepcopy(x); ids=x.get('screen_ids')
        if not isinstance(ids,list) or not ids or any(i not in screens for i in ids): raise HTTPException(422,'Map workflow to observed screens')
        if any(t['id']==x.get('id') for t in s['catalog']['cases']): raise HTTPException(409,'Existing ID: edit the existing case instead')
        # Verify selectors for each role against observed controls; unobserved actions can be authored later in the editor.
        from components import target_key
        mapped=[screens[i] for i in ids]; controls={target_key(t['account'],a) for t in mapped for a in t['controls'] if a.get('selector')}
        for phase in ('setup_steps','steps','cleanup_steps'):
            if not isinstance(x.get(phase,[]),list): raise HTTPException(422,'Workflow steps must be arrays')
            for st in x.get(phase,[]):
                if not isinstance(st,dict): raise HTTPException(422,'Invalid step')
                if st.get('selector') and checked(target_key,st.get('account'),st) not in controls: raise HTTPException(422,'Step selector not observed for its account')
        req='REQ-WF-'+stable_id(x.get('id')); x.update(revision=1,status='active',requirements={req:1},oracle_source=rule['source'])
        s['project']['requirements'].append({'id':req,'revision':1,'title':rule['title'],'source':rule['source'],'discovery_id':rid})
        checked(safe_case,x); checked(validate,s['project'],{'cases':[x]}); s['catalog']['cases'].append(x); save(c,pid,s,'reviewed cross-application workflow draft created')
    return s


def approve_cases(pid:str,b:dict):
    reviewer=str(b.get('reviewer','')).strip(); ids=b.get('ids')
    if not reviewer or b.get('confirm') is not True or not isinstance(ids,list) or not ids or not all(isinstance(i,str) for i in ids) or len(set(ids))!=len(ids): raise HTTPException(422,'Select cases and confirm human review')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b)
        from environments import check as check_environment
        check_environment(c,s)
        selected=[x for x in s['catalog']['cases'] if x['id'] in ids and x['status']=='active']
        if len(selected)!=len(ids): raise HTTPException(422,'Unknown or retired cases')
        from quality_cli import matrix_current
        if any(not matrix_current(s,x) for x in selected):raise HTTPException(409,'Refresh stale matrix draft from its source case')
        checked(validate,s['project'],{'cases':selected})
        validate_visual_cases(s,selected)
        for x in selected: s.setdefault('case_approvals',{})[x['id']]={'reviewer':reviewer,'time':now(),'digest':case_digest(s['project'],x)}
        save(c,pid,s,'selected cases approved')
    return s


def ci_export(pid:str):
    with db() as c:
        s=load(c,pid)
        from environments import check as check_environment
        check_environment(c,s)
    ids=valid_approvals(s); active=[x for x in s['catalog']['cases'] if x['status']=='active']
    if not ids or set(ids)!={x['id'] for x in active} or impact(s)['uncovered']: raise HTTPException(409,'Approve all current cases and cover all requirements before full CI export')
    cat={'cases':active}; checked(validate,s['project'],cat)
    return {'project':s['project'],'catalog':cat,'approval':{'digest':digest(s['project'],cat),'approved_ids':[x['id'] for x in active],'reviewer':'Local review records','time':now()},'review_records':s.get('case_approvals',{})}


def manual_result(pid:str,b:dict):
    status=b.get('status'); note=str(b.get('note','')).strip(); reviewer=str(b.get('reviewer','')).strip(); build=str(b.get('build','')).strip()
    if status not in ('PASS','FAIL','BLOCKED','PARTIAL','INCONCLUSIVE','REVIEW REQUIRED') or not note or not reviewer or not build or b.get('confirm') is not True: raise HTTPException(422,'Status, evidence note, tester, build and confirmation required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s=load(c,pid); require_version(s,b)
        from environments import check as check_environment
        check_environment(c,s)
        x=next((x for x in s['catalog']['cases'] if x['id']==b.get('id') and x['automation']=='manual' and x['id'] in valid_approvals(s)),None)
        if not x: raise HTTPException(409,'Approved manual case required')
        if status not in ('PASS','FAIL','BLOCKED') and not x.get('audit'): raise HTTPException(422,'Extended statuses are only available for UI audit manual cases')
        context=x.get('audit',{}).get('verification_context')
        if context and status in ('PASS','FAIL','PARTIAL') and (b.get('actual_context')!=context or b.get('human_execution_confirm') is not True):raise HTTPException(422,'Confirm actual human execution and matching device/AT context; otherwise record blocked or revise case')
        rid=uid(); data={'id':rid,'time':now(),'build':build,'environment':s['project']['environment'],**({'environment_profile':s['managed_environment']['profile']} if s.get('managed_environment') else {}),'snapshot':s,'selected':[x['id']],'completed':now(),'results':[{'id':x['id'],'revision':x['revision'],'status':status,'method':'manual','reviewer':reviewer,'evidence_note':note,**({'actual_context':context,'human_execution_confirm':True} if context and status in ('PASS','FAIL','PARTIAL') else {})}]}
        attach_run_report(pid,rid,data,'completed',c)
        c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(rid,pid,now(),'completed',dump(data)))
    return {'id':rid}


def evidence_file(pid:str,rid:str,name:str):
    import re
    if not re.fullmatch(r'[a-f0-9]{32}-[a-f0-9]{32}\.(png|zip)',name): raise HTTPException(404,'Evidence not found')
    with db() as c:
        r=c.execute('SELECT data FROM runs WHERE id=? AND project=?',(rid,pid)).fetchone()
        if not r or not any(name in x.get('evidence',[]) for x in json.loads(r['data'])['results']): raise HTTPException(404,'Evidence not found')
    path=DB.parent/'evidence'/rid/name
    if path.is_symlink() or not path.is_file(): raise HTTPException(404,'Evidence not found')
    return path


def calculate(b:dict):
    return {'expected':checked(oracle,b.get('kind'),b.get('inputs',{})),'policy':'Example arithmetic only; confirm approved business policy and rounding independently.'}


def codex_snapshot(c,pid,rid):
    s=load(c,pid)
    row=c.execute("SELECT data FROM discoveries WHERE id=? AND project=? AND status='completed'",(rid,pid)).fetchone()
    if not row: raise HTTPException(404,'Completed discovery required')
    report=json.loads(row['data'])
    if report['configuration_digest']!=scope_digest(s['project']): raise HTTPException(409,'Rediscover changed configuration')
    return s,report


def codex_packet(pid:str,rid:str,b:dict):
    if b.get('confirm') is not True: raise HTTPException(422,'Confirm reviewed synthetic observations are approved for Codex processing')
    with db() as c:
        s,r=codex_snapshot(c,pid,rid); require_version(s,b)
        return packet(s,r)


def codex_preview(pid:str,rid:str,b:dict):
    with db() as c:
        s,r=codex_snapshot(c,pid,rid); require_version(s,b)
        proposal=b.get('proposal'); result=checked(compile_drafts,s,r,proposal)
        return {**result,'proposal_digest':stable_id(proposal)}


def codex_commit(pid:str,rid:str,b:dict):
    if b.get('confirm') is not True or not isinstance(b.get('reviewer'),str) or not b['reviewer'].strip(): raise HTTPException(422,'Human rule and draft review required')
    proposal=b.get('proposal')
    if not isinstance(b.get('decisions'),dict) or not b['decisions']: raise HTTPException(422,'Explicit human decisions required')
    if b.get('proposal_digest')!=stable_id(proposal): raise HTTPException(409,'Preview the exact proposal before committing')
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); s,r=codex_snapshot(c,pid,rid); require_version(s,b)
        checked(compile_drafts,s,r,proposal)
        result=checked(compile_drafts,s,r,proposal,b.get('decisions',{}))
        for x in result['cases']: checked(safe_case,x)
        s['project']['requirements'].extend(result['requirements']); s['catalog']['cases'].extend(result['cases'])
        s.setdefault('codex_reviews',[]).append({'discovery_id':rid,'reviewer':b['reviewer'],'time':now(),'proposal_digest':b['proposal_digest'],'questions':result['questions'],'case_ids':[x['id'] for x in result['cases']]})
        save(c,pid,s,'Codex business review; unapproved cases imported')
        return s


def business_graph(pid:str,rid:str):
    from knowledge import build_graph as make_graph
    with db() as c:
        s,r=codex_snapshot(c,pid,rid); return make_graph(s,r)




def request_cancel(pid,rid,reviewer,confirm=False):
    """Durable cooperative stop: never forcibly interrupt an in-flight fixture/cleanup."""
    if confirm is not True or not isinstance(reviewer,str) or not reviewer.strip():raise CoreError(422,'Human cancellation confirmation required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT status,data FROM runs WHERE project=? AND id=?',(pid,rid)).fetchone()
        if not row or row['status']!='running':raise CoreError(409,'Only an active run can be cancelled')
        data=json.loads(row['data'])
        if not data.get('cancel_request'):
            data['cancel_request']={'reviewer':reviewer.strip(),'time':now()};c.execute('UPDATE runs SET data=? WHERE id=?',(dump(data),rid))
        return {'run':rid,'status':'CANCELLATION REQUESTED','note':'Active case(s) finish; pending cases are blocked. If process stopped unexpectedly, verify cleanup and recover explicitly.'}


def recover_jobs(pid,confirm=False):
    """Explicit operator recovery after verifying no local browser job is alive."""
    if confirm is not True:raise CoreError(422,'Confirm all affected browser processes are stopped')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');load(c,pid);count=0
        for row in c.execute("SELECT * FROM discoveries WHERE project=? AND status='running'",(pid,)).fetchall():
            data=json.loads(row['data']);data.setdefault('issues',[]).append({'reason':'Operator recovered interrupted discovery'});data['completed']=now();c.execute('UPDATE discoveries SET status=?,data=? WHERE id=?',('interrupted',dump(data),row['id']));count+=1
        for row in c.execute("SELECT * FROM runs WHERE project=? AND status='running'",(pid,)).fetchall():
            data=json.loads(row['data']);done={x['id'] for x in data.get('results',[])};data['results']=data.get('results',[])+[{'id':i,'status':'BLOCKED','reason':'Operator recovered interrupted run; cleanup not verified'} for i in data['selected'] if i not in done];data['completed']=now();attach_run_report(pid,row['id'],data,'interrupted',c);c.execute('UPDATE runs SET status=?,data=? WHERE id=?',('interrupted',dump(data),row['id']));count+=1
        return {'recovered_jobs':count,'warning':'Verify fixture cleanup before rerunning.'}
