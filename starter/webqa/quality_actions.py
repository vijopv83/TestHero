"""Bounded, review-first Playwright extensions. No remote tools or raw network logs."""
import hashlib,json,math,re,time
from urllib.parse import urljoin,urlsplit
from components import element_scope

ACTIONS={'api_assert','assert_network','assert_console','assert_contained','assert_permission','press_key','tap','upload_fixture','assert_download','open_popup','close_popup','assert_reflow','assert_orientation','assert_har_fixture','assert_cpu_budget','swipe','assert_locale','assert_text_fit'}
ASSERTIONS={x for x in ACTIONS if x.startswith('assert_')}|{'api_assert'}
NO_SELECTOR={'api_assert','assert_network','assert_console','assert_permission','close_popup','assert_reflow','assert_orientation','assert_har_fixture','assert_cpu_budget','assert_locale'}
SENSITIVE={'upload_fixture','assert_download','open_popup','assert_har_fixture','swipe'}
METHODS={'GET','HEAD','OPTIONS','POST','PUT','PATCH','DELETE'}
READ={'GET','HEAD','OPTIONS'}
PERMISSIONS={'geolocation','notifications','clipboard-read','clipboard-write'}
KEYS={'Tab','Shift+Tab','Enter','Escape','Space','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End','PageUp','PageDown'}

def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError('Invalid bounded integer')
    return v

def path(v):
    if not isinstance(v,str) or not re.fullmatch(r'/[A-Za-z0-9_./~%-]{0,240}',v) or v.startswith('//') or '%' in v or any(p in ('.','..') for p in v.split('/')):raise ValueError('Exact query-free relative route required')
    return v

def synthetic_json(v):
    # Values are approved fixture data, never session state. No dynamic executable payloads.
    raw=json.dumps(v,allow_nan=False,ensure_ascii=False).encode()
    if len(raw)>32768:raise ValueError('Synthetic JSON exceeds 32 KiB')
    return raw

def validate_schema(schema,depth=0):
    if depth>8 or not isinstance(schema,dict):raise ValueError('Bounded JSON contract object required')
    t=schema.get('type');common={'type','enum'};extra={'object':{'properties','required','additionalProperties'},'array':{'items','minItems','maxItems'},'string':{'minLength','maxLength'},'integer':{'minimum','maximum'},'number':{'minimum','maximum'},'boolean':set(),'null':set()}
    if t not in extra or set(schema)-common-extra[t]:raise ValueError('Unsupported JSON contract keyword or type')
    if 'enum' in schema:
        if not isinstance(schema['enum'],list) or not 1<=len(schema['enum'])<=50:raise ValueError('Bounded enum required')
        synthetic_json(schema['enum'])
    if t=='object':
        props=schema.get('properties',{});required=schema.get('required',[])
        if not isinstance(props,dict) or len(props)>100 or not isinstance(required,list) or len(set(required))!=len(required) or not set(required)<=set(props) or type(schema.get('additionalProperties',True)) is not bool:raise ValueError('Invalid object contract')
        for v in props.values():validate_schema(v,depth+1)
    elif t=='array':
        if 'items' not in schema:raise ValueError('Array items contract required')
        validate_schema(schema['items'],depth+1)
    for lo,hi in [('minItems','maxItems'),('minLength','maxLength'),('minimum','maximum')]:
        if lo in schema or hi in schema:
            for k in (lo,hi):
                if k in schema:
                    v=schema[k]
                    if lo=='minimum':
                        if type(v) not in (int,float) or not math.isfinite(v):raise ValueError('Finite numeric bounds required')
                    else:integer(v,0,1000000)
            if lo in schema and hi in schema and schema[lo]>schema[hi]:raise ValueError('Reversed schema bounds')
    if depth==0:synthetic_json(schema)

def check_schema(value,schema):
    t=schema['type'];types={'object':lambda v:type(v)is dict,'array':lambda v:type(v)is list,'string':lambda v:type(v)is str,'integer':lambda v:type(v)is int,'number':lambda v:type(v)is int or (type(v)is float and math.isfinite(v)),'boolean':lambda v:type(v)is bool,'null':lambda v:v is None}
    if not types[t](value):raise AssertionError('API JSON schema type mismatch')
    if 'enum' in schema and json.dumps(value,sort_keys=True,allow_nan=False) not in [json.dumps(v,sort_keys=True,allow_nan=False) for v in schema['enum']]:raise AssertionError('API JSON schema enum mismatch')
    if t=='object':
        props=schema.get('properties',{})
        if not set(schema.get('required',[]))<=set(value) or (not schema.get('additionalProperties',True) and not set(value)<=set(props)):raise AssertionError('API JSON schema object keys mismatch')
        for k in set(value)&set(props):check_schema(value[k],props[k])
    elif t=='array':
        if not schema.get('minItems',0)<=len(value)<=schema.get('maxItems',1000000):raise AssertionError('API JSON schema array length mismatch')
        for v in value:check_schema(v,schema['items'])
    elif t=='string':
        if not schema.get('minLength',0)<=len(value)<=schema.get('maxLength',1000000):raise AssertionError('API JSON schema string length mismatch')
    elif t in ('number','integer') and (value<schema.get('minimum',-math.inf) or value>schema.get('maximum',math.inf)):raise AssertionError('API JSON schema numeric bounds mismatch')

def validate_step(s):
    a=s['action']
    if a not in ACTIONS:return
    if a in NO_SELECTOR and s.get('frame_path'):raise ValueError('This action is not frame scoped')
    if a=='api_assert':
        path(s.get('path'));m=s.get('method','GET')
        if m not in METHODS:raise ValueError('Unsupported API method')
        integer(s.get('expected_status'),100,599)
        if 'json_body' in s:
            if m in READ:raise ValueError('Read API cannot carry fixture body')
            synthetic_json(s['json_body'])
        if 'expected_json' in s:synthetic_json(s['expected_json'])
        if 'expected_schema' in s:validate_schema(s['expected_schema'])
        if 'expected_headers' in s:
            h=s['expected_headers'];allowed={'content-type','cache-control','vary','allow'}
            if not isinstance(h,dict) or not set(h)<=allowed or any(not isinstance(v,str) or len(v)>256 for v in h.values()):raise ValueError('Only bounded non-sensitive response header assertions allowed')
        if s.get('max_ms') is not None:integer(s['max_ms'],1,8000)
    elif a=='assert_network':
        path(s.get('path'));integer(s.get('expected_count'),0,1000)
        if s.get('method','GET') not in METHODS:raise ValueError('Invalid method')
        if 'expected_status' in s:integer(s['expected_status'],100,599)
        for k in ('expected_requests','expected_failed'):
            if k in s:integer(s[k],0,1000)
    elif a=='assert_har_fixture':
        path(s.get('path'));integer(s.get('expected_status'),200,599)
        if s.get('method','GET')!='GET' or 'expected_json' not in s:raise ValueError('Only approved GET JSON fixtures can be recorded')
        synthetic_json(s['expected_json'])
    elif a=='assert_orientation':
        if s.get('expected') not in ('portrait','landscape'):raise ValueError('Orientation expected')
    elif a=='assert_locale':
        for k in ('expected_browser','expected_document'):
            if not isinstance(s.get(k),str) or not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}',s[k]):raise ValueError('Approved browser and document locales required')
    elif a=='assert_cpu_budget':
        integer(s.get('max_task_ms'),1,60000)
    elif a=='swipe':
        if s.get('direction') not in ('left','right','up','down'):raise ValueError('Swipe direction required')
        integer(s.get('distance',100),20,250)
    elif a=='assert_console':integer(s.get('max_errors',0),0,1000)
    elif a=='assert_contained':
        if s.get('container') is not None and (not isinstance(s['container'],str) or not s['container'].strip()):raise ValueError('Invalid container selector')
    elif a=='assert_permission':
        if s.get('permission') not in PERMISSIONS or s.get('expected') not in ('granted','denied','prompt'):raise ValueError('Permission contract required')
    elif a=='press_key' and s.get('key') not in KEYS:raise ValueError('Unsupported keyboard key')
    elif a=='upload_fixture':
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}\.(txt|csv|json)',s.get('filename','')) or not isinstance(s.get('text'),str) or len(s['text'].encode())>32768:raise ValueError('Only bounded inline synthetic text fixtures allowed')
    elif a=='assert_download':
        if not re.fullmatch(r'[a-f0-9]{64}',s.get('sha256','')):raise ValueError('Approved SHA-256 digest required')
        integer(s.get('max_bytes',1000000),1,5000000)
    elif a=='assert_reflow':integer(s.get('width'),240,2560);integer(s.get('height',900),240,2560)


def validate_case(c):
    steps=c.get('setup_steps',[])+c.get('steps',[])+c.get('cleanup_steps',[])
    for s in steps:validate_step(s)
    if any(s['action']=='assert_har_fixture' for s in c.get('setup_steps',[])+c.get('cleanup_steps',[])):raise ValueError('HAR recording only in test steps')
    rules=c.get('network_rules',[])
    if not isinstance(rules,list) or len(rules)>20:raise ValueError('Bounded network rules required')
    seen=set()
    for rule in rules:
        if set(rule)-{'account','path','method','kind','status','json_body','delay_ms'}:raise ValueError('Unknown network rule field')
        if not isinstance(rule.get('account'),str) or not rule['account']:raise ValueError('Rule requires account')
        key=(rule['account'],path(rule.get('path')),rule.get('method','GET'))
        if key in seen or key[2] not in METHODS:raise ValueError('Duplicate or invalid network rule')
        seen.add(key);kind=rule.get('kind')
        if kind=='mock':
            integer(rule.get('status'),200,599)
            if 300<=rule['status']<400:raise ValueError('Redirect mock prohibited')
            synthetic_json(rule.get('json_body'))
        elif kind=='delay':integer(rule.get('delay_ms'),1,2000)
        elif kind!='abort':raise ValueError('Unknown network rule')
    sensitive=bool(rules) or bool(c.get('ui_profile',{}).get('permissions')) or bool(c.get('ui_profile',{}).get('network')) or any(s['action'] in SENSITIVE or (s['action']=='api_assert' and (s.get('method','GET') not in READ or 'json_body' in s)) for s in steps)
    if sensitive and (c.get('synthetic_fixture') is not True or not str(c.get('fixture_isolation_reason','')).strip()):raise ValueError('Synthetic fixture and isolation rationale required')
    if any((s['action']=='api_assert' and s.get('method','GET') not in READ) or s['action']=='upload_fixture' for s in steps) and not c.get('cleanup_steps'):raise ValueError('Mutating API and upload cases require approved cleanup')
    if (rules or c.get('ui_profile',{}).get('network')) and c.get('audit'):raise ValueError('Network simulations cannot stand in for audit evidence')
    if c.get('parallel_safe') is not None and type(c['parallel_safe']) is not bool:raise ValueError('parallel_safe must be boolean')
    return sensitive


def parallel_eligible(case,accounts):
    # Conservative: only explicitly attested isolated read-only anonymous cases.
    # GET can still mutate server state, so synthetic isolation remains mandatory.
    if case.get('automation')!='automated' or case.get('parallel_safe') is not True or case.get('synthetic_fixture') is not True or not str(case.get('fixture_isolation_reason','')).strip():return False
    if case.get('network_rules') or case.get('ui_profile',{}).get('permissions') or case.get('ui_profile',{}).get('network'):return False
    allowed={'goto','assert_url','assert_text','assert_visible','assert_value','assert_count','assert_hidden','assert_enabled','assert_disabled','assert_decimal','assert_contained','assert_console','assert_network','assert_reflow','api_assert'}
    steps=case.get('setup_steps',[])+case['steps']+case.get('cleanup_steps',[])
    return all(s['action'] in allowed and accounts[s['account']].get('anonymous') is True and (s['action']!='api_assert' or s.get('method','GET') in READ) for s in steps)

def context_options(p):
    if not p:return {}
    o={'viewport':{'width':p['width'],'height':p['height']}}
    for src,dst in [('touch','has_touch'),('mobile','is_mobile'),('scale','device_scale_factor'),('locale','locale'),('contrast','contrast'),('forced_colors','forced_colors'),('reduced_motion','reduced_motion')]:
        if src in p:o[dst]=p[src]
    if p.get('theme') in ('light','dark'):o['color_scheme']=p['theme']
    return o


def verify_profile(p):
    for k in ('touch','mobile'):
        if k in p and type(p[k]) is not bool:raise ValueError('Invalid device flag')
    if p.get('mobile') and p.get('browser','chromium')=='firefox':raise ValueError('Firefox does not support mobile context emulation')
    if 'scale' in p and (type(p['scale']) not in (int,float) or not math.isfinite(p['scale']) or not 1<=p['scale']<=4):raise ValueError('Device scale 1–4 required')
    if 'locale' in p and (not isinstance(p['locale'],str) or not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}',p['locale'])):raise ValueError('Invalid locale')
    for k,values in [('contrast',('no-preference','more')),('forced_colors',('none','active')),('reduced_motion',('no-preference','reduce'))]:
        if k in p and p[k] not in values:raise ValueError('Invalid emulation option')
    if 'network' in p:
        n=p['network']
        if p.get('browser','chromium')!='chromium' or not isinstance(n,dict) or set(n)!={'latency_ms','download_kbps','upload_kbps'}:raise ValueError('Chromium bounded network profile required')
        integer(n['latency_ms'],0,2000);integer(n['download_kbps'],64,100000);integer(n['upload_kbps'],64,100000)
    if 'permissions' in p and (not isinstance(p['permissions'],list) or len(p['permissions'])!=len(set(p['permissions'])) or not set(p['permissions'])<=PERMISSIONS):raise ValueError('Unsupported browser permission')


def apply_network(page,p):
    n=p.get('network')
    if not n:return
    cdp=page.context.new_cdp_session(page)
    try:
        cdp.send('Network.enable');cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':n['latency_ms'],'downloadThroughput':n['download_kbps']*1000/8,'uploadThroughput':n['upload_kbps']*1000/8})
    except Exception:cdp.detach();raise
    # Keep the session for the lifetime of the target.
    return cdp


def har_rules(har,target,account,origin):
    """Convert narrowly scoped synthetic GET/JSON HAR entries to reviewable mock drafts.
    Do not retain any raw headers, cookies, request/response timing or other HAR content.
    Refuse authentication, query, redirects, post data and duplicate routes.
    """
    if origin(target)!=target.rstrip('/') or not isinstance(account,str) or not account.strip():raise ValueError('Approved origin and account required')
    entries=har.get('log',{}).get('entries',[])
    if not isinstance(entries,list) or not 1<=len(entries)<=20:raise ValueError('1–20 synthetic HAR entries required')
    rules=[];seen=set()
    for e in entries:
        req=e['request'];resp=e['response'];u=urlsplit(req['url']);p=path(u.path or '/')
        if origin(req['url'])!=origin(target) or u.query or u.fragment or req.get('method')!='GET' or req.get('postData') or req.get('cookies') or resp.get('cookies') or resp.get('redirectURL'):raise ValueError('HAR route is not a safe synthetic GET fixture')
        if any(str(h.get('name','')).lower() in ('authorization','proxy-authorization','cookie','set-cookie','x-api-key') for h in req.get('headers',[])+resp.get('headers',[])):raise ValueError('Credential-bearing HAR prohibited')
        if p in seen:raise ValueError('Duplicate HAR route')
        seen.add(p);code=integer(resp['status'],200,599)
        if 300<=code<400:raise ValueError('Redirect fixtures prohibited')
        c=resp['content'];mime=c.get('mimeType','').split(';')[0].strip().lower()
        if mime!='application/json' or c.get('encoding') or not isinstance(c.get('text'),str) or len(c['text'].encode())>32768:raise ValueError('Only bounded unencoded JSON HAR fixtures supported')
        body=json.loads(c['text']);synthetic_json(body);rules.append({'account':account,'path':p,'method':'GET','kind':'mock','status':code,'json_body':body})
    return rules


def har_entry(url,status,body):
    text=synthetic_json(body).decode()
    return {'startedDateTime':'1970-01-01T00:00:00.000Z','time':0,'request':{'method':'GET','url':url,'httpVersion':'HTTP/1.1','cookies':[],'headers':[],'queryString':[],'headersSize':-1,'bodySize':0},'response':{'status':status,'statusText':'','httpVersion':'HTTP/1.1','cookies':[],'headers':[],'content':{'size':len(text.encode()),'mimeType':'application/json','text':text},'redirectURL':'','headersSize':-1,'bodySize':len(text.encode())},'cache':{},'timings':{'send':0,'wait':0,'receive':0},'comment':'Verified synthetic response content; timing and headers deliberately not recorded'}

class Monitor:
    """Collect only counts for approved exact route/method pairs; never headers, bodies or raw URLs."""
    def __init__(self,case,aid,target,origin):
        self.target=target;self.origin=origin;self.errors=0;self.counts={};self.requests={};self.failed={};self.fixture_responses={};self.truncated=False
        self.watched={(s['path'],s.get('method','GET')) for phase in ('setup_steps','steps','cleanup_steps') for s in case.get(phase,[]) if s['account']==aid and s['action'] in ('assert_network','assert_har_fixture')}
        self.har_watched={(s['path'],'GET') for phase in ('setup_steps','steps','cleanup_steps') for s in case.get(phase,[]) if s['account']==aid and s['action']=='assert_har_fixture'}
        self.rules={(r['path'],r.get('method','GET')):r for r in case.get('network_rules',[]) if r['account']==aid}
    def key(self,url,method):
        try:
            u=urlsplit(url)
            if self.origin(url)==self.target and not u.query and not u.fragment:return (u.path or '/',method)
        except ValueError:pass
        return None
    def request(self,r):
        k=self.key(r.url,r.method)
        if k in self.watched:self.requests[k]=min(10001,self.requests.get(k,0)+1)
    def failure(self,r):
        k=self.key(r.url,r.method)
        if k in self.watched:self.failed[k]=min(10001,self.failed.get(k,0)+1)
    def response(self,r):
        k=self.key(r.url,r.request.method)
        if k not in self.watched:return
        if sum(self.counts.values())>=10000:self.truncated=True;return
        key=(*k,r.status);self.counts[key]=self.counts.get(key,0)+1
        if k in self.har_watched:
            a=self.fixture_responses.setdefault(k,[])
            if len(a)<2:a.append(r)
    def error(self,*args):self.errors=min(10001,self.errors+1)
    def console(self,m):
        if m.type=='error':self.error()
    def attach_performance(self,page):
        self.performance_session=page.context.new_cdp_session(page);self.performance_session.send('Performance.enable');metrics={m['name']:m['value'] for m in self.performance_session.send('Performance.getMetrics')['metrics']};self.task_start=metrics['TaskDuration']
    def route(self,r):
        rule=self.rules.get(self.key(r.request.url,r.request.method))
        if not rule:return False
        if rule['kind']=='abort':r.abort('failed')
        elif rule['kind']=='delay':time.sleep(rule['delay_ms']/1000);r.continue_()
        else:r.fulfill(status=rule['status'],content_type='application/json',body=synthetic_json(rule.get('json_body')).decode())
        return True
    def assert_network(self,s):
        if self.truncated:raise ValueError('Network count truncated')
        k=(s['path'],s.get('method','GET'));expected=s.get('expected_status')
        total=sum(v for (p,m,st),v in self.counts.items() if (p,m)==k)
        match=sum(v for (p,m,st),v in self.counts.items() if (p,m)==k and (expected is None or st==expected))
        req=self.requests.get(k,0);failed=self.failed.get(k,0)
        if total!=s['expected_count'] or match!=total or ('expected_requests' in s and req!=s['expected_requests']) or ('expected_failed' in s and failed!=s['expected_failed']):raise AssertionError('Network request/response count or status mismatch')
        return {'request_count':req,'response_count':total,'failed_count':failed,'expected_count':s['expected_count'],'status_matched':match}
    def har_fixture(self,s):
        k=(s['path'],'GET');rs=self.fixture_responses.get(k,[])
        if self.truncated or len(rs)!=1 or self.requests.get(k)!=1:raise ValueError('Exactly one observed synthetic response required')
        r=rs[0]
        if r.status!=s['expected_status'] or r.headers.get('content-type','').split(';')[0].lower()!='application/json':raise AssertionError('Synthetic HAR response contract mismatch')
        raw=r.body()
        if len(raw)>32768:raise ValueError('Synthetic HAR body exceeds limit')
        actual=json.dumps(json.loads(raw),sort_keys=True,allow_nan=False,separators=(',',':')).encode();expected=json.dumps(s['expected_json'],sort_keys=True,allow_nan=False,separators=(',',':')).encode()
        if actual!=expected:raise AssertionError('Synthetic HAR JSON mismatch')
        return {'har_verified':True,'body_sha256':hashlib.sha256(actual).hexdigest(),'response_status':r.status,'bytes':len(raw)}


def run(page,ctx,s,variables,monitor,app,origin,pages,aid,primary):
    a=s['action'];validate_step(s)
    if a=='api_assert':
        target=urljoin(app['url'],path(s['path']))
        if origin(target)!=origin(app['url']):raise ValueError('API outside account origin')
        opts={'method':s.get('method','GET'),'timeout':8000,'max_redirects':0,'fail_on_status_code':False}
        if 'json_body' in s:opts['data']=s['json_body']
        t=time.monotonic();r=ctx.request.fetch(target,**opts)
        try:
            elapsed=round((time.monotonic()-t)*1000)
            if r.status!=s['expected_status']:raise AssertionError('API status mismatch')
            if any(r.headers.get(k)!=v for k,v in s.get('expected_headers',{}).items()):raise AssertionError('API header mismatch')
            if 'expected_json' in s or 'expected_schema' in s:
                raw=r.body()
                if len(raw)>1000000:raise ValueError('API response exceeds assertion limit')
                def unique_keys(pairs):
                    d=dict(pairs)
                    if len(d)!=len(pairs):raise ValueError('Duplicate JSON keys')
                    return d
                def bad_constant(_):raise ValueError('Non-standard JSON constant')
                try:obj=json.loads(raw,object_pairs_hook=unique_keys,parse_constant=bad_constant)
                except (ValueError,UnicodeError,RecursionError):raise AssertionError('Malformed API JSON response') from None
                if 'expected_json' in s and json.dumps(obj,sort_keys=True,allow_nan=False)!=json.dumps(s['expected_json'],sort_keys=True,allow_nan=False):raise AssertionError('API JSON contract mismatch')
                if 'expected_schema' in s:check_schema(obj,s['expected_schema'])
            if 'max_ms' in s and elapsed>s['max_ms']:raise AssertionError('API duration budget exceeded')
            return {'status':r.status,'elapsed_ms':elapsed,'json_checked':'expected_json' in s,'schema_checked':'expected_schema' in s,'headers_checked':len(s.get('expected_headers',{}))}
        finally:r.dispose()
    if a=='assert_network':return monitor.assert_network(s)
    if a=='assert_har_fixture':return monitor.har_fixture(s)
    if a=='assert_locale':
        v=page.evaluate('() => ({browser:navigator.language,document:document.documentElement.lang})')
        if v['browser'].lower()!=s['expected_browser'].lower() or v['document'].lower()!=s['expected_document'].lower():raise AssertionError('Browser or document locale mismatch')
        return {'locale_matched':True}
    if a=='assert_orientation':
        if not page.evaluate('(v)=>matchMedia("(orientation: "+v+")").matches',s['expected']):raise AssertionError('Viewport orientation mismatch')
        return {'orientation':s['expected']}
    if a=='assert_cpu_budget':
        if page is not primary[aid]:raise ValueError('Renderer budget on primary page only')
        # Chromium renderer task time, not host CPU utilization.
        cdp=getattr(monitor,'performance_session',None)
        if cdp is None:raise ValueError('Chromium performance session unavailable')
        metrics={m['name']:m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
        v=(metrics['TaskDuration']-monitor.task_start)*1000
        if not math.isfinite(v) or v<0:raise ValueError('Renderer task timing unavailable')
        if v>s['max_task_ms']:raise AssertionError('Renderer task budget exceeded')
        return {'task_duration_ms':round(v,2),'budget_ms':s['max_task_ms'],'method':'Chromium CDP TaskDuration delta; not CPU utilization'}
    if a=='assert_console':
        if monitor.errors>s.get('max_errors',0):raise AssertionError('Console/page error budget exceeded')
        return {'errors':monitor.errors,'budget':s.get('max_errors',0)}
    if a=='assert_permission':
        value=page.evaluate('async n => (await navigator.permissions.query({name:n})).state',s['permission'])
        if value!=s['expected']:raise AssertionError('Permission state mismatch')
        return {'permission':s['permission'],'state':value}
    if a=='assert_reflow':
        old=page.viewport_size
        try:
            page.set_viewport_size({'width':s['width'],'height':s.get('height',900)})
            v=page.evaluate('async () => {await Promise.race([new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))),new Promise(r=>setTimeout(r,1000))]);return {width:document.documentElement.clientWidth,overflow:Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth)}}')
            if abs(v['width']-s['width'])>1:raise AssertionError('CSS layout viewport differs from approved reflow width')
            v=v['overflow']
            if v>1:raise AssertionError('Reflow overflow')
            return {'width':s['width'],'overflow_px':v,'method':'viewport reflow, not browser zoom'}
        finally:
            if old:page.set_viewport_size(old)
    if a=='close_popup':
        if page is primary[aid]:raise ValueError('No selected popup')
        page.close();pages[aid]=primary[aid];return
    loc=element_scope(page,s.get('frame_path',[])).locator(s['selector'])
    if a=='press_key':loc.press(s['key']);return
    if a=='tap':loc.tap();return
    if a=='swipe':
        loc.scroll_into_view_if_needed();r=loc.bounding_box();v=page.viewport_size
        if not r or not v:raise ValueError('Swipe target unavailable')
        x=r['x']+r['width']/2;y=r['y']+r['height']/2;d=s.get('distance',100);dx,dy={'left':(-d,0),'right':(d,0),'up':(0,-d),'down':(0,d)}[s['direction']]
        if not (0<x<v['width'] and 0<y<v['height'] and 0<x+dx<v['width'] and 0<y+dy<v['height']):raise ValueError('Swipe exceeds viewport')
        if not page.evaluate('navigator.maxTouchPoints>0'):raise ValueError('Touch-enabled context required')
        cdp=ctx.new_cdp_session(page)
        try:
            cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
            for i in range(1,6):cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx*i/5,'y':y+dy*i/5}]})
            cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        finally:cdp.detach()
        return
    if a=='assert_text_fit':
        if loc.count()!=1 or not loc.is_visible():raise AssertionError('Expected unique visible text component')
        m=loc.evaluate('e => ({x:Math.max(0,e.scrollWidth-e.clientWidth),y:Math.max(0,e.scrollHeight-e.clientHeight)})')
        if m['x']>1 or m['y']>1:raise AssertionError('Text component overflow')
        return {'horizontal_overflow_px':m['x'],'vertical_overflow_px':m['y'],'method':'element scroll geometry; not semantic translation review'}
    if a=='assert_contained':
        loc.scroll_into_view_if_needed();r=loc.bounding_box()
        container=element_scope(page,s.get('frame_path',[])).locator(s['container']).bounding_box() if s.get('container') else {'x':0,'y':0,**page.viewport_size}
        if not r or not container:raise AssertionError('Missing visible geometry')
        if r['x']<container['x']-1 or r['y']<container['y']-1 or r['x']+r['width']>container['x']+container['width']+1 or r['y']+r['height']>container['y']+container['height']+1:raise AssertionError('Component outside approved bounds')
        return {'contained':True}
    if a=='upload_fixture':
        loc.set_input_files({'name':s['filename'],'mimeType':'text/plain','buffer':s['text'].encode()});return
    if a=='assert_download':
        with page.expect_download(timeout=8000) as event:loc.click()
        d=event.value
        try:
            f=d.path()
            if f.stat().st_size>s.get('max_bytes',1000000):raise ValueError('Download exceeds approved limit')
            if hashlib.sha256(f.read_bytes()).hexdigest()!=s['sha256']:raise AssertionError('Download digest mismatch')
            return {'bytes':f.stat().st_size,'digest_matched':True}
        finally:d.delete()
    if a=='open_popup':
        if page is not primary[aid]:raise ValueError('Nested popup unsupported')
        with page.expect_popup(timeout=8000) as event:loc.click()
        popup=event.value
        try:
            popup.wait_for_load_state('domcontentloaded',timeout=8000)
            if origin(popup.url)!=origin(app['url']):raise ValueError('Popup outside approved account origin')
            popup.set_default_timeout(5000);popup.set_default_navigation_timeout(8000);popup.on('console',monitor.console);popup.on('pageerror',monitor.error);pages[aid]=popup
        except Exception:popup.close();raise
        return
    raise ValueError('Unknown quality action')
