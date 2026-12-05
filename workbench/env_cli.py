"""Local environment management; all writes and runs require human confirmation."""
import argparse,json
from pathlib import Path
import environments as e

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    def cmd(name,*args,review=False,confirm=False):
        q=sub.add_parser(name)
        for a in args:q.add_argument(a)
        if review:q.add_argument('--reviewer',required=True)
        if review or confirm:q.add_argument('--confirm',action='store_true')
        return q
    cmd('create','master',review=True);cmd('list');cmd('status','group');cmd('set','group','profile','file',review=True);cmd('clone','group','source','profile','file',review=True);cmd('sync','group','profile',review=True).add_argument('--discard-local',action='store_true');cmd('approve-profile','group','profile',review=True)
    cmd('profile','group','profile');cmd('compare-profiles','group','left','right');cmd('history','group','profile');cmd('compare-runs','group','bindings');cmd('campaign-history','group')
    q=cmd('run','group','profile',confirm=True);q.add_argument('--build',required=True);q.add_argument('--ids',nargs='+');q.add_argument('--workers',type=int,default=1);q.add_argument('--synthetic-confirm',action='store_true');q.add_argument('--evidence',action='store_true')
    q=cmd('campaign','group','builds',confirm=True);q.add_argument('--ids',nargs='+');q.add_argument('--workers',type=int,default=1);q.add_argument('--synthetic-confirm',action='store_true')
    a=p.parse_args(argv); read=lambda f:json.loads(Path(f).read_text()); code=0
    if a.cmd=='create':r=e.create_group(a.master,a.reviewer,a.confirm)
    elif a.cmd=='list':r=[{'id':g['id'],'master_project':g['master_project'],'profiles':list(g['profiles'])} for g in e.groups()]
    elif a.cmd=='status':r=e.inspect(a.group)
    elif a.cmd=='set':r=e.update_profile(a.group,a.profile,read(a.file),a.reviewer,a.confirm)
    elif a.cmd=='clone':r=e.update_profile(a.group,a.profile,read(a.file),a.reviewer,a.confirm,clone_from=a.source)
    elif a.cmd=='sync':r=e.sync(a.group,a.profile,a.reviewer,a.confirm,a.discard_local)
    elif a.cmd=='approve-profile':r=e.approve_profile(a.group,a.profile,a.reviewer,a.confirm)
    elif a.cmd=='profile':r=e.profile_details(a.group,a.profile)
    elif a.cmd=='compare-profiles':r=e.compare_profiles(a.group,a.left,a.right)
    elif a.cmd=='history':r=e.history(a.group,a.profile)
    elif a.cmd=='compare-runs':r=e.compare_runs(a.group,read(a.bindings))
    elif a.cmd=='campaign-history':r=e.campaign_history(a.group)
    elif a.cmd=='run':
        r=e.execute(a.group,a.profile,a.build,a.ids,a.confirm,a.workers,a.synthetic_confirm,a.evidence);code=int(r['status']!='completed' or not r['results'] or any(x['status']!='PASS' for x in r['results']))
    elif a.cmd=='campaign':
        r=e.campaign(a.group,read(a.builds),a.ids,a.confirm,a.workers,a.synthetic_confirm);code=int(any(v['status']!='PASS' for v in r['results'].values()))
    print(json.dumps(r,indent=2));return code
