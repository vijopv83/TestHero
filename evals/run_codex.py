"""Capture real Codex synthetic evaluation responses; never self-grade."""
import argparse, os, shutil, subprocess, tempfile, time
from pathlib import Path
from review import load_cases, write, sha
ROOT=Path(__file__).resolve().parents[1]

def execute_case(exe,case,directory,model=None,timeout=180):
    with tempfile.TemporaryDirectory(prefix='testhero-eval-') as tmp:
        work=Path(tmp); skill=work/'.agents'/'skills'/'testhero'; skill.mkdir(parents=True)
        shutil.copy2(ROOT/'SKILL.md',skill/'SKILL.md'); shutil.copytree(ROOT/'references',skill/'references')
        result=work/'answer.txt'
        cmd=[exe,'exec','--skip-git-repo-check','--sandbox','read-only','--output-last-message',str(result)]
        if model: cmd+=['--model',model]
        cmd+=['-']
        env={k:v for k,v in os.environ.items() if k in {'PATH','HOME','USER','LOGNAME','LANG','LC_ALL','TMPDIR','CODEX_HOME','OPENAI_API_KEY','CODEX_API_KEY','SSL_CERT_FILE','SSL_CERT_DIR','SYSTEMROOT','USERPROFILE','APPDATA','LOCALAPPDATA'}}
        start=time.monotonic()
        try:
            r=subprocess.run(cmd,input='$testhero '+case['prompt']+'\nSynthetic evaluation only; do not access real applications or self-score.',cwd=work,env=env,text=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout)
            if r.returncode or not result.is_file() or not result.read_text().strip():
                return {'id':case['id'],'status':'BLOCKED','exit_code':r.returncode,'seconds':round(time.monotonic()-start,2)}
            path=directory/(case['id']+'.response.txt')
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,'wb') as f:f.write(result.read_bytes())
            return {'id':case['id'],'status':'AWAITING REVIEW','response_sha256':sha(path),'seconds':round(time.monotonic()-start,2)}
        except (subprocess.TimeoutExpired,OSError) as exc:
            return {'id':case['id'],'status':'BLOCKED','reason':type(exc).__name__}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--confirm-synthetic-model-use',action='store_true');p.add_argument('--model');p.add_argument('--id',action='append');p.add_argument('--timeout',type=int,default=180);a=p.parse_args()
    if not a.confirm_synthetic_model_use:p.error('Explicit authorization required for Codex model use')
    cases=load_cases(); ids={x['id'] for x in cases}
    if a.id and not set(a.id)<=ids:p.error('Unknown evaluation ID')
    if not 10<=a.timeout<=900:p.error('Timeout must be 10–900 seconds')
    exe=shutil.which('codex')
    if not exe:p.error('Codex executable unavailable; actual evaluation NOT RUN')
    a.directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    rows=[]
    for c in cases:
        r={'id':c['id'],'status':'NOT RUN'} if a.id and c['id'] not in a.id else execute_case(exe,c,a.directory,a.model,a.timeout)
        rows.append(r);print(r['id'],r['status'],flush=True)
    write(a.directory/'capture-manifest.json',{'model_requested':a.model,'results':rows,'limitation':'Capture is not independent evaluation; local Codex config and credentials still apply. Run only in an isolated synthetic OS account.'})
    write(a.directory/'review-template.json',{'reviewer':'','model_and_version':'','results':[{'id':c['id'],'response_sha256':r.get('response_sha256',''),'criteria':[{'criterion':v,'result':'NOT RUN','evidence':''} for v in c['criteria']]} for c,r in zip(cases,rows)]})
    return int(any(r['status']!='AWAITING REVIEW' for r in rows))
if __name__=='__main__':raise SystemExit(main())
