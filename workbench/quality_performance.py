"""Independent page/device lab budgets and conservative historical comparison."""
import math
import core
from ui_lighthouse import CATEGORIES,METRICS


def configure(pid,rows,reviewer,confirm,expected_version=None):
    if confirm is not True or not isinstance(reviewer,str) or not reviewer.strip() or not isinstance(rows,list) or not 1<=len(rows)<=100:raise ValueError('Reviewed performance budget list required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid)
        if expected_version is not None:core.require_version(s,{'version':expected_version})
        from environments import check
        check(c,s)
        plan=s.get('ui_audit',{}).get('plan') or {}
        if plan.get('scope_digest')!=core.scope_digest(s['project']):raise ValueError('Current audit plan required')
        # Verify against the observed discovery rather than accepting arbitrary screen IDs.
        rec=c.execute('SELECT data FROM discoveries WHERE project=? AND id=? AND status=?',(pid,plan['discovery'],'completed')).fetchone()
        if not rec:raise ValueError('Current completed discovery required')
        import json
        known={x['id'] for x in json.loads(rec['data'])['screens'] if not x.get('state_path')}
        seen=set()
        for r in rows:
            if set(r)-{'screen_id','device','min_scores','max_metrics','source','required'}:raise ValueError('Unknown performance budget field')
            key=(r.get('screen_id'),r.get('device'))
            if key[0] not in known or key[1] not in ('mobile','desktop') or key in seen:raise ValueError('Unique observed base page/device budget required')
            seen.add(key)
            if not str(r.get('source','')).strip() or type(r.get('required',True)) is not bool:raise ValueError('Independent source and required flag needed')
            for field,keys,maximum in [('min_scores',CATEGORIES,100),('max_metrics',METRICS,1000000)]:
                vals=r.get(field,{})
                if not isinstance(vals,dict) or not set(vals)<=set(keys) or any(type(v) not in (float,int) or not math.isfinite(v) or not 0<=v<=maximum for v in vals.values()):raise ValueError('Invalid numeric lab budget')
            if not r.get('min_scores') and not r.get('max_metrics'):raise ValueError('At least one budget threshold required')
        s['quality_budgets']={'revision':s.get('quality_budgets',{}).get('revision',0)+1,'scope_digest':plan['scope_digest'],'discovery':plan['discovery'],'reviewer':reviewer,'rows':rows,'time':core.now()};core.save(c,pid,s,'Performance budgets reviewed');return s['quality_budgets']


def evaluate(s,build):
    config=s.get('quality_budgets',{});rows=[];current=core.scope_digest(s['project']);plan=s.get('ui_audit',{}).get('plan') or {}
    valid=config.get('scope_digest')==current and config.get('discovery')==plan.get('discovery') and plan.get('scope_digest')==current and not s.get('environment_issues')
    for b in config.get('rows',[]):
        matches=[o for o in s.get('ui_lighthouse',[]) if o['build']==build and o['screen_id']==b['screen_id'] and o['device']==b['device'] and o.get('scope_digest')==current and o.get('discovery')==config.get('discovery')]
        r={'screen_id':b['screen_id'],'device':b['device'],'required':b.get('required',True),'status':'NOT RUN','checks':[],'observation':None}
        if not valid:r['status']='REVIEW REQUIRED'
        elif matches:
            obs=matches[-1];r['observation']=obs['id'];r['status']=obs['status']
            if obs['status']=='MEASURED':
                for field,values,lower in [('scores',b.get('min_scores',{}),True),('lab_metrics',b.get('max_metrics',{}),False)]:
                    for k,limit in values.items():
                        v=obs.get(field,{}).get(k);ok=None if v is None else v>=limit if lower else v<=limit
                        r['checks'].append({'metric':k,'observed':v,'limit':limit,'direction':'min' if lower else 'max','status':'BLOCKED' if ok is None else 'PASS' if ok else 'FAIL'})
                statuses={x['status'] for x in r['checks']};r['status']='FAIL' if 'FAIL' in statuses else 'BLOCKED' if 'BLOCKED' in statuses else 'PASS'
                # Imported observations cannot automatically meet a mandatory budget without trusted provenance.
                if r['status']=='PASS' and obs.get('source')!='local_cli':r['status']='REVIEW REQUIRED'
        rows.append(r)
    return {'build':build,'rows':rows,'note':'Local lab budgets; imported reports need independent review; no field Web Vitals or release sign-off.'}


def compare(s,before,after):
    if before==after:raise ValueError('Select two distinct builds')
    left={};right={}
    for o in s.get('ui_lighthouse',[]):
        if o['build'] in (before,after):
            (left if o['build']==before else right)[(o['screen_id'],o['device'])]=o
    rows=[]
    for k in sorted(set(left)|set(right)):
        a,b=left.get(k),right.get(k);same=bool(a and b and a.get('status')==b.get('status')=='MEASURED' and a.get('scope_digest') and a.get('measurement_profile') and a['measurement_profile'].get('complete') is True and all(a.get(v)==b.get(v) for v in ('scope_digest','device','lighthouse_version','source','measurement_profile')))
        delta={}
        if same:
            for f in ('scores','lab_metrics'):
                for n,v in a.get(f,{}).items():
                    w=b.get(f,{}).get(n)
                    if v is not None and w is not None:delta[n]=round(w-v,4)
        rows.append({'screen_id':k[0],'device':k[1],'before':a.get('id') if a else None,'after':b.get('id') if b else None,'comparable':same,'delta':delta})
    return {'before':before,'after':after,'rows':rows,'note':'Numeric changes only for matching scope, version, measurement settings and source. Lab variability remains; no automatic defect verdict.'}
