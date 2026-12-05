"""Local release/cycle/defect management over the canonical case store.
Human attestations are not authenticated identity or deployment verification.
"""
import hashlib, json, re, copy
from collections import Counter,defaultdict
from pathlib import Path
import core
from advanced import variants

KINDS={'smoke','sit','regression','uat','acceptance','other'}
SEVERITIES={'Critical','High','Medium','Low'}

def require(ok,message):
    if not ok: raise core.CoreError(422,message)
def text(v,field,maxlen=1000):
    require(isinstance(v,str) and bool(v.strip()) and len(v)<=maxlen,'Required bounded '+field)
    return v.strip()
def confirmed(reviewer,confirm):
    require(confirm is True,'Explicit human confirmation required')
    return text(reviewer,'reviewer',120)
def hash_obj(obj):return hashlib.sha256(core.dump(obj).encode()).hexdigest()
def tables(c):
    c.execute('CREATE TABLE IF NOT EXISTS qa_releases(id TEXT PRIMARY KEY, project TEXT NOT NULL, state TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS qa_release_events(id TEXT PRIMARY KEY, release_id TEXT NOT NULL, time TEXT NOT NULL, event TEXT NOT NULL, state TEXT NOT NULL)')
def load(c,pid,rid):
    tables(c);r=c.execute('SELECT state FROM qa_releases WHERE id=? AND project=?',(rid,pid)).fetchone()
    if not r:raise core.CoreError(404,'Release not found')
    return json.loads(r['state'])
def save(c,r,event):
    r['version']+=1;c.execute('INSERT OR REPLACE INTO qa_releases VALUES(?,?,?)',(r['id'],r['project'],core.dump(r)))
    c.execute('INSERT INTO qa_release_events VALUES(?,?,?,?,?)',(core.uid(),r['id'],core.now(),event,core.dump(r)))
    return r
def change(c,pid,rid,b):
    c.execute('BEGIN IMMEDIATE');r=load(c,pid,rid);core.require_version(r,b);return r
def list_releases(pid):
    with core.db() as c:
        core.load(c,pid);tables(c);return [json.loads(x['state']) for x in c.execute('SELECT state FROM qa_releases WHERE project=? ORDER BY rowid DESC',(pid,))]
def get(pid,rid):
    with core.db() as c:return load(c,pid,rid)
def history(pid,rid):
    with core.db() as c:
        load(c,pid,rid);return [dict(x) for x in c.execute('SELECT id,time,event FROM qa_release_events WHERE release_id=? ORDER BY time DESC',(rid,))]
def create(pid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        tables(c);c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);core.require_version(s,{'version':b.get('project_version')})
        req={x['id']:x for x in s['project']['requirements'] if not x['id'].startswith('AUDIT-')}
        ids=b.get('requirements',list(req));critical=b.get('critical_requirements',ids)
        require(isinstance(ids,list) and bool(ids) and len(ids)==len(set(ids)) and set(ids)<=set(req),'Select existing in-scope requirements')
        require(isinstance(critical,list) and len(set(critical))==len(critical) and set(critical)<=set(ids),'Critical requirements must be in scope')
        excluded=b.get('exclusions',{});require(isinstance(excluded,dict) and set(excluded)==set(req)-set(ids),'Record a reason for every excluded requirement')
        for v in excluded.values():text(v,'exclusion reason')
        case_exclusions=b.get('case_exclusions',{});candidate={x['id'] for x in s['catalog']['cases'] if x.get('status')=='active' and not x.get('audit') and set(x.get('requirements',{}))&set(ids)}
        require(isinstance(case_exclusions,dict) and set(case_exclusions)<=candidate,'Only in-scope cases may be excluded')
        for v in case_exclusions.values():text(v,'case exclusion reason')
        required_gates=b.get('required_gates',['ui-ux','performance','rollback','security'])
        require(isinstance(required_gates,list) and len(set(required_gates))==len(required_gates) and all(x in {'ui-ux','performance','rollback','security','migration','uat','reconciliation'} for x in required_gates),'Select known release gates')
        from datetime import date
        target_date=text(b.get('target_date'),'target date',30);date.fromisoformat(target_date)
        r={'id':core.uid(),'project':pid,'name':text(b.get('name'),'release name',160),'owner':text(b.get('owner'),'owner',120),'target_date':target_date,'version':0,'reviewer':reviewer,'created':core.now(),'requirements':[req[x] for x in ids],'critical_requirements':critical,'exclusions':excluded,'scope_digest':hash_obj(req),'case_exclusions':case_exclusions,'required_gates':required_gates,'cycles':{},'defects':{},'risks':{},'gate_attestations':{},'instability_reviews':{},'effort_records':[],'assessments':[]}
        # Existing releases are not retroactively gated. New releases on mapped projects must bind reviewed coverage.
        import business_coverage as bc
        bc.tables(c)
        require(type(b.get('business_coverage_required',False)) is bool,'Business coverage requirement must be boolean')
        r['business_coverage_required']=bool(b.get('business_coverage_required') or bc.current(c,pid))
        r['business_coverage_binding']=None
        return save(c,r,'Release scope frozen')
def bind_coverage(pid,rid,b):
    """Freeze reviewed design coverage in the release record using canonical P1/P2 service."""
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    import business_coverage as bc
    with core.db() as c:
        r=change(c,pid,rid,b);bc.tables(c);s=core.load(c,pid);m=bc.current(c,pid)
        require(m is not None,'Create and review a business coverage map first')
        report=bc.calculate(c,pid,s,m,bc.last_review(c,pid,m['revision']))
        require(b.get('revision')==report['revision'] and b.get('fingerprint')==report['fingerprint'] and b.get('review_id')==report['review_id'],'Coverage changed; review exact current scope')
        require(report['assessment']=='READY FOR HUMAN REVIEW','Resolve scope and critical/high design gaps before binding coverage')
        # A release must represent each of its frozen requirements in the reviewed map.
        # Map-level exclusions cannot silently override release scope.
        mapped={k for o in report['obligations'] if o['applicability']=='applicable' for k in o['requirements']}
        require(all(x['id'] in mapped for x in r['requirements']),'Release requirements missing from applicable business obligations')
        require(all(not (o['applicability']=='applicable' and set(o['requirements']) & set(r['critical_requirements']) and not o['design']) for o in report['obligations']),'Critical release requirement has a missing design obligation')
        binding={'revision':report['revision'],'fingerprint':report['fingerprint'],'review_id':report['review_id'],
                 'digest':bc.hash_obj(report),'snapshot':report,'reviewer':reviewer,'time':core.now(),
                 'note':text(b.get('note'),'coverage binding rationale')}
        r['business_coverage_required']=True;r['business_coverage_binding']=binding
        save(c,r,'Business coverage scope bound');return {'revision':binding['revision'],'review_id':binding['review_id'],'digest':binding['digest']}

def coverage_gate(c,r,anchor):
    """Re-evaluate the frozen design gate. Never substitutes for run/deployment evidence."""
    if not r.get('business_coverage_required'):
        return {'required':False,'status':'NOT ASSESSED','issues':[],'note':'Legacy or unmapped release; no business completeness claim'}
    import business_coverage as bc
    bc.tables(c);m=bc.current(c,r['project']);binding=r.get('business_coverage_binding')
    def blocked(reason):
        return {'required':True,'status':'REVIEW REQUIRED','issues':[reason],'note':'Business design gate; not execution or deployment approval'}
    if not m or not binding:return blocked('Business coverage binding required')
    d=bc.calculate(c,r['project'],anchor,m,bc.last_review(c,r['project'],m['revision']))
    if any(d[k]!=binding[k] for k in ('revision','fingerprint','review_id')):return blocked('Business coverage binding stale; re-review and bind')
    if bc.hash_obj(binding['snapshot'])!=binding['digest']:return blocked('Business coverage snapshot integrity mismatch')
    if d['assessment']!='READY FOR HUMAN REVIEW':return blocked('Business scope or critical/high design coverage unresolved')
    applicable=[o for o in d['obligations'] if o['applicability']=='applicable']
    mapped={k for o in applicable for k in o['requirements']}
    if any(x['id'] not in mapped for x in r['requirements']):return blocked('Release requirement missing from business map')
    if any(set(o['requirements']) & set(r['critical_requirements']) and not o['design'] for o in applicable):return blocked('Critical release requirement design coverage unresolved')
    # Check every adequate link of critical/high obligations relevant to this release.
    # Unlinked critical/high obligations are included conservatively.
    scope={x['id'] for x in r['requirements']}
    needed={o['id'] for o in applicable if (o['risk'] in ('critical','high') or set(o['requirements']) & set(r['critical_requirements'])) and (not o['requirements'] or set(o['requirements']) & scope)}
    links=[x for x in d['mappings'] if x['adequate'] and x['obligation_id'] in needed]
    # Anchor maps do not prove equivalence of resolved environment-specific cases.
    # Require exact current case/dataset plans in at least one active anchor cycle.
    planned=set()
    for cy in r['cycles'].values():
        if cy.get('superseded_by') or cy['target_project']!=r['project']:continue
        for case_id,p in cy['planned'].items():
            for ds in p['datasets']:planned.add((case_id,p['digest'],ds))
    current=bc.case_digests(anchor)
    missing=[{'case_id':x['case_id'],'dataset':ds,'obligation_id':x['obligation_id']} for x in links for ds in x['datasets'] if (x['case_id'],current.get(x['case_id']),ds) not in planned]
    return {'required':True,'status':'REVIEW REQUIRED' if missing else 'PASS','design_status':'PASS','issues':['Required business assertion cases/datasets not planned in exact anchor cycle'] if missing else [],
            'revision':d['revision'],'review_id':d['review_id'],'metrics':d['metrics']['obligations'],'missing_plans':missing,
            'note':'Design and plan gate only. Existing attached run/deployment and requirement evidence gates remain mandatory.'}

def coverage_evidence_gate(c,r,anchor,design):
    """Use P1 assertion evaluation with only explicitly attached compatible cycle runs."""
    if not design['required'] or design['status']!='PASS':
        return {'status':'NOT ASSESSED','missing':[]}
    import business_coverage as bc
    snapshot=r['business_coverage_binding']['snapshot']
    scope={x['id'] for x in r['requirements']}
    needed={o['id'] for o in snapshot['obligations'] if o['applicability']=='applicable' and (o['risk'] in ('critical','high') or set(o['requirements']) & set(r['critical_requirements'])) and (not o['requirements'] or set(o['requirements']) & scope)}
    if not needed:return {'status':'NOT APPLICABLE','missing':[],'checked_links':0,'note':'No critical/high or critical-requirement obligations in release scope'}
    cases=bc.cases_of(anchor);approved=set(core.valid_approvals(anchor))
    missing=[];checked=0
    for cy in r['cycles'].values():
        if cy.get('superseded_by') or cy['target_project']!=r['project']:continue
        rows,_,issues=latest(c,cy)
        for link in snapshot['mappings']:
            case=cases.get(link['case_id'])
            if not link['adequate'] or link['obligation_id'] not in needed or not case or case['id'] not in cy['planned']:continue
            datasets=[ds for ds in link['datasets'] if ds in cy['planned'][case['id']]['datasets']]
            if not datasets:continue
            checked+=len(datasets)
            attempts={}
            for ds in datasets:
                obs=rows.get((case['id'],ds))
                if not obs or issues or obs['status']!='PASS':continue
                d=stored_run(c,r['project'],obs['run'])
                results=[x for x in d.get('results',[]) if x.get('id')==case['id'] and x.get('dataset')==ds and x.get('revision')==case['revision']]
                if len(results)==1:
                    attempts[(case['id'],ds)]={'run':d['id'],'compatible':compatible(cy,d),'complete':d['status']=='completed','result':results[0]}
            _,_,evidence=bc._evidence({**link,'datasets':datasets},case,attempts,case['id'] in approved and core.case_digest(anchor['project'],case)==cy['planned'][case['id']]['digest'])
            for item in evidence:
                if not item['verified']:missing.append({'cycle_id':cy['id'],'obligation_id':link['obligation_id'],'case_id':case['id'],'assertion':link['assertion'],'dataset':item['dataset'],'run':item['run']})
    return {'status':'PASS' if checked and not missing else 'UNRESOLVED','checked_links':checked,'missing':missing,
            'note':'Only attached compatible cycle evidence; no unbound build-wide pass reuse.'}

def cycle_project(c,anchor,pid):
    a=core.load(c,anchor);s=core.load(c,pid)
    if pid!=anchor:
        marker=s.get('managed_environment',{});require(bool(marker),'Cycle target must be the release project or its managed execution profile')
        from environments import group
        require(group(c,marker['group'])['master_project']==anchor,'Cycle profile belongs to another master')
    return s
def provenance(b):
    p=b.get('provenance');require(isinstance(p,dict) and set(p)=={'deployment_id','artifact_sha256','source','observed_at','reviewer'},'Deployment provenance fields required')
    for k in ('deployment_id','source','observed_at','reviewer'):text(p[k],k)
    require(bool(re.fullmatch('[0-9a-f]{64}',str(p['artifact_sha256']))),'Artifact SHA-256 required')
    return {**p,'verification':'OPERATOR ATTESTED; deployment not independently verified'}
def add_cycle(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);target=b.get('target_project',pid);s=cycle_project(c,pid,target);require(s['version']==b.get('target_version'),'Target changed; reload target project')
        req={x['id']:x for x in s['project']['requirements']};require(all(req.get(x['id'])==x for x in r['requirements']),'Release requirement scope changed; create a revised release')
        kind=b.get('kind');require(kind in KINDS,'Unknown test cycle type')
        cases={x['id']:x for x in s['catalog']['cases'] if x.get('status')=='active' and not x.get('audit')}
        ids=b.get('case_ids');require(isinstance(ids,list) and bool(ids) and len(ids)==len(set(ids)) and set(ids)<=set(cases),'Choose unique active functional cases')
        scope={x['id']:x['revision'] for x in r['requirements']};require(all(any(scope.get(k)==v for k,v in cases[i]['requirements'].items()) for i in ids),'Case does not map to release scope');require(not set(ids)&set(r['case_exclusions']),'Excluded case cannot be planned without a revised release')
        # Every selected case/dataset is mandatory; no hidden automatic omission.
        planned={i:{'digest':core.case_digest(s['project'],cases[i]),'revision':cases[i]['revision'],'requirements':cases[i]['requirements'],'priority':cases[i].get('priority','Medium'),'datasets':[d for d,_ in variants(cases[i])],'automation':cases[i]['automation'],'title':cases[i]['title']} for i in ids}
        assignments=b.get('assignments',{});require(isinstance(assignments,dict) and set(assignments)<=set(ids),'Case assignments must belong to cycle')
        for v in assignments.values():text(v,'case owner',120)
        cycle={'id':core.uid(),'name':text(b.get('name'),'cycle name',160),'kind':kind,'owner':text(b.get('owner'),'cycle owner',120),'reviewer':reviewer,'target_project':target,'environment':s['project']['environment'],'profile':(s.get('managed_environment') or {}).get('profile'),'build':text(b.get('build'),'build',200),'provenance':provenance(b),'planned':planned,'assignments':assignments,'runs':[],'created':core.now(),'superseded_by':None}
        r['cycles'][cycle['id']]=cycle;save(c,r,'Cycle scope frozen');return cycle

def cycle(r,cid):
    require(cid in r['cycles'],'Unknown cycle');return r['cycles'][cid]
def stored_run(c,pid,rid):
    row=c.execute('SELECT * FROM runs WHERE project=? AND id=?',(pid,rid)).fetchone();require(row is not None,'Run does not belong to cycle target')
    return {**json.loads(row['data']),'status':row['status'],'time':row['time']}
def compatible(cy,d):
    if d.get('build')!=cy['build'] or d.get('environment')!=cy['environment'] or d.get('environment_profile')!=cy['profile']:return False
    snap=d.get('snapshot',{});p=snap.get('project');cases={x['id']:x for x in snap.get('catalog',{}).get('cases',[])}
    return bool(p and d.get('selected') and all(i in cy['planned'] and i in cases and core.case_digest(p,cases[i])==cy['planned'][i]['digest'] for i in d['selected']))
def attach(pid,rid,cid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);cy=cycle(r,cid);d=stored_run(c,cy['target_project'],b.get('run_id'))
        require(not cy.get('superseded_by'),'Superseded cycle is immutable');require(d['status'] in ('completed','interrupted'),'Wait until the run is finalized')
        require(compatible(cy,d),'Run build, target or reviewed case snapshot differs from cycle')
        bound=d.get('release_context')
        if bound:require(bound.get('release_id')==r['id'] and bound.get('cycle_id')==cy['id'] and bound.get('provenance')==cy['provenance'],'Run was initiated for another release/cycle or deployment')
        require(b.get('deployment_id')==cy['provenance']['deployment_id'] and b.get('artifact_sha256')==cy['provenance']['artifact_sha256'],'Confirm exact deployment identity from authoritative evidence')
        require(not any(x['id']==d['id'] for x in cy['runs']),'Run already attached')
        require(d['time']>=cy['created'],'Run predates frozen cycle; create a cycle before execution')
        cy['runs'].append({'id':d['id'],'reviewer':reviewer,'attested_at':core.now(),'source':text(b.get('source'),'deployment/evidence source'),'hash':hash_obj(d),'time':d['time']});save(c,r,'Run evidence attached');return cy

def latest(c,cy):
    rows={};series=defaultdict(list);issues=[]
    for a in sorted(cy['runs'],key=lambda x:(x['time'],x['id'])):
        try:d=stored_run(c,cy['target_project'],a['id'])
        except core.CoreError:issues.append('Missing attached run');continue
        if hash_obj(d)!=a['hash'] or not compatible(cy,d):issues.append('Attached run integrity/scope mismatch');continue
        for i in d['selected']:
            for ds in cy['planned'][i]['datasets']:
                key=(i,ds);obs=[x for x in d.get('results',[]) if x.get('id')==i and x.get('dataset')==ds and x.get('revision')==cy['planned'][i]['revision']]
                status='BLOCKED' if d['status']!='completed' else obs[0]['status'] if len(obs)==1 else 'NOT RUN' if not obs else 'INCONCLUSIVE'
                if status not in ('PASS','FAIL','BLOCKED','NOT RUN','INCONCLUSIVE','PARTIAL','REVIEW REQUIRED'):status='INCONCLUSIVE'
                row={'case_id':i,'dataset':ds,'status':status,'run':d['id'],'time':d['time'],'digest':cy['planned'][i]['digest'],'build':cy['build'],'deployment_id':cy['provenance']['deployment_id'],'artifact_sha256':cy['provenance']['artifact_sha256']}
                rows[key]=row;series[key].append(row)
    return rows,series,issues

def defect(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);cy=cycle(r,b.get('cycle_id'));_,series,issues=latest(c,cy);require(not issues,'Attached evidence integrity issue')
        key=(b.get('case_id'),b.get('dataset'));obs=next((x for x in series.get(key,[]) if x['run']==b.get('run_id') and x['status']=='FAIL'),None)
        require(obs is not None,'Defect requires actual attached failing instance')
        require(b.get('severity') in SEVERITIES,'Choose defect severity')
        require(not any(x['original']['run']==obs['run'] and x['original']['case_id']==key[0] and x['original']['dataset']==key[1] for x in r['defects'].values()),'Defect already recorded for this evidence')
        d={'id':core.uid(),'title':text(b.get('title'),'defect title',200),'severity':b['severity'],'owner':text(b.get('owner'),'defect owner',120),'status':'OPEN','original':{**obs,'target_project':cy['target_project'],'cycle_id':cy['id']},'events':[{'status':'OPEN','reviewer':reviewer,'time':core.now(),'note':text(b.get('note'),'reproduction/business impact')} ]}
        r['defects'][d['id']]=d;save(c,r,'Defect logged');return d

def transition(pid,rid,did,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'));status=b.get('status');note=text(b.get('note'),'transition rationale')
    allowed={'OPEN':{'CONFIRMED','REJECTED'},'CONFIRMED':{'IN PROGRESS','REJECTED'},'IN PROGRESS':{'READY FOR RETEST'},'READY FOR RETEST':{'CLOSED','REOPENED'},'REOPENED':{'IN PROGRESS'},'CLOSED':{'REOPENED'},'REJECTED':{'OPEN'}}
    with core.db() as c:
        r=change(c,pid,rid,b);require(did in r['defects'],'Unknown defect');d=r['defects'][did];require(status in allowed[d['status']],'Invalid defect state transition');event={'status':status,'reviewer':reviewer,'time':core.now(),'note':note}
        if status in ('CLOSED','REOPENED'):
            cy=cycle(r,b.get('cycle_id'));o=d['original'];require(cy['target_project']==o['target_project'],'Retest must target the same execution profile')
            require(cy['provenance']['deployment_id']!=o['deployment_id'] or cy['provenance']['artifact_sha256']!=o['artifact_sha256'] or status=='REOPENED','Closure requires new reviewed deployment evidence')
            rows,_,issues=latest(c,cy);obs=rows.get((o['case_id'],o['dataset']));require(not issues and obs and obs['run']==b.get('run_id') and obs['digest']==o['digest'] and obs['time']>o['time'] and obs['status']==('PASS' if status=='CLOSED' else 'FAIL'),'Retest needs a later compatible attached result with required outcome')
            event['retest']={**obs,'cycle_id':cy['id']}
        d['status']=status;d['events'].append(event);save(c,r,'Defect '+status);return d

def risk(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);require(b.get('severity') in SEVERITIES,'Choose risk severity');status=b.get('status','OPEN');require(status in ('OPEN','MITIGATED','ACCEPTED'),'Unknown risk state');key=b.get('id') or core.uid()
        require(key not in r['risks'] or b.get('id')==key,'Risk ID mismatch')
        if b.get('id'):require(key in r['risks'],'Unknown risk')
        require(status!='ACCEPTED' or b['severity'] not in ('Critical','High'),'Critical/high risks cannot be waived in this local manager')
        entry={'id':key,'title':text(b.get('title'),'risk title',200),'severity':b['severity'],'owner':text(b.get('owner'),'risk owner',120),'status':status,'mitigation':text(b.get('mitigation'),'mitigation/next action'),'reviewer':reviewer,'time':core.now()}
        if status=='ACCEPTED':entry['expiry']=text(b.get('expiry'),'expiry date',30);from datetime import date;require(date.fromisoformat(entry['expiry'])>=date.today(),'Risk acceptance expired')
        r['risks'][key]=entry;save(c,r,'Risk reviewed');return entry

def gate(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);cy=cycle(r,b.get('cycle_id'));require(not cy.get('superseded_by'),'Superseded cycle is immutable');require(b.get('gate') in r['required_gates'],'Gate not selected for release');require(b.get('status') in ('PASS','FAIL','BLOCKED'),'Gate needs explicit evidence outcome');require(b.get('gate')!='performance' or b.get('status')!='PASS','Performance pass must come from existing budget evidence, not manual override')
        # Manual attestation is a record, not an automated scanner result. Link to an actual reviewed artifact/source.
        g={'cycle_id':cy['id'],'gate':b['gate'],'status':b['status'],'source':text(b.get('source'),'evidence reference'),'reviewer':reviewer,'time':core.now(),'cycle_digest':hash_obj(cy)}
        r['gate_attestations'][cy['id']+':'+b['gate']]=g;save(c,r,'Gate evidence reviewed');return g

def collect(c,r):
    anchor=core.load(c,r['project']);req={x['id']:x for x in anchor['project']['requirements'] if not x['id'].startswith('AUDIT-')};scope_current=hash_obj(req)==r['scope_digest']
    required={x['id']:[] for x in r['requirements']};rows=[];cycles=[];gates=[];issues=[];instability=[]
    for cy in r['cycles'].values():
        if cy.get('superseded_by'):continue
        result,series,err=latest(c,cy);issues.extend(err);s=cycle_project(c,r['project'],cy['target_project']);current={x['id']:x for x in s['catalog']['cases'] if x.get('status')=='active'};approved=set(core.valid_approvals(s))
        from environments import check
        try:check(c,s)
        except core.CoreError:err.append('Environment review required')
        if err:issues.extend(err)
        local=[]
        for i,p in cy['planned'].items():
            valid=i in current and i in approved and core.case_digest(s['project'],current[i])==p['digest'] and not err and scope_current
            for ds in p['datasets']:
                obs=result.get((i,ds));status='REVIEW REQUIRED' if not valid else obs['status'] if obs else 'NOT RUN'
                row={'cycle_id':cy['id'],'cycle':cy['name'],'profile':cy['profile'] or cy['environment'],'build':cy['build'],'case_id':i,'title':p['title'],'dataset':ds,'status':status,'priority':p['priority'],'owner':cy.get('assignments',{}).get(i,cy['owner']),'run':obs['run'] if obs else None};local.append(row);rows.append(row)
                for k,v in p['requirements'].items():
                    if k in required and req.get(k,{}).get('revision')==v:required[k].append(status)
                hist=series.get((i,ds),[]);outcomes={x['status'] for x in hist};
                if {'PASS','FAIL'}<=outcomes:
                    key=hash_obj([cy['id'],i,ds]);review=r.get('instability_reviews',{}).get(key,{});instability.append({'cycle_id':cy['id'],'cycle':cy['name'],'case_id':i,'dataset':ds,'attempts':len(hist),'reviewed':review.get('evidence_digest')==hash_obj(hist),'note':'Mixed outcomes in same attested deployment; investigate, not confirmed flaky'})
        counts=dict(Counter(x['status'] for x in local));cycles.append({'id':cy['id'],'name':cy['name'],'kind':cy['kind'],'owner':cy['owner'],'build':cy['build'],'profile':cy['profile'] or cy['environment'],'provenance':cy['provenance'],'counts':counts,'planned':len(local)})
        for g in r['required_gates']:
            record=r['gate_attestations'].get(cy['id']+':'+g);st=record['status'] if record and record['cycle_digest']==hash_obj(cy) and not err and scope_current else 'REVIEW REQUIRED' if record else 'NOT RUN'
            source=record.get('source') if record else None
            if g in ('ui-ux','performance') and not err and scope_current and st!='FAIL':
                # Existing evidence engines retain their own independent mandatory checks.
                if g=='performance':
                    from quality_performance import evaluate
                    budget=[v for v in evaluate(s,cy['build'])['rows'] if v['required']]
                    st='PASS' if budget and all(v['status']=='PASS' for v in budget) else 'FAIL' if any(v['status']=='FAIL' for v in budget) else 'NOT RUN'
                    source='Current reviewed page/device budget evidence'
                else:
                    # Gate PASS requires both a reviewed reference and current audit readiness.
                    from ui_audit import score
                    if not s.get('ui_audit',{}).get('plan'):st='NOT RUN'
                    else:
                        verdict=score(cy['target_project'],cy['build'])['verdict']
                        st='FAIL' if verdict=='Release blocked' else 'PASS' if verdict=='Ready for release approval' and st=='PASS' else 'NOT RUN'
                    source=record.get('source') if record else 'Reviewed current UI/UX audit report required'
            gates.append({'cycle':cy['name'],'gate':g,'status':st,'source':source,'note':'Current audit/budget evidence or human evidence attestation'})
    reqrows=[]
    for item in r['requirements']:
        sts=required[item['id']];reqrows.append({'id':item['id'],'title':item['title'],'revision':item['revision'],'critical':item['id'] in r['critical_requirements'],'instances':len(sts),'verified':bool(sts) and all(x=='PASS' for x in sts),'status':'UNCOVERED' if not sts else 'VERIFIED' if all(x=='PASS' for x in sts) else 'UNRESOLVED'})
    candidate={x['id'] for x in anchor['catalog']['cases'] if x.get('status')=='active' and not x.get('audit') and set(x.get('requirements',{}))&set(required)};planned={x['case_id'] for x in rows};unplanned=sorted(candidate-planned-set(r['case_exclusions']));counts=dict(Counter(x['status'] for x in rows));hard_defects=[d for d in r['defects'].values() if d['status'] not in ('CLOSED','REJECTED') and d['severity'] in ('Critical','High')];open_risks=[d for d in r['risks'].values() if d['status']=='OPEN' and d['severity'] in ('Critical','High')]
    from datetime import date
    expired=[d for d in r['risks'].values() if d['status']=='ACCEPTED' and date.fromisoformat(d['expiry'])<date.today()]
    # A failure remains unresolved even if a separate later cycle passes. Never silently supersede cycles.
    blockers=[]
    business=coverage_gate(c,r,anchor)
    if business['required'] and business['status']!='PASS':blockers.extend(business['issues'])
    business['evidence']=coverage_evidence_gate(c,r,anchor,business)
    if business['required'] and business['status']=='PASS' and business['evidence']['status'] not in ('PASS','NOT APPLICABLE'):blockers.append('Required business assertion evidence unresolved')
    if not scope_current:blockers.append('Release requirement scope stale')
    if issues:blockers.append('Attached evidence integrity issue')
    if not cycles:blockers.append('No planned cycle')
    if unplanned:blockers.append('In-scope active cases not planned or explicitly excluded')
    if any(not x['verified'] for x in reqrows):blockers.append('Unverified or uncovered requirements')
    if any(x['status']!='PASS' for x in rows):blockers.append('Required instances unresolved')
    if any(x['status']!='PASS' for x in gates):blockers.append('Required release gates unresolved')
    if hard_defects:blockers.append('Open critical/high defects')
    if any(not v['reviewed'] for v in instability):blockers.append('Mixed pass/fail attempts require independent investigation')
    if open_risks or expired:blockers.append('Open critical/high or expired accepted risks')
    return {'release':r['name'],'release_id':r['id'],'version':r['version'],'owner':r['owner'],'target_date':r['target_date'],'cycles':cycles,'superseded_cycles':[{'id':v['id'],'name':v['name'],'superseded_by':v['superseded_by']} for v in r['cycles'].values() if v.get('superseded_by')],'unplanned_cases':unplanned,'case_exclusions':r['case_exclusions'],'requirement_exclusions':r['exclusions'],'rows':rows,'counts':counts,'requirements':reqrows,'gates':gates,'defects':list(r['defects'].values()),'risks':list(r['risks'].values()),'effort_records':r.get('effort_records',[]),'instability':instability,'blockers':blockers,'business_coverage':business,'assessment':'NO-GO' if hard_defects or counts.get('FAIL') or any(x['status']=='FAIL' for x in gates) else 'INSUFFICIENT EVIDENCE' if blockers else 'READY FOR HUMAN REVIEW','provenance_note':'Deployment identity and gate evidence are operator attestations, not independently verified system identity.'}
def report(pid,rid):
    with core.db() as c:
        tables(c);c.execute('BEGIN');return collect(c,load(c,pid,rid))
def assess(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);result=collect(c,r);decision=b.get('decision');require(decision in ('GO','NO-GO','INSUFFICIENT EVIDENCE'),'Record explicit release recommendation')
        require(decision!='GO' or result['assessment']=='READY FOR HUMAN REVIEW','Unresolved blockers prevent GO')
        a={'decision':decision,'reviewer':reviewer,'time':core.now(),'rationale':text(b.get('rationale'),'assessment rationale'),'evidence_digest':hash_obj(result),'snapshot':result,'note':'Local reviewer recommendation; not deployment approval'};r['assessments'].append(a);save(c,r,'Release assessment recorded');return a

def supersede(pid,rid,cid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'));note=text(b.get('note'),'supersession rationale')
    with core.db() as c:
        r=change(c,pid,rid,b);old=cycle(r,cid);new=cycle(r,b.get('replacement'));require(old['id']!=new['id'] and not old.get('superseded_by') and not new.get('superseded_by'),'Choose two current distinct cycles')
        require(old['target_project']==new['target_project'] and old['kind']==new['kind'] and new['created']>old['created'],'Replacement must be later, same target and cycle type')
        require(old['provenance']['artifact_sha256']!=new['provenance']['artifact_sha256'],'Replacement requires a new deployment artifact')
        require(set(old['planned'])<=set(new['planned']) and all(old['planned'][i]['digest']==new['planned'][i]['digest'] for i in old['planned']),'Replacement must preserve the exact prior scope')
        result,_,issues=latest(c,new);require(not issues and all(result.get((i,d),{}).get('status')=='PASS' for i,p in new['planned'].items() for d in p['datasets']),'Replacement must have complete passing attached evidence')
        old['superseded_by']=new['id'];old['supersession']={'reviewer':reviewer,'note':note,'time':core.now()};save(c,r,'Earlier deployment cycle superseded with preserved evidence');return old

def run_cycle(pid,rid,cid,b):
    confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=load(c,pid,rid);core.require_version(r,b);cy=cycle(r,cid);require(not cy.get('superseded_by'),'Superseded cycle is immutable')
        s=cycle_project(c,pid,cy['target_project']);cases={x['id']:x for x in s['catalog']['cases']};ids=b.get('ids',list(cy['planned']))
        require(isinstance(ids,list) and bool(ids) and len(set(ids))==len(ids) and set(ids)<=set(cy['planned']),'Select cases from reviewed cycle only')
        require(all(i in cases and core.case_digest(s['project'],cases[i])==cy['planned'][i]['digest'] for i in ids),'Cycle case snapshot stale')
        require(b.get('deployment_id')==cy['provenance']['deployment_id'] and b.get('artifact_sha256')==cy['provenance']['artifact_sha256'],'Review current deployment identity before execution')
        target=s['id'];build=cy['build'];version=s['version'];binding={'anchor':pid,'release_id':rid,'cycle_id':cid,'release_version':r['version'],'deployment_id':b['deployment_id'],'artifact_sha256':b['artifact_sha256'],'coverage_diagnostic':b.get('coverage_diagnostic') is True,'diagnostic_reason':b.get('diagnostic_reason')}
    result=core.start_run(target,{'version':version,'build':build,'ids':ids,'confirm':True,'synthetic_confirm':b.get('synthetic_confirm') is True,'evidence':b.get('evidence') is True,'workers':b.get('workers',1),'release_binding':binding},synchronous=True)
    d=core.run_detail(target,result['id']);return {'run_id':d['id'],'status':d['status'],'results':d['results'],'note':'Review actual deployment/run evidence, then attach explicitly. No automatic release acceptance.'}


def review_instability(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);cy=cycle(r,b.get('cycle_id'));_,series,issues=latest(c,cy);i=b.get('case_id');ds=b.get('dataset');hist=series.get((i,ds),[])
        require(not cy.get('superseded_by') and not issues and {'PASS','FAIL'}<={x['status'] for x in hist},'Choose actual mixed pass/fail evidence')
        require(hist[-1]['status']=='PASS','Latest selected attempt must pass; diagnosis does not override failure')
        require(b.get('cause') in ('harness','environment','fixture','resolved transient'),'Review demonstrated cause; unresolved application defects require defect lifecycle')
        entry={'cycle_id':cy['id'],'case_id':i,'dataset':ds,'reviewer':reviewer,'cause':b['cause'],'note':text(b.get('note'),'independent investigation and retest rationale'),'source':text(b.get('source'),'evidence reference'),'time':core.now(),'evidence_digest':hash_obj(hist)}
        r.setdefault('instability_reviews',{})[hash_obj([cy['id'],i,ds])]=entry;save(c,r,'Mixed attempt investigation recorded');return entry


def validate_run_binding(c,pid,s,binding,ids,build):
    require(isinstance(binding,dict),'Reviewed release binding required')
    r=load(c,binding.get('anchor'),binding.get('release_id'));require(r['version']==binding.get('release_version'),'Release changed before execution; reload')
    cy=cycle(r,binding.get('cycle_id'));require(not cy.get('superseded_by') and cy['target_project']==pid and cy['build']==build,'Execution differs from frozen cycle')
    require(binding.get('deployment_id')==cy['provenance']['deployment_id'] and binding.get('artifact_sha256')==cy['provenance']['artifact_sha256'],'Deployment attestation differs')
    cases={x['id']:x for x in s['catalog']['cases']};require(all(i in cy['planned'] and i in cases and cy['planned'][i]['digest']==core.case_digest(s['project'],cases[i]) for i in ids),'Case scope differs from frozen cycle')
    gate=coverage_gate(c,r,core.load(c,r['project']))
    diagnostic=binding.get('coverage_diagnostic') is True
    if gate['required'] and gate['status']!='PASS':
        require(diagnostic and set(ids)<set(cy['planned']),'Business coverage review/plan required; only explicitly scoped diagnostic subset may run')
        text(binding.get('diagnostic_reason'),'diagnostic scope rationale')
    return {'release_id':r['id'],'cycle_id':cy['id'],'release_version':r['version'],'provenance':copy.deepcopy(cy['provenance']),'coverage_diagnostic':diagnostic,'diagnostic_reason':binding.get('diagnostic_reason') if diagnostic else None,'note':'Operator-attested deployment identity at execution; review post-run before attaching.'}

def effort(pid,rid,b):
    reviewer=confirmed(b.get('reviewer'),b.get('confirm'))
    with core.db() as c:
        r=change(c,pid,rid,b);cy=cycle(r,b.get('cycle_id'));require(not cy.get('superseded_by'),'Current cycle required')
        fields=('manual_baseline_minutes','setup_minutes','automation_wall_minutes','maintenance_minutes','manual_review_minutes')
        import math
        require(all(type(b.get(k)) in (int,float) and math.isfinite(b[k]) and 0<=b[k]<=1000000 for k in fields),'Nonnegative bounded effort minutes required')
        require(not any(v['cycle_id']==cy['id'] for v in r.get('effort_records',[])),'One reviewed effort observation per cycle; keep corrections in a revised release')
        require(bool(cy['runs']),'Attach actual cycle runs before effort review')
        values={k:b[k] for k in fields};actual=sum(values[k] for k in fields if k!='manual_baseline_minutes');entry={'cycle_id':cy['id'],**values,'total_observed_minutes':actual,'difference_vs_manual_baseline':values['manual_baseline_minutes']-actual,'reviewer':reviewer,'time':core.now(),'source':text(b.get('source'),'measured or independently reviewed effort source'),'note':'Operator supplied effort observations, not automatic economic ROI or cash savings'}
        r.setdefault('effort_records',[]).append(entry);save(c,r,'Cycle effort reviewed');return entry
