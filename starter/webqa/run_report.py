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
    rows=instance_rows(data,cases);counts=Counter(r.get('status') if r.get('status') in STATUSES else 'INCONCLUSIVE' for r in rows)
    return {'instances':len(rows),'status_counts':dict(counts),'selected_cases':len(set(data.get('selected',[x['id'] for x in cases]))),'all_selected_pass':bool(rows) and all(x.get('status')=='PASS' for x in rows) and data.get('status','completed')=='completed','step_elapsed_ms':sum(s.get('elapsed_ms',0) for r in rows for s in r.get('step_results',[]))}

def outcome_chart(counts):
    """Counts only, usable in private and aggregate reports."""
    palette={'PASS':'#168366','FAIL':'#c23c51','BLOCKED':'#bb790c','NOT RUN':'#8995a7','PARTIAL':'#a36d16','INCONCLUSIVE':'#7664ad','REVIEW REQUIRED':'#426e9d'}
    total=sum(counts.values());parts=[];leg=[];pos=0
    for name in STATUSES:
        n=counts.get(name,0)
        if not n:continue
        width=n*1000/total;parts.append(f'<rect x="{pos:.3f}" y="0" width="{width:.3f}" height="22" fill="{palette.get(name,"#8995a7")}"/>');pos+=width
        leg.append(f'<span class="legend-item"><i style="background:{palette.get(name,"#8995a7")}"></i>{esc(name)} <b>{n}</b></span>')
    svg='<svg viewBox="0 0 1000 22" role="img" aria-label="Outcome distribution" preserveAspectRatio="none">'+''.join(parts)+'</svg>' if total else '<p>No planned instances.</p>'
    return '<div class="outcome-chart">'+svg+'<div class="legend">'+''.join(leg)+'</div></div>'

def section_links(items):
    return '<nav class="report-nav" aria-label="Report sections">'+''.join(f'<a href="#{esc(k)}">{esc(v)}</a>' for k,v in items)+'</nav>'

def render(data,cases,project=None,evidence_dir=None,include_images=False,previous=None,audit=None,public=False):
    """Private by default. Public variant only numeric counts; no project text, paths, IDs, evidence."""
    rows=instance_rows(data,cases);tot=summary(data,cases);counts=tot['status_counts'];by={x['id']:x for x in cases};project=project or {};accounts={x['id']:x for x in project.get('accounts',[])}
    def badge(v):return f'<span class="status {"pass" if v=="PASS" else "fail" if v=="FAIL" else "pending"}">{esc(v)}</span>'
    def table(headers,body):return '<div class="scroll" tabindex="0" role="region" aria-label="Scrollable data table"><table><thead><tr>'+''.join('<th scope="col">'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div>'
    def row(values):return '<tr>'+''.join('<td>'+esc(x)+'</td>' for x in values)+'</tr>'
    metrics=''.join(f'<div class="kpi tone-{k.lower().replace(chr(32),chr(45))}"><span>{esc(k)}</span><strong>{counts.get(k,0)}</strong></div>' for k in STATUSES)
    passed=tot['all_selected_pass'];verdict='All selected instances passed' if passed else 'Selected run not fully passed';title='TestHero · Test execution report'
    links=[('summary','Summary')]+([('context','Run context'),('coverage','Coverage'),('results','Test results'),('evidence','Visual evidence')] if not public else [])
    rate=counts.get('PASS',0)*100/tot['instances'] if tot['instances'] else None
    rate_text=f'{rate:.1f}%' if rate is not None else '—'
    header=f'<a class="skip" href="#main-content">Skip to report content</a><header><div class="eyebrow">TESTHERO / QUALITY ENGINEERING</div><h1>{title}</h1><p>{esc(verdict)} · Not production approval</p></header><main id="main-content" tabindex="-1">'+section_links(links)+f'<section id="summary"><div class="section-heading"><div><div class="eyebrow sub">01 / OUTCOMES</div><h2>Execution summary</h2></div><span class="status {"pass" if passed else "pending"}">{"ALL SELECTED PASS" if passed else "REVIEW REQUIRED"}</span></div><div class="hero-grid"><div class="rate"><span>Pass / planned instances</span><strong>{rate_text}</strong><small>{counts.get("PASS",0)} of {tot["instances"]}</small></div><div class="distribution">{outcome_chart(counts)}<p>{tot["selected_cases"]} selected cases · {tot["step_elapsed_ms"]/1000:.2f}s recorded step time (not wall-clock time)</p></div></div><div class="grid">{metrics}</div><p class="muted">Blocked, incomplete and unexecuted instances remain in the denominator. This is selected-run evidence, not a release decision.</p></section>'
    if public:return document(title,header+'<section><h2>Scope</h2><p>Aggregate-only shareable report. No case identifiers, raw text or evidence exported.</p></section></main>')
    header+=f'<section id="context"><h2>Run context</h2><p class="notice">PRIVATE LOCAL REPORT — may contain approved business expectations and tester notes. Raw values, credentials, variable contents and URLs are not copied from steps. Do not distribute without review.</p>'+table(['Field','Value'],[row((k,v)) for k,v in [('Run ID',data.get('id',data.get('run_id'))),('Build',data.get('build')),('Environment',data.get('environment')),('Named profile',data.get('environment_profile','Unmanaged project')),('Started',data.get('time')),('Completed',data.get('completed')),('Run state',data.get('status','completed')),('Worker count',data.get('execution_snapshot',{}).get('parallel_workers',1))]])+'</section>'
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
    header+='<section id="coverage"><h2>Execution coverage</h2><p>Role/profile counts overlap for multi-role cases; this is selected-run coverage, not full application coverage.</p>'+table(['Role','Browser engine','Viewport','Theme','Status','Instances'],[row((*k,v)) for k,v in sorted(scopes.items())])+'</section>'
    if audit:header+='<section><h2>Audit release assessment (current saved plan)</h2>'+table(['Metric','Value'],[row((k,audit.get(k))) for k in ('score','verification_coverage','verdict')])+'<p>Separate build-wide assessment; not derived solely from this run.</p></section>'
    header+='<section id="results"><h2>Detailed test results</h2><div class="filters"><label>Search case details <input id="search" type="search" placeholder="Case, role, requirement…"></label><label><span id="status-label">Status</span><select id="status" aria-labelledby="status-label"><option value="">All statuses</option>'+''.join(f'<option>{esc(s)}</option>' for s in STATUSES)+'</select></label><button id="expand" type="button">Expand visible cases</button><button id="collapse" type="button">Collapse cases</button><span id="visible" role="status" aria-live="polite"></span></div>'+''.join(details)+'</section><section id="evidence"><h2>Private visual evidence gallery</h2>'+(''.join(gallery) or '<p>No embedded images. Raw traces are never embedded. Evidence capture and synthetic-data confirmation are separate opt-ins.</p>')+'</section></main>'
    return document(title,header)

def document(title,body):
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"><title>'''+esc(title)+'''</title><style>
:root{color-scheme:light;--ink:#142b41;--line:#d4dce5;--muted:#4a5c70}*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,sans-serif;color:var(--ink);background:#eef2f6}header{background:#173650;color:white;padding:28px max(4vw,16px)}h1{font-size:clamp(24px,4vw,36px);margin:.25em 0}.eyebrow{font-size:12px;letter-spacing:.14em;font-weight:700}main{max-width:1440px;margin:auto;padding:20px max(2vw,12px)}section{background:white;border:1px solid var(--line);border-radius:12px;margin:0 0 18px;padding:18px}h2{font-size:21px;margin:0 0 12px}h3{font-size:16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:10px}.kpi{padding:12px;border:1px solid var(--line);border-radius:8px}.kpi span{display:block;color:var(--muted);font-size:12px}.kpi strong{font-size:30px}.skip{position:absolute;left:12px;top:-100px;background:#fff;padding:10px;z-index:10}.skip:focus{top:8px}.scroll{overflow:auto;max-width:100%}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:8px;vertical-align:top;border-bottom:1px solid var(--line);overflow-wrap:anywhere}th{background:#edf2f7}details{margin:10px 0;border:1px solid var(--line);border-radius:8px;padding:10px}summary{cursor:pointer;padding:6px;overflow-wrap:anywhere}.status{font-size:11px;font-weight:700;padding:3px 8px;border-radius:4px;display:inline-block}.pass{background:#d9f5e2;color:#12542e}.fail{background:#fee0e0;color:#8c1919}.pending{background:#fff0cc;color:#744800}.filters{display:flex;gap:10px;flex-wrap:wrap;align-items:end;margin-bottom:14px}label{display:flex;flex-direction:column;font-size:13px}input,select,button{font:inherit;padding:8px;border:1px solid #718096;border-radius:6px;background:white;color:var(--ink);min-height:44px}button{cursor:pointer}:focus-visible{outline:3px solid #1d4ed8;outline-offset:2px}.notice{border-left:4px solid #9a6400;padding:8px 12px;background:#fff6df}figure{margin:12px 0}img{max-width:100%;height:auto;border:1px solid var(--line)}figcaption{overflow-wrap:anywhere}a{color:#174e91}[hidden]{display:none!important}@media print{body{background:white}section{break-inside:avoid}.filters{display:none}header{color:black;background:white}}
:root{--ink:#14263a;--muted:#536779;--line:#d9e2ec;--brand:#153f56;--teal:#168366}body{background:#f3f6f9;font-size:15px}header{padding:34px max(calc((100vw - 1320px)/2),24px);background:#173b50;border-bottom:5px solid #258d7e}header p{margin:4px 0 0;color:#d8e5ee}header .eyebrow{color:#a6dfd6}h1{font-size:clamp(26px,4vw,39px);letter-spacing:-.035em}main{max-width:1360px;padding:24px max(2vw,12px)}section{padding:24px;margin-bottom:18px;border-radius:15px;box-shadow:0 2px 12px #162d4310;min-width:0}h2{font-size:22px;letter-spacing:-.025em}h3{font-size:16px}.report-nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}.report-nav a{padding:9px 14px;background:#fff;border:1px solid var(--line);border-radius:7px;color:#23485b;text-decoration:none;font-weight:600;font-size:13px}.report-nav a:hover{text-decoration:underline}.section-heading{display:flex;justify-content:space-between;gap:12px;align-items:start;flex-wrap:wrap}.sub{color:#587183;font-size:11px}.hero-grid{display:grid;grid-template-columns:minmax(160px, .6fr) minmax(0,2fr);gap:20px;align-items:center;margin:12px 0 20px}.rate{padding:18px;border-left:4px solid var(--teal);background:#eef6f4;border-radius:8px}.rate span,.rate small{display:block;color:#365a58;font-size:12px}.rate strong{display:block;font-size:clamp(35px,5vw,54px);letter-spacing:-.05em;font-variant-numeric:tabular-nums;line-height:1.2}.outcome-chart svg{display:block;width:100%;height:24px;border-radius:6px;overflow:hidden}.legend{display:flex;gap:10px 18px;flex-wrap:wrap;margin-top:12px}.legend-item{font-size:12px;display:inline-flex;align-items:center;gap:5px;color:#354b5f}.legend-item i{width:9px;height:9px;border-radius:2px;flex:none}.distribution p{font-size:13px;color:var(--muted);margin:12px 0 0}.grid{grid-template-columns:repeat(auto-fit,minmax(112px,1fr));gap:10px}.kpi{border-top:3px solid #a8b6c4;background:#fbfcfd;min-width:0}.kpi.tone-pass{border-top-color:#168366}.kpi.tone-fail{border-top-color:#c23c51}.kpi.tone-blocked{border-top-color:#bb790c}.kpi strong{font-size:29px;font-variant-numeric:tabular-nums}.kpi span{font-weight:650;overflow-wrap:anywhere}.muted{color:var(--muted);font-size:13px}.status{letter-spacing:.02em}.scroll{border:1px solid var(--line);border-radius:9px;margin:10px 0 14px}th{background:#edf3f7;color:#354e62;font-size:12px;font-weight:650}th,td{padding:10px 12px}tbody tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#f9fbfc}details.case{padding:0;border-radius:10px;overflow:hidden}details.case>summary{padding:14px;background:#f7f9fb;font-weight:500}details.case[open]{padding:0 12px 14px}details.case[open]>summary{margin:0 -12px 12px;border-bottom:1px solid var(--line)}.filters{padding:12px;background:#f5f8fa;border-radius:9px}.filters label{min-width:0}.filters input{max-width:100%}.notice{font-size:13px;border-radius:6px}.score-table{font-variant-numeric:tabular-nums}.report-foot{color:var(--muted);font-size:12px;text-align:center;margin:20px 0}.kpi,.distribution,.hero-grid{min-width:0}button{font-weight:600}a:focus-visible{outline-offset:3px}@media(max-width:640px){header{padding:24px 16px}section{padding:14px}.hero-grid{grid-template-columns:1fr;gap:12px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.filters>*{max-width:100%;width:100%}.report-nav a{font-size:12px;padding:8px 10px}.rate strong{font-size:42px}h2{font-size:20px}}@media print{.report-nav,.filters{display:none}section{box-shadow:none;border:1px solid #bbb;break-inside:auto}header{border-bottom:2px solid #333}header p,header .eyebrow{color:#333}.rate{background:white}details.case{break-inside:auto}table{font-size:10px}.scroll{overflow:visible}}
 </style></head><body>'''+body+'''<script>const q=document.getElementById('search'),s=document.getElementById('status'),cases=[...document.querySelectorAll('details.case')];function filter(){let n=0;for(const c of cases){c.hidden=!!((s.value&&s.value!==c.dataset.status)||(q.value&&!c.textContent.toLowerCase().includes(q.value.toLowerCase())));if(!c.hidden)n++}document.getElementById('visible').textContent=n+' visible'}if(q&&s){q.addEventListener('input',filter);s.addEventListener('change',filter);document.getElementById('expand').onclick=()=>cases.filter(c=>!c.hidden).forEach(c=>c.open=true);document.getElementById('collapse').onclick=()=>cases.forEach(c=>c.open=false);filter()}</script></body></html>'''

def write_report(path,data,cases,**kwargs):return atomic(path,render(data,cases,**kwargs))
