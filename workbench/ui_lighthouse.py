"""Local, operator-authorized Lighthouse observation adapter; no AI or hosted service.
Lighthouse is an optional installed executable, never downloaded automatically.
Raw LHR can contain private content: only allowlisted numeric results are retained.
"""
import json, math, os, shutil, subprocess, tempfile, re
from pathlib import Path
from urllib.parse import urlsplit
import core

CATEGORIES=('performance','accessibility','best-practices','seo')
METRICS=('first-contentful-paint','largest-contentful-paint','total-blocking-time','cumulative-layout-shift','speed-index','interactive','server-response-time')

def number(v):
    return v if type(v) in (int,float) and math.isfinite(v) and v>=0 else None

def measurement_profile(raw):
    c=raw.get('configSettings',{}); t=c.get('throttling') or {};screen=c.get('screenEmulation') or {};method=c.get('throttlingMethod');out={'formFactor':c.get('formFactor') if c.get('formFactor') in ('mobile','desktop') else None,'throttlingMethod':method if method in ('simulate','devtools','provided') else None,'throttling':{k:number(t.get(k)) for k in ('rttMs','throughputKbps','requestLatencyMs','downloadThroughputKbps','uploadThroughputKbps','cpuSlowdownMultiplier')},'screenEmulation':{k:number(screen.get(k)) for k in ('width','height','deviceScaleFactor')}}
    out['complete']=bool(out['throttlingMethod'] and all(v is not None for v in out['screenEmulation'].values()) and all(out['throttling'].get(k) is not None for k in ('rttMs','throughputKbps','cpuSlowdownMultiplier')));return out

def summarize(raw,url,device):
    if not isinstance(raw,dict):raise ValueError('Invalid Lighthouse report')
    if raw.get('runtimeError'):return {'status':'BLOCKED','reason':'Lighthouse runtime error; inspect original privately'}
    def endpoint(v):
        p=urlsplit(v);return (core.origin(v),p.path or '/',p.query,p.fragment)
    if endpoint(raw.get('requestedUrl',''))!=endpoint(url) or endpoint(raw.get('finalDisplayedUrl',raw.get('finalUrl','')))!=endpoint(url):raise ValueError('Lighthouse route differs from approved route')
    setting=raw.get('configSettings',{}).get('formFactor')
    if setting!=device:raise ValueError('Lighthouse device profile mismatch')
    version=raw.get('lighthouseVersion','')
    if not isinstance(version,str) or not re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?',version):raise ValueError('Missing Lighthouse version')
    cats={k:number(raw.get('categories',{}).get(k,{}).get('score')) for k in CATEGORIES}
    if any(v is None or v>1 for v in cats.values()):return {'status':'INCONCLUSIVE','reason':'Missing or invalid category scores'}
    audits=raw.get('audits',{});metrics={k:number(audits.get(k,{}).get('numericValue')) for k in METRICS}
    return {'status':'MEASURED','lighthouse_version':version,'device':device,'scores':{k:round(v*100,2) for k,v in cats.items()},'lab_metrics':metrics,'measurement_profile':measurement_profile(raw),'note':'Lab observation only; no field INP, WCAG conformance, or release approval. No raw URLs, screenshots, descriptions or details retained.'}

def scope(pid,screen_id,operator_import=False):
    import ui_audit
    s=core.get(pid);a=ui_audit.conf(s);plan=a.get('plan')
    if s.get('environment_issues'):raise ValueError('Current environment profile approval and synchronization required')
    if not plan or plan['scope_digest']!=core.scope_digest(s['project']):raise ValueError('Current audit discovery plan required')
    report=core.discovery_detail(pid,plan['discovery']);screen=next((x for x in report['screens'] if x['id']==screen_id),None)
    if not screen or screen.get('state_path'):raise ValueError('Observed base route required')
    from auth_session import auth_mode
    ac=next((x for x in s['project']['accounts'] if x['id']==screen['account']),None)
    if not ac or (auth_mode(ac)!='anonymous' and not operator_import):raise ValueError('Direct Lighthouse adapter supports anonymous routes only; authenticated audits require operator-controlled DevTools and separate manual verification')
    app=next(x for x in s['project']['applications'] if x['id']==screen['application']);url=screen['url'];p=urlsplit(url)
    if core.origin(url)!=core.origin(app['url']) or p.query or p.fragment:raise ValueError('Exact approved query-free base route required')
    return url,plan['discovery']

def run(pid,screen_id,build,device,confirm=False,report=None):
    if confirm is not True or device not in ('desktop','mobile') or not build.strip():raise ValueError('Confirm anonymous synthetic/public QA data, navigation and subresources; specify build and device')
    initial=core.get(pid);configuration=core.scope_digest(initial['project'])
    url,discovery=scope(pid,screen_id,operator_import=report is not None)
    if report is not None:
        p=Path(report)
        if p.stat().st_size>40_000_000:raise ValueError('Report too large')
        result=summarize(json.loads(p.read_text()),url,device);source='operator_import_unverified_provenance'
    else:
        exe=shutil.which('lighthouse');source='local_cli'
        if not exe:result={'status':'BLOCKED','reason':'Lighthouse executable unavailable; install locally using approved package manager'}
        else:
            with tempfile.TemporaryDirectory(prefix='testhero-lighthouse-') as tmp:
                path=Path(tmp)/'report.json';args=[exe,url,'--output=json','--output-path='+str(path),'--quiet','--only-categories='+','.join(CATEGORIES),'--chrome-flags=--headless --disable-extensions','--'+('preset=desktop' if device=='desktop' else 'form-factor=mobile')]
                # Keep credentials and arbitrary runtime configuration out of child environment.
                env={k:os.environ[k] for k in ('PATH','HOME','TMPDIR','TEMP','TMP','SYSTEMROOT','CHROME_PATH','LANG') if k in os.environ}
                try:
                    r=subprocess.run(args,cwd=tmp,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180)
                    result=summarize(json.loads(path.read_text()),url,device) if r.returncode==0 and path.is_file() and path.stat().st_size<=40_000_000 else {'status':'BLOCKED','reason':'Lighthouse process failed or report missing; verify local Chrome and CLI'}
                except (OSError,subprocess.TimeoutExpired,ValueError):result={'status':'BLOCKED','reason':'Lighthouse execution or report validation failed'}
    rec={**result,'id':core.uid(),'time':core.now(),'build':build,'screen_id':screen_id,'discovery':discovery,'device':device,'source':source,'scope_digest':configuration}
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);
        if core.scope_digest(s['project'])!=configuration or (s.get('ui_audit',{}).get('plan') or {}).get('discovery')!=discovery:raise ValueError('Audit scope changed during measurement; discard result and review')
        s.setdefault('ui_lighthouse',[]).append(rec);core.save(c,pid,s,'Lighthouse observation recorded')
    return rec
