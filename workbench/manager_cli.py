"""Release management, reviewed defect lifecycle, and local backup CLI."""
import argparse,json,sys
from pathlib import Path
import qa_manager as m
import qa_backup as backup
import core

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('list');a.add_argument('project')
    for name in ('show','history','summary','report','create','cycle','attach','run-cycle','defect','transition','risk','gate','assess','supersede','review-instability','effort','bind-coverage'):
        a=s.add_parser(name);a.add_argument('project')
        if name!='create':a.add_argument('release')
        if name in ('attach','run-cycle','supersede'):a.add_argument('cycle')
        if name=='transition':a.add_argument('defect')
        if name not in ('show','history','summary','report'):
            a.add_argument('file');a.add_argument('--confirm',action='store_true')
        if name=='report':a.add_argument('--out',required=True);a.add_argument('--public',action='store_true')
    a=s.add_parser('backup');a.add_argument('out');a.add_argument('--confirm-stopped',action='store_true')
    a=s.add_parser('restore');a.add_argument('source');a.add_argument('out');a.add_argument('--confirm',action='store_true')
    a=s.add_parser('artifact-hash');a.add_argument('file')
    a=s.add_parser('cancel');a.add_argument('project');a.add_argument('run');a.add_argument('--reviewer',required=True);a.add_argument('--confirm',action='store_true')
    a=s.add_parser('defects-csv');a.add_argument('project');a.add_argument('release');a.add_argument('--out',required=True);a.add_argument('--confirm-private',action='store_true')
    a=p.parse_args(argv)
    if a.cmd=='list':result=m.list_releases(a.project)
    elif a.cmd=='show':result=m.get(a.project,a.release)
    elif a.cmd=='history':result=m.history(a.project,a.release)
    elif a.cmd=='summary':result=m.report(a.project,a.release)
    elif a.cmd=='report':
        from qa_release_report import export
        result=export(a.project,a.release,a.out,a.public)
    elif a.cmd=='backup':result=backup.backup(a.out,a.confirm_stopped)
    elif a.cmd=='restore':result=backup.restore(a.source,a.out,a.confirm)
    elif a.cmd=='artifact-hash':
        f=Path(a.file);backup.regular(f);result={'bytes':f.stat().st_size,'sha256':backup.sha(f),'note':'Local artifact hash only; does not prove deployed identity'}
    elif a.cmd=='cancel':result=core.request_cancel(a.project,a.run,a.reviewer,a.confirm)
    elif a.cmd=='defects-csv':
        import os,csv
        if not a.confirm_private:raise ValueError('Confirm private export')
        rows=m.get(a.project,a.release)['defects'].values();fields=['id','title','severity','owner','status','case_id','run'];safe=lambda v: "'"+str(v) if str(v).lstrip().startswith(('=','+','-','@','\t','\r','\n')) else v
        with os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
            for d in rows:w.writerow({k:safe(d.get(k,d['original'].get(k,''))) for k in fields})
        result={'output':a.out,'count':len(rows),'private':True}
    else:
        b=json.loads(Path(a.file).read_text());b['confirm']=a.confirm
        if a.cmd=='create':result=m.create(a.project,b)
        elif a.cmd=='cycle':result=m.add_cycle(a.project,a.release,b)
        elif a.cmd=='attach':result=m.attach(a.project,a.release,a.cycle,b)
        elif a.cmd=='run-cycle':result=m.run_cycle(a.project,a.release,a.cycle,b)
        elif a.cmd=='defect':result=m.defect(a.project,a.release,b)
        elif a.cmd=='transition':result=m.transition(a.project,a.release,a.defect,b)
        elif a.cmd=='risk':result=m.risk(a.project,a.release,b)
        elif a.cmd=='gate':result=m.gate(a.project,a.release,b)
        elif a.cmd=='supersede':result=m.supersede(a.project,a.release,a.cycle,b)
        elif a.cmd=='review-instability':result=m.review_instability(a.project,a.release,b)
        elif a.cmd=='effort':result=m.effort(a.project,a.release,b)
        elif a.cmd=='bind-coverage':result=m.bind_coverage(a.project,a.release,b)
        else:result=m.assess(a.project,a.release,b)
    print(json.dumps(result,indent=2));return 0
