"""Targeted canonical audit drafts, privacy-safe exports and manual evidence support."""
import json, os, re, tempfile
from pathlib import Path
import core, ui_audit as a
from ui_probes import validate_probe

# Narrow probes remain supplemental to all required manual parent instances.
CHECK_PROBES={'UI-01-03':{'component_style'},'UI-02-04':{'component_style'},'UI-04-04':{'component_geometry'},'UI-05-01':{'component_style'},'UI-06-04':{'control_name'},'UI-07-01':{'component_style'},'QA-02-02':{'focus_style'},'QA-02-03':{'control_name'},'QA-02-04':{'target_geometry'},'QA-03-03':{'layout_shift_budget'}}

CHECK_PROBES.update({'QA-02-01':{'keyboard_order'},'UI-03-04':{'state_attribute'},'UX-04-05':{'state_attribute'},'UI-05-05':{'equivalent_styles'},'QA-03-05':{'dom_growth_budget'},'QA-02-05':{'page_language'},'QA-04-02':{'state_attribute'},'UX-07-04':{'state_attribute'}})

CHECK_PROBES['QA-02-03'].add('axe_scan');CHECK_PROBES['QA-03-05'].update({'heap_growth_budget','workflow_endurance'});CHECK_PROBES['QA-02-02'].add('dialog_focus');CHECK_PROBES['QA-04-02'].add('control_state');CHECK_PROBES['UX-04-05'].add('control_state')

def draft(pid,b,confirm=False):
    if not confirm:raise ValueError('Explicit approved policy and draft generation confirmation required')
    cid=b.get('check_id');probe=b.get('probe');selector=b.get('selector','');expected=b.get('oracle_source','')
    if probe not in CHECK_PROBES.get(cid,set()) or not isinstance(expected,str) or not expected.strip():raise ValueError('Supported audit check/probe and independent policy source required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);cfg=a.conf(s);plan=cfg.get('plan')
        if not plan or plan['scope_digest']!=core.scope_digest(s['project']) or cid not in cfg['checks'] or b.get('profile') not in cfg['profiles']:raise ValueError('Current scoped audit plan/profile required')
        prof=b['profile']
        if prof.get('density','default')!='default' or prof.get('language','default')!='default':raise ValueError('Theme/density/language UI switching must be manually verified')
        row=c.execute('SELECT data FROM discoveries WHERE project=? AND id=?',(pid,plan['discovery'])).fetchone();report=json.loads(row['data']);screen=next((x for x in report['screens'] if x['id']==b.get('screen_id')),None)
        if not screen or screen.get('state_path'):raise ValueError('Observed base route required; manually verify other states')
        ac=next((x for x in s['project']['accounts'] if x['id']==screen['account']),None)
        if not ac:raise ValueError('Observed account required')
        targets=[b.get(k) for k in ('open_selector','close_selector','panel_selector')] if probe=='workflow_endurance' else b.get('selectors',[]) if probe in ('keyboard_order','equivalent_styles') else [] if probe in ('layout_shift_budget','dom_growth_budget','page_language','axe_scan','heap_growth_budget') else [selector,b.get('focus_selector')] if probe=='dialog_focus' else [selector]
        if any(not any(x.get('selector')==target and not x.get('frame_path') for x in screen.get('controls',[])) for target in targets):raise ValueError('Observed unique top-level selector required')
        st={'action':'assert_ui_audit','account':ac['id'],'probe':probe}
        if selector:st['selector']=selector
        for k in ('expected_styles','min_width','min_height','focus_authorized','max_shift','selectors','keyboard_authorized','properties','attribute','expected_attribute','expected_language','samples','interval_ms','max_growth','axe_sha256','axe_tags','max_growth_bytes','focus_selector','expected_state','open_selector','close_selector','panel_selector','cycles','settle_ms','closed_dwell_ms','max_node_growth','max_listener_growth','interaction_authorized','synthetic_only'):
            if k in b:st[k]=b[k]
        validate_probe(st)
        meta={'check_id':cid,'screen_id':screen['id'],'account':ac['id'],'application':ac['application'],'role':ac['role'],'profile':prof,'state_path':[],'method':'component-probe','required':True,'component_id':a.hashobj([screen['id'],targets])[:20] if probe in ('keyboard_order','equivalent_styles','workflow_endurance') else a.hashobj([screen['id'],selector])[:20],'probe':probe}
        tid='TC-UI-'+a.hashobj(meta)[:24]
        if any(x['id']==tid for x in s['catalog']['cases']):raise ValueError('Existing case; edit and reapprove using canonical commands')
        req=next(x for x in s['project']['requirements'] if x['id']=='AUDIT-'+cid);from auth_session import auth_mode
        steps=([{'account':ac['id'],'action':'login'}] if auth_mode(ac)!='anonymous' else [])+[{'account':ac['id'],'action':'goto','path':screen['url']},{'account':ac['id'],'action':'assert_url','path':screen['url']},st]
        case={'id':tid,'revision':1,'status':'active','title':a.CHECK_BY[cid]['title']+' — '+probe,'expected':a.CHECK_BY[cid]['expected'],'oracle_source':expected,'requirements':{req['id']:req['revision']},'automation':'automated','priority':'High','steps':steps,'audit':meta,'screen_ids':[screen['id']],'ui_profile':prof}
        if probe=='workflow_endurance':
            if s['project']['environment']!='demo' and b.get('isolated_fixture_confirm') is not True:raise ValueError('Confirm isolated synthetic fixture before drafting endurance')
            case['fixture_isolation_reason']='Approved synthetic reversible UI cycle; isolated context; no persistent data-changing operations permitted'
        core.safe_case(case);from webqa import validate
        validate(s['project'],{'cases':[case]});s['catalog']['cases'].append(case);plan['ids'].append(tid);cfg['gates']={};core.save(c,pid,s,'UI component draft generated');return case

def manual_components(pid,confirm=False):
    if not confirm:raise ValueError('Confirm generation of additional component/state review cases')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);cfg=a.conf(s);plan=cfg.get('plan')
        if not plan or plan['scope_digest']!=core.scope_digest(s['project']):raise ValueError('Current discovery plan required')
        row=c.execute('SELECT data FROM discoveries WHERE project=? AND id=?',(pid,plan['discovery'])).fetchone();report=json.loads(row['data']);screens=report['screens'];existing={x['id']:x for x in s['catalog']['cases']};created=[]
        selected=set(cfg['checks'])&{'UI-05-01','UI-05-04','UI-06-04','UX-03-01','UX-04-05','QA-02-02','QA-02-03','QA-02-04','QA-04-02'}
        total=sum(len(x.get('controls',[])) for x in screens)*len(selected)*len(cfg['profiles'])
        if total>20000:raise ValueError('Component expansion exceeds 20,000 combinations; narrow scope')
        for screen in screens:
            ac=next((x for x in s['project']['accounts'] if x['id']==screen['account']),None)
            if not ac:continue
            for control in screen.get('controls',[]):
                if not control.get('selector'):continue
                for cid in sorted(selected):
                    for prof in cfg['profiles']:
                        component=a.hashobj([screen['id'],control['selector'],control.get('frame_path',[])])[:20];meta={'check_id':cid,'screen_id':screen['id'],'account':ac['id'],'application':ac['application'],'role':ac['role'],'profile':prof,'state_path':screen.get('state_path',[]),'method':'component-manual','required':True,'component_id':component};tid='TC-UI-'+a.hashobj(meta)[:24]
                        if tid not in plan['ids']:plan['ids'].append(tid)
                        if tid in existing:continue
                        req=next(x for x in s['project']['requirements'] if x['id']=='AUDIT-'+cid);check=a.CHECK_BY[cid];case={'id':tid,'revision':1,'status':'active','title':check['title']+' — component review','expected':check['expected'],'oracle_source':'Reviewed audit policy '+cid,'requirements':{req['id']:req['revision']},'automation':'manual','priority':'High' if cid.startswith('QA-02') else 'Medium','steps':[],'audit':meta,'screen_ids':[screen['id']],'ui_profile':prof,'manual_procedure':{'route':screen['url'],'selector':control['selector'],'frame_path':control.get('frame_path',[]),'verify':check['expected'],'evidence':check['evidence'],'applicability':check['applicability']}};core.safe_case(case);created.append(case);existing[tid]=case
        s['catalog']['cases'].extend(created);cfg['gates']={};core.save(c,pid,s,'Component/state audit manual drafts generated');return {'created':len(created),'required_instances':len(plan['ids']),'approved':False,'note':'Observed component states only; missing and unobserved states require guided review'}

def safe_summary(pid,build,out):
    """Shareable aggregate only. Deliberately exclude all free text, IDs, URLs, images and traces."""
    data=a.score(pid,build);safe={k:data[k] for k in ('earned','applicable','excluded','score','verification_coverage','verdict','atomic_conclusive_coverage')};safe['gates']=data['gates'];safe['categories']=data['categories'];safe['lighthouse']=[{k:r[k] for k in ('status','device','scores','lab_metrics','lighthouse_version') if k in r} for r in data.get('lighthouse',[])];safe['privacy']='Aggregate-only export; raw evidence intentionally omitted, not automatically sanitized.'
    p=Path(out);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(safe,f,indent=2)
    return {'output':str(p),'raw_evidence_exported':False}

def redact_png(src,dst,boxes,confirm=False):
    """Operator supplies explicit rectangular redactions. No automatic PII detection claim."""
    if not confirm or not isinstance(boxes,list) or not boxes:raise ValueError('Confirm reviewed redaction rectangles')
    from ui_baselines import read_png,put
    from PIL import ImageDraw
    from io import BytesIO
    _,im=read_png(src);draw=ImageDraw.Draw(im)
    for b in boxes:
        if not isinstance(b,list) or len(b)!=4 or any(type(v) is not int for v in b) or not 0<=b[0]<b[2]<=im.width or not 0<=b[1]<b[3]<=im.height:raise ValueError('Invalid redaction rectangle')
        draw.rectangle((b[0],b[1],b[2]-1,b[3]-1),fill='black')
    buf=BytesIO();im.save(buf,format='PNG');put(Path(dst),buf.getvalue());return {'output':str(dst),'rectangles':len(boxes),'review_required':True,'note':'Inspect for remaining sensitive data before sharing; never use redacted evidence to approve visual regression.'}

def workflow_draft(pid,b,confirm=False):
    """Copy an existing workflow into the audit plan without modifying the source or its approval."""
    import copy
    if not confirm or b.get('check_id') not in ('UX-02-01','UX-02-04','UX-07-05','QA-04-04','QA-05-04','UI-03-04','UI-04-05','UX-07-04','QA-02-05','QA-04-01','QA-04-02','QA-04-03','QA-04-05','UX-03-02','UX-04-05','UX-05-02','UX-05-03','UX-06-04'):raise ValueError('Confirm selected workflow audit contract')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);cfg=a.conf(s);plan=cfg.get('plan');cid=b['check_id'];prof=b.get('profile')
        if not plan or cid not in cfg['checks'] or prof not in cfg['profiles'] or plan['scope_digest']!=core.scope_digest(s['project']):raise ValueError('Current audit plan and profile required')
        src=next((x for x in s['catalog']['cases'] if x['id']==b.get('source_case') and x['status']=='active' and x['automation']=='automated' and not x.get('audit')),None)
        if not src or src['id'] not in core.valid_approvals(s):raise ValueError('Approved active functional source case required')
        if not set(src.get('screen_ids',[])) or not set(src['screen_ids'])<=set(plan['screens']):raise ValueError('All workflow screens must map to the audit discovery scope')
        if prof.get('density','default')!='default' or prof.get('language','default')!='default':raise ValueError('Unimplemented app density/language switching requires manual verification')
        req=next(x for x in s['project']['requirements'] if x['id']=='AUDIT-'+cid);steps=src.get('setup_steps',[])+src['steps']+src.get('cleanup_steps',[]);acids=list(dict.fromkeys(st['account'] for st in steps));acs=[x for x in s['project']['accounts'] if x['id'] in acids];meta={'check_id':cid,'screen_id':src['screen_ids'][0],'account':','.join(acids),'application':','.join(dict.fromkeys(x['application'] for x in acs)),'role':','.join(dict.fromkeys(x['role'] for x in acs)),'profile':prof,'state_path':[],'method':'workflow','required':True,'source_case':src['id']};meta.update({'domain_contract':b['domain_contract']} if b.get('domain_contract') is not None else {});tid='TC-UI-'+a.hashobj(meta)[:24]
        if any(x['id']==tid for x in s['catalog']['cases']):raise ValueError('Existing workflow audit case; edit and reapprove rather than overwrite')
        case=copy.deepcopy(src);case.update(id=tid,revision=1,audit=meta,ui_profile=prof,source_case_revision=src['revision'],source_case_digest=core.case_digest(s['project'],src));case['requirements'][req['id']]=req['revision'];case['title']='Audit workflow — '+src['title']
        if b.get('domain_contract') is not None:
            domain=b['domain_contract'];allowed={'enterprise-saas','banking-nbfc','internal-audit','fund-administration','e-commerce'}
            if domain not in allowed or not b.get('post_probe') or not isinstance(b.get('oracle_source'),str) or not b['oracle_source'].strip():raise ValueError('Domain workflow requires independent policy and executable postcondition')
            case['audit']['domain_contract']=domain
        post=b.get('post_probe')
        if post is not None:
            if not isinstance(post,dict) or post.get('probe') not in ('state_attribute','page_language','component_style','dialog_focus','control_state','heap_growth_budget') or not isinstance(b.get('oracle_source'),str) or not b['oracle_source'].strip():raise ValueError('Independent reviewed preference policy and supported postcondition required')
            target=post.get('screen_id');aid=post.get('account');report=json.loads(c.execute('SELECT data FROM discoveries WHERE project=? AND id=?',(pid,plan['discovery'])).fetchone()['data']);screen=next((x for x in report['screens'] if x['id']==target and x['account']==aid),None)
            if not screen or target not in src['screen_ids'] or aid!=src['steps'][-1]['account'] or screen.get('state_path'):raise ValueError('Observed base route of final workflow account required')
            targets=[] if post['probe'] in ('page_language','heap_growth_budget') else [post.get('selector'),post.get('focus_selector')] if post['probe']=='dialog_focus' else [post.get('selector')]
            if any(not any(x.get('selector')==target and not x.get('frame_path') for x in screen.get('controls',[])) for target in targets):raise ValueError('Observed top-level component required')
            st={k:post[k] for k in ('probe','account','selector','attribute','expected_attribute','expected_language','expected_styles','focus_selector','expected_state','samples','interval_ms','max_growth_bytes') if k in post};st['action']='assert_ui_audit';validate_probe(st)
            case['steps'] += [{'account':aid,'action':'assert_url','path':screen['url']},st];case['oracle_source']=src['oracle_source']+'; preference contract: '+b['oracle_source']
        elif cid in ('UI-03-04','UI-04-05','UX-07-04','QA-02-05'):raise ValueError('Preference workflow requires reviewed postcondition')
        core.safe_case(case);from webqa import validate
        validate(s['project'],{'cases':[case]});s['catalog']['cases'].append(case);plan['ids'].append(tid);cfg['gates']={};core.save(c,pid,s,'UI workflow draft generated');return case

def feature_candidates(pid,previous,current):
    """Missing controls and screens are candidate gaps, never automatic confirmed removals."""
    p=core.discovery_detail(pid,previous);q=core.discovery_detail(pid,current)
    if p['configuration_digest']!=q['configuration_digest']:raise ValueError('Discovery scopes differ; manual comparison required')
    old={x['id']:x for x in p['screens']};new={x['id']:x for x in q['screens']};out=[]
    for sid,s in old.items():
        if sid not in new:out.append({'screen':sid,'kind':'screen_not_reobserved','status':'Review Required'});continue
        keys=lambda screen:{a.hashobj([v.get('selector'),v.get('frame_path',[]),v.get('tag'),v.get('role')]):v for v in screen.get('controls',[]) if v.get('selector')}
        x,y=keys(s),keys(new[sid]);out.extend({'screen':sid,'component':k,'kind':'control_not_reobserved','status':'Review Required'} for k in sorted(x.keys()-y.keys()))
        for k in sorted(x.keys()&y.keys()):
            fields=[f for f in ('required','disabled','type','target') if x[k].get(f)!=y[k].get(f)]
            if fields:out.append({'screen':sid,'component':k,'kind':'control_contract_changed','fields':fields,'status':'Review Required'})
    return {'previous':previous,'current':current,'candidates':out,'note':'Observation difference only; dynamic data, permissions, incomplete exploration and locator changes require investigation.'}

STATES={'default','hover','focus','pressed','selected','active','loading','empty','no-results','saving','uploading','downloading','error','timeout','offline','success','partial-success','disabled','read-only','permission-denied','warning','validation-failure','expired-session','stale-data','concurrent-modification','archived','deleted','pending-approval','rejected','completed','dialog','drawer'}

def state_obligations(pid,definitions,confirm=False):
    """Explicit required but possibly unobserved states; never auto-pass from discovery."""
    if not confirm or not isinstance(definitions,list) or not 1<=len(definitions)<=500:raise ValueError('Review 1–500 required state definitions and confirm')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);cfg=a.conf(s);plan=cfg.get('plan')
        if not plan or plan['scope_digest']!=core.scope_digest(s['project']):raise ValueError('Current audit plan required')
        report=json.loads(c.execute('SELECT data FROM discoveries WHERE project=? AND id=?',(pid,plan['discovery'])).fetchone()['data']);screens={x['id']:x for x in report['screens']};existing={x['id']:x for x in s['catalog']['cases']};added=[]
        for b in definitions:
            cid=b.get('check_id');screen=screens.get(b.get('screen_id'));prof=b.get('profile');state=b.get('state');selector=b.get('selector','');frames=b.get('frame_path',[]);expected=b.get('expected');procedure=b.get('procedure');source=b.get('oracle_source');context=b.get('verification_context')
            if cid not in cfg['checks'] or not screen or prof not in cfg['profiles'] or state not in STATES or not all(isinstance(x,str) and x.strip() for x in (expected,procedure,source)):raise ValueError('Observed screen, approved policy, state, procedure and profile required')
            if frames and not selector or selector and not any(x.get('selector')==selector and x.get('frame_path',[])==frames for x in screen.get('controls',[])):raise ValueError('Component and frame must be observed, or omit selector for screen state')
            ac=next((x for x in s['project']['accounts'] if x['id']==screen['account']),None)
            if not ac:raise ValueError('Account mapping required')
            meta={'check_id':cid,'screen_id':screen['id'],'application':ac['application'],'account':ac['id'],'role':ac['role'],'profile':prof,'state_path':screen.get('state_path',[]),'required_state':state,'component_id':a.hashobj([screen['id'],selector]+([frames] if frames else []))[:20],'method':'state-obligation','required':True}
            if context is not None:
                if not isinstance(context,dict) or context.get('kind') not in ('assistive-technology','physical-device','human-usability','browser-zoom') or set(context)-{'kind','device','os','browser','assistive_technology','version','input_method','zoom_percent'}:raise ValueError('Explicit manual verification context required')
                if context['kind']=='browser-zoom':
                    if type(context.get('zoom_percent')) is not int or not 100<=context['zoom_percent']<=500:raise ValueError('Actual browser zoom percentage (100–500) required')
                elif 'zoom_percent' in context:raise ValueError('Zoom percentage belongs to browser-zoom context')
                fields=['device','os','browser','version','input_method']+(['assistive_technology'] if context['kind']=='assistive-technology' else [])
                if any(not isinstance(context.get(k),str) or not context[k].strip() or len(context[k])>200 for k in fields):raise ValueError('Actual platform, version and input method required')
                meta['verification_context']=context
            tid='TC-UI-'+a.hashobj(meta)[:24];req=next(x for x in s['project']['requirements'] if x['id']=='AUDIT-'+cid)
            if tid in existing:
                if existing[tid]['expected']!=expected or existing[tid]['oracle_source']!=source or existing[tid].get('manual_procedure',{}).get('procedure')!=procedure:raise ValueError('Existing state expectation changed; use canonical revision and review')
                if existing[tid]['status']!='active':raise ValueError('Retired obligation requires explicit review')
            else:
                case={'id':tid,'revision':1,'title':a.CHECK_BY[cid]['title']+' — '+state,'expected':expected,'oracle_source':source,'requirements':{req['id']:req['revision']},'status':'active','automation':'manual','priority':'High','steps':[],'audit':meta,'screen_ids':[screen['id']],'ui_profile':prof,'manual_procedure':{'route':screen['url'],'selector':selector,'frame_path':frames,'procedure':procedure,'verify':expected,'evidence':a.CHECK_BY[cid]['evidence'],**({'verification_context':context,'recording_requirement':'Human operator records actual device/AT version, outcome and evidence; automation is not a substitute.'} if context else {})}};core.safe_case(case);added.append(case);existing[tid]=case
            if tid not in plan['ids']:plan['ids'].append(tid)
        s['catalog']['cases'].extend(added);cfg['gates']={};core.save(c,pid,s,'Reviewed required state obligations drafted');return {'created':len(added),'required_instances':len(plan['ids']),'approved':False}

def coverage_gaps(pid):
    """Reviewable gap inventory, not a claim of complete screen or state applicability."""
    s=core.get(pid);cfg=a.conf(s);plan=cfg.get('plan')
    if not plan:raise ValueError('Generate an audit plan first')
    d=core.discovery_detail(pid,plan['discovery']);cases={x['id']:x for x in s['catalog']['cases']};planned=[cases[i] for i in plan['ids'] if i in cases];mapped={x['audit'].get('screen_id') for x in planned if x.get('audit')};out=[]
    for screen in d.get('screens',[]):
        sid=screen['id'];subset=[x for x in planned if x.get('audit',{}).get('screen_id')==sid];roles={x.get('audit',{}).get('role') for x in subset};controls=[v for v in screen.get('controls',[]) if v.get('selector')];component_ids={a.hashobj([sid,v['selector'],v.get('frame_path',[])])[:20] for v in controls};covered={x['audit'].get('component_id') for x in subset if x.get('audit',{}).get('method')=='component-manual'}
        required={x['audit']['required_state'] for x in subset if x.get('audit',{}).get('required_state')};out.append({'screen_id':sid,'account':screen['account'],'roles':sorted(str(r) for r in roles),'observed_components':len(component_ids),'components_with_manual_cases':len(component_ids&covered),'unmapped_component_ids':sorted(component_ids-covered),'required_states':sorted(required),'state_applicability_review_pending':sorted(STATES-required),'no_planned_cases':sid not in mapped,'component_gaps':screen.get('component_gaps',[])})
    return {'scope_current':plan['scope_digest']==core.scope_digest(s['project']),'incomplete_discovery':plan['incomplete_discovery'],'unmapped_accounts':plan.get('unmapped_accounts',[]),'review_gaps':plan['review_gaps'],'missing_case_ids':[i for i in plan['ids'] if i not in cases],'unapproved_ids':[i for i in plan['ids'] if i not in s['approved_ids']],'screens':out,'note':'Unreviewed states require applicability decisions; not automatically mandatory or N/A.'}

def preference_candidates(pid):
    """Find possible theme/density/language controls from opt-in observed labels only. No clicks."""
    s=core.get(pid);plan=a.conf(s).get('plan')
    if not plan or plan['scope_digest']!=core.scope_digest(s['project']):raise ValueError('Current audit plan required')
    d=core.discovery_detail(pid,plan['discovery']);out=[]
    patterns={'theme':r'\b(theme|dark mode|light mode|contrast mode|appearance)\b','density':r'\b(density|compact|comfortable)\b','language':r'\b(language|locale)\b'}
    for sc in d['screens']:
        for ctl in sc.get('controls',[]):
            if not ctl.get('selector') or ctl.get('tag') not in ('button','input','select','a') and ctl.get('role') not in ('button','tab','switch'):continue
            label=ctl.get('label') or ''
            for kind,pat in patterns.items():
                if re.search(pat,label,re.I):out.append({'screen_id':sc['id'],'account':sc['account'],'selector':ctl['selector'],'frame_path':ctl.get('frame_path',[]),'kind':kind,'status':'Review Required','next':'Review intended preference, authorized interaction, persistence and cleanup; create an approved workflow.'})
    return {'candidates':out,'note':'Label-based hypotheses only; absent matches do not prove the preference is unavailable. No action executed.'}
