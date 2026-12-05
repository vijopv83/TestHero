"""Explicit per-screen/component/profile state applicability. Decisions never award points."""
import json
import core
import ui_audit as a
from ui_extensions import STATES

MAX_ROWS=20000

def inventory(s,report):
    cfg=a.conf(s);plan=cfg['plan'];rows={}
    if not plan or plan['scope_digest']!=core.scope_digest(s['project']):raise ValueError('Current discovery plan required')
    for screen in report['screens']:
        targets=[('',[])]+[(x['selector'],x.get('frame_path',[])) for x in screen.get('controls',[]) if x.get('selector')]
        for selector,frames in targets:
            for profile in cfg['profiles']:
                row={'screen_id':screen['id'],'account':screen['account'],'selector':selector,'frame_path':frames,'profile':profile,'component_id':a.hashobj([screen['id'],selector]+([frames] if frames else []))[:20]}
                rows[a.hashobj(row)[:24]]=row
                if len(rows)*len(STATES)>MAX_ROWS:raise ValueError('Applicability matrix exceeds 20,000 state slots; narrow scope')
    return rows

def report_for(c,pid,plan):
    row=c.execute('SELECT data FROM discoveries WHERE project=? AND id=?',(pid,plan['discovery'])).fetchone()
    if not row:raise ValueError('Discovery unavailable')
    return json.loads(row['data'])

def signature(s,rows):
    cfg=a.conf(s);return a.hashobj([cfg['revision'],cfg['plan']['discovery'],cfg['plan']['scope_digest'],rows])

def inspect(pid):
    s=core.get(pid);cfg=a.conf(s)
    with core.db() as c: rows=inventory(s,report_for(c,pid,cfg['plan']))
    sig=signature(s,rows);saved=s.get('ui_applicability',{});current=saved.get('signature')==sig
    return {'signature':sig,'states':sorted(STATES),'rows':[{'id':k,**v,'decisions':saved.get('decisions',{}).get(k,{}) if current else {}} for k,v in rows.items()],'saved_current':current,'note':'Decide required (link existing state-obligation case IDs) or not-applicable (reason) for every slot. No automatic pass or exclusion from core score.'}

def save(pid,b,confirm=False):
    if not confirm or not isinstance(b,dict) or not isinstance(b.get('reviewer'),str) or not b['reviewer'].strip():raise ValueError('Independent reviewer and confirmation required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);cfg=a.conf(s);plan=cfg['plan'];rows=inventory(s,report_for(c,pid,plan));sig=signature(s,rows)
        if b.get('signature')!=sig:raise ValueError('Stale applicability review; regenerate inventory')
        incoming=b.get('decisions');cases={x['id']:x for x in s['catalog']['cases']}
        if not isinstance(incoming,dict) or not incoming or not set(incoming)<=set(rows):raise ValueError('Unknown applicability row')
        old=s.get('ui_applicability',{});decisions=old.get('decisions',{}) if old.get('signature')==sig else {}
        for key,states in incoming.items():
            if not isinstance(states,dict) or not states or not set(states)<=STATES:raise ValueError('Unknown state')
            for state,d in states.items():
                if not isinstance(d,dict) or d.get('status') not in ('required','not-applicable'):raise ValueError('Explicit state decision required')
                reason=d.get('reason');ids=d.get('case_ids',[])
                if not isinstance(reason,str) or not reason.strip() or len(reason)>1000 or not isinstance(ids,list) or len(ids)>100 or not all(isinstance(i,str) for i in ids):raise ValueError('Reason and case list required')
                if d['status']=='required':
                    if not ids or not all(matches(cases.get(i),rows[key],state,plan) for i in ids):raise ValueError('Required state must link active matching planned obligation cases')
                elif ids:raise ValueError('N/A cannot link required cases')
                # Existing obligations cannot be silently excluded by an N/A decision.
                if d['status']=='not-applicable' and any(matches(x,rows[key],state,plan) for x in cases.values()):raise ValueError('Existing required obligation must be reviewed through canonical lifecycle')
                decisions.setdefault(key,{})[state]={'status':d['status'],'reason':reason,'case_ids':ids,'reviewer':b['reviewer'],'time':core.now()}
        s['ui_applicability']={'signature':sig,'decisions':decisions};cfg['gates']={};core.save(c,pid,s,'UI applicability review saved');return summary(s,rows)

def matches(case,row,state,plan):
    if not case or case['status']!='active' or case['id'] not in plan['ids']:return False
    m=case.get('audit',{});p=case.get('manual_procedure',{})
    return m.get('method')=='state-obligation' and m.get('screen_id')==row['screen_id'] and m.get('profile')==row['profile'] and m.get('required_state')==state and p.get('selector','')==row['selector'] and p.get('frame_path',[])==row['frame_path']

def summary(s,rows):
    cfg=a.conf(s);plan=cfg['plan'];saved=s.get('ui_applicability',{});current=saved.get('signature')==signature(s,rows);decisions=saved.get('decisions',{}) if current else {};cases={x['id']:x for x in s['catalog']['cases']};required=na=stale=0
    for key,row in rows.items():
        for state,d in decisions.get(key,{}).items():
            if d['status']=='required':
                if all(matches(cases.get(i),row,state,plan) for i in d['case_ids']) and d['case_ids']:required+=1
                else:stale+=1
            elif any(matches(x,row,state,plan) for x in cases.values()):stale+=1
            else:na+=1
    total=len(rows)*len(STATES);return {'total':total,'required':required,'not_applicable':na,'pending':total-required-na,'stale':stale,'current':current,'complete':bool(total) and total==required+na,'note':'Applicability decisions are not execution evidence.'}

def assess(pid,s):
    cfg=a.conf(s)
    if not cfg.get('plan'):return {'complete':False,'reason':'No audit plan'}
    try:
        with core.db() as c:rows=inventory(s,report_for(c,pid,cfg['plan']))
        return summary(s,rows)
    except ValueError:return {'complete':False,'reason':'Applicability inventory unavailable or scope too large'}
