"""Codex-first local workflow. Use alongside the Workbench; no external API or model invocation."""
import argparse,json,sys,os
from pathlib import Path
from core import CoreError as HTTPException
import core as m

def read(path): return json.loads(Path(path).read_text())
def output(data,path=None):
    if path:
        # Never overwrite an earlier review packet or export.
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f: json.dump(data,f,indent=2); f.write('\n')
    else: print(json.dumps(data,indent=2))

def main():
    if len(sys.argv)>1 and sys.argv[1]=='intelligence':
        from intelligence_cli import main as intelligence_main
        return intelligence_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='explore':
        from auto_explore_cli import main as explore_main
        return explore_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='dual':
        from dual_cli import main as dual_main
        return dual_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='observe':
        from observation_cli import main as observe_main
        return observe_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='coverage':
        from coverage_cli import main as coverage_main
        return coverage_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='manage':
        from manager_cli import main as manager_main
        return manager_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='env':
        from env_cli import main as env_main
        return env_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='quality':
        from quality_cli import main as quality_main
        return quality_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='audit':
        from ui_cli import main as audit_main
        return audit_main(sys.argv[2:])
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('projects')
    x=sub.add_parser('recover'); x.add_argument('project'); x.add_argument('--confirm-stopped',action='store_true')
    for command in ('history','ci-export'):
        x=sub.add_parser(command); x.add_argument('project'); x.add_argument('--out')
    x=sub.add_parser('impact'); x.add_argument('project'); x.add_argument('discovery'); x.add_argument('seeds',nargs='+')
    x=sub.add_parser('import-hypotheses'); x.add_argument('project'); x.add_argument('discovery'); x.add_argument('file'); x.add_argument('--confirm',action='store_true')
    x=sub.add_parser('manual-result'); x.add_argument('project'); x.add_argument('file'); x.add_argument('--confirm',action='store_true')
    x=sub.add_parser('init'); x.add_argument('name'); x.add_argument('--demo',action='store_true')
    x=sub.add_parser('configure'); x.add_argument('project'); x.add_argument('file')
    x=sub.add_parser('project'); x.add_argument('project')
    x=sub.add_parser('discover'); x.add_argument('project'); x.add_argument('--max-pages',type=int,default=8); x.add_argument('--labels',action='store_true'); x.add_argument('--confirm',action='store_true')
    x=sub.add_parser('approve'); x.add_argument('project'); x.add_argument('ids',nargs='+'); x.add_argument('--reviewer',required=True); x.add_argument('--confirm',action='store_true')
    x=sub.add_parser('run'); x.add_argument('project'); x.add_argument('--ids',nargs='+'); x.add_argument('--build',required=True); x.add_argument('--confirm',action='store_true'); x.add_argument('--evidence',action='store_true'); x.add_argument('--synthetic-confirm',action='store_true'); x.add_argument('--workers',type=int,default=1)
    x=sub.add_parser('runs'); x.add_argument('project')
    x=sub.add_parser('run-report');x.add_argument('project');x.add_argument('run');x.add_argument('--out',required=True);x.add_argument('--public',action='store_true')
    x=sub.add_parser('graph'); x.add_argument('project'); x.add_argument('discovery'); x.add_argument('--out',required=True)
    x=sub.add_parser('cases'); x.add_argument('project'); x.add_argument('file'); x.add_argument('--confirm',action='store_true')
    x=sub.add_parser('retire'); x.add_argument('project'); x.add_argument('id'); x.add_argument('--reason',required=True); x.add_argument('--confirm',action='store_true')
    x=sub.add_parser('discoveries'); x.add_argument('project')
    for cmd in ('packet','preview','commit'):
        x=sub.add_parser(cmd); x.add_argument('project'); x.add_argument('discovery')
        if cmd=='packet': x.add_argument('--out',required=True); x.add_argument('--confirm',action='store_true')
        else: x.add_argument('proposal')
        if cmd=='preview': x.add_argument('--out',required=True)
        if cmd=='commit':
            x.add_argument('review'); x.add_argument('--confirm',action='store_true'); x.add_argument('--reviewer',required=True)
    args=parser.parse_args()
    if args.cmd=='projects': output(m.projects()); return
    if args.cmd=='init': output(m.create({'name':args.name,'demo':args.demo})); return
    if args.cmd=='discoveries': output(m.discovery_list(args.project)); return
    if args.cmd=='recover': output(m.recover_jobs(args.project,args.confirm_stopped)); return
    if args.cmd=='project': output(m.get(args.project)); return
    if args.cmd=='runs': output(m.runs(args.project)); return
    if args.cmd=='run-report':output(m.export_run_report(args.project,args.run,args.out,args.public));return
    if args.cmd=='history': output(m.history(args.project),args.out); return
    if args.cmd=='ci-export': output(m.ci_export(args.project),args.out); return
    if args.cmd=='impact':
        from knowledge import affected
        output(affected(m.business_graph(args.project,args.discovery),args.seeds)); return
    if args.cmd=='graph': output(m.business_graph(args.project,args.discovery),args.out); return
    version=m.get(args.project)['version']; b={'version':version}
    if args.cmd=='import-hypotheses': output(m.analyse_discovery(args.project,args.discovery,{**b,'proposals':read(args.file),'confirm':args.confirm})); return
    if args.cmd=='manual-result': output(m.manual_result(args.project,{**read(args.file),**b,'confirm':args.confirm})); return
    if args.cmd=='configure': output(m.config(args.project,{**b,'project':read(args.file)})); return
    if args.cmd=='discover':
        result=m.begin_discovery(args.project,{**b,'max_pages':args.max_pages,'labels':args.labels,'confirm':args.confirm},synchronous=True)
        report=m.discovery_detail(args.project,result['id']); output({'id':result['id'],'status':report['status'],'screens':len(report['screens']),'issues':report['issues'],'pending':len(report['pending'])})
        return 0 if report['status']=='completed' and not report['issues'] and not report['pending'] else 2
    if args.cmd=='approve': output(m.approve_cases(args.project,{**b,'ids':args.ids,'reviewer':args.reviewer,'confirm':args.confirm})); return
    if args.cmd=='run':
        r=m.start_run(args.project,{**b,'build':args.build,'confirm':args.confirm,'evidence':args.evidence,'synthetic_confirm':args.synthetic_confirm,'workers':args.workers,**({'ids':args.ids} if args.ids else {})},synchronous=True)
        data=m.run_detail(args.project,r['id']); output({'id':r['id'],'status':data['status'],'results':data['results'],'html_report':data.get('html_report')}); return int(data['status']!='completed' or not data['results'] or any(x['status']!='PASS' for x in data['results']))
    if args.cmd=='cases':
        if not args.confirm: raise ValueError('Review draft edits before saving')
        output(m.cases(args.project,{**b,'cases':read(args.file)['cases']})); return
    if args.cmd=='retire':
        if not args.confirm: raise ValueError('Review retirement before saving')
        output(m.retire(args.project,{**b,'id':args.id,'reason':args.reason})); return
    if args.cmd=='packet': output(m.codex_packet(args.project,args.discovery,{**b,'confirm':args.confirm}),args.out)
    elif args.cmd=='preview': output(m.codex_preview(args.project,args.discovery,{**b,'proposal':read(args.proposal)}),args.out)
    else:
        review=read(args.review)
        result=m.codex_commit(args.project,args.discovery,{**b,'proposal':read(args.proposal),'proposal_digest':review['proposal_digest'],'decisions':review['decisions'],'reviewer':args.reviewer,'confirm':args.confirm})
        output({'version':result['version'],'created':result['codex_reviews'][-1]['case_ids'],'status':'unapproved drafts; review and approve via CLI or optional Workbench'})
if __name__=='__main__':
    try: sys.exit(main())
    except (HTTPException,ValueError,KeyError,TypeError,OSError) as e:
        print('Cannot proceed: '+(str(e.detail) if isinstance(e,HTTPException) else type(e).__name__),file=sys.stderr);sys.exit(2)
