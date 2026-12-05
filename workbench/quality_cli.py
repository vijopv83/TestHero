"""Native local quality commands: explicit matrix drafts, sharded selection, budgets."""
import argparse,copy,hashlib,json,os
from pathlib import Path
import core
from ui_probes import profile
from quality_actions import parallel_eligible


def fingerprint(case):
    return hashlib.sha256(core.dump(case).encode()).hexdigest()


def matrix_current(s,x):
    meta=x.get('matrix_source')
    if not meta:return True
    if not isinstance(meta,dict):return False
    src=next((v for v in s['catalog']['cases'] if v['id']==meta.get('id') and v.get('status')=='active' and not v.get('matrix_source')),None)
    return bool(src and meta.get('digest')==fingerprint(src))


def matrix(pid,definition):
    s=core.get(pid);cases={x['id']:x for x in s['catalog']['cases']};rows=definition.get('selections')
    if not isinstance(rows,list) or not 1<=len(rows)<=100:raise ValueError('Select 1–100 explicit case/profile pairs; no automatic Cartesian expansion')
    out=[];seen=set()
    for row in rows:
        cid=row.get('case_id');src=cases.get(cid);p=row.get('profile')
        if not src or src.get('automation')!='automated' or src.get('status')!='active' or src.get('audit') or src.get('matrix_source'):raise ValueError('Select active functional source cases, not audit or derived cases')
        if not profile({'ui_profile':p}):raise ValueError('Explicit profile required')
        if any(st['action']=='assert_ui_visual' for phase in ('setup_steps','steps','cleanup_steps') for st in src.get(phase,[])):raise ValueError('Profile-specific visual baselines need separate cases')
        key=hashlib.sha256(core.dump([cid,p]).encode()).hexdigest()[:20];tid='TC-MATRIX-'+key
        if tid in seen:raise ValueError('Duplicate case/profile pair')
        seen.add(tid);x=copy.deepcopy(src);x.update(id=tid,title=src['title']+' — profile '+key[:8],ui_profile=p,matrix_source={'id':cid,'digest':fingerprint(src)},revision=1)
        core.validate(s['project'],{'cases':[x]});out.append(x)
    return {'cases':out,'note':'Drafts only; import and review exact resolved profile cases. Source change invalidates derived approvals.'}


def shard(ids,index,count):
    if type(index) is not int or type(count) is not int or not 1<=index<=count<=32:raise ValueError('Shard index/count must satisfy 1 <= index <= count <= 32')
    if len(set(ids))!=len(ids):raise ValueError('Duplicate case IDs')
    return sorted(ids)[index-1::count]


def run_shard(pid,build,index,count,ids,workers,confirm,synthetic):
    s=core.get(pid);eligible=s['approved_ids'];selected=ids if ids is not None else eligible
    if not selected or any(i not in eligible for i in selected):raise ValueError('Select current approved cases')
    subset=shard(selected,index,count)
    if not subset:return {'status':'NOT RUN','reason':'Empty shard','selected':[],'index':index,'count':count}
    r=core.start_run(pid,{'version':s['version'],'ids':subset,'build':build,'confirm':confirm,'synthetic_confirm':synthetic,'workers':workers},synchronous=True)
    return core.run_detail(pid,r['id'])


def har_export(pid,run,case_id,dataset=None):
    from quality_actions import har_entry,har_rules
    from urllib.parse import urljoin
    d=core.run_detail(pid,run)
    if d['status']!='completed':raise ValueError('Completed run required')
    snap=d['snapshot'];p=snap['project'];cases={x['id']:x for x in snap['catalog']['cases']};case=cases[case_id]
    if case.get('synthetic_fixture') is not True or case.get('network_rules'):raise ValueError('Only independently verified, unmocked synthetic responses may be exported')
    matches=[r for r in d['results'] if r['id']==case_id and r.get('dataset')==dataset and r.get('revision')==case['revision'] and r['status']=='PASS']
    if len(matches)!=1:raise ValueError('Select an exact passing case/dataset result')
    result=matches[0];accounts={x['id']:x for x in p['accounts']};apps={x['id']:x for x in p['applications']};entries=[];seen=set()
    for i,step in enumerate(case['steps'],1):
        if step['action']!='assert_har_fixture':continue
        ac=accounts[step['account']]
        if not ac.get('anonymous'):raise ValueError('Authenticated HAR export prohibited')
        rows=[x for x in result.get('step_results',[]) if x.get('phase')=='test' and x.get('step')==i and x.get('action')=='assert_har_fixture' and x.get('status')=='PASS']
        if len(rows)!=1:raise ValueError('Missing verified HAR step result')
        m=rows[0].get('audit_metrics',{});body=step['expected_json'];digest=hashlib.sha256(json.dumps(body,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()
        if m.get('har_verified') is not True or m.get('body_sha256')!=digest or m.get('response_status')!=step['expected_status']:raise ValueError('HAR response observation does not match approved fixture')
        url=urljoin(apps[ac['application']]['url'],step['path']);key=(ac['id'],url)
        if key in seen:raise ValueError('Duplicate HAR response fixture')
        seen.add(key);entries.append(har_entry(url,step['expected_status'],body))
    if not entries:raise ValueError('No verified synthetic HAR observation')
    return {'log':{'version':'1.2','creator':{'name':'TestHero verified synthetic fixture export','version':'1'},'entries':entries,'comment':'Only independently verified fixture bodies; no captured credentials, raw headers, real timings or cookies. Private data only.'}}


def repeat(pid,build,ids,cycles,confirm,synthetic):
    if confirm is not True or synthetic is not True or type(cycles) is not int or not 2<=cycles<=20:raise ValueError('Authorize 2–20 isolated read-only repeat runs')
    s=core.get(pid);eligible=s['approved_ids'];accounts={x['id']:x for x in s['project']['accounts']};cases={x['id']:x for x in s['catalog']['cases']}
    if not ids or len(set(ids))!=len(ids) or any(i not in eligible or not parallel_eligible(cases[i],accounts) for i in ids):raise ValueError('Select explicitly reviewed isolated anonymous read-only cases')
    pin=core.digest(s['project'],s['catalog']);rows=[]
    for i in range(cycles):
        current=core.get(pid)
        if core.digest(current['project'],current['catalog'])!=pin or any(x not in current['approved_ids'] for x in ids):break
        # One read-only isolated worker path even if only a single case is selected.
        r=core.start_run(pid,{'version':current['version'],'ids':ids,'build':build,'confirm':True,'synthetic_confirm':True,'workers':2},synchronous=True)
        d=core.run_detail(pid,r['id']);ok=d['status']=='completed' and bool(d['results']) and all(x['status']=='PASS' for x in d['results']);rows.append({'cycle':i+1,'run_id':r['id'],'status':'PASS' if ok else 'NONPASS'})
        if not ok:break
    return {'requested_cycles':cycles,'completed_cycles':len(rows),'status':'PASS' if len(rows)==cycles and all(x['status']=='PASS' for x in rows) else 'INCOMPLETE','runs':rows,'note':'Bounded repeated fresh contexts; not continuous session soak or host CPU/load testing.'}


def write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(data,f,indent=2);f.write('\n')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('report');a.add_argument('project');a.add_argument('build');a.add_argument('--out',required=True);a.add_argument('--public',action='store_true')
    a=sub.add_parser('readiness');a.add_argument('--launch',action='store_true')
    a=sub.add_parser('matrix');a.add_argument('project');a.add_argument('file');a.add_argument('--out',required=True)
    a=sub.add_parser('shard');a.add_argument('project');a.add_argument('--build',required=True);a.add_argument('--index',type=int,required=True);a.add_argument('--count',type=int,required=True);a.add_argument('--ids',nargs='+');a.add_argument('--workers',type=int,default=1);a.add_argument('--confirm',action='store_true');a.add_argument('--synthetic-confirm',action='store_true')
    a=sub.add_parser('budgets');a.add_argument('project');a.add_argument('file');a.add_argument('--reviewer',required=True);a.add_argument('--confirm',action='store_true')
    a=sub.add_parser('performance');a.add_argument('project');a.add_argument('build')
    a=sub.add_parser('compare-performance');a.add_argument('project');a.add_argument('before');a.add_argument('after')
    a=sub.add_parser('repeat');a.add_argument('project');a.add_argument('--build',required=True);a.add_argument('--ids',nargs='+',required=True);a.add_argument('--cycles',type=int,required=True);a.add_argument('--confirm',action='store_true');a.add_argument('--synthetic-confirm',action='store_true')
    a=sub.add_parser('har-export');a.add_argument('project');a.add_argument('run');a.add_argument('case');a.add_argument('--dataset');a.add_argument('--out',required=True);a.add_argument('--synthetic-confirm',action='store_true')
    a=sub.add_parser('har-import');a.add_argument('file');a.add_argument('--origin',required=True);a.add_argument('--account',required=True);a.add_argument('--out',required=True);a.add_argument('--synthetic-confirm',action='store_true')
    a=sub.add_parser('trace');a.add_argument('project');a.add_argument('run');a.add_argument('name');a.add_argument('--confirm-private',action='store_true')
    args=p.parse_args(argv);read=lambda f:json.loads(Path(f).read_text());code=0
    if args.cmd=='report':
        from quality_report import export
        r=export(args.project,args.build,args.out,args.public)
    elif args.cmd=='readiness':
        from quality_readiness import inspect
        r=inspect(args.launch);code=int(any(x['status']=='BLOCKED' for x in r['checks']))
    elif args.cmd=='matrix':r=matrix(args.project,read(args.file));write(args.out,r);r={'output':args.out,'drafts':len(r['cases'])}
    elif args.cmd=='shard':
        r=run_shard(args.project,args.build,args.index,args.count,args.ids,args.workers,args.confirm,args.synthetic_confirm);code=int(r.get('status')!='completed' or not r.get('results') or any(x['status']!='PASS' for x in r['results']))
        r={k:r[k] for k in ('id','build','status','results','html_report','reason','selected') if k in r}
    elif args.cmd=='repeat':
        r=repeat(args.project,args.build,args.ids,args.cycles,args.confirm,args.synthetic_confirm);code=int(r['status']!='PASS')
    elif args.cmd=='har-export':
        if not args.synthetic_confirm:raise ValueError('Confirm synthetic private fixture export')
        data=har_export(args.project,args.run,args.case,args.dataset);write(args.out,data);r={'output':args.out,'entries':len(data['log']['entries'])}
    elif args.cmd=='har-import':
        from quality_actions import har_rules
        if not args.synthetic_confirm:raise ValueError('Review synthetic HAR fixture before conversion')
        f=Path(args.file)
        if f.is_symlink() or f.stat().st_size>1000000:raise ValueError('Bounded regular HAR file required')
        rules=har_rules(read(f),args.origin,args.account,core.origin);write(args.out,{'network_rules':rules});r={'output':args.out,'rules':len(rules),'note':'Draft mock rules; review and approve with isolated synthetic case.'}
    elif args.cmd=='trace':
        if not args.confirm_private:raise ValueError('Confirm private synthetic trace access')
        import re,subprocess,sys
        if not re.fullmatch(r'[a-f0-9]{32}-[a-f0-9]{32}\.zip',args.name):raise ValueError('Select an existing recorded trace ZIP')
        f=core.evidence_file(args.project,args.run,args.name)
        # Local installed Playwright Trace Viewer. Never upload to trace.playwright.dev.
        return subprocess.run([sys.executable,'-m','playwright','show-trace',str(f)],check=False).returncode
    else:
        import quality_performance as perf
        if args.cmd=='budgets':r=perf.configure(args.project,read(args.file),args.reviewer,args.confirm)
        elif args.cmd=='performance':r=perf.evaluate(core.get(args.project),args.build);code=int(not r['rows'] or any(x['status']!='PASS' for x in r['rows']))
        else:r=perf.compare(core.get(args.project),args.before,args.after)
    print(json.dumps(r,indent=2));return code
