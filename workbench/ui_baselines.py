"""Private immutable PNG candidates, approvals and pixel-diff evidence. No network or AI."""
import hashlib,json,os,re,uuid
from pathlib import Path
from io import BytesIO
import core
from ui_probes import profile

def sha(b):return hashlib.sha256(b).hexdigest()
from ui_visual import normalize,diff_images

def read_png(path):
    path=Path(path)
    if path.stat().st_size>30_000_000:raise ValueError('PNG exceeds 30 MB')
    return normalize(path.read_bytes())

def folder(pid):
    if not re.fullmatch('[a-f0-9]{32}',pid):raise ValueError('Invalid project ID')
    path=core.DB.parent/'ui-baselines'/pid;path.mkdir(parents=True,exist_ok=True,mode=0o700);return path

def put(path,b):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b)

def candidate(pid,path,meta,confirm=False):
    if not confirm:raise ValueError('Confirm synthetic or sanitized screenshot; no automatic redaction')
    fields={'application','environment','build','screen_id','role','profile','density','language','data_profile','state','capture_kind'}
    if not fields<=set(meta) or set(meta)-fields-{'masks','mask_justification','mask_noncritical_confirm'} or any(not isinstance(meta[k],str) or not meta[k].strip() for k in fields-{'profile'}):raise ValueError('Complete baseline identity required')
    if not profile({'ui_profile':meta['profile']}):raise ValueError('Explicit profile required')
    if meta['capture_kind'] not in ('viewport','full-page','component'):raise ValueError('Invalid capture kind')
    b,img=read_png(path);bid=uuid.uuid4().hex
    if meta.get('masks'):
        from ui_visual import validate_masks
        if meta['capture_kind']!='viewport' or meta.get('mask_noncritical_confirm') is not True or not isinstance(meta.get('mask_justification'),str) or not meta['mask_justification'].strip():raise ValueError('Confirm no critical information or controls are masked')
        validate_masks(meta['masks'],img.size)
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid)
        from environments import check as check_environment
        check_environment(c,s)
        if meta['application'] not in {x['id'] for x in s['project']['applications']} or meta['environment']!=s['project']['environment']:raise ValueError('Baseline application/environment mismatch')
        put(folder(pid)/(bid+'.png'),b);rec={'id':bid,'metadata':meta,'sha256':sha(b),'size':list(img.size),'status':'candidate','time':core.now(),**({'environment_profile_digest':s['managed_environment']['profile_digest']} if s.get('managed_environment') else {})}
        s.setdefault('ui_baselines',{})[bid]=rec;core.save(c,pid,s,'UI baseline candidate imported');return rec

def approve(pid,bid,reviewer,reason,confirm=False):
    if not confirm or not reviewer.strip() or not reason.strip():raise ValueError('Human baseline review and justification required')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);rec=s.get('ui_baselines',{}).get(bid)
        from environments import check as check_environment
        check_environment(c,s)
        if s.get('managed_environment') and rec and rec.get('environment_profile_digest')!=s['managed_environment']['profile_digest']:raise ValueError('Baseline profile revision changed')
        if not rec or rec['status']!='candidate':raise ValueError('Candidate required')
        if sha((folder(pid)/(bid+'.png')).read_bytes())!=rec['sha256']:raise ValueError('Baseline changed')
        rec.update(status='approved',reviewer=reviewer,reason=reason,approved=core.now());core.save(c,pid,s,'UI baseline approved');return rec

def compare(pid,bid,path,metadata,tolerance=0.0,confirm=False):
    from PIL import ImageChops,Image
    if not confirm:raise ValueError('Confirm actual screenshot is synthetic or sanitized')
    if type(tolerance) not in (float,int) or not 0<=tolerance<=1:raise ValueError('Tolerance is a changed pixel fraction between 0 and 1')
    s=core.get(pid);rec=s.get('ui_baselines',{}).get(bid)
    if s.get('environment_issues') or (s.get('managed_environment') and rec and rec.get('environment_profile_digest')!=s['managed_environment']['profile_digest']):raise ValueError('Current environment profile approval and baseline revision required')
    if not rec or rec['status']!='approved':raise ValueError('Approved baseline required')
    if set(metadata)!=set(rec['metadata']) or any(metadata[k]!=rec['metadata'][k] for k in metadata if k!='build') or not str(metadata['build']).strip():raise ValueError('Actual profile differs from baseline')
    root=folder(pid);bp=root/(bid+'.png');raw=bp.read_bytes()
    if sha(raw)!=rec['sha256']:raise ValueError('Baseline integrity failure')
    actual,img=read_png(path);_,base=read_png(bp);rid=uuid.uuid4().hex;put(root/(rid+'-actual.png'),actual)
    from ui_visual import comparison_metrics
    comparison,diff=comparison_metrics(base,img,rec['metadata'].get('masks',[]));fraction=comparison['changed_fraction'];put(root/(rid+'-diff.png'),diff)
    result={'id':rid,'baseline':bid,'actual_build':metadata['build'],'status':'PASS' if base.size==img.size and fraction<=tolerance else 'FAIL','changed_fraction':fraction,'tolerance':tolerance,'dimension_change':base.size!=img.size,'actual_sha256':sha(actual),'actual':rid+'-actual.png','diff':rid+'-diff.png','baseline_png':bid+'.png','time':core.now(),'scope':'pixel comparison with reviewed masks if configured; no automatic release approval',**comparison}
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);s.setdefault('ui_visual_results',[]).append(result);core.save(c,pid,s,'UI baseline compared')
    return result


def draft(pid,bid,tolerance,selector='',confirm=False):
    """Add a visual assertion to the canonical audit plan, never auto-approve."""
    import ui_audit as a
    from auth_session import auth_mode
    from ui_visual import validate_visual
    if not confirm:raise ValueError('Review synthetic capture authorization before generating a visual case')
    with core.db() as c:
        c.execute('BEGIN IMMEDIATE');s=core.load(c,pid);cfg=a.conf(s);plan=cfg.get('plan');rec=s.get('ui_baselines',{}).get(bid)
        if not plan or 'QA-05-02' not in cfg['checks'] or not rec or rec['status']!='approved':raise ValueError('Approved baseline and visual audit plan required')
        row=c.execute('SELECT data FROM discoveries WHERE project=? AND id=?',(pid,plan['discovery'])).fetchone();report=json.loads(row['data']) if row else {};meta=rec['metadata'];screen=next((x for x in report.get('screens',[]) if x['id']==meta['screen_id']),None)
        if not screen or screen.get('state_path') or meta['profile'] not in cfg['profiles'] or meta['density']!='default' or meta['state'] not in ('base','listing') or meta['profile'].get('language','default')!='default' or meta['profile'].get('density','default')!='default':raise ValueError('Only observed base routes and explicit matching profiles are supported for automatic visual cases')
        ac=next((x for x in s['project']['accounts'] if x['id']==screen['account']),None)
        if not ac or ac['role']!=meta['role'] or ac['application']!=meta['application']:raise ValueError('Baseline role or application mismatch')
        st={'account':ac['id'],'action':'assert_ui_visual','baseline_id':bid,'baseline_sha256':rec['sha256'],'capture_kind':meta['capture_kind'],'tolerance':tolerance}
        for k in ('masks','mask_justification','mask_noncritical_confirm'):
            if k in meta:st[k]=meta[k]
        if selector:
            if meta['capture_kind']!='component' or not any(x.get('selector')==selector and not x.get('frame_path') for x in screen.get('controls',[])):raise ValueError('Use a discovered top-level component selector')
            st['selector']=selector
        validate_visual(st)
        metadata={'check_id':'QA-05-02','screen_id':screen['id'],'account':ac['id'],'application':ac['application'],'role':ac['role'],'profile':meta['profile'],'state_path':[],'method':'visual','required':True,'baseline_id':bid,'data_profile':meta['data_profile']}
        # Stable identity by scope, capture selector and data profile, not baseline revision. New baseline requires explicit case edit and reapproval.
        identity={k:v for k,v in metadata.items() if k!='baseline_id'};identity.update(capture_kind=st['capture_kind'],selector=selector)
        tid='TC-UI-'+a.hashobj(identity)[:24];old=next((x for x in s['catalog']['cases'] if x['id']==tid),None)
        if old:raise ValueError('Existing visual case; use canonical cases edit and reapprove, do not replace automatically')
        req=next(x for x in s['project']['requirements'] if x['id']=='AUDIT-QA-05-02');steps=([{'account':ac['id'],'action':'login'}] if auth_mode(ac)!='anonymous' else [])+[{'account':ac['id'],'action':'goto','path':screen['url']},{'account':ac['id'],'action':'assert_url','path':screen['url']},st]
        case={'id':tid,'revision':1,'status':'active','title':'Compare approved visual baseline','expected':'Dimensions match; changed pixel fraction within explicitly approved tolerance','oracle_source':'Approved immutable PNG '+bid,'requirements':{req['id']:req['revision']},'automation':'automated','priority':'High','steps':steps,'screen_ids':[screen['id']],'audit':metadata,'ui_profile':meta['profile'],'visual_synthetic_confirm':True}
        core.safe_case(case);s['catalog']['cases'].append(case);plan['ids'].append(tid);cfg['gates']={};core.save(c,pid,s,'UI visual draft generated');return case
