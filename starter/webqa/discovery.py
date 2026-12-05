"""Bounded, read-mostly browser inventory. Observations are not requirements."""
import hashlib, json, os, re, time
from collections import deque
from urllib.parse import urlsplit, urljoin
from webqa import origin, MissingCredentials
from components import collect_components, get_frame, validate_frame_path, EXACT
from auth_session import auth_mode, load_session, verify_session, SessionUnavailable

def stable_id(*parts):
    return hashlib.sha256(json.dumps(parts,sort_keys=True).encode()).hexdigest()[:20]

def safe_url(url, base):
    """Only same-origin, query-free routes; never persist URL tokens or parameters."""
    try:
        u=urlsplit(urljoin(base,url))
        if origin(u.geturl())!=origin(base) or u.query or u.fragment: return None
        # Exclude obvious mutations, sensitive routes and record-specific IDs.
        if re.search(r'(?i)(?:^|/)(?:logout|signout|sign-out|delete|remove|approve|reject|submit|pay|payment|export|download|reset|token|callback)(?:/|$)',u.path): return None
        if re.search(r'(?i)(?:\d{4,}|[0-9a-f]{8}-[0-9a-f-]{20,}|[A-Za-z0-9_-]{32,})',u.path): return None
        return origin(base)+(u.path or '/')
    except (ValueError,TypeError): return None

# No field values, body text, table rows, screenshots, network payloads, cookies or hidden inputs.
DOM_SCRIPT=r'''() => {
 const visible=e=>!!(e.getClientRects().length)&&getComputedStyle(e).visibility!=='hidden';
 const clean=s=>(s||'').trim().replace(/\s+/g,' ').slice(0,100);
 const roots=[document]; for(let i=0;i<roots.length && roots.length<100;i++){for(const e of roots[i].querySelectorAll('*')){if(e.shadowRoot && roots.length<100)roots.push(e.shadowRoot);}}
 const all=s=>roots.flatMap(r=>[...r.querySelectorAll(s)]);
 const selector=e=>{const id=e.id; if(id&&/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(id)&&all('#'+CSS.escape(id)).length===1)return '#'+id;
 for(const attr of ['data-testid','name','aria-label']){const v=e.getAttribute(attr);if(v&&/^[A-Za-z][A-Za-z0-9 _-]{0,63}$/.test(v)){const s='['+attr+'="'+v+'"]';if(all(s).length===1)return s;}}return null;};
 return {controls:all('h1,h2,h3,a[href],button,input,select,textarea,[role=tab],[role=button],[role=status],output,p[id],span[id],td[id],div[data-testid]').filter(e=>visible(e)&&e.type!=='hidden').slice(0,300).map(e=>({tag:e.tagName.toLowerCase(),role:e.getAttribute('role')||'',type:e.tagName==='INPUT'?e.type:'',required:!!e.required||e.getAttribute('aria-required')==='true',disabled:!!e.disabled||e.getAttribute('aria-disabled')==='true',expand:!e.closest('form')&&e.tagName==='BUTTON'&&e.type==='button'&&(e.hasAttribute('aria-expanded')||e.getAttribute('aria-haspopup')==='dialog'),selector:selector(e),label:clean(e.getAttribute('aria-label')||(e.labels&&e.labels[0]?.innerText)||(['A','BUTTON','H1','H2','H3'].includes(e.tagName)?e.innerText:'')),href:e.tagName==='A'?e.href:null})),forms:all('form').length,tables:all('table').length,frames:all('iframe').filter(visible).map(selector)};
}'''

def clean_label(label):
    # Best-effort masking only; operators must use synthetic data and review exports.
    return re.sub(r'\b\S+@\S+\b|\b\d{4,}\b|\b[A-Za-z0-9_-]{28,}\b','[redacted]',label)[:100]

def observe(raw,url,app,account,labels=False,state_path=None):
    controls=[]; links=[]
    for x in raw['controls']:
        dest=safe_url(x.get('href'),url) if x.get('href') else None
        if dest: links.append(dest)
        controls.append({k:x.get(k) for k in ('tag','role','type','required','disabled','selector')} | {'label':clean_label(x.get('label','')) if labels else '', 'target':dest})
        if x.get('frame_path'): controls[-1]['frame_path']=x['frame_path']
    obj={'id':stable_id(app,account,url),'application':app,'account':account,'url':url,'controls':controls,'forms':raw['forms'],'tables':raw['tables']}
    if raw.get('component_gaps'): obj['component_gaps']=raw['component_gaps']
    if state_path:
        obj['state_path']=state_path; obj['id']=stable_id(app,account,url,state_path)
    obj['fingerprint']=stable_id(obj); return obj,sorted(set(links))

def graph(snapshot):
    nodes={}; edges=[]
    def node(id,kind,**attrs): nodes[id]={'id':id,'kind':kind,**attrs}
    for s in snapshot['screens']:
        a='app:'+s['application']; r='account:'+s['account']; k='screen:'+s['id']
        node(a,'application'); node(r,'account'); node(k,'screen',url=s['url'],fingerprint=s['fingerprint'])
        for source,target,rel in [(a,k,'contains'),(r,k,'observed_access')]: edges.append({'source':source,'target':target,'relation':rel,'confidence':'observed'})
        if s.get('state_path'):
            parent='screen:'+stable_id(s['application'],s['account'],s['url']);
            if parent not in nodes: node(parent,'unvisited_route',url=s['url'])
            edges.append({'source':parent,'target':k,'relation':'guided_state','confidence':'observed'})
        for c in s['controls']:
            if c['target']:
                target='screen:'+stable_id(s['application'],s['account'],c['target'])
                if target not in nodes: node(target,'unvisited_route',url=c['target'])
                edges.append({'source':k,'target':target,'relation':'links_to','confidence':'observed'})
    return {'nodes':list(nodes.values()),'edges':edges}

def compare(old,new):
    a={x['id']:x for x in old.get('screens',[])}; b={x['id']:x for x in new.get('screens',[])}
    return {'added':sorted(b.keys()-a.keys()),'changed':sorted(k for k in a.keys()&b.keys() if a[k]['fingerprint']!=b[k]['fingerprint'] or a[k].get('ui_inventory_fingerprint')!=b[k].get('ui_inventory_fingerprint')),'not_reobserved':sorted(a.keys()-b.keys())}

def validate_guided(project):
    for key,default,limit in [('discovery_depth',2,5),('discovery_state_budget',10,40)]:
        value=project.get(key,default)
        if type(value) is not int or not 1<=value<=limit: raise ValueError('Invalid discovery bound: '+key)
    plans=project.get('discovery_plans',[])
    if not isinstance(plans,list) or len(plans)>20: raise ValueError('At most 20 guided discovery plans')
    apps={a['id']:a for a in project['applications']}; accounts={a['id']:a for a in project['accounts']}
    identities=set()
    for plan in plans:
        ac=accounts.get(plan.get('account')); selectors=plan.get('selectors')
        if not ac: raise ValueError('Guided plan needs an existing account')
        app=apps[ac['application']]; target=safe_url(plan.get('path',''),app['url'])
        if not target or not isinstance(selectors,list) or not 1<=len(selectors)<=5: raise ValueError('Guided plan needs an in-scope route and 1–5 selectors')
        for v in selectors: guided_target(v)
        identity=(ac['id'],target,tuple(guided_key(v) for v in selectors))
        if identity in identities: raise ValueError('Duplicate guided plan')
        identities.add(identity)
    return plans

def guided_target(value):
    if isinstance(value,str): selector,frames=value,[]
    elif isinstance(value,dict) and set(value)=={'selector','frame_path'}: selector,frames=value['selector'],validate_frame_path(value['frame_path'])
    else: raise ValueError('Invalid guided control')
    if not isinstance(selector,str) or not EXACT.fullmatch(selector): raise ValueError('Guided control needs explicit selector')
    return selector,frames

def guided_key(value):
    selector,frames=guided_target(value)
    return tuple(frames),selector

def observe_guided(page, app, account, selectors, labels=False):
    """Only explicitly approved tab/expand controls. Request policy remains active."""
    base=safe_url(page.url,app['url'])
    if not base: raise ValueError('Excluded starting route')
    for value in selectors:
        selector,frames=guided_target(value); scope=page
        for frame_selector in frames: scope=get_frame(scope,frame_selector,base)
        loc=scope.locator(selector)
        if loc.count()!=1 or not loc.is_visible() or not loc.is_enabled(): raise ValueError('Guided control is not uniquely accessible')
        allowed=loc.evaluate("""e => !e.closest('form') && !e.matches('a, input, [type=submit]') && (e.getAttribute('role')==='tab' || (e.tagName==='BUTTON' && e.type==='button' && (e.hasAttribute('aria-expanded') || e.getAttribute('aria-haspopup')==='dialog')))""")
        if not allowed: raise ValueError('Guided control must be a tab or explicit expand/dialog button outside forms')
        loc.click(timeout=5000)
        if safe_url(page.url,app['url'])!=base: raise ValueError('Guided discovery only accepts same-route states')
    return observe(collect_components(page,DOM_SCRIPT,base),base,app['id'],account['id'],labels,selectors)[0]

def auto_tabs(raw):
    # Legacy public helper returns only top-level controls.
    return list(dict.fromkeys(c['selector'] for c in raw.get('controls',[]) if not c.get('frame_path') and c.get('role')=='tab' and c.get('selector') and not c.get('disabled')))

def interactive_candidates(raw, expand=False, frames=False):
    out={}
    for c in raw.get('controls',[]):
        if not c.get('selector') or c.get('disabled') or (c.get('frame_path') and not frames):continue
        if c.get('role')!='tab' and not (expand and c.get('expand')):continue
        value={'selector':c['selector'],'frame_path':c['frame_path']} if c.get('frame_path') else c['selector']
        try:out[guided_key(value)]=value
        except ValueError:continue
    return list(out.values())[:5]

def discover(project, max_pages=10, labels=False, chromium=None):
    from playwright.sync_api import sync_playwright,expect
    plans=validate_guided(project); apps={a['id']:a for a in project['applications']}; accounts=project['accounts']; report={'screens':[],'issues':[],'pending':[],'mode':'guided' if plans else 'passive','labels_enabled':labels}
    if not apps: raise ValueError('Configure at least one application')
    def record(screen,page):
        if project.get('ui_inventory') is True:
            from ui_probes import SCAN
            try:
                raw=page.evaluate(SCAN); screen['ui_inventory']={k:raw[k] for k in ('inventory','viewport','truncated','complex_components')}; screen['ui_inventory_fingerprint']=stable_id(screen['ui_inventory'])
            except Exception:
                screen['ui_inventory_gap']='Computed style inventory unavailable'
        report['screens'].append(screen)
    # Accounts explicitly map to applications; unconfigured applications are public-only observations.
    targets=[(apps[a['application']],a) for a in accounts]
    targets += [(a,{'id':'public:'+a['id'],'anonymous':True}) for a in apps.values() if not any(x['application']==a['id'] for x in accounts)]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,**({'executable_path':chromium} if chromium else {}))
        try:
            for app,ac in targets:
                try: ctx=browser.new_context(accept_downloads=False,service_workers='block',**load_session(ac,app,origin))
                except SessionUnavailable:
                    report['issues'].append({'account':ac['id'],'reason':'Session unavailable'}); continue
                login_phase=False; allowed=origin(app['url']); page=ctx.new_page(); page.set_default_timeout(5000)
                def route(r):
                    try: ok=origin(r.request.url)==allowed and (r.request.method in ('GET','HEAD','OPTIONS') or login_phase)
                    except ValueError: ok=False
                    r.continue_() if ok else r.abort()
                ctx.route('**/*',route)
                if hasattr(ctx,'route_web_socket'): ctx.route_web_socket('**/*',lambda ws: ws.close())
                try:
                    if auth_mode(ac)=='session':
                        verify_session(page,ac,app,origin,expect)
                    elif not ac.get('anonymous'):
                        user=os.getenv(ac['username_env']); pwvalue=os.getenv(ac['password_env']); login=ac.get('login')
                        if not user or not pwvalue: raise MissingCredentials()
                        if not login: raise ValueError('Explicit login mapping required')
                        target=urljoin(app['url'],login['path'])
                        if origin(target)!=allowed: raise ValueError('Login outside scope')
                        page.goto(target,wait_until='domcontentloaded',timeout=8000)
                        if origin(page.url)!=allowed: raise ValueError('Unexpected login redirect')
                        login_phase=True
                        try:
                            page.locator(login['username_selector']).fill(user); page.locator(login['password_selector']).fill(pwvalue); page.locator(login['submit_selector']).click(); expect(page.locator(login['success_selector'])).to_be_visible(timeout=5000)
                        finally: login_phase=False
                    else:
                        response=page.goto(app['url'],wait_until='domcontentloaded',timeout=8000)
                        if response and response.status>=400: raise ValueError('HTTP error')
                    start=safe_url(page.url,app['url']); queue=deque([start] if start else []); visited=set()
                    if not start: report['issues'].append({'account':ac['id'],'reason':'Initial URL excluded by route policy'})
                    while queue and len(visited)<max_pages:
                        url=queue.popleft()
                        if url in visited: continue
                        visited.add(url)
                        try:
                            if page.url!=url:
                                response=page.goto(url,wait_until='domcontentloaded',timeout=8000)
                                if response and response.status>=400: raise ValueError('HTTP error')
                            actual=safe_url(page.url,app['url'])
                            if actual!=url: raise ValueError('Redirect or excluded route')
                            raw=collect_components(page,DOM_SCRIPT,url); screen,links=observe(raw,url,app['id'],ac['id'],labels); record(screen,page)
                            queue.extend(x for x in links if x not in visited and x not in queue)
                            if project.get('auto_interactive') is True:
                                def candidates(raw):
                                    return interactive_candidates(raw,project.get('auto_expand') is True,project.get('auto_frames') is True)
                                paths=deque([[sel] for sel in candidates(raw)]); seen_paths=set(); count=0
                                while paths and count<project.get('discovery_state_budget',10):
                                    path=paths.popleft(); key=tuple(guided_key(v) for v in path)
                                    if key in seen_paths: continue
                                    seen_paths.add(key); count+=1
                                    try:
                                        page.goto(url,wait_until='domcontentloaded',timeout=8000)
                                        if safe_url(page.url,app['url'])!=url: raise ValueError('Unexpected route')
                                        state=observe_guided(page,app,ac,path,labels); record(state,page)
                                        nested=collect_components(page,DOM_SCRIPT,url); _,state_links=observe(nested,url,app['id'],ac['id'],labels,path)
                                        queue.extend(x for x in state_links if x not in visited and x not in queue)
                                        if len(path)<project.get('discovery_depth',2):
                                            paths.extend(path+[sel] for sel in candidates(nested) if guided_key(sel) not in key)
                                    except Exception as exc: report['issues'].append({'account':ac['id'],'url':url,'reason':'Automatic state blocked: '+type(exc).__name__})
                                if paths: report['issues'].append({'account':ac['id'],'url':url,'reason':'Interactive state budget reached'})
                        except Exception as exc: report['issues'].append({'account':ac['id'],'url':url,'reason':'Browser policy blocked navigation' if 'ERR_BLOCKED_BY_ADMINISTRATOR' in str(exc) else type(exc).__name__})
                    report['pending'].extend({'account':ac['id'],'url':x} for x in queue)
                    for plan in (x for x in plans if x['account']==ac['id']):
                        url=safe_url(plan['path'],app['url'])
                        try:
                            response=page.goto(url,wait_until='domcontentloaded',timeout=8000)
                            if response and response.status>=400: raise ValueError('HTTP error')
                            if safe_url(page.url,app['url'])!=url: raise ValueError('Unexpected redirect')
                            record(observe_guided(page,app,ac,plan['selectors'],labels),page)
                        except Exception as exc: report['issues'].append({'account':ac['id'],'url':url,'reason':'Guided plan blocked: '+type(exc).__name__})
                except SessionUnavailable: report['issues'].append({'account':ac['id'],'reason':'Session identity check failed'})
                except MissingCredentials: report['issues'].append({'account':ac['id'],'reason':'Missing credentials'})
                except Exception as exc: report['issues'].append({'account':ac['id'],'reason':'Browser policy blocked navigation' if 'ERR_BLOCKED_BY_ADMINISTRATOR' in str(exc) else type(exc).__name__})
                finally: ctx.close()
        finally: browser.close()
    report['screens']=list({x['id']:x for x in report['screens']}.values())
    for screen in report['screens']:
        for gap in screen.get('component_gaps',[]): report['issues'].append({'account':screen['account'],'url':screen['url'],'reason':gap})
    report['graph']=graph(report); return report
