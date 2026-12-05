"""Named non-production profiles over a single master Workbench catalogue.

Local only. Managed projects use the ordinary runner, review records and audit
state. Profile changes and master drift fail closed before approval/execution.
"""
import copy, json, os, re
from pathlib import Path
from urllib.parse import urlsplit
import core
from webqa import digest, validate, origin
from auth_session import auth_mode

NAME = re.compile(r'[a-z][a-z0-9_-]{0,39}\Z')
SECRET = re.compile(r'^(password|username|token|secret|storage_state|session_state|api_key|authorization)$', re.I)
PROFILE_KEYS = {'environment','applications','accounts','allowed_origins','discovery_plans','auto_interactive','auto_expand','auto_frames','discovery_depth','discovery_state_budget','ui_inventory'}

def fail(message): raise core.CoreError(422, message)
def confirmed(reviewer, confirm):
    if confirm is not True or not isinstance(reviewer,str) or not reviewer.strip(): fail('Human reviewer and explicit confirmation required')
def no_busy(c):
    from observation import no_active as no_observer
    no_observer(c)
    if c.execute("SELECT 1 FROM runs WHERE status='running'").fetchone() or c.execute("SELECT 1 FROM discoveries WHERE status='running'").fetchone(): fail('Finish active runs and discovery before changing environment configuration')
def tables(c):
    c.execute('CREATE TABLE IF NOT EXISTS environment_groups(id TEXT PRIMARY KEY, state TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS environment_history(id TEXT PRIMARY KEY, group_id TEXT, time TEXT, event TEXT, state TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS environment_campaigns(id TEXT PRIMARY KEY, group_id TEXT, state TEXT NOT NULL)')
def group(c,gid):
    tables(c); row=c.execute('SELECT state FROM environment_groups WHERE id=?',(gid,)).fetchone()
    if not row: raise core.CoreError(404,'Environment group not found')
    return json.loads(row['state'])
def persist(c,g,event):
    c.execute('INSERT OR REPLACE INTO environment_groups VALUES(?,?)',(g['id'],core.dump(g)))
    c.execute('INSERT INTO environment_history VALUES(?,?,?,?,?)',(core.uid(),g['id'],core.now(),event,core.dump(g)))
def master(c,g):
    s=core.load(c,g['master_project'])
    if s.get('managed_environment'): fail('A managed execution project cannot become a master')
    # Audit cases, their evidence, baseline IDs and requirements are local to a profile.
    cases=[copy.deepcopy(x) for x in s['catalog']['cases'] if not x.get('audit')]
    req=[copy.deepcopy(r) for r in s['project']['requirements'] if not r['id'].startswith('AUDIT-')]
    for x in cases:
        if any(k.startswith('AUDIT-') for k in x.get('requirements',{})): fail('Functional master case references local audit requirement')
        for st in x.get('setup_steps',[])+x.get('steps',[])+x.get('cleanup_steps',[]):
            if st.get('action')=='assert_ui_visual': fail('Visual comparisons must be authored in each environment project')
            if st.get('action') in ('goto','assert_url') and (urlsplit(st['path']).scheme or urlsplit(st['path']).netloc): fail('Master cases require relative routes, not environment-specific absolute URLs')
    if not cases: fail('Master must contain at least one functional case')
    if any(not any(ac['application']==app['id'] for ac in s['project']['accounts']) for app in s['project']['applications']): fail('Master requires an explicit account alias for each application, including anonymous/public roles')
    interface={'applications':{a['id']:sorted(a['roles']) for a in s['project']['applications']},'accounts':{a['id']:[a['application'],a['role']] for a in s['project']['accounts']}}
    return {'requirements':req,'catalog':{'cases':cases},'interface':interface,'digest':digest({'requirements':req,'interface':interface},{'cases':cases})}
def clean(value):
    # References, not credential fields. This is not a general DLP scanner.
    if isinstance(value,dict):
        if any(SECRET.fullmatch(str(k)) for k in value): fail('Secret-like fields are not permitted in profiles or overrides')
        for v in value.values(): clean(v)
    elif isinstance(value,list):
        for v in value: clean(v)
def split_definition(definition,m):
    if not isinstance(definition,dict) or set(definition)-{'configuration','overrides'}: fail('Use configuration and optional overrides only')
    p=copy.deepcopy(definition.get('configuration',{})); o=copy.deepcopy(definition.get('overrides',{}))
    if not isinstance(p,dict) or set(p)-PROFILE_KEYS or not isinstance(o,dict): fail('Invalid profile configuration or overrides')
    if any(not isinstance(k,str) for k in o): fail('Override IDs must be strings')
    clean(definition)
    p['requirements']=copy.deepcopy(m['requirements']); core.safe_project(p)
    # Stable logical IDs, including role/portal binding. No implicit account mapping.
    a={x['id']:sorted(x['roles']) for x in p['applications']}; ac={x['id']:[x['application'],x['role']] for x in p['accounts']}
    if a!=m['interface']['applications'] or ac!=m['interface']['accounts']: fail('Profile applications, roles and account aliases must match master logical interface')
    return p,o

def refs(p):
    return {a[k] for a in p['accounts'] for k in ('username_env','password_env','session_env') if a.get(k)}
def origins(p): return {origin(a['url']) for a in p['applications']}|{origin(u) for u in p.get('allowed_origins',[])}
def session_paths(p):
    return {str(Path(os.environ[a['session_env']]).expanduser().resolve()) for a in p['accounts'] if auth_mode(a)=='session' and os.environ.get(a.get('session_env',''))}
def isolate(g,name,p,check_sessions=False):
    for n,profile in g['profiles'].items():
        if n==name: continue
        other=profile['definition']['configuration']
        if origins(p)&origins(other): fail('Profiles must use distinct application/allowed origins; same-origin deployment paths are unsupported')
        if refs(p)&refs(other): fail('Each profile requires distinct credential and session reference names')
        if check_sessions and session_paths(p)&session_paths(other): fail('Session file is shared between environment profiles')

def resolved(m,definition):
    p,overrides=split_definition(definition,m)
    cat=copy.deepcopy(m['catalog']); byid={x['id']:x for x in cat['cases']}
    for cid,ov in overrides.items():
        x=byid.get(cid)
        if not x or x.get('status')!='active' or not isinstance(ov,dict) or set(ov)-{'variables','datasets','policy'}: fail('Invalid override case or fields: '+cid)
        variables=ov.get('variables',{})
        if not isinstance(variables,dict) or not set(variables)<=set(x.get('variables',{})) or any(not isinstance(v,str) for v in variables.values()): fail('Override only declared string variables')
        x.setdefault('variables',{}).update(variables)
        if 'datasets' in ov: x['datasets']=copy.deepcopy(ov['datasets'])
        if variables or 'datasets' in ov:
            if 'policy' not in ov: fail('Dataset or variable overrides require independent expected outcome, source and rationale')
        if 'policy' in ov:
            policy=ov['policy']
            if not isinstance(policy,dict) or set(policy)!={'source','expected','reason'} or any(not isinstance(v,str) or not v.strip() for v in policy.values()): fail('Policy override requires independent source, expectation and rationale')
            if not variables and 'datasets' not in ov: fail('Policy override must change declared variables or dataset inputs; cannot merely relabel an assertion')
            x['oracle_source']=policy['source']; x['expected']=policy['expected']; x['environment_policy_reason']=policy['reason']
        # Preserve the master revision. Exact resolved digest also binds overrides.
    validate(p,cat)
    return p,cat

def profile_hash(definition): return digest(definition,{})
def functional_snapshot(s):
    p=copy.deepcopy(s['project']); p['requirements']=[r for r in p['requirements'] if not r['id'].startswith('AUDIT-')]
    return p,{'cases':[x for x in s['catalog']['cases'] if not x.get('audit')]}
def profile_for(g,name):
    if name not in g['profiles']: raise core.CoreError(404,'Unknown environment profile')
    return g['profiles'][name]

def _check(c,s,approval=True,session_check=False):
    """Called inside core's transaction, including legacy CLI and Workbench paths."""
    marker=s.get('managed_environment')
    if not marker: return
    g=group(c,marker['group']); name=marker['profile']; profile=profile_for(g,name)
    if profile['project_id']!=s['id']: fail('Managed project binding mismatch')
    m=master(c,g)
    if marker['master_digest']!=m['digest']: fail('Master catalogue changed; sync this environment before execution')
    if marker['profile_digest']!=profile_hash(profile['definition']): fail('Environment configuration changed; sync required')
    p,cat=resolved(m,profile['definition']); actual_p,actual_cat=functional_snapshot(s)
    if digest(p,cat)!=digest(actual_p,actual_cat): fail('Managed project drift; review and sync from master before execution')
    isolate(g,name,p,session_check)
    if approval and profile.get('approval',{}).get('digest')!=marker['profile_digest']: fail('Approve the environment profile before navigation or execution')

def check(c,s,approval=True,session_check=False):
    try: return _check(c,s,approval,session_check)
    except (ValueError,KeyError,TypeError,AttributeError,AssertionError) as exc: fail('Invalid managed environment configuration; review profile and master')

def create_group(source,reviewer,confirm):
    confirmed(reviewer,confirm)
    with core.db() as c:
        tables(c); c.execute('BEGIN IMMEDIATE'); no_busy(c)
        g={'id':core.uid(),'master_project':source,'reviewer':reviewer,'profiles':{}}
        master(c,g); persist(c,g,'group created'); return g

def groups():
    with core.db() as c:
        tables(c); return [json.loads(r['state']) for r in c.execute('SELECT state FROM environment_groups ORDER BY id')]

def group_token(c,g):return digest(g,{'master_digest':master(c,g)['digest'],'project_versions':{n:core.load(c,v['project_id'])['version'] for n,v in g['profiles'].items()}})
def check_token(c,g,expected_token):
    if expected_token is not None and expected_token!=group_token(c,g):fail('Environment group or master changed; reload and review')

def update_profile(gid,name,definition,reviewer,confirm,clone_from=None,expected_token=None):
    confirmed(reviewer,confirm)
    if not isinstance(name,str) or not NAME.fullmatch(name): fail('Profile names must be lowercase, letters/digits/underscore/hyphen, max 40')
    with core.db() as c:
        tables(c); c.execute('BEGIN IMMEDIATE'); no_busy(c); g=group(c,gid); check_token(c,g,expected_token); m=master(c,g)
        existing=g['profiles'].get(name)
        if clone_from:
            if existing: fail('Clone destination must be new')
            src=profile_for(g,clone_from)
            # Caller supplies fresh URLs/credentials, never inherited secrets or approvals.
            definition=copy.deepcopy(definition)
            if 'overrides' not in definition: definition['overrides']=copy.deepcopy(src['definition'].get('overrides',{}))
        p,cat=resolved(m,definition); isolate(g,name,p)
        ph=profile_hash(definition)
        if existing:
            if existing['definition']==definition: return {'profile':name,'project_id':existing['project_id'],'changed':False,'note':'Use sync for master changes'}
            existing.update(definition=copy.deepcopy(definition),reviewer=reviewer,approval={},revision=existing['revision']+1)
            # Existing resolved project stays untouched until explicit sync; gate blocks drift.
            persist(c,g,'profile changed'); return {'profile':name,'project_id':existing['project_id'],'changed':True,'sync_required':True}
        pid=core.uid(); title=f"{core.load(c,g['master_project'])['name']} [{name}]"
        s={'id':pid,'name':title,'version':1,'project':p,'catalog':cat,'approval':None,'case_approvals':{},'managed_environment':{'group':gid,'profile':name,'master_digest':m['digest'],'profile_digest':ph,'resolved_digest':digest(p,cat)}}
        c.execute('INSERT INTO projects VALUES(?,?,?)',(pid,title,core.dump(s))); core.event(c,pid,'managed environment created',s)
        g['profiles'][name]={'project_id':pid,'definition':copy.deepcopy(definition),'revision':1,'reviewer':reviewer,'approval':{},**({'cloned_from':clone_from} if clone_from else {})}
        persist(c,g,'profile created'); return {'profile':name,'project_id':pid,'changed':True,'approval_required':True}

def sync(gid,name,reviewer,confirm,discard_local=False,expected_token=None):
    confirmed(reviewer,confirm)
    with core.db() as c:
        tables(c); c.execute('BEGIN IMMEDIATE'); no_busy(c); g=group(c,gid); check_token(c,g,expected_token); profile=profile_for(g,name); m=master(c,g)
        s=core.load(c,profile['project_id']); p,cat=resolved(m,profile['definition']); isolate(g,name,p)
        old_p,old_cat=functional_snapshot(s)
        if digest(old_p,old_cat)!=s['managed_environment'].get('resolved_digest') and discard_local is not True: fail('Local functional drafts differ from last synchronized snapshot; preserve or promote them to master, then explicitly confirm discard-local before sync')
        # Keep local audit artifacts; never copy them across profiles. Changed profile invalidates approvals.
        audit_cases=[x for x in s['catalog']['cases'] if x.get('audit')]; audit_req=[r for r in s['project']['requirements'] if r['id'].startswith('AUDIT-')]
        if set(x['id'] for x in audit_cases)&set(x['id'] for x in cat['cases']): fail('Audit case ID conflicts with master')
        marker={'group':gid,'profile':name,'master_digest':m['digest'],'profile_digest':profile_hash(profile['definition']),'resolved_digest':digest(p,cat)}
        p['requirements']+=audit_req; cat['cases']+=audit_cases
        if s['project']==p and s['catalog']==cat and s.get('managed_environment')==marker: return {'profile':name,'changed':False,'project_id':s['id']}
        s.update(project=p,catalog=cat,managed_environment=marker)
        # Existing exact core digests retain only valid individual approvals. No new approval is created.
        core.save(c,s['id'],s,'environment synchronized from master'); persist(c,g,'profile synced by '+reviewer)
        return {'profile':name,'changed':True,'project_id':s['id'],'approved_ids':core.valid_approvals(s)}

def approve_profile(gid,name,reviewer,confirm,expected_token=None):
    confirmed(reviewer,confirm)
    with core.db() as c:
        tables(c); c.execute('BEGIN IMMEDIATE'); no_busy(c); g=group(c,gid); check_token(c,g,expected_token); p=profile_for(g,name); s=core.load(c,p['project_id']); check(c,s,approval=False)
        p['approval']={'digest':profile_hash(p['definition']),'reviewer':reviewer,'time':core.now()}; persist(c,g,'profile approved'); return {'profile':name,'project_id':s['id'],'approval':p['approval']}

def inspect(gid):
    with core.db() as c:
        g=group(c,gid); m=master(c,g); rows=[]
        for name,p in g['profiles'].items():
            s=core.load(c,p['project_id']); problems=[]
            try: check(c,s)
            except (core.CoreError,ValueError,KeyError,TypeError) as exc: problems.append(str(exc))
            rows.append({'profile':name,'project_id':s['id'],'environment':p['definition']['configuration']['environment'],'revision':p['revision'],'ready':not problems,'issues':problems,'approved_case_ids':core.valid_approvals(s) if not problems else [],'profile_digest':profile_hash(p['definition']),'master_digest':s['managed_environment']['master_digest']})
        return {'id':gid,'master_project':g['master_project'],'master_digest':m['digest'],'review_token':group_token(c,g),'profiles':rows}

def profile_details(gid,name):
    with core.db() as c:
        p=profile_for(group(c,gid),name)
        return copy.deepcopy(p)

def compare_profiles(gid,left,right):
    with core.db() as c:
        g=group(c,gid); a=profile_for(g,left); b=profile_for(g,right)
        # Do not disclose values of datasets, credentials, or business policies in summaries.
        changes=[k for k in sorted(set(a['definition']['configuration'])|set(b['definition']['configuration'])) if a['definition']['configuration'].get(k)!=b['definition']['configuration'].get(k)]
        oa,ob=a['definition'].get('overrides',{}),b['definition'].get('overrides',{})
        return {'left':left,'right':right,'different_configuration_sections':changes,'different_override_case_ids':[k for k in sorted(set(oa)|set(ob)) if oa.get(k)!=ob.get(k)]}

def select(gid,name,ids=None):
    with core.db() as c:
        g=group(c,gid); s=core.load(c,profile_for(g,name)['project_id']); check(c,s,session_check=True)
        current=core.valid_approvals(s)
        chosen=ids if ids is not None else [x['id'] for x in s['catalog']['cases'] if x.get('status')=='active' and not x.get('audit')]
        if not chosen or len(chosen)!=len(set(chosen)) or any(x not in current for x in chosen): fail('All selected cases must have current environment-specific case approval')
        return s,chosen

def execute(gid,name,build,ids,confirm,workers=1,synthetic_confirm=False,evidence=False):
    if confirm is not True or not isinstance(build,str) or not build.strip(): fail('Explicit environment execution confirmation and build required')
    s,chosen=select(gid,name,ids); r=core.start_run(s['id'],{'version':s['version'],'build':build,'ids':chosen,'confirm':True,'workers':workers,'synthetic_confirm':synthetic_confirm,'evidence':evidence},synchronous=True); d=core.run_detail(s['id'],r['id'])
    return {'profile':name,'project_id':s['id'],'run_id':r['id'],'build':build,'status':d['status'],'results':d['results'],'html_report':d.get('html_report')}

def history(gid,name):
    with core.db() as c: p=profile_for(group(c,gid),name); pid=p['project_id']
    return {'profile':name,'project_id':pid,'runs':core.runs(pid)}

def compare_runs(gid,bindings):
    if not isinstance(bindings,dict) or len(bindings)<2: fail('Provide at least two profile-to-run ID bindings')
    with core.db() as c: g=group(c,gid)
    result={}; all_keys=set(); run_meta={}
    for name,rid in bindings.items():
        p=profile_for(g,name); d=core.run_detail(p['project_id'],rid); snap=d['snapshot']; marker=snap.get('managed_environment',{})
        if marker.get('group')!=gid or marker.get('profile')!=name: fail('Run does not belong to the selected profile')
        if d['status']=='running': fail('Compare completed or interrupted runs only')
        run_meta[name]={'run_id':rid,'build':d['build'],'status':d['status'],'master_digest':marker['master_digest'],'profile_digest':marker['profile_digest']}
        cases={x['id']:x for x in snap['catalog']['cases'] if x['id'] in d['selected']}; cells={}
        for cid,x in cases.items():
            for dataset,_ in core.variants(x):
                key=(cid,dataset or ''); cells[key]={'status':'NOT RUN','revision':x['revision'],'case_digest':digest({}, {'case':x})}
        seen=set()
        for r in d['results']:
            key=(r['id'],r.get('dataset') or '')
            if key in cells:
                if key in seen: fail('Duplicate result instance in saved run')
                seen.add(key); cells[key]['status']=r['status']
        all_keys.update(cells); result[name]=cells
    rows=[]
    for cid,ds in sorted(all_keys):
        cells={n:result[n].get((cid,ds),{'status':'NOT SELECTED'}) for n in bindings}
        comparable=all('case_digest' in x for x in cells.values()) and len({x['case_digest'] for x in cells.values()})==1
        rows.append({'case_id':cid,'dataset':ds or None,'same_case_definition':comparable,'profiles':cells})
    return {'runs':run_meta,'rows':rows,'note':'Same case definition does not establish environment or build equivalence; different data/policy/visual definitions are not directly comparable.'}

def campaign(gid,builds,ids,confirm,workers=1,synthetic_confirm=False):
    if confirm is not True or not isinstance(builds,dict) or len(builds)<2 or any(not isinstance(x,str) or not x.strip() for x in builds.values()): fail('Authorize campaign with at least two named environment builds')
    # Preflight each before starting; pin exact master/profile/case selection and project version.
    plans={}
    for name,build in builds.items():
        s,chosen=select(gid,name,ids); plans[name]={'project_id':s['id'],'version':s['version'],'selected':chosen,'build':build,'marker':s['managed_environment']}
    record={'id':core.uid(),'group':gid,'time':core.now(),'plans':plans,'results':{n:{'status':'NOT RUN'} for n in plans},'status':'RUNNING'}
    def save():
        with core.db() as c:
            tables(c); c.execute('INSERT OR REPLACE INTO environment_campaigns VALUES(?,?,?)',(record['id'],gid,core.dump(record)))
    save()
    for name,plan in plans.items():
        try:
            s,chosen=select(gid,name,plan['selected'])
            if s['version']!=plan['version'] or s['managed_environment']!=plan['marker']: fail('Campaign scope changed after preflight')
            # Reserve run in core using the original reviewed version, then execute synchronously.
            r=core.start_run(s['id'],{'version':plan['version'],'build':plan['build'],'ids':chosen,'confirm':True,'workers':workers,'synthetic_confirm':synthetic_confirm},synchronous=True); d=core.run_detail(s['id'],r['id'])
            record['results'][name]={'run_id':r['id'],'status':'PASS' if d['results'] and all(x['status']=='PASS' for x in d['results']) and d['status']=='completed' else 'NONPASS','run_status':d['status']}
        except (core.CoreError,ValueError,KeyError,TypeError,OSError) as exc: record['results'][name]={'status':'BLOCKED','reason':type(exc).__name__}
        save()
    record['status']='COMPLETED'; save(); return record

def campaign_history(gid):
    with core.db() as c:
        group(c,gid); return [json.loads(r['state']) for r in c.execute('SELECT state FROM environment_campaigns WHERE group_id=?',(gid,))]
