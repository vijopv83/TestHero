"""Build-scoped quality evidence, separate from human release approval. Local/offline."""
from collections import Counter
from pathlib import Path
import core
from advanced import variants
from run_report import document,esc,outcome_chart,section_links,atomic,STATUSES


def collect(pid,build):
    if not isinstance(build,str) or not build.strip() or len(build)>200:raise ValueError('Exact build identifier required')
    s=core.get(pid);p=s['project'];approved=set(s['approved_ids']);active=[c for c in s['catalog']['cases'] if c.get('status')=='active' and not c.get('audit')]
    latest={};attempts=[];cases={c['id']:c for c in active}
    for run in core.runs(pid):
        if run['build']!=build:continue
        detail=core.run_detail(pid,run['id']);snap=detail.get('snapshot') or {};old={c['id']:c for c in snap.get('catalog',{}).get('cases',[])}
        attempts.append({'id':run['id'],'state':run['status'],'time':run['time'],'counts':dict(Counter(r.get('status','INCONCLUSIVE') for r in detail.get('results',[])))})
        for cid in run['selected']:
            if cid not in cases or cid in latest:continue
            # Newest selected attempt wins, even when stale or interrupted. Do not resurrect an older pass.
            compatible=bool(snap.get('project') and cid in old and core.case_digest(p,cases[cid])==core.case_digest(snap['project'],old[cid]))
            latest[cid]=(run,compatible,[r for r in detail.get('results',[]) if r.get('id')==cid])
    rows=[]
    for c in active:
        planned=variants(c);match=latest.get(c['id']);run,compatible,results=match if match else ({},False,[])
        for d,_ in planned:
            rr=[r for r in results if r.get('dataset')==d and r.get('revision')==c['revision']]
            if c['id'] not in approved or s.get('environment_issues') or (match and not compatible):status='REVIEW REQUIRED'
            elif not match:status='NOT RUN'
            elif len(rr)>1:status='INCONCLUSIVE'
            elif run['status']!='completed':status='BLOCKED' if run['status']=='interrupted' else 'NOT RUN'
            elif not rr:status='NOT RUN'
            else:status=rr[0].get('status','INCONCLUSIVE')
            if status not in STATUSES:status='INCONCLUSIVE'
            rows.append({'id':c['id'],'revision':c['revision'],'title':c['title'],'dataset':d,'status':status,'run':run.get('id'),'priority':c.get('priority'),'profile':c.get('ui_profile',{})})
    counts=dict(Counter(r['status'] for r in rows));audit=None
    if s.get('ui_audit',{}).get('plan'):
        from ui_audit import score
        a=score(pid,build);audit={k:a[k] for k in ('score','verification_coverage','verdict','gates','categories','measurements','lighthouse','applicability_review','visual_comparisons') if k in a}
    from quality_performance import evaluate
    perf=evaluate(s,build);required=[r for r in perf['rows'] if r['required']]
    # Not a release recommendation. The existing audit gates and authorized reviewers remain authoritative.
    attention=bool(not rows or any(r['status']!='PASS' for r in rows) or not audit or audit.get('verdict')!='Ready for release approval' or not required or any(r['status']!='PASS' for r in required))
    current=core.get(pid)
    if current['version']!=s['version'] or core.digest(current['project'],current['catalog'])!=core.digest(p,s['catalog']):raise ValueError('Project changed while collecting report; regenerate')
    if [(r['id'],r['status'],dict(Counter(v.get('status','INCONCLUSIVE') for v in r['results']))) for r in core.runs(pid) if r['build']==build]!=[(r['id'],r['state'],r['counts']) for r in attempts]:raise ValueError('Run history changed while collecting report; regenerate')
    return {'project':s['name'],'build':build,'environment':p['environment'],'profile':(s.get('managed_environment') or {}).get('profile'),'generated':core.now(),'counts':counts,'rows':rows,'attempts':attempts,'audit':audit,'performance':perf,'attention':attention,'environment_issues':bool(s.get('environment_issues'))}


def render(data,public=False):
    counts=data['counts'];total=sum(counts.values());rate=100*counts.get('PASS',0)/total if total else None
    rate_label=f'{rate:.1f}%' if rate is not None else '—'
    def table(headers,rows):return '<div class="scroll" tabindex="0" role="region" aria-label="Scrollable quality table"><table><thead><tr>'+''.join(f'<th scope="col">{esc(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{esc(v)}</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table></div>'
    def section(id,title,body):return f'<section id="{id}"><h2>{esc(title)}</h2>{body}</section>'
    def kpi(k,v):return f'<div class="kpi"><span>{esc(k)}</span><strong>{esc(v)}</strong></div>'
    audit=data.get('audit');perf=data['performance']['rows'];pcount=Counter(x['status'] for x in perf);gcount=Counter(audit.get('gates',{}).values()) if audit else Counter()
    links=[('summary','Overview'),('functional','Functional'),('audit','UI/UX'),('performance','Performance'),('history','History')]
    h='<a class="skip" href="#main-content">Skip to report content</a><header><div class="eyebrow">TESTHERO / BUILD QUALITY</div><h1>Build quality evidence</h1><p>'+('Aggregate-only shareable report' if public else esc(data['project'])+' · '+esc(data['environment'])+' · '+esc(data['build']))+' · Not production approval</p></header><main id="main-content" tabindex="-1">'+section_links(links)
    h+=section('summary','Executive overview',f'<div class="section-heading"><p>Evidence review only. {"Attention required" if data["attention"] else "Review evidence with the authorized owner"}.</p></div><div class="hero-grid"><div class="rate"><span>Functional pass / planned</span><strong>{rate_label}</strong><small>{counts.get("PASS",0)} of {total} instances</small></div><div class="distribution">{outcome_chart(counts)}</div></div><div class="grid">'+kpi('Functional instances',total)+kpi('UI/UX score',audit.get('score') if audit else 'Not run')+kpi('Budget checks passed',pcount.get('PASS',0))+kpi('Saved run attempts',len(data['attempts']))+'</div><p class="muted">Current catalogue and approvals, exact build and environment. Missing or stale evidence stays unresolved. No combined release score is invented.</p>')
    h+=section('functional','Functional and profile coverage',table(['Outcome','Instances'],[(k,counts.get(k,0)) for k in STATUSES])+('' if public else table(['Case / revision','Test','Dataset','Priority','Browser / viewport','Outcome','Run'],[(f'{r["id"]} / {r["revision"]}',r['title'],r['dataset'],r['priority'],f'{r["profile"].get("browser","default")} {r["profile"].get("width","—")} × {r["profile"].get("height","—")}',r['status'],r['run']) for r in data['rows']])))
    if audit:
        details=table(['Gate outcome','Count'],sorted(gcount.items()))
        if not public:
            details+=table(['Category','Earned','Applicable','Coverage %'],[(r['category'],r['earned'],r['maximum'],r['coverage']) for r in audit.get('categories',[])])+table(['Gate','Status'],list(audit.get('gates',{}).items()))
            details+=table(['Screen','Role','Engine','Viewport','Required','Conclusive','Failed'],[(r['screen'],r['role'],r['engine'],f'{r["width"]} × {r["height"]}',r['required'],r['conclusive'],r['failed']) for r in audit.get('measurements',{}).get('responsive_role_matrix',[])])
        h+=section('audit','UI/UX audit',f'<p>{esc(audit["verdict"])} · {esc(audit["verification_coverage"])}% conclusive coverage. Separate current audit assessment.</p>'+details)
    else:h+=section('audit','UI/UX audit','<p>NOT RUN — no current audit plan. No accessibility or responsive certification implied.</p>')
    details=table(['Budget outcome','Count'],sorted(pcount.items())) if perf else '<p>NOT RUN — no reviewed page/device budgets.</p>'
    if not public:
        details+=table(['Page / device','Metric','Observed','Limit','Direction','Outcome'],[(f'{r["screen_id"]} / {r["device"]}',c['metric'],c['observed'],c['limit'],c['direction'],c['status']) for r in perf for c in r['checks']]) if any(r['checks'] for r in perf) else ''
        if perf:details+=table(['Page','Device','Required','Budget outcome'],[(r['screen_id'],r['device'],r['required'],r['status']) for r in perf])
        observations=(audit or {}).get('lighthouse',[])
        if observations:details+=table(['Screen','Device','Status','Source','Performance','Accessibility','Best practices','SEO','LCP ms','CLS'],[(r['screen_id'],r['device'],r['status'],r.get('source'),r.get('scores',{}).get('performance'),r.get('scores',{}).get('accessibility'),r.get('scores',{}).get('best-practices'),r.get('scores',{}).get('seo'),r.get('lab_metrics',{}).get('largest-contentful-paint'),r.get('lab_metrics',{}).get('cumulative-layout-shift')) for r in observations])
    h+=section('performance','Performance and Lighthouse',details+'<p class="muted">Lab observations only. Imported evidence requires review; no field Web Vitals or full WCAG claim.</p>')
    h+=section('history','Saved attempts',table(['State','Count'],sorted(Counter(r['state'] for r in data['attempts']).items())) if public else table(['Run','Timestamp','State','Recorded outcome counts'],[(r['id'],r['time'],r['state'],str(r['counts'])) for r in data['attempts']]))
    return document('TestHero · Build quality evidence',h+'<p class="report-foot">Offline local report · Human review required · No external AI</p></main>')


def export(pid,build,out,public=False):
    path=Path(out)
    if path.exists() or path.is_symlink():raise ValueError('Choose a new report destination')
    data=collect(pid,build);atomic(path,render(data,public));return {'output':str(path),'public':public,'functional_counts':data['counts'],'attention':data['attention']}
