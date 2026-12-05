"""Bounded read-only UI probes. No external AI, page text or credential collection."""
import re, math

PROBES={'overflow','image_alt','form_labels','contrast','heading_order','style_inventory','navigation_budget'}
class AuditFailure(AssertionError):
    def __init__(self,metrics): super().__init__('UI audit assertion mismatch'); self.metrics=metrics
class AuditUnknown(ValueError):
    def __init__(self,metrics): super().__init__('UI audit evidence insufficient'); self.metrics=metrics

# Only observed light DOM. Complex accessible-name and compositing rules require human verification.
SCAN=r'''() => {
 const visible=e=>{let s=getComputedStyle(e),r=e.getBoundingClientRect();return r.width>0&&r.height>0&&s.visibility==='visible'&&s.display!=='none'};
 const all=Array.from(document.querySelectorAll('*')); const cap=5000;
 const elems=all.slice(0,cap).filter(visible), count={overflow:0,image_alt:0,form_labels:0,contrast:0,heading_order:0};
 let contrastChecked=0,contrastUnknown=0,labelsChecked=0,imagesChecked=0,headingChecked=0,previous=0;
 const styles={}; const add=(k,v)=>{if(!styles[k]) styles[k]={};styles[k][v]=(styles[k][v]||0)+1};
 function rgb(s){let m=s.match(/^rgba?\(\s*(\d+(?:\.\d+)?)[, ]+\s*(\d+(?:\.\d+)?)[, ]+\s*(\d+(?:\.\d+)?)(?:[, /]+\s*(\d+(?:\.\d+)?))?\s*\)$/);return m?[+m[1],+m[2],+m[3],m[4]===undefined?1:+m[4]]:null}
 const lum=c=>c.slice(0,3).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
 for(const e of elems){const s=getComputedStyle(e);if(e.matches('button,input,select,textarea,a,[role=button],h1,h2,h3,h4,p')) for(const k of ['color','backgroundColor','fontFamily','fontSize','fontWeight','lineHeight','borderRadius','padding','margin','boxShadow']) add(k,s[k]);
 if(e.tagName==='IMG'){imagesChecked++;if(!e.hasAttribute('alt')&&!e.hasAttribute('aria-label')&&!e.hasAttribute('aria-labelledby')&&!['presentation','none'].includes(e.getAttribute('role')))count.image_alt++}
 if(e.matches('input:not([type=hidden]):not([type=button]):not([type=submit]):not([type=reset]):not([type=image]),select,textarea')){labelsChecked++;if(!((e.labels&&Array.from(e.labels).some(l=>l.textContent.trim()))||(e.getAttribute('aria-label')||'').trim()||(e.getAttribute('aria-labelledby')||'').split(/\s+/).some(id=>document.getElementById(id)?.textContent.trim())||(e.getAttribute('title')||'').trim()))count.form_labels++}
 if(/^H[1-6]$/.test(e.tagName)){let level=+e.tagName[1];headingChecked++;if(previous&&level>previous+1)count.heading_order++;previous=level}
 if(!Array.from(e.childNodes).some(n=>n.nodeType===3&&n.textContent.trim()))continue;
 if(e.closest('script,style,svg,canvas')||e.matches('input,textarea,select,option'))continue;
 const fg=rgb(s.color);let bg=null,unknown=!fg||fg[3]!==1;
 for(let a=e;a;a=a.parentElement){const z=getComputedStyle(a),b=rgb(z.backgroundColor);if(z.opacity!=='1'||z.backgroundImage!=='none'||z.filter!=='none'||z.mixBlendMode!=='normal'||!b||(b[3]>0&&b[3]<1)){unknown=true;break}if(!bg&&b[3]===1)bg=b}
 if(unknown||!bg){contrastUnknown++;continue}contrastChecked++;let large=parseFloat(s.fontSize)>=24||(parseFloat(s.fontSize)>=18.6667&&parseInt(s.fontWeight)>=700);let x=lum(fg),y=lum(bg);if((Math.max(x,y)+.05)/(Math.min(x,y)+.05)<(large?3:4.5))count.contrast++;
 }
 count.overflow=Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth);
 const inventory={};for(const [k,v] of Object.entries(styles))inventory[k]=Object.entries(v).sort((a,b)=>b[1]-a[1]).slice(0,20);
 return {count,checked:{image_alt:imagesChecked,form_labels:labelsChecked,contrast:contrastChecked,heading_order:headingChecked,overflow:1},contrast_unknown:contrastUnknown,truncated:all.length>cap,complex_components:document.querySelectorAll('iframe').length+elems.filter(e=>e.shadowRoot).length,inventory,viewport:{width:innerWidth,height:innerHeight},navigation_ms:performance.getEntriesByType('navigation')[0]?.domContentLoadedEventEnd||0};
}'''

def validate_probe(s):
    if s.get('probe') not in PROBES: raise ValueError('Unknown UI audit probe')
    if s.get('frame_path'): raise ValueError('UI probes are top-document only')
    if s['probe']=='navigation_budget' and (type(s.get('budget_ms')) not in (int,float) or not math.isfinite(s['budget_ms']) or s['budget_ms']<=0): raise ValueError('Approved positive navigation budget required')
    if s['probe']=='style_inventory': raise ValueError('Inventory is observation, not assertion')

def profile(case):
    p=case.get('ui_profile',{})
    if not isinstance(p,dict) or set(p)-{'width','height','browser','theme','density','language','touch','mobile','scale','locale','contrast','forced_colors','reduced_motion','permissions','network'}:raise ValueError('Invalid UI profile')
    if not p:return {}
    if p.get('browser','chromium') not in ('chromium','firefox','webkit'):raise ValueError('Unknown browser')
    for k in ('width','height'):
        if type(p.get(k)) is not int or not 240<=p[k]<=2560:raise ValueError('Viewport out of range')
    if p.get('theme','default') not in ('default','light','dark'):raise ValueError('Unsupported emulated theme')
    from quality_actions import verify_profile
    verify_profile(p)
    return p

def audit(page,s):
    validate_probe(s); d=page.evaluate(SCAN); key=s['probe']
    if key=='navigation_budget':
        v=d['navigation_ms']; m={'probe':key,'observed_ms':round(v,2),'budget_ms':s['budget_ms'],'method':'lab DOMContentLoaded timing; not field Web Vitals'}
        if not v:raise AuditUnknown(m)
        if v>s['budget_ms']:raise AuditFailure(m)
        return m
    m={'probe':key,'violations':d['count'][key],'checked':d['checked'][key],'viewport':d['viewport'],'truncated':d['truncated'],'complex_components':d['complex_components']}
    if key=='contrast':m['unresolved']=d['contrast_unknown']
    if m['violations']>0:raise AuditFailure(m)
    if not m['checked'] or d['truncated'] or d['complex_components'] or m.get('unresolved'):raise AuditUnknown(m)
    return m

# Narrow, independently approved component contracts. No page text or input values returned.
COMPONENT_PROPERTIES={'color','backgroundColor','fontFamily','fontSize','fontWeight','lineHeight','borderRadius','padding','margin','boxShadow','height','width','display','visibility','outlineStyle','outlineWidth'}
EXTRA_PROBES={'control_name','component_style','component_geometry','focus_style','target_geometry','layout_shift_budget'}
PROBES.update(EXTRA_PROBES)
_original_validate=validate_probe
_original_audit=audit

def validate_probe(s):
    _original_validate(s)
    k=s['probe']
    if k not in EXTRA_PROBES:return
    if k=='layout_shift_budget':
        v=s.get('max_shift');
        if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1:raise ValueError('Approved lab layout shift budget required')
        return
    if not isinstance(s.get('selector'),str) or not s['selector'].strip() or s['selector'].strip() in ('body','html','*',':root'):raise ValueError('Specific observed component required')
    if k=='component_style':
        expected=s.get('expected_styles')
        if not isinstance(expected,dict) or not expected or not set(expected)<=COMPONENT_PROPERTIES or any(not isinstance(v,str) or not v.strip() or len(v)>200 for v in expected.values()):raise ValueError('Approved computed-style contract required')
    if k in ('component_geometry','target_geometry'):
        for field in ('min_width','min_height'):
            v=s.get(field)
            if type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=2560:raise ValueError('Approved positive dimension contract required')
    if k=='focus_style' and s.get('focus_authorized') is not True:raise ValueError('Explicit focus interaction approval required')

def audit(page,s):
    validate_probe(s);k=s['probe']
    if k not in EXTRA_PROBES:return _original_audit(page,s)
    m={'probe':k,'scope':'bounded component/policy observation, not full accessibility conformance'}
    if k=='layout_shift_budget':
        # Buffered entries can be unavailable; never infer a zero from unsupported API.
        data=page.evaluate('''() => new Promise(resolve=>{if(!window.PerformanceObserver||!PerformanceObserver.supportedEntryTypes.includes('layout-shift'))return resolve(null);let entries=[];let o=new PerformanceObserver(l=>entries.push(...l.getEntries()));o.observe({type:'layout-shift',buffered:true});setTimeout(()=>{entries.push(...o.takeRecords());o.disconnect();resolve(entries.filter(e=>!e.hadRecentInput).map(e=>e.value))},300)})''')
        if data is None:raise AuditUnknown(m)
        m.update(observed_sum=sum(data),limit=s['max_shift'],method='buffered lab shift sum, not session-window CLS or field data')
        if m['observed_sum']>s['max_shift']:raise AuditFailure(m)
        return m
    loc=page.locator(s['selector'])
    if loc.count()!=1 or not loc.is_visible():raise AuditUnknown({**m,'reason':'Component not unique and visible'})
    if k=='component_style':
        actual=loc.evaluate('(e, keys) => Object.fromEntries(keys.map(k=>[k,getComputedStyle(e)[k]]))',list(s['expected_styles']));m['mismatched_properties']=[key for key,value in s['expected_styles'].items() if actual[key]!=value]
        if m['mismatched_properties']:raise AuditFailure(m)
    elif k in ('component_geometry','target_geometry'):
        box=loc.bounding_box();m.update(width=box['width'],height=box['height'],minimum_width=s['min_width'],minimum_height=s['min_height'])
        if box['width']<s['min_width'] or box['height']<s['min_height']:raise AuditFailure(m)
    elif k=='control_name':
        # Playwright's accessible snapshot; avoid retaining the name itself. This covers explicit role/name presence only.
        name=loc.evaluate('''e=>{let ids=(e.getAttribute('aria-labelledby')||'').trim().split(/\\s+/);return Boolean(ids.some(id=>document.getElementById(id)?.textContent.trim())||(e.getAttribute('aria-label')||'').trim()||(e.labels&&Array.from(e.labels).some(l=>l.textContent.trim()))||(e.textContent||'').trim()||(e.getAttribute('title')||'').trim())}''')
        m['explicit_name_present']=name
        if not name:raise AuditUnknown({**m,'reason':'No supported naming source; verify computed accessible name manually'})
    elif k=='focus_style':
        # Focus is a guided local interaction, not proof of keyboard tab order or visible focus.
        keys=['outlineStyle','outlineWidth','outlineColor','boxShadow','borderColor','backgroundColor']
        before=loc.evaluate('(e,ks)=>ks.map(k=>getComputedStyle(e)[k])',keys);loc.focus(timeout=3000);after=loc.evaluate('(e,ks)=>({active:document.activeElement===e,styles:ks.map(k=>getComputedStyle(e)[k])})',keys)
        m['focused']=after['active'];m['style_change']=before!=after['styles']
        if not m['focused'] or not m['style_change']:raise AuditUnknown({**m,'reason':'Focus indication requires manual visual and keyboard verification'})
    return m

# v0.15: approved keyboard sequence, state contracts and bounded DOM stability.
NEW_PROBES={'keyboard_order','state_attribute','equivalent_styles','dom_growth_budget','page_language'}
PROBES.update(NEW_PROBES)
_previous_validate=validate_probe
_previous_audit=audit
STATE_ATTRIBUTES={'aria-expanded','aria-selected','aria-checked','aria-pressed','aria-disabled','aria-current','data-theme','data-density','lang','dir','role'}

def specific_selector(s):
    return isinstance(s,str) and bool(s.strip()) and len(s)<=200 and s.strip() not in ('*','body','html',':root') and '${' not in s

def validate_probe(s):
    k=s.get('probe')
    if k not in NEW_PROBES:return _previous_validate(s)
    if s.get('frame_path'):raise ValueError('Top-document policy only')
    if k in ('keyboard_order','equivalent_styles'):
        selectors=s.get('selectors')
        if not isinstance(selectors,list) or not 2<=len(selectors)<=20 or not all(specific_selector(x) for x in selectors) or len(set(selectors))!=len(selectors):raise ValueError('2–20 distinct reviewed component selectors required')
        if k=='keyboard_order' and s.get('keyboard_authorized') is not True:raise ValueError('Explicit keyboard authorization required')
        if k=='equivalent_styles' and (not isinstance(s.get('properties'),list) or not s['properties'] or not set(s['properties'])<=COMPONENT_PROPERTIES):raise ValueError('Approved equivalent component properties required')
    elif k=='state_attribute':
        if not specific_selector(s.get('selector')) or s.get('attribute') not in STATE_ATTRIBUTES or not isinstance(s.get('expected_attribute'),str) or not 0<len(s['expected_attribute'])<=64:raise ValueError('Specific component and approved state attribute required')
    elif k=='page_language':
        if not isinstance(s.get('expected_language'),str) or not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*',s['expected_language']):raise ValueError('Approved language tag required')
    else:
        if type(s.get('samples')) is not int or not 2<=s['samples']<=20 or type(s.get('interval_ms')) is not int or not 50<=s['interval_ms']<=1000 or type(s.get('max_growth')) is not int or not 0<=s['max_growth']<=10000:raise ValueError('Bounded sample count, interval and approved DOM growth limit required')

def audit(page,s):
    validate_probe(s);k=s['probe']
    if k not in NEW_PROBES:return _previous_audit(page,s)
    m={'probe':k,'scope':'Approved bounded policy, not WCAG conformance or confirmed memory leak'}
    def unique(selector):
        loc=page.locator(selector)
        if loc.count()!=1 or not loc.is_visible():raise AuditUnknown({**m,'reason':'Target not uniquely visible'})
        return loc
    if k=='page_language':
        actual=page.locator('html').get_attribute('lang');m['matches']=bool(actual and actual.casefold()==s['expected_language'].casefold())
        if not m['matches']:raise AuditFailure(m)
    elif k=='state_attribute':
        m['matches']=unique(s['selector']).get_attribute(s['attribute'])==s['expected_attribute']
        if not m['matches']:raise AuditFailure(m)
    elif k=='equivalent_styles':
        vals=[unique(x).evaluate('(e,ks)=>ks.map(k=>getComputedStyle(e)[k])',s['properties']) for x in s['selectors']];m.update(compared=len(vals),mismatches=sum(v!=vals[0] for v in vals[1:]))
        if m['mismatches']:raise AuditFailure(m)
    elif k=='keyboard_order':
        locs=[unique(x) for x in s['selectors']];start=page.url;locs[0].focus();m['verified_transitions']=0
        focused=lambda loc:loc.evaluate('e=>e.getRootNode().activeElement===e')
        if not focused(locs[0]):raise AuditUnknown(m)
        for loc in locs[1:]:
            page.keyboard.press('Tab')
            if page.url!=start:raise AuditUnknown({**m,'reason':'Unexpected navigation'})
            if not focused(loc):raise AuditFailure(m)
            m['verified_transitions']+=1
    else:
        counts=page.evaluate('''async ({samples,interval})=>{let out=[];for(let i=0;i<samples;i++){out.push(document.querySelectorAll('*').length);if(i+1<samples)await new Promise(r=>setTimeout(r,interval))}return out}''',{'samples':s['samples'],'interval':s['interval_ms']});m.update(samples=counts,growth=max(counts)-counts[0],limit=s['max_growth'],method='idle top-document element counts, not heap or leak measurement')
        if m['growth']>s['max_growth']:raise AuditFailure(m)
    return m

# v0.16: trusted local axe bundle and bounded browser observations.
V16_PROBES={'axe_scan','heap_growth_budget','dialog_focus','control_state'}
PROBES.update(V16_PROBES)
_v15_validate=validate_probe
_v15_audit=audit
AXE_TAGS={'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'}
def validate_probe(s):
    k=s.get('probe')
    if k not in V16_PROBES:return _v15_validate(s)
    if s.get('frame_path'):raise ValueError('Top-document audit only')
    if k=='axe_scan':
        if not re.fullmatch(r'[a-f0-9]{64}',str(s.get('axe_sha256',''))) or not isinstance(s.get('axe_tags'),list) or not s['axe_tags'] or not set(s['axe_tags'])<=AXE_TAGS:raise ValueError('Pin trusted local axe bundle hash and approved WCAG tags')
    elif k=='heap_growth_budget':
        if type(s.get('samples')) is not int or not 2<=s['samples']<=20 or type(s.get('interval_ms')) is not int or not 50<=s['interval_ms']<=1000 or type(s.get('max_growth_bytes')) is not int or not 0<=s['max_growth_bytes']<=1_000_000_000:raise ValueError('Bounded heap sampling and approved byte budget required')
    elif k=='dialog_focus':
        if not specific_selector(s.get('selector')) or not specific_selector(s.get('focus_selector')):raise ValueError('Reviewed dialog and focus selectors required')
    elif not specific_selector(s.get('selector')) or s.get('expected_state') not in ('enabled','disabled','editable','readonly','checked','unchecked','visible','hidden'):raise ValueError('Reviewed control and expected state required')

def audit(page,s):
    validate_probe(s);k=s['probe']
    if k not in V16_PROBES:return _v15_audit(page,s)
    m={'probe':k,'scope':'Bounded approved observation; not complete WCAG or backend authorization verification'}
    if k=='axe_scan':
        import os,hashlib
        from pathlib import Path
        raw=os.getenv('TESTHERO_AXE_JS','');p=Path(raw)
        if not raw or not p.is_file() or p.stat().st_size>10_000_000:raise AuditUnknown({**m,'reason':'Local axe bundle unavailable'})
        bundle=p.read_bytes()
        if hashlib.sha256(bundle).hexdigest()!=s['axe_sha256']:raise AuditUnknown({**m,'reason':'Local axe bundle hash mismatch'})
        try:
            page.evaluate(bundle.decode('utf-8'))
            result=page.evaluate('''async tags=>{let r=await window.axe.run(document,{runOnly:{type:'tag',values:tags},iframes:false});return {version:r.testEngine?.version,violations:r.violations.map(x=>({id:x.id,nodes:x.nodes.length})),incomplete:r.incomplete.length,passes:r.passes.length,frames:document.querySelectorAll('iframe').length}}''',s['axe_tags'])
            if not isinstance(result,dict) or not isinstance(result.get('version'),str) or not re.fullmatch(r'[0-9.]{1,30}',result['version']) or not isinstance(result.get('violations'),list) or not all(type(result.get(n)) is int and result[n]>=0 for n in ('incomplete','passes','frames')):raise ValueError('Invalid axe result')
            vs=result['violations'];m.update(version=result['version'],violations=[{'id':v['id'],'nodes':v['nodes']} for v in vs if re.fullmatch(r'[a-z0-9-]{1,80}',v.get('id','')) and type(v.get('nodes')) is int and v['nodes']>0],incomplete=result['incomplete'],passes=result['passes'],frames=result['frames'])
            if len(vs)!=len(m['violations']):raise ValueError('Invalid rule records')
        except Exception:raise AuditUnknown({**m,'reason':'Local scanner execution failed or result malformed'})
        if m['violations']:raise AuditFailure(m)
        if m['incomplete'] or m['frames'] or not m['passes']:raise AuditUnknown(m)
    elif k=='heap_growth_budget':
        try:
            cdp=page.context.new_cdp_session(page)
            try:
                vals=[]
                for i in range(s['samples']):
                    vals.append(int(cdp.send('Runtime.getHeapUsage')['usedSize']))
                    if i+1<s['samples']:page.wait_for_timeout(s['interval_ms'])
            finally:cdp.detach()
        except Exception:raise AuditUnknown({**m,'reason':'CDP heap observation unavailable'})
        m.update(samples_bytes=vals,growth_bytes=max(vals)-vals[0],limit_bytes=s['max_growth_bytes'],method='Chromium CDP idle sampling; GC and page activity affect readings; not a memory leak diagnosis')
        if m['growth_bytes']>m['limit_bytes']:raise AuditFailure(m)
    elif k=='dialog_focus':
        loc=page.locator(s['selector']);f=page.locator(s['focus_selector'])
        if loc.count()!=1 or not loc.is_visible() or f.count()!=1:raise AuditUnknown({**m,'reason':'Dialog state or target unavailable'})
        m['focus_matches']=f.evaluate('e=>e.getRootNode().activeElement===e');m['focus_inside']=loc.evaluate('e=>e.contains(e.ownerDocument.activeElement)')
        if not m['focus_matches'] or not m['focus_inside']:raise AuditFailure(m)
    else:
        loc=page.locator(s['selector']);state=s['expected_state']
        if loc.count()!=1:raise AuditUnknown({**m,'reason':'Control not unique or absent; absence not equivalent to hidden'})
        if state in ('checked','unchecked') and not loc.evaluate("e=>e.matches('input[type=checkbox],input[type=radio],[role=checkbox],[role=radio],[role=switch]')"):raise AuditUnknown(m)
        if state in ('editable','readonly') and not loc.evaluate("e=>e.matches('input,textarea,[contenteditable]')"):raise AuditUnknown(m)
        checks={'enabled':loc.is_enabled,'disabled':lambda:not loc.is_enabled(),'editable':loc.is_editable,'readonly':lambda:loc.is_enabled() and not loc.is_editable(),'checked':loc.is_checked,'unchecked':lambda:not loc.is_checked(),'visible':loc.is_visible,'hidden':lambda:not loc.is_visible()}
        m['matches']=checks[state]();m['expected_state']=state
        if not m['matches']:raise AuditFailure(m)
    return m

# v0.17: repeat approved reversible UI interactions in one Chromium context.
PROBES.add('workflow_endurance')
_v16_validate=validate_probe
_v16_audit=audit

def validate_probe(s):
    _v16_validate(s)
    if s['probe']!='workflow_endurance':return
    if s.get('interaction_authorized') is not True or s.get('synthetic_only') is not True:raise ValueError('Explicit reversible synthetic UI interaction authorization required')
    for k in ('open_selector','close_selector','panel_selector'):
        if not isinstance(s.get(k),str) or not s[k].strip() or len(s[k])>300 or s[k].strip() in ('body','html','*',':root'):raise ValueError('Specific approved controls required')
    if s['open_selector']==s['close_selector'] or s['panel_selector'] in (s['open_selector'],s['close_selector']):raise ValueError('Distinct open, close and panel locators required')
    if 'closed_dwell_ms' in s and (type(s['closed_dwell_ms']) is not int or not 0<=s['closed_dwell_ms']<=10000):raise ValueError('Invalid approved closed-state dwell')
    for k,lo,hi in [('cycles',2,50),('settle_ms',0,1000),('max_growth_bytes',0,500_000_000),('max_node_growth',0,100_000),('max_listener_growth',0,100_000)]:
        if type(s.get(k)) is not int or not lo<=s[k]<=hi:raise ValueError('Invalid approved endurance budget: '+k)
    if s.get('closed_dwell_ms',0)*s.get('cycles',0)>45000:raise ValueError('Total approved closed-state dwell exceeds 45 seconds')

def audit(page,s):
    validate_probe(s)
    if s['probe']!='workflow_endurance':return _v16_audit(page,s)
    import time
    m={'probe':'workflow_endurance','cycles_completed':0,'samples':[],'method':'Same-page Chromium CDP renderer counters; no forced GC; growth is not proof of a memory leak'}
    opener,closer,panel=[page.locator(s[k]) for k in ('open_selector','close_selector','panel_selector')]
    url=page.url
    if opener.count()!=1 or panel.count()!=1 or panel.is_visible():raise AuditUnknown({**m,'reason':'Expected initial closed state not available'})
    def sample(cdp):
        counters=cdp.send('Memory.getDOMCounters');heap=cdp.send('Runtime.getHeapUsage');return {'nodes':int(counters['nodes']),'listeners':int(counters['jsEventListeners']),'heap_bytes':int(heap['usedSize'])}
    try:cdp=page.context.new_cdp_session(page)
    except Exception:raise AuditUnknown({**m,'reason':'Chromium CDP unavailable'})
    start=time.monotonic()
    try:
        try:m['samples'].append(sample(cdp))
        except Exception:raise AuditUnknown({**m,'reason':'Renderer counters unavailable'})
        for i in range(s['cycles']):
            if time.monotonic()-start>75:raise AuditUnknown({**m,'reason':'Endurance observation time budget exceeded'})
            if opener.count()!=1 or not opener.is_visible() or not opener.is_enabled():raise AuditUnknown({**m,'reason':'Open control unavailable'})
            opener.click(timeout=2500)
            if page.url!=url:raise AuditUnknown({**m,'reason':'Unexpected navigation; stop repeated interactions'})
            try:panel.wait_for(state='visible',timeout=1500)
            except Exception:raise AuditFailure({**m,'reason':'Panel did not open'})
            if closer.count()!=1 or not closer.is_visible() or not closer.is_enabled():raise AuditUnknown({**m,'reason':'Close control unavailable'})
            closer.click(timeout=2500)
            if page.url!=url:raise AuditUnknown({**m,'reason':'Unexpected navigation; stop repeated interactions'})
            try:panel.wait_for(state='hidden',timeout=1500)
            except Exception:raise AuditFailure({**m,'reason':'Panel did not close'})
            page.wait_for_timeout(s['settle_ms']);
            dwell=s.get('closed_dwell_ms',0)
            if dwell:
                if time.monotonic()-start+dwell/1000>75:raise AuditUnknown({**m,'reason':'Continuous session dwell exceeds observation budget'})
                page.wait_for_timeout(dwell)
                if page.url!=url or panel.is_visible():raise AuditFailure({**m,'reason':'Unexpected state/navigation during closed-state dwell'})
            m['cycles_completed']+=1
            m['closed_dwell_ms']=dwell
            try:m['samples'].append(sample(cdp))
            except Exception:raise AuditUnknown({**m,'reason':'Renderer counter sampling failed'})
        first=m['samples'][0];m['growth']={k:max(x[k] for x in m['samples'])-first[k] for k in first};m['budgets']={'nodes':s['max_node_growth'],'listeners':s['max_listener_growth'],'heap_bytes':s['max_growth_bytes']};m['exceeded']=[k for k in first if m['growth'][k]>m['budgets'][k]];m['elapsed_ms']=round((time.monotonic()-start)*1000)
        if m['exceeded']:raise AuditFailure(m)
        return m
    finally:cdp.detach()
