"""Local acceptance: real HTTP URL-only discovery -> synthetic proposal -> human-simulated
review -> approval -> two deterministic cross-portal reruns. No actual Codex inference.
Run only against the included disposable fixture. Blocked discovery is nonzero, not PASS.
"""
import os,sys,time,tempfile,subprocess,json,copy,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core as m
source=m.RUNNER.parent
with tempfile.TemporaryDirectory() as t:
    m.DB=Path(t)/'acceptance.sqlite';os.environ.update(DEMO_MAKER_USER='maker',DEMO_MAKER_PASSWORD='demo-only',DEMO_CHECKER_USER='checker',DEMO_CHECKER_PASSWORD='demo-only')
    fixture=subprocess.Popen([sys.executable,str(source/'demo_sites.py')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if fixture.poll() is not None: raise RuntimeError('Fixture failed to start; ports 8765/8766 must be free')
            try:
                for port in (8765,8766): urllib.request.urlopen(f'http://127.0.0.1:{port}/',timeout=1).close()
                break
            except OSError:time.sleep(.1)
        else: raise RuntimeError('Fixture unavailable')
        s=m.create({'name':'Synthetic URL-only acceptance'});pid=s['id'];p=json.loads((source/'project.json').read_text());p['requirements']=[];s=m.config(pid,{'version':s['version'],'project':p})
        rid=m.begin_discovery(pid,{'version':s['version'],'confirm':True,'labels':True,'max_pages':5},synchronous=True)['id'];d=m.discovery_detail(pid,rid)
        if d['status']!='completed' or d['issues'] or d['pending'] or {x['account'] for x in d['screens']}!={'maker','checker'}:
            print(json.dumps({'status':'BLOCKED','discovery_status':d['status'],'issues':d['issues'],'pending':d['pending']},indent=2));raise SystemExit(2)
        version=m.get(pid)['version'];packet=m.codex_packet(pid,rid,{'version':version,'confirm':True});proposal={k:packet[k] for k in ('format','project_id','version','discovery_id','snapshot')}
        x=json.loads((source/'catalog.v06-example.json').read_text())['cases'][0];case={k:copy.deepcopy(v) for k,v in x.items() if k in ('title','automation','steps','variables','setup_steps','cleanup_steps')};proposal['workflows']=[{'id':'maker-checker','title':x['title'],'expected':x['expected'],'question':'Confirm independent synthetic fixture contract','screen_ids':[a['id'] for a in d['screens']],'case':case}]
        preview=m.codex_preview(pid,rid,{'version':version,'proposal':proposal});s=m.codex_commit(pid,rid,{'version':version,'proposal':proposal,'proposal_digest':preview['proposal_digest'],'reviewer':'Synthetic acceptance harness','confirm':True,'decisions':{'maker-checker':{'confirm':True,'expected':x['expected'],'source':x['oracle_source']}}});cid=s['catalog']['cases'][0]['id'];assert m.get(pid)['approved_ids']==[]
        s=m.approve_cases(pid,{'version':s['version'],'ids':[cid],'reviewer':'Synthetic acceptance harness','confirm':True})
        for i in range(2):
            r=m.start_run(pid,{'version':s['version'],'ids':[cid],'build':f'v08-{i+1}','confirm':True},synchronous=True);result=m.run_detail(pid,r['id'])['results'];assert len(result)==1 and result[0]['status']=='PASS' and result[0]['cleanup_status']=='PASS',result
        print('PASS: authenticated URL-only discovery, draft compilation, approval and two live cross-portal reruns')
    finally:
        fixture.terminate()
        try:fixture.wait(timeout=5)
        except subprocess.TimeoutExpired:fixture.kill();fixture.wait()
