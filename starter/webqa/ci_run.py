"""Run a previously reviewed exported CI bundle; no AI or auto-approval."""
import argparse,json,subprocess,sys,tempfile,shutil,xml.etree.ElementTree as ET
from pathlib import Path
from webqa import validate,digest

def junit(results,path):
    root=ET.Element('testsuite',name='TestHero',tests=str(len(results)),failures=str(sum(x['status']=='FAIL' for x in results)),errors=str(sum(x['status']=='BLOCKED' for x in results)),skipped=str(sum(x['status']=='NOT RUN' for x in results)))
    for r in results:
        c=ET.SubElement(root,'testcase',name=r['id']+(' / '+r['dataset'] if r.get('dataset') else ''),classname='TestHero')
        if r['status']!='PASS': ET.SubElement(c,{'FAIL':'failure','BLOCKED':'error','NOT RUN':'skipped'}[r['status']],message=r.get('reason',r['status']))
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('bundle',type=Path);parser.add_argument('--build',required=True);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--chromium');parser.add_argument('--confirm',action='store_true');parser.add_argument('--synthetic-confirm',action='store_true');a=parser.parse_args()
    if not a.confirm: parser.error('Explicit execution authorization --confirm required')
    bundle=json.loads(a.bundle.read_text());p,c,approval=(bundle[k] for k in ('project','catalog','approval'));validate(p,c)
    ids=[x['id'] for x in c['cases'] if x['status']=='active']
    if not ids or approval['digest']!=digest(p,c) or approval['approved_ids']!=ids: raise ValueError('Review snapshot missing or changed')
    a.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        for n in ('webqa.py','execution.py','advanced.py','auth_session.py','oracles.py','components.py','ui_probes.py','ui_visual.py','run_report.py','ui_privacy_capture.py','quality_actions.py'): shutil.copy(Path(__file__).parent/n,t/n)
        for n,data in [('project',p),('catalog',c),('approval',approval)]: (t/(n+'.json')).write_text(json.dumps(data))
        cmd=[sys.executable,str(t/'webqa.py'),'run','--build',a.build]
        if a.synthetic_confirm:cmd+=['--synthetic-confirm']
        if a.chromium:cmd+=['--chromium',a.chromium]
        try:
            result=subprocess.run(cmd,cwd=t,timeout=1800,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            manifests=list((t/'runs').glob('*.json'))
        except subprocess.TimeoutExpired: manifests=list((t/'runs').glob('*.json'))
        data=json.loads(manifests[0].read_text()) if len(manifests)==1 else {'build':a.build,'results':[{'id':i,'status':'BLOCKED','reason':'Runner did not complete'} for i in ids]}
    from run_report import write_report,instance_rows
    data['selected']=ids;data['results']=instance_rows(data,[x for x in c['cases'] if x['id'] in ids]);(a.out/'results.json').write_text(json.dumps(data,indent=2));junit(data['results'],a.out/'junit.xml');write_report(a.out/'report.html',data,[x for x in c['cases'] if x['id'] in ids],project=p);return int(data.get('status','completed')!='completed' or not data['results'] or any(r['status']!='PASS' for r in data['results']))
if __name__=='__main__':sys.exit(main())
