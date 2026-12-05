"""UI audit orchestration over the existing project, approvals, cases and runs."""
import argparse, copy, csv, hashlib, html, json, os, re, sys, tempfile, shutil
from pathlib import Path
import core
from ui_probes import profile
ROOT=Path(__file__).resolve().parents[1]
CHECKS=json.loads((ROOT/'references/ui-ux-audit/checks.json').read_text())
CHECK_BY={x['id']:x for x in CHECKS}
GATES=['critical_defects','high_release_blockers','critical_workflows','feature_preservation','critical_visual_regression','critical_accessibility','mandatory_verification','role_and_data_exposure','defect_retests','required_approvals','mandatory_baselines','required_evidence']
MODES={'quick':['UI-03','UX-03','QA-01','QA-02'],'comprehensive':None,'accessibility':['QA-02','UI-03','UI-06'],'responsive':['QA-01'],'design-system':['UI-01','UI-02','UI-03','UI-04','UI-05','UI-06','UI-07','UI-08'],'workflow':['UX-01','UX-02','UX-03','UX-04','UX-05','UX-06','UX-07'],'visual':['QA-05'],'role':['QA-04'],'change':None,'release':None,'custom':None}

def hashobj(x):return hashlib.sha256(core.dump(x).encode()).hexdigest()
def conf(s):
    a=s.get('ui_audit')
    if not a:raise ValueError('Initialize UI audit first')
    return a

def configure(pid,b):
    mode=b.get('mode','comprehensive'); selected=b.get('checks')
    if mode not in MODES:raise ValueError('Unknown audit mode')
    if mode=='custom' and not selected:raise ValueError('Select custom checks')
    if selected is None:selected=[x['id'] for x in CHECKS if MODES[mode] is None or x['category'] in MODES[mode]]
    if not isinstance(selected,list) or not selected or len(set(selected))!=len(selected) or not set(selected)<=set(CHECK_BY):raise ValueError('Invalid check selection')
    profiles=b.get('profiles',[{'width':390,'height':844,'browser':'chromium','theme':'default'},{'width':1440,'height':900,'browser':'chromium','theme':'default'}])
    if not isinstance(profiles,list) or not 1<=len(profiles)<=24 or len({hashobj(p) for p in profiles})!=len(profiles):raise ValueError('1–24 unique viewport profiles required')
    for p in profiles:
        if not profile({'ui_profile':p}):raise ValueError('Explicit profile required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid)
        if b.get('confirm') is not True:raise ValueError('Confirm audit scope before saving')
        old=s.get('ui_audit',{}); a={'revision':old.get('revision',0)+1,'mode':mode,'checks':selected,'profiles':profiles,'accessibility_target':b.get('accessibility_target','WCAG 2.2 AA'),'navigation_budget_ms':b.get('navigation_budget_ms'),'scope_note':str(b.get('scope_note','')),'exclusions':{},'gates':{},'plan':None,'applicability_required':mode in ('comprehensive','release') or b.get('applicability_required') is True}
        if a['navigation_budget_ms'] is not None:
            from ui_probes import validate_probe
            validate_probe({'probe':'navigation_budget','budget_ms':a['navigation_budget_ms']})
        s['ui_audit']=a;core.save(c,pid,s,'UI audit scope configured');return a

def generate(pid,rid,confirm=False):
    if not confirm:raise ValueError('Review scope and confirm draft generation; no tests approved')
    report=core.discovery_detail(pid,rid)
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);a=conf(s);p=s['project'];accounts={x['id']:x for x in p['accounts']}; existing={x['id']:x for x in s['catalog']['cases']}; reqs={x['id']:x for x in p['requirements']}
        # Only current discovery scope is eligible. Old/partial observations remain explicitly incomplete.
        if report.get('configuration_digest')!=core.scope_digest(p):raise ValueError('Discovery scope changed; rediscover')
        screens=report.get('screens',[])
        if not screens:raise ValueError('No observed screens; obtain discovery or manually author cases')
        if len(screens)*len(a['checks'])*len(a['profiles'])>20000:raise ValueError('Audit expansion exceeds 20,000 combinations; narrow the audit scope')
        expected=[];new=[]; skipped=[]
        for cid in a['checks']:
            check=CHECK_BY[cid];reqid='AUDIT-'+cid
            if reqid not in reqs:
                req={'id':reqid,'revision':1,'title':check['expected'],'source':'TestHero 100-point audit policy; human case approval required'};p['requirements'].append(req);reqs[reqid]=req
            for screen in screens:
                ac=accounts.get(screen['account'])
                # Manual checks remain required even if a narrow automated probe passes.
                for prof in a['profiles']:
                    for method in ['manual']+(['automated'] if check['probe'] and ac and not screen.get('state_path') and prof.get('density','default')=='default' and prof.get('language','default')=='default' and (check['probe']!='navigation_budget' or a['navigation_budget_ms']) else []):
                        meta={'check_id':cid,'screen_id':screen['id'],'account':screen['account'],'application':screen['application'],'role':ac['role'] if ac else 'public (unmapped)','profile':prof,'state_path':screen.get('state_path',[]),'method':method,'required':True}
                        tid='TC-UI-'+hashobj(meta)[:24];expected.append(tid)
                        if tid in existing:
                            if existing[tid]['status']!='active':skipped.append({'id':tid,'reason':'Previously retired; review required'})
                            elif existing[tid].get('audit')!=meta or existing[tid].get('requirements')!={reqid:reqs[reqid]['revision']} or (method=='automated' and check['probe']=='navigation_budget' and existing[tid]['steps'][-1].get('budget_ms')!=a['navigation_budget_ms']):skipped.append({'id':tid,'reason':'Audit metadata changed; review required'})
                            continue
                        steps=[]
                        if method=='automated':
                            from auth_session import auth_mode
                            if auth_mode(ac)!='anonymous':steps.append({'account':ac['id'],'action':'login'})
                            steps += [{'account':ac['id'],'action':'goto','path':screen['url']},{'account':ac['id'],'action':'assert_url','path':screen['url']},{'account':ac['id'],'action':'assert_ui_audit','probe':check['probe'],**({'budget_ms':a['navigation_budget_ms']} if check['probe']=='navigation_budget' else {})}]
                        case={'id':tid,'revision':1,'title':check['title']+(' — bounded probe' if method=='automated' else ' — manual verification'),'expected':check['expected'],'oracle_source':'Audit policy '+cid+'; not observed behaviour','requirements':{reqid:reqs[reqid]['revision']},'status':'active','automation':method,'priority':'High' if cid.startswith('QA-02') else 'Medium','steps':steps,'audit':meta,'screen_ids':[screen['id']],'ui_profile':prof,'manual_procedure':{'route':screen['url'],'verify':check['expected'],'evidence':check['evidence'],'applicability':check['applicability']}}
                        core.safe_case(case);new.append(case)
        for x in existing.values():
            meta=x.get('audit',{})
            if meta.get('method') in ('visual','component-manual','component-probe','workflow','state-obligation') and meta.get('check_id') in a['checks'] and meta.get('profile') in a['profiles'] and meta.get('screen_id') in {v['id'] for v in screens} and x['status']=='active':
                expected.append(x['id'])
                if meta.get('method')=='workflow':
                    src=existing.get(meta.get('source_case'))
                    if not src or src['status']!='active' or src['revision']!=x.get('source_case_revision') or not set(x.get('screen_ids',[]))<=set(v['id'] for v in screens):skipped.append({'id':x['id'],'reason':'Source workflow changed or is not fully reobserved; review required'})
                if meta.get('method')=='state-obligation':
                    observed=next((v for v in screens if v['id']==meta['screen_id']),None);selector=x.get('manual_procedure',{}).get('selector')
                    if selector and not any(v.get('selector')==selector and v.get('frame_path',[])==x.get('manual_procedure',{}).get('frame_path',[]) for v in observed.get('controls',[])):skipped.append({'id':x['id'],'reason':'Required state component not reobserved; review required'})
                if meta.get('method','').startswith('component'):
                    old_screen=next((v for v in screens if v['id']==meta['screen_id']),None)
                    if meta['method']=='component-probe' and meta.get('probe') in ('layout_shift_budget','dom_growth_budget','page_language','heap_growth_budget','axe_scan'):continue
                    selector=x['steps'][-1].get('selector') if meta['method']=='component-probe' else x.get('manual_procedure',{}).get('selector')
                    frames=x.get('manual_procedure',{}).get('frame_path',[])
                    targets=[x['steps'][-1].get(k) for k in ('open_selector','close_selector','panel_selector')] if meta.get('probe')=='workflow_endurance' else x['steps'][-1].get('selectors',[selector,x['steps'][-1].get('focus_selector')] if meta.get('probe')=='dialog_focus' else [selector]) if meta['method']=='component-probe' else [selector]
                    if not all(any(v.get('selector')==target and v.get('frame_path',[])==frames for v in old_screen.get('controls',[])) for target in targets):skipped.append({'id':x['id'],'reason':'Previously mapped component not reobserved; review required'})
        for x in existing.values():
            meta=x.get('audit',{})
            if meta.get('method') in ('state-obligation','component-manual','component-probe','workflow','visual') and meta.get('check_id') in a['checks'] and meta.get('profile') in a['profiles'] and x['id'] not in expected:
                expected.append(x['id']);skipped.append({'id':x['id'],'reason':'Previously required instance not reobserved or retired; review required'})
        s['catalog']['cases'].extend(new);a['plan']={'discovery':rid,'scope_digest':core.scope_digest(p),'ids':expected,'created':core.now(),'screens':[x['id'] for x in screens],'incomplete_discovery':bool(report.get('pending') or report.get('issues') or report.get('status')!='completed' or any(x.get('component_gaps') for x in screens)),'review_gaps':skipped,'unmapped_accounts':sorted(set(accounts)-{x['account'] for x in screens})};a['gates']={};core.save(c,pid,s,'UI audit drafts generated')
        return {'created':len(new),'required_instances':len(expected),'preserved':len(expected)-len(new),'review_gaps':skipped,'approved':False,'plan':a['plan']}

def exclude(pid,check,reviewer,reason,confirm):
    if check not in CHECK_BY or not reviewer.strip() or not reason.strip() or not confirm:raise ValueError('Explicit reviewed exclusion and justification required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);a=conf(s)
        if check not in a['checks']:raise ValueError('Check not in scope')
        a['exclusions'][check]={'reviewer':reviewer,'reason':reason,'time':core.now()};a['gates']={};core.save(c,pid,s,'UI audit exclusion approved')

def gate(pid,name,status,build,reviewer,evidence,confirm):
    if name not in GATES or status not in ('PASS','FAIL') or not all(str(x).strip() for x in (build,reviewer,evidence)) or not confirm:raise ValueError('Gate requires human decision, evidence, build and confirmation')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);a=conf(s)
        a['gates'][name]={'status':status,'build':build,'reviewer':reviewer,'evidence':evidence,'time':core.now(),'plan_digest':hashobj(a['plan']),'catalog_digest':core.digest(s['project'],s['catalog'])};core.save(c,pid,s,'UI audit release gate reviewed')

def aggregate(statuses):
    if not statuses:return 'Not Tested'
    if 'Fail' in statuses:return 'Fail'
    for status in ('Blocked','Inconclusive','Review Required','Not Tested'):
        if status in statuses:return status
    if all(x=='Pass' for x in statuses):return 'Pass'
    if all(x in ('Pass','Partial') for x in statuses) and 'Partial' in statuses:return 'Partial'
    return 'Inconclusive'

def score(pid,build):
    s=core.get(pid);a=conf(s);plan=a['plan'] or {'ids':[],'screens':[],'incomplete_discovery':True,'review_gaps':[]};cases={x['id']:x for x in s['catalog']['cases']};eligible=set(s['approved_ids']);latest={}
    # Never count stale revisions, changed approval/configuration, or other build results.
    for run in core.runs(pid):
        if run['build']!=build:continue
        detail=core.run_detail(pid,run['id']); snap=detail.get('snapshot') or {}
        old={x['id']:x for x in snap.get('catalog',{}).get('cases',[])}
        for cid in run['selected']:
            if cid in latest or cid not in cases:continue
            compatible=bool(snap.get('project') and cid in old and cid in eligible and core.case_digest(s['project'],cases[cid])==core.case_digest(snap['project'],old[cid]))
            # Latest selected attempt supersedes older evidence, even if stale or interrupted.
            issue='Review Required' if not compatible else 'Blocked' if run['status']=='interrupted' else 'Not Tested' if run['status']!='completed' else None
            rr=[r for r in run['results'] if r['id']==cid and r.get('revision')==cases[cid]['revision']] if not issue else []
            latest[cid]={'run':run['id'],'results':rr,'issue':issue}
    by={cid:[] for cid in a['checks']}; instances=[]
    for tid in plan['ids']:
        case=cases.get(tid); entry=latest.get(tid,{});rr=entry.get('results',[])
        if not case or not case.get('audit'):continue
        meta=case['audit'];status=entry.get('issue') or ('Review Required' if tid not in eligible or case['status']!='active' else 'Not Tested')
        if rr:
            mapping={'PASS':'Pass','FAIL':'Fail','BLOCKED':'Blocked','NOT RUN':'Not Tested','PARTIAL':'Partial','INCONCLUSIVE':'Inconclusive','REVIEW REQUIRED':'Review Required'}
            status=aggregate([mapping.get(r['status'],'Inconclusive') for r in rr])
            from advanced import variants
            if sorted(str(v.get('dataset')) for v in rr)!=sorted(str(d) for d,_ in variants(case)) and status!='Fail':status='Inconclusive'
        if meta.get('method')=='workflow':
            source=cases.get(meta.get('source_case'))
            if not source or source['revision']!=case.get('source_case_revision') or source['status']!='active' or source['id'] not in eligible:status='Review Required'
        row={'id':tid,**meta,'status':status,'run':entry.get('run'),'results':rr};instances.append(row)
        if meta['check_id'] in by:by[meta['check_id']].append(status)
    rows=[];earned=0;applicable=0;conclusive=0
    for check in CHECKS:
        cid=check['id'];status='Not Tested'
        if cid in a['checks']:
            statuses=by[cid];status=aggregate(statuses)
            if len(instances)!=len(plan['ids']) and status=='Pass':status='Review Required'
            if cid in a['exclusions'] and 'Fail' not in statuses:status='Not Applicable'
            if status!='Not Applicable':applicable+=1;earned+=1 if status=='Pass' else .5 if status=='Partial' else 0;conclusive+=status in ('Pass','Partial','Fail')
        rows.append({'id':cid,'category':check['category'],'title':check['title'],'selected':cid in a['checks'],'status':status,'exclusion':a['exclusions'].get(cid)})
    value=round(100*earned/applicable,2) if applicable else None; coverage=round(100*conclusive/applicable,2) if applicable else 0
    gates={k:('NOT RUN' if a['gates'].get(k,{}).get('build')!=build or a['gates'].get(k,{}).get('plan_digest')!=hashobj(a['plan']) or a['gates'].get(k,{}).get('catalog_digest')!=core.digest(s['project'],s['catalog']) else a['gates'][k]['status']) for k in GATES}
    full=set(a['checks'])==set(CHECK_BY);complete=bool(plan['ids']) and len(instances)==len(plan['ids']) and not plan['incomplete_discovery'] and not plan['review_gaps'] and not plan.get('unmapped_accounts') and plan.get('scope_digest')==core.scope_digest(s['project']) and coverage==100 and full and applicable>0
    from ui_applicability import assess
    applicability=assess(pid,s) if a.get('applicability_required') or s.get('ui_applicability') else {'complete':False,'note':'Legacy or optional scope; review not enforced'}
    if a.get('applicability_required') and not applicability['complete']:
        complete=False
        if gates['mandatory_verification']!='FAIL':gates['mandatory_verification']='NOT RUN'
    comparisons=[x for x in s.get('ui_visual_results',[]) if x['actual_build']==build]
    if any(x['status']=='FAIL' for x in comparisons):gates['critical_visual_regression']='FAIL'  # conservative unresolved pixel change; review and rerun on new build
    from ui_governance import exceptions,compare_history
    findings=s.get('ui_findings',{})
    if any(x['status']=='open' and x['severity']=='Critical' for x in findings.values()):gates['critical_defects']='FAIL'
    if any(x['status']=='open' and x['release_blocking'] and x['severity']=='High' for x in findings.values()):gates['high_release_blockers']='FAIL'
    expired=[x for x in exceptions(s,build) if x['build']==build and not x['effective']]
    if expired:gates['required_approvals']='NOT RUN' if gates['required_approvals']!='FAIL' else 'FAIL'
    from quality_performance import evaluate
    budgets=evaluate(s,build)
    required=[x['status'] for x in budgets['rows'] if x['required']]
    if 'FAIL' in required:gates['mandatory_verification']='FAIL'
    elif any(x!='PASS' for x in required) and gates['mandatory_verification']!='FAIL':gates['mandatory_verification']='NOT RUN'
    if 'FAIL' in gates.values() or any(r['status']=='Fail' for r in rows):verdict='Release blocked'
    elif not complete or any(v!='PASS' for v in gates.values()):verdict='Audit incomplete'
    elif value>=95:verdict='Ready for release approval'
    elif value>=85:verdict='Conditionally eligible'
    else:verdict='Release blocked'
    categories=[]
    for cat in sorted({x['category'] for x in CHECKS}):
        group=[x for x in rows if x['category']==cat and x['selected']];included=[x for x in group if x['status']!='Not Applicable'];statuses=[x['status'] for x in included];points=statuses.count('Pass')+.5*statuses.count('Partial');categories.append({'category':cat,'maximum':len(included),'earned':points,'coverage':round(100*sum(v in ('Pass','Partial','Fail') for v in statuses)/len(included),2) if included else None,'counts':{st:statuses.count(st) for st in ('Pass','Partial','Fail','Not Tested','Blocked','Inconclusive','Review Required')}})
    candidates=[{'id':'UI-FIND-'+hashobj([r['id'],build])[:16],'case':r['id'],'check':r['check_id'],'screen':r['screen_id'],'role':r['role'],'profile':r['profile'],'build':build,'classification':'Unconfirmed assertion mismatch; investigate application, fixture and harness','run':r['run'],'priority':cases[r['id']].get('priority','Medium')} for r in instances if r['status']=='Fail']
    result={'project':s['name'],'build':build,'scope_revision':a['revision'],'mode':a['mode'],'earned':earned,'applicable':applicable,'excluded':len(a['checks'])-applicable,'score':value,'verification_coverage':coverage,'verdict':verdict,'gates':gates,'checks':rows,'instances':instances,'plan':plan,'time':core.now(),'release_approved':False,'visual_comparisons':comparisons,'categories':categories,'triage_candidates':candidates,'atomic_conclusive_coverage':round(100*sum(r['status'] in ('Pass','Partial','Fail') for r in instances)/len(plan['ids']),2) if plan['ids'] else 0,'baseline_manifest':s.get('ui_baselines',{}),'gate_reviews':a['gates'],'lighthouse':[x for x in s.get('ui_lighthouse',[]) if x['build']==build],'exceptions':exceptions(s,build),'findings':findings,'history':compare_history(s)}
    from ui_measurements import measurements
    result['performance_budgets']=budgets;result['measurements']=measurements(result);result['applicability_review']=applicability
    return result

def export_report(pid,build,out):
    data=score(pid,build);destination=Path(out);destination.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if destination.exists():raise ValueError('Choose a new report directory')
    out=Path(tempfile.mkdtemp(prefix='.ui-report-',dir=destination.parent))
    def write(name,v):
        fd=os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:f.write(v)
    write('audit.json',json.dumps(data,indent=2)+'\n');e=lambda x:html.escape(str(x));rows=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (r['id'],r['title'],r['status'],r['selected']))+'</tr>' for r in data['checks']); instances=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (r['id'],r['check_id'],r['screen_id'],r['role'],r['profile'],r['status'],r['run']))+'</tr>' for r in data['instances']);gates=''.join('<li>'+e(k)+': '+e(v)+'</li>' for k,v in data['gates'].items())
    categoryrows=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (r['category'],r['earned'],r['maximum'],r['coverage'],r['counts']))+'</tr>' for r in data['categories'])
    visualrows=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (r['baseline'],r['status'],r['changed_fraction'],r['dimension_change'],r['actual'],r['diff']))+'</tr>' for r in data['visual_comparisons'])
    candidate_rows=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (r['id'],r['case'],r['screen'],r['priority'],r['classification']))+'</tr>' for r in data['triage_candidates'])
    write('audit.html',f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>TestHero UI audit</title><style>body{{font:16px system-ui;margin:2rem;color:#182637;background:#fff}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.5rem;text-align:left;overflow-wrap:anywhere}}th{{background:#edf2f6}}.scroll{{overflow:auto}}h1,h2{{color:#173650}}</style><main><h1>UI/UX audit — {e(data["project"])}</h1><p>Build {e(build)} · {e(data["mode"])}</p><p><strong>{e(data["verdict"])}</strong> | Quality score {e(data["score"])} | Verification coverage {e(data["verification_coverage"])}%</p><p>Earned {data["earned"]} / {data["applicable"]} applicable points; {data["excluded"]} excluded. Not production approval.</p><h2>Release gates</h2><ul>{gates}</ul><h2>Category assessment</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable audit data"><table><thead><tr><th scope="col">Category</th><th scope="col">Points</th><th scope="col">Maximum</th><th scope="col">Coverage (%)</th><th scope="col">Statuses</th></tr></thead><tbody>{categoryrows}</tbody></table></div><h2>Visual comparisons (private artifact filenames)</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable audit data"><table><thead><tr><th scope="col">Baseline</th><th scope="col">Status</th><th scope="col">Changed fraction</th><th scope="col">Dimensions changed</th><th scope="col">Actual</th><th scope="col">Diff</th></tr></thead><tbody>{visualrows}</tbody></table></div><h2>Triage candidates — not confirmed defects</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable audit data"><table><thead><tr><th scope="col">ID</th><th scope="col">Case</th><th scope="col">Screen</th><th scope="col">Priority</th><th scope="col">Classification</th></tr></thead><tbody>{candidate_rows}</tbody></table></div><h2>100 core checks</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable audit data"><table><thead><tr><th scope="col">ID</th><th scope="col">Check</th><th scope="col">Status</th><th scope="col">Selected</th></tr></thead><tbody>{rows}</tbody></table></div><h2>Atomic results</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable audit data"><table><thead><tr><th scope="col">Case</th><th scope="col">Check</th><th scope="col">Screen</th><th scope="col">Role</th><th scope="col">Profile</th><th scope="col">Status</th><th scope="col">Run</th></tr></thead><tbody>{instances}</tbody></table></div></main></html>')
    report=out/'audit.html';markup=report.read_text(); sections=''
    for heading,values in [('Lighthouse lab observations',data['lighthouse']),('Reviewed performance budgets',data['performance_budgets']),('Confirmed defects and retests',data['findings']),('Exceptions (nonmandatory only)',data['exceptions']),('Historical release comparisons',data['history']),('Responsive, role and observed-state coverage',data['measurements']),('Component and state applicability review',data['applicability_review'])]:
        sections+=f'<section><h2>{e(heading)}</h2><pre style="white-space:pre-wrap;overflow-wrap:anywhere">{e(json.dumps(values,indent=2))}</pre></section>'
    # Browser-native local filter; query stays on this page and no sensitive evidence is exported automatically.
    sections+='<label for="filter">Filter visible table rows</label> <input id="filter" type="search"><script>document.getElementById("filter").addEventListener("input",function(){let q=this.value.toLowerCase();document.querySelectorAll("tbody tr").forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q))})</script>'
    from ui_dashboard import heatmap
    # Preserve the original detailed audit tables and evidence; share the offline report theme.
    from run_report import document,section_links
    content=markup.split('<main>',1)[1].split('</main>',1)[0]
    content=content[content.index('<h2>Release gates</h2>'):]
    header=f'<a class="skip" href="#main-content">Skip to report content</a><header><div class="eyebrow">TESTHERO / UI &amp; UX</div><h1>UI/UX quality audit</h1><p>{e(data["project"])} · Build {e(build)} · {e(data["mode"])} · Not production approval</p></header><main id="main-content" tabindex="-1">'
    metrics=[('Quality score',data['score']),('Conclusive coverage',str(data['verification_coverage'])+'%'),('Applicable points',data['applicable']),('Excluded',data['excluded'])]
    header+=section_links([('summary','Summary'),('gates','Gates & details'),('heatmap','Heatmap & history'),('observations','Observations')])+f'<section id="summary"><div class="section-heading"><h2>Audit summary</h2><span class="status pending">{e(data["verdict"])}</span></div><div class="grid">'+''.join(f'<div class="kpi"><span>{e(k)}</span><strong>{e(v)}</strong></div>' for k,v in metrics)+'</div><p>Earned '+e(data['earned'])+' / '+e(data['applicable'])+' applicable points. Review required gates and supporting evidence separately.</p></section>'
    report.write_text(document('TestHero · UI/UX quality audit',header+'<section id="gates">'+content+'</section><div id="heatmap">'+heatmap(data)+'</div><div id="observations">'+sections+'</div></main>'))
    with (out/'checks.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','category','title','selected','status','exclusion']);w.writeheader();w.writerows(data['checks'])
    write('triage.json',json.dumps(data['triage_candidates'],indent=2)+'\n')
    if destination.exists():raise ValueError('Destination already exists; staged report retained privately')
    out.rename(destination)
    return {'output':str(destination),'verdict':data['verdict'],'score':data['score']}
