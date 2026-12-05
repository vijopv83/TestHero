"""Pure helpers for v0.7: deterministic datasets, triage, independent oracles and discovery hypotheses."""
import copy, re, hashlib, json
from decimal import Decimal, localcontext, ROUND_HALF_UP
from execution import parse_decimal, NAME

def variants(case):
    rows=case.get('datasets',[])
    if not isinstance(rows,list) or len(rows)>50: raise ValueError('Datasets must be an array of at most 50 rows')
    if not rows: return [(None,case)]
    if case.get('automation')!='automated': raise ValueError('Datasets require automated cases')
    names=set(); out=[]
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',row['id']) or row['id'] in names: raise ValueError('Unique dataset IDs required')
        names.add(row['id']); overrides=row.get('variables')
        if not isinstance(overrides,dict) or not overrides or not set(overrides)<=set(case.get('variables',{})) or any(not isinstance(v,str) for v in overrides.values()): raise ValueError('Dataset overrides must reference declared string variables')
        x=copy.deepcopy(case); x.pop('datasets',None); x['variables'].update(overrides); out.append((row['id'],x))
    return out

def triage(result):
    if result['status'] in ('PASS','NOT RUN'): return {'category':'none','confirmed':False}
    reason=result.get('reason','').lower()
    if 'credential' in reason or 'session missing' in reason: kind='configuration'
    elif 'browser policy' in reason or 'browser installation' in reason or 'exceeded' in reason: kind='environment'
    elif result.get('failed_phase')=='setup' or 'cleanup' in reason: kind='fixture_or_harness'
    elif result['status']=='FAIL': kind='assertion_mismatch'
    else: kind='action_or_harness'
    return {'category':kind,'confirmed':False,'next':'Reproduce against approved expectations and known-good fixtures; investigate before declaring an application defect.'}

def oracle(kind,inputs):
    """Explicit policy examples only. No inference from application results or regulator defaults."""
    from oracles import compute
    return compute(kind,inputs,parse_decimal)

def hypotheses(report):
    """Deterministic suggestions only, never approved requirements. Stable IDs and observation provenance."""
    out=[]
    for s in report.get('screens',[]):
        def emit(control,action,title,expected):
            key=json.dumps([s['id'],control.get('selector'),action],sort_keys=True)
            out.append({'id':'H-'+hashlib.sha256(key.encode()).hexdigest()[:16],'screen_id':s['id'],'selector':control.get('selector'),'action':action,'title':title,'expected':expected,'classification':'inferred','evidence':{'account':s['account'],'url':s['url'],'fingerprint':s['fingerprint'],'control':control},'question':'Is this intended for this role and business state? Confirm independently.'})
        for c in s['controls']:
            if c.get('frame_path') or not c.get('selector') or c.get('type')=='password': continue
            label=c.get('label') or c['selector']
            if c.get('required'): emit(c,'manual','Validate mandatory input '+label,'Missing required input is rejected without an unintended state change')
            if c.get('disabled'): emit(c,'assert_disabled','Verify restricted action '+label,'Control is disabled for this role and state')
            if c.get('tag') in ('h1','h2') and c.get('label'): emit(c,'assert_text','Verify screen heading '+label,c['label'])
            if c.get('tag')=='button' and re.search(r'approve|reject|submit|close|publish|pay',label,re.I): emit(c,'manual','Verify business transition '+label,'Only authorized roles may execute the intended transition; verify resulting state independently')
    return out[:500]

def locator_proposals(old,new,cases):
    """Exact unique semantic match only; no test changes or approval bypass."""
    before={s['id']:s for s in old.get('screens',[])}; after={s['id']:s for s in new.get('screens',[])}; out=[]
    def sig(c): return tuple(c.get(k) for k in ('tag','role','type','label'))
    for case in cases:
        if case.get('status')!='active': continue
        for sid in case.get('screen_ids',[]):
            a,b=before.get(sid),after.get(sid)
            if not a or not b: continue
            current={c.get('selector') for c in b['controls'] if not c.get('frame_path')}
            for phase in ('setup_steps','steps','cleanup_steps'):
                for i,st in enumerate(case.get(phase,[])):
                    sel=st.get('selector')
                    if st.get('frame_path') or not sel or sel in current or st.get('account')!=a['account']: continue
                    source=[c for c in a['controls'] if not c.get('frame_path') and c.get('selector')==sel and c.get('label')]
                    if len(source)!=1 or '[redacted]' in source[0]['label']: continue
                    match=[c for c in b['controls'] if not c.get('frame_path') and c.get('selector') and sig(c)==sig(source[0])]
                    if len(match)==1: out.append({'case_id':case['id'],'revision':case['revision'],'phase':phase,'index':i,'old_selector':sel,'new_selector':match[0]['selector'],'screen_id':sid,'confidence':'inferred; review required'})
    return out
