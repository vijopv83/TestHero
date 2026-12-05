"""Offline private run report, shared by CLI, Workbench and CI. No external assets."""
import base64, html, json, os, re, tempfile
from collections import Counter
from pathlib import Path
from advanced import variants
STATUSES=('PASS','FAIL','BLOCKED','NOT RUN','PARTIAL','INCONCLUSIVE','REVIEW REQUIRED')
EVIDENCE=re.compile(r'[a-f0-9]{32}-[a-f0-9]{32}\.(png|zip)\Z')
def esc(v):return html.escape(str(v if v is not None else '—'),quote=True)
def atomic(path,content):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,tmp=tempfile.mkstemp(prefix='.report-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(content);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return path

def instance_rows(data,cases):
    by={x['id']:x for x in cases};selected=data.get('selected',list(by));rows=list(data.get('results',[]));seen={(x['id'],x.get('dataset')) for x in rows}
    # Missing results stay visible; never silently turn a missing dataset into a pass.
    for i in selected:
        c=by.get(i,{})
        planned=[d for d,_ in variants(c)] if c else [None]
        for d in planned:
            if (i,d) not in seen:rows.append({'id':i,'dataset':d,'revision':c.get('revision'),'status':'NOT RUN','reason':'No recorded result for selected instance','step_results':[]})
    return rows

def summary(data,cases):
    rows=instance_rows(data,cases);counts=Counter(r.get('status','INCONCLUSIVE') for r in rows)
    return {'instances':len(rows),'status_counts':dict(counts),'selected_cases':len(set(data.get('selected',[x['id'] for x in cases]))),'all_selected_pass':bool(rows) and all(x.get('status')=='PASS' for x in rows) and data.get('status','completed')=='completed','step_elapsed_ms':sum(s.get('elapsed_ms',0) for r in rows for s in r.get('step_results',[]))}

def render(data,cases,project=None,evidence_dir=None,include_images=False,previous=None,audit=None,public=False):
    """Private by default. Public variant only numeric counts; no project text, paths, IDs, evidence."""
    rows=instance_rows(data,cases);tot=summary(data,cases);counts=tot['status_counts'];by={x['id']:x for x in cases};project=project or {};accounts={x['id']:x for x in project.get('accounts',[])}
    def badge(v):return f'<span class="status {"pass" if v=="PASS" else "fail" if v=="FAIL" else "pending"}">{esc(v)}</span>'
    def table(headers,body):return '<div class="scroll" tabindex="0" role="region" aria-label="Scrollable data table"><table><thead><tr>'+''.join('<th scope="col">'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div>'
    def row(values):return '<tr>'+''.join('<td>'+esc(x)+'</td>' for x in values)+'</tr>'
    metrics=''.join(f'<div class="kpi"><span>{esc(k)}</span><strong>{counts.get(k,0)}</strong></div>' for k in STATUSES)
    passed=tot['all_selected_pass'];verdict='All selected instances passed' if passed else 'Selected run not fully passed';title='TestHero · Test execution report'
    header=f'<a class="skip" href="#main-content">Skip to report content</a><header><div class="eyebrow">TESTHERO / QUALITY ENGINEERING</div><h1>{title}</h1><p>{esc(verdict)} · Not production approval</p></header><main id="main-content" tabindex="-1"><section><h2>Execution summary</h2><div class="grid">{metrics}</div><p>{tot["instances"]} test instances · {tot["selected_cases"]} selected cases · {tot["step_elapsed_ms"]/1000:.2f}s recorded step time (not wall-clock time)</p></section>'
    if public:return document(title,header+'<section><h2>Scope</h2><p>Aggregate-only shareable report. No case identifiers, raw text or evidence exported.</p></section></main>')
    header+=f'<section><h2>Run context</h2><p class="notice">PRIVATE LOCAL REPORT — may contain approved business expectations and tester notes. Raw values, credentials, variable contents and URLs are not copied from steps. Do not distribute without review.</p>'+table(['Field','Value'],[row((k,v)) for k,v in [('Run ID',data.get('id',data.get('run_id'))),('Build',data.get('build')),('Environment',data.get('environment')),('Named profile',data.get('environment_profile','Unmanaged project')),('Started',data.get('time')),('Completed',data.get('completed')),('Run state',data.get('status','completed')),('Worker count',data.get('execution_snapshot',{}).get('parallel_workers',1))]])+'</section>'
    scopes=Counter(); details=[];gallery=[];image_bytes=0
    old={(x['id'],x.get('dataset'),x.get('revision')):x.get('status') for x in (previous or {}).get('results',[])}
    for n,r in enumerate(rows,1):
        c=by.get(r['id'],{});meta=c.get('audit',{});profile=r.get('ui_profile',c.get('ui_profile',{})) or {};st=r.get('status','INCONCLUSIVE');roles=sorted({accounts.get(s.get('account'),{}).get('role',s.get('account','—')) for s in c.get('steps',[])}) or [meta.get('role','—')]
        for role in roles:scopes[(role,profile.get('browser','default'),str(profile.get('width','—'))+' × '+str(profile.get('height','—')),profile.get('theme','default'),st)]+=1
        planned={};actual={(s.get('phase'),s.get('step')):s for s in r.get('step_results',[])}
        for phase,field in [('setup','setup_steps'),('test','steps'),('cleanup','cleanup_steps')]:
            for i,s in enumerate(c.get(field,[]),1):planned[phase,i]=s
        steps=[]
        for key in dict.fromkeys([*planned,*actual]):
            p=planned.get(key,{});a=actual.get(key,{});m=a.get('audit_metrics',{});expectation=p.get('expected') if p.get('action','').startswith('assert_') and p.get('action') not in ('assert_url','assert_value','assert_text') else None
            # Literal strings, inputs, URLs, locators and session data are intentionally omitted.
            if p.get('action') in ('assert_text','assert_value','assert_url'):expectation='Approved exact assertion (value omitted)'
            if p.get('action') in ('assert_ui_audit','assert_ui_visual'):expectation=p.get('probe','Approved visual baseline')
            actual_summary=json.dumps(m,ensure_ascii=False,sort_keys=True) if m else ('Assertion matched' if a.get('status')=='PASS' and a.get('action','').startswith('assert_') else a.get('reason','—'))
            steps.append(row((key[0],key[1],a.get('account',p.get('account')),a.get('action',p.get('action')),a.get('status','NOT RUN'),a.get('elapsed_ms'),expectation,actual_summary)))
        evidence=[]
        for name in r.get('evidence',[]):
            if not isinstance(name,str) or not EVIDENCE.fullmatch(name):continue
            label=r.get('evidence_labels',{}).get(name,'Private screenshot' if name.endswith('.png') else 'Private trace')
            evidence.append(esc(label)+' · '+esc(name))
            if include_images and name.endswith('.png') and evidence_dir:
                f=Path(evidence_dir)/name
                if f.is_file() and not f.is_symlink() and f.stat().st_size<=3_000_000 and image_bytes+f.stat().st_size<=20_000_000:
                    from PIL import Image
                    from io import BytesIO
                    try:
                        with Image.open(f) as im:
                            if im.format!='PNG' or im.width*im.height>20_000_000:continue
                            buf=BytesIO();im.convert('RGB').save(buf,format='PNG');raw=buf.getvalue()
                        if len(raw)>3_000_000 or image_bytes+len(raw)>20_000_000:continue
                        image_bytes+=len(raw);gallery.append(f'<figure><figcaption>{esc(r["id"])} / {esc(r.get("dataset"))} · {esc(label)}</figcaption><img alt="Private execution screenshot for test {esc(r["id"])}" loading="lazy" src="data:image/png;base64,{base64.b64encode(raw).decode()}"></figure>')
                    except (OSError,ValueError):pass
        prev=old.get((r['id'],r.get('dataset'),r.get('revision')),'Not compared')
        fields=[('Case revision',r.get('revision',c.get('revision'))),('Dataset',r.get('dataset','default')),('Priority',c.get('priority')),('Automation',c.get('automation')),('Role(s)',', '.join(roles)),('Requirements',', '.join(f'{k} v{v}' for k,v in c.get('requirements',{}).items())),('Screen / audit check',str(meta.get('screen_id','—'))+' / '+str(meta.get('check_id','—'))),('Profile',json.dumps(profile,ensure_ascii=False)),('Expected business outcome',c.get('expected')),('Actual outcome',r.get('reason',r.get('evidence_note','See assertion and step results; raw observed values not retained'))),('Cleanup',r.get('cleanup_status')),('Triage',r.get('triage',{}).get('category','Not classified')),('Defect confirmation','Not established by execution alone'),('Previous comparable result',prev),('Evidence', '; '.join(evidence) or 'None retained')]
        if r.get('actual_context'):fields.append(('Human-verified platform / AT',json.dumps(r['actual_context'],ensure_ascii=False)))
        if c.get('automation')=='manual':fields.append(('Manual procedure',json.dumps({k:v for k,v in c.get('manual_procedure',{}).items() if k not in ('route','selector','frame_path')},ensure_ascii=False)))
        details.append(f'<details class="case" data-status="{esc(st)}" {"open" if st!="PASS" else ""}><summary>{badge(st)} <strong>{esc(r["id"])}</strong> · {esc(c.get("title","Case definition unavailable"))} · {esc(r.get("dataset") or "default")}</summary>'+table(['Case detail','Value'],[row(x) for x in fields])+'<h3>Step-by-step execution</h3>'+ (table(['Phase','Step','Account','Action','Status','ms','Expected','Actual / evidence'],steps) if steps else '<p>No recorded automated steps.</p>')+'</details>')
    header+='<section><h2>Execution coverage</h2><p>Role/profile counts overlap for multi-role cases; this is selected-run coverage, not full application coverage.</p>'+table(['Role','Browser engine','Viewport','Theme','Status','Instances'],[row((*k,v)) for k,v in sorted(scopes.items())])+'</section>'
    if audit:header+='<section><h2>Audit release assessment (current saved plan)</h2>'+table(['Metric','Value'],[row((k,audit.get(k))) for k in ('score','verification_coverage','verdict')])+'<p>Separate build-wide assessment; not derived solely from this run.</p></section>'
    header+='<section><h2>Detailed test results</h2><div class="filters"><label>Search case details <input id="search" type="search" placeholder="Case, role, requirement…"></label><label><span id="status-label">Status</span><select id="status" aria-labelledby="status-label"><option value="">All statuses</option>'+''.join(f'<option>{esc(s)}</option>' for s in STATUSES)+'</select></label><button id="expand" type="button">Expand visible cases</button><button id="collapse" type="button">Collapse cases</button><span id="visible" role="status" aria-live="polite"></span></div>'+''.join(details)+'</section><section><h2>Private visual evidence gallery</h2>'+(''.join(gallery) or '<p>No embedded images. Raw traces are never embedded. Evidence capture and synthetic-data confirmation are separate opt-ins.</p>')+'</section></main>'
    return document(title,header)

def document(title,body):
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"><title>'''+esc(title)+'''</title><style>
:root{color-scheme:light;--ink:#142b41;--line:#d4dce5;--muted:#4a5c70}*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,sans-serif;color:var(--ink);background:#eef2f6}header{background:#173650;color:white;padding:28px max(4vw,16px)}h1{font-size:clamp(24px,4vw,36px);margin:.25em 0}.eyebrow{font-size:12px;letter-spacing:.14em;font-weight:700}main{max-width:1440px;margin:auto;padding:20px max(2vw,12px)}section{background:white;border:1px solid var(--line);border-radius:12px;margin:0 0 18px;padding:18px}h2{font-size:21px;margin:0 0 12px}h3{font-size:16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:10px}.kpi{padding:12px;border:1px solid var(--line);border-radius:8px}.kpi span{display:block;color:var(--muted);font-size:12px}.kpi strong{font-size:30px}.skip{position:absolute;left:12px;top:-100px;background:#fff;padding:10px;z-index:10}.skip:focus{top:8px}.scroll{overflow:auto;max-width:100%}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:8px;vertical-align:top;border-bottom:1px solid var(--line);overflow-wrap:anywhere}th{background:#edf2f7}details{margin:10px 0;border:1px solid var(--line);border-radius:8px;padding:10px}summary{cursor:pointer;padding:6px;overflow-wrap:anywhere}.status{font-size:11px;font-weight:700;padding:3px 8px;border-radius:4px;display:inline-block}.pass{background:#d9f5e2;color:#12542e}.fail{background:#fee0e0;color:#8c1919}.pending{background:#fff0cc;color:#744800}.filters{display:flex;gap:10px;flex-wrap:wrap;align-items:end;margin-bottom:14px}label{display:flex;flex-direction:column;font-size:13px}input,select,button{font:inherit;padding:8px;border:1px solid #718096;border-radius:6px;background:white;color:var(--ink);min-height:44px}button{cursor:pointer}:focus-visible{outline:3px solid #1d4ed8;outline-offset:2px}.notice{border-left:4px solid #9a6400;padding:8px 12px;background:#fff6df}figure{margin:12px 0}img{max-width:100%;height:auto;border:1px solid var(--line)}figcaption{overflow-wrap:anywhere}a{color:#174e91}[hidden]{display:none!important}@media print{body{background:white}section{break-inside:avoid}.filters{display:none}header{color:black;background:white}} </style></head><body>'''+body+'''<script>const q=document.getElementById('search'),s=document.getElementById('status'),cases=[...document.querySelectorAll('details.case')];function filter(){let n=0;for(const c of cases){c.hidden=!!((s.value&&s.value!==c.dataset.status)||(q.value&&!c.textContent.toLowerCase().includes(q.value.toLowerCase())));if(!c.hidden)n++}document.getElementById('visible').textContent=n+' visible'}if(q&&s){q.addEventListener('input',filter);s.addEventListener('change',filter);document.getElementById('expand').onclick=()=>cases.filter(c=>!c.hidden).forEach(c=>c.open=true);document.getElementById('collapse').onclick=()=>cases.forEach(c=>c.open=false);filter()}</script></body></html>'''

def write_report(path,data,cases,**kwargs):return atomic(path,render(data,cases,**kwargs))
