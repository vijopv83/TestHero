"""Run independent acceptance checks; save a new report. A blocked or unrun gate is not PASS."""
import argparse,datetime,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--gate-timeout',type=int,default=90);p.add_argument('--live',action='store_true',help='Authorize included disposable localhost demo runs');a=p.parse_args()
    if a.out.exists():p.error('Choose a new report path')
    py=sys.executable; checks=[('structure',ROOT,[py,'scripts/validate.py']),('standalone-audit',ROOT,[py,'scripts/audit_standalone.py']),('ui-preservation',ROOT,[py,'scripts/audit_ui_preservation.py']),('financial-unit',ROOT/'starter/qa',[py,'-m','unittest','discover','-s','tests','-v']),('backend-unit',ROOT/'workbench',[py,'-m','unittest','discover','-s','tests','-p','test_*.py','-v'])]
    checks += [(name,ROOT/'workbench',[py,'tests/'+name+'.py']) for name in ('browser_dom','browser_execution_v6','browser_v07','browser_v08','browser_v09','browser_v10','browser_v11','browser_standalone_v12','browser_ui_audit_v13','browser_ui_audit_v14','browser_ui_audit_v15','browser_report_v16','browser_v017')]
    live=[(name,ROOT/'workbench',[py,'tests/'+name+'.py']) for name in ('browser_live_v08','browser_smoke')]
    live.append(('axe-live',ROOT/'workbench',[py,'tests/browser_axe_v017.py']))
    live.append(('lighthouse-live',ROOT/'workbench',[py,'tests/lighthouse_acceptance.py','--out',str(a.out.resolve())+'.lighthouse.json']))
    if a.live:checks.extend(live)
    if a.gate_timeout<1:p.error('Gate timeout must be positive')
    rows=[]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    # Write an exclusive initial report, then atomically checkpoint after each gate.
    def report():return {'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'synthetic acceptance only','gates':rows,'release_ready':False}
    with a.out.open('x') as f:json.dump(report(),f,indent=2)
    def checkpoint():
        tmp=a.out.with_suffix(a.out.suffix+'.tmp');tmp.write_text(json.dumps(report(),indent=2)+'\n');tmp.replace(a.out)
    for name,cwd,cmd in checks:
        try:
            r=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=a.gate_timeout);log=r.stdout+'\n'+r.stderr
            status='PASS' if r.returncode==0 else 'BLOCKED' if any(s in log for s in ('ERR_BLOCKED_BY_ADMINISTRATOR','Browser policy blocked navigation','Executable doesn\'t exist','Missing X server','Lighthouse executable unavailable','Local fixture HTTP server unavailable','Local axe-core executable bundle unavailable')) else 'FAIL'
            rows.append({'gate':name,'status':status,'exit_code':r.returncode,'log':log[-30000:]})
        except subprocess.TimeoutExpired:rows.append({'gate':name,'status':'BLOCKED','reason':'Acceptance process timeout'})
        checkpoint();print(name,rows[-1]['status'],flush=True)
    if not a.live:rows.extend({'gate':name,'status':'NOT RUN','reason':'Operator has not authorized live fixture runs'} for name,_,_ in live)
    rows.append({'gate':'real-codex-behaviour','status':'NOT RUN','reason':'Requires actual Codex session and independent evals/review.py results' if shutil.which('codex') else 'Codex executable unavailable; actual agent evaluation not run'})
    rows.append({'gate':'real-sso-mfa','status':'NOT RUN','reason':'Requires authorized identity provider and operator session capture'})
    checkpoint()
    return int(any(x['status']!='PASS' for x in rows))
if __name__=='__main__':sys.exit(main())
