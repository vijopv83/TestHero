"""Audit exceptions, confirmed findings and comparable release snapshots."""
import datetime as dt, hashlib, json, re, copy
from pathlib import Path
import core

# Exceptions are recorded, not implicit overrides of mandatory release gates.
# The approved risk applies only to a scoped non-mandatory deviation.
def exception(pid,b,confirm=False):
    required=('build','scope','description','justification','risk_acceptance','owner','approver','expiry','mitigation')
    if confirm is not True or any(not isinstance(b.get(k),str) or not b[k].strip() for k in required):raise ValueError('Complete exception decision and confirmation required')
    if b.get('mandatory') is not False or b.get('legal_or_regulatory') is not False:raise ValueError('Mandatory, legal and regulatory gates cannot be waived')
    expiry=dt.date.fromisoformat(b['expiry'])
    if expiry<dt.datetime.now(dt.timezone.utc).date():raise ValueError('Exception already expired')
    if b['owner']==b['approver']:raise ValueError('Independent exception approver required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);a=s.get('ui_audit')
        if not a or not a.get('plan'):raise ValueError('Audit plan required')
        rec={k:b[k] for k in required};rec.update(id=core.uid(),time=core.now(),scope_revision=a['revision'],status='approved',mandatory=False,legal_or_regulatory=False)
        s.setdefault('ui_exceptions',[]).append(rec);a['gates']={};core.save(c,pid,s,'Nonmandatory audit exception recorded');return rec

def exceptions(s,build):
    today=dt.datetime.now(dt.timezone.utc).date();revision=s.get('ui_audit',{}).get('revision')
    return [{**x,'effective':x['build']==build and x['scope_revision']==revision and dt.date.fromisoformat(x['expiry'])>=today and x['status']=='approved'} for x in s.get('ui_exceptions',[])]

def finding(pid,b,confirm=False):
    import ui_audit as a
    required=('build','case','title','expected','actual','impact','evidence','reviewer','owner','severity')
    if confirm is not True or any(not isinstance(b.get(k),str) or not b[k].strip() for k in required) or b['severity'] not in ('Critical','High','Medium','Low','Cosmetic'):raise ValueError('Human-confirmed finding with evidence and severity required')
    if type(b.get('release_blocking')) is not bool:raise ValueError('Explicit release blocking decision required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);case=next((x for x in s['catalog']['cases'] if x['id']==b['case'] and x.get('audit')),None)
        if not case:raise ValueError('Existing audit case required')
        # Deduplicate same case and normalized title, retain each observed occurrence.
        fid='UI-DEF-'+hashlib.sha256(core.dump([case['id'],b['title'].strip().casefold()]).encode()).hexdigest()[:20]
        reg=s.setdefault('ui_findings',{});old=reg.get(fid);occ={k:b[k] for k in required};occ.update(time=core.now(),revision=case['revision'],release_blocking=b['release_blocking'])
        if old:old['occurrences'].append(occ);old.update(status='open',severity=b['severity'],release_blocking=b['release_blocking']);rec=old
        else:rec={'id':fid,'case':case['id'],'check':case['audit']['check_id'],'status':'open','severity':b['severity'],'release_blocking':b['release_blocking'],'occurrences':[occ],'retests':[]};reg[fid]=rec
        s['ui_audit']['gates']={};core.save(c,pid,s,'UI finding confirmed');return rec

def close(pid,fid,run_id,reviewer,confirm=False):
    if not confirm or not reviewer.strip():raise ValueError('Confirm independent retest review')
    detail=core.run_detail(pid,run_id)
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);rec=s.get('ui_findings',{}).get(fid)
        if not rec or rec['status']!='open':raise ValueError('Open defect required')
        case=next((x for x in s['catalog']['cases'] if x['id']==rec['case']),None);snap=detail.get('snapshot',{});prior=next((x for x in snap.get('catalog',{}).get('cases',[]) if x['id']==rec['case']),None);rows=[x for x in detail.get('results',[]) if x['id']==rec['case']]
        from advanced import variants
        if not case or not prior or case['id'] not in core.valid_approvals(s) or detail.get('completed','')<=rec['occurrences'][-1]['time'] or not rows or len(rows)!=len(variants(case)) or any(r['status']!='PASS' or r.get('revision')!=case['revision'] for r in rows) or core.case_digest(s['project'],case)!=core.case_digest(snap['project'],prior):raise ValueError('Current approved, complete passing retest after finding required')
        rec['status']='closed';rec['retests'].append({'run':run_id,'build':detail['build'],'reviewer':reviewer,'time':core.now()});s['ui_audit']['gates']={};core.save(c,pid,s,'UI defect closed after reviewed retest');return rec

def snapshot(pid,build,confirm=False):
    import ui_audit as a
    if not confirm:raise ValueError('Confirm historical snapshot')
    data=a.score(pid,build);s=core.get(pid);sig=a.hashobj({'checks':s['ui_audit']['checks'],'profiles':s['ui_audit']['profiles'],'exclusions':sorted(s['ui_audit']['exclusions']),'budget':s['ui_audit']['navigation_budget_ms'],'target':s['ui_audit']['accessibility_target'],'plan_ids':sorted(data['plan']['ids'])})
    rec={'id':core.uid(),'build':build,'time':core.now(),'scope_signature':sig,'score':data['score'],'coverage':data['verification_coverage'],'verdict':data['verdict'],'findings':{k:v['status'] for k,v in s.get('ui_findings',{}).items()}}
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');current=core.load(c,pid)
        if current['version']!=s['version']:raise ValueError('Project changed; retry snapshot')
        current.setdefault('ui_history',[]).append(rec);core.save(c,pid,current,'UI audit historical snapshot');return rec

def compare_history(s):
    rows=s.get('ui_history',[]);out=[]
    for i,x in enumerate(rows):
        old=rows[i-1] if i else None;comparable=bool(old and old['scope_signature']==x['scope_signature']);out.append({**x,'comparable_to_previous':comparable,'score_delta':round(x['score']-old['score'],2) if comparable and x['score'] is not None and old['score'] is not None else None})
    return out
