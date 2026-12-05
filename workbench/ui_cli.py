"""Audit commands for the existing Codex terminal interface."""
import argparse,json
import ui_audit as a
import ui_baselines as v
import core
from pathlib import Path

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    def cmd(name,*fields,confirm=False):
        x=sub.add_parser(name);x.add_argument('project')
        for f in fields:x.add_argument(f)
        if confirm:x.add_argument('--confirm',action='store_true')
        return x
    cmd('init','config',confirm=True);cmd('guided');cmd('generate','discovery',confirm=True);cmd('review');run=cmd('run','build',confirm=True);run.add_argument('--ids',nargs='+');run.add_argument('--evidence',action='store_true');run.add_argument('--synthetic-confirm',action='store_true');cmd('score','build');cmd('report','build','out');cmd('exclude','check','reviewer','reason',confirm=True);cmd('gate','name','status','build','reviewer','evidence',confirm=True)
    cmd('baseline-import','png','metadata',confirm=True);cmd('baseline-approve','id','reviewer','reason',confirm=True);cmd('baseline-compare','id','png','metadata',confirm=True).add_argument('--tolerance',type=float,default=0)
    x=cmd('baseline-draft','id',confirm=True);x.add_argument('--tolerance',type=float,default=0);x.add_argument('--selector',default='')
    cmd('impacted','discovery');cmd('baselines');cmd('coverage-gaps');cmd('preference-candidates');cmd('applicability');cmd('applicability-review','definition',confirm=True)
    cmd('state-obligations','definitions',confirm=True);cmd('trace-summary','trace','out',confirm=True);cmd('safe-png','src','dst','regions',confirm=True);cmd('component-draft','definition',confirm=True);cmd('expand-components',confirm=True);cmd('workflow-draft','definition',confirm=True);cmd('feature-compare','previous','current')
    l=cmd('lighthouse','screen','build','device',confirm=True);l.add_argument('--report',help='Import locally collected LHR instead of invoking CLI')
    cmd('exception','definition',confirm=True);cmd('finding','definition',confirm=True);cmd('retest-close','id','run','reviewer',confirm=True);cmd('snapshot','build',confirm=True);cmd('history');cmd('safe-summary','build','out');cmd('redact-png','src','dst','rectangles',confirm=True)
    x=p.parse_args(argv);pid=x.project;read=lambda path:json.loads(Path(path).read_text());s=core.get(pid)
    if x.cmd=='init':r=a.configure(pid,{**read(x.config),'confirm':x.confirm})
    elif x.cmd=='guided':
        import sys
        from guided import choose,ask,yes
        if not sys.stdin.isatty():raise ValueError('Run guided in an interactive terminal, or ask missing audit questions in Codex and use audit init')
        if s.get('ui_audit') and not yes('An audit configuration already exists. Replace scope?'):r={'status':'RESUME','config':s['ui_audit']}
        else:
            mode=choose('Audit mode',[k for k in a.MODES if k!='custom'],'comprehensive');widths=ask('Viewport widths separated by commas','390,1440');profiles=[{'width':int(w),'height':844 if int(w)<768 else 900,'browser':'chromium','theme':'default'} for w in widths.split(',')];cfg={'mode':mode,'profiles':profiles,'scope_note':ask('Audit scope and restrictions','Synthetic QA data; no destructive actions'),'accessibility_target':ask('Accessibility target','WCAG 2.2 AA')}
            r=a.configure(pid,{**cfg,'confirm':True}) if yes('Save audit configuration? No tests will be approved or run') else {'status':'CANCELLED'}
    elif x.cmd=='generate':r=a.generate(pid,x.discovery,x.confirm)
    elif x.cmd=='review':r={'config':a.conf(s),'cases':[c for c in s['catalog']['cases'] if c.get('audit')],'approved_ids':s['approved_ids']}
    elif x.cmd=='run':
        plan=a.conf(s).get('plan') or {};ids=x.ids or [i for i in plan.get('ids',[]) if i in s['approved_ids'] and any(c['id']==i and c['automation']=='automated' for c in s['catalog']['cases'])]
        if not ids or not set(ids)<=set(plan.get('ids',[])):raise ValueError('Select approved audit plan tests')
        run=core.start_run(pid,{'version':s['version'],'build':x.build,'ids':ids,'confirm':x.confirm,'evidence':x.evidence,'synthetic_confirm':x.synthetic_confirm},synchronous=True);r=core.run_detail(pid,run['id']);r={k:r[k] for k in ('id','status','results','html_report')}
        try:r['audit_report']=a.export_report(pid,x.build,core.DB.parent/'reports'/run['id']/'audit')
        except Exception as e:r['audit_report']={'status':'ERROR','reason':type(e).__name__}
        print(json.dumps(r,indent=2));return int(any(y['status']!='PASS' for y in r['results']) or not r['results'])
    elif x.cmd=='score':r=a.score(pid,x.build)
    elif x.cmd=='report':r=a.export_report(pid,x.build,x.out)
    elif x.cmd=='exclude':r=a.exclude(pid,x.check,x.reviewer,x.reason,x.confirm)
    elif x.cmd=='gate':r=a.gate(pid,x.name,x.status,x.build,x.reviewer,x.evidence,x.confirm)
    elif x.cmd=='baseline-import':r=v.candidate(pid,x.png,read(x.metadata),x.confirm)
    elif x.cmd=='baseline-approve':r=v.approve(pid,x.id,x.reviewer,x.reason,x.confirm)
    elif x.cmd=='baseline-compare':r=v.compare(pid,x.id,x.png,read(x.metadata),x.tolerance,x.confirm)
    elif x.cmd=='baseline-draft':r=v.draft(pid,x.id,x.tolerance,x.selector,x.confirm)
    elif x.cmd=='impacted':
        d=core.discovery_detail(pid,x.discovery);auditids={c['id'] for c in s['catalog']['cases'] if c.get('audit') and c['status']=='active'};r={'discovery':x.discovery,'affected_cases':sorted(auditids.intersection(d['affected_cases'])),'stale_cases':sorted(auditids.intersection(s['impact']['stale'])),'unmapped_cases':sorted(auditids.intersection(d['unmapped_cases'])),'diff':d.get('diff',{}),'note':'Review changes before rerunning; missing observations are not confirmed removal'}
    elif x.cmd=='applicability':
        from ui_applicability import inspect
        r=inspect(pid)
    elif x.cmd=='applicability-review':
        from ui_applicability import save
        r=save(pid,read(x.definition),x.confirm)
    elif x.cmd=='coverage-gaps':
        from ui_extensions import coverage_gaps
        r=coverage_gaps(pid)
    elif x.cmd=='preference-candidates':
        from ui_extensions import preference_candidates
        r=preference_candidates(pid)
    elif x.cmd=='state-obligations':
        from ui_extensions import state_obligations
        r=state_obligations(pid,read(x.definitions),x.confirm)
    elif x.cmd=='safe-png':
        from ui_privacy import safe_png
        r=safe_png(x.src,x.dst,read(x.regions),x.confirm)
    elif x.cmd=='trace-summary':
        from ui_privacy import trace_summary
        r=trace_summary(x.trace,x.out,x.confirm)
    elif x.cmd=='component-draft':
        from ui_extensions import draft
        r=draft(pid,read(x.definition),x.confirm)
    elif x.cmd=='expand-components':
        from ui_extensions import manual_components
        r=manual_components(pid,x.confirm)
    elif x.cmd=='workflow-draft':
        from ui_extensions import workflow_draft
        r=workflow_draft(pid,read(x.definition),x.confirm)
    elif x.cmd=='feature-compare':
        from ui_extensions import feature_candidates
        r=feature_candidates(pid,x.previous,x.current)
    elif x.cmd=='lighthouse':
        from ui_lighthouse import run
        r=run(pid,x.screen,x.build,x.device,x.confirm,x.report);print(json.dumps(r,indent=2));return int(r['status']!='MEASURED')
    elif x.cmd=='exception':
        from ui_governance import exception
        r=exception(pid,read(x.definition),x.confirm)
    elif x.cmd=='finding':
        from ui_governance import finding
        r=finding(pid,read(x.definition),x.confirm)
    elif x.cmd=='retest-close':
        from ui_governance import close
        r=close(pid,x.id,x.run,x.reviewer,x.confirm)
    elif x.cmd=='snapshot':
        from ui_governance import snapshot
        r=snapshot(pid,x.build,x.confirm)
    elif x.cmd=='history':
        from ui_governance import compare_history
        r=compare_history(s)
    elif x.cmd=='safe-summary':
        from ui_extensions import safe_summary
        r=safe_summary(pid,x.build,x.out)
    elif x.cmd=='redact-png':
        from ui_extensions import redact_png
        r=redact_png(x.src,x.dst,read(x.rectangles),x.confirm)
    else:r={'baselines':s.get('ui_baselines',{}),'comparisons':s.get('ui_visual_results',[])}
    print(json.dumps(r,indent=2));return 0
