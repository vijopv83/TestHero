"""Local image math and approved screenshot assertion for the shared runner."""
import hashlib, math, os, re
from io import BytesIO
from pathlib import Path
from ui_probes import AuditFailure, AuditUnknown

def sha(b):return hashlib.sha256(b).hexdigest()
def normalize(raw):
    from PIL import Image
    if len(raw)>30_000_000:raise ValueError('PNG exceeds 30 MB')
    with Image.open(BytesIO(raw)) as img:
        if img.format!='PNG' or img.width*img.height>20_000_000:raise ValueError('Only bounded PNG images accepted')
        rgba=img.convert('RGBA');out=Image.new('RGBA',rgba.size,'white');out.alpha_composite(rgba);rgb=out.convert('RGB');buf=BytesIO();rgb.save(buf,format='PNG');return buf.getvalue(),rgb

def diff_images(base,img):
    from PIL import Image,ImageChops
    width,height=max(base.width,img.width),max(base.height,img.height)
    if width*height>20_000_000:raise ValueError('Combined diff dimensions exceed limit')
    a=Image.new('RGB',(width,height),(255,0,255));a.paste(base,(0,0));b=Image.new('RGB',(width,height),(0,255,255));b.paste(img,(0,0));diff=ImageChops.difference(a,b);mask=diff.point(lambda v:255 if v else 0);r,g,bl=mask.split();merged=ImageChops.lighter(ImageChops.lighter(r,g),bl);fraction=merged.histogram()[255]/(width*height);buf=BytesIO();diff.save(buf,format='PNG');return fraction,buf.getvalue()

def validate_masks(masks, size=None):
    if not isinstance(masks,list) or len(masks)>10:raise ValueError('At most ten explicit mask rectangles')
    for b in masks:
        if not isinstance(b,list) or len(b)!=4 or any(type(v) is not int for v in b) or not 0<=b[0]<b[2]<=2560 or not 0<=b[1]<b[3]<=2560:raise ValueError('Invalid mask rectangle')
    if size and (any(b[2]>size[0] or b[3]>size[1] for b in masks) or sum((b[2]-b[0])*(b[3]-b[1]) for b in masks)>.05*size[0]*size[1]):raise ValueError('Mask outside image or exceeds 5 percent of image area')

def comparison_metrics(base,img,masks=None):
    from PIL import Image,ImageDraw
    masks=masks or [];validate_masks(masks,base.size)
    raw,diff=diff_images(base,img)
    # Advisory luminance difference, not a semantic or accessibility decision.
    a=base.convert('L').resize((32,32));b=img.convert('L').resize((32,32));perceptual=round(sum(abs(x-y) for x,y in zip(a.getdata(),b.getdata()))/(32*32*255),6)
    fraction=raw
    if masks and base.size==img.size:
        aa,bb=base.copy(),img.copy()
        for im in (aa,bb):
            draw=ImageDraw.Draw(im)
            for x,y,r,t in masks:draw.rectangle((x,y,r-1,t-1),fill='black')
        fraction,_=diff_images(aa,bb)
    return {'changed_fraction':fraction,'raw_changed_fraction':raw,'luminance_difference_advisory':perceptual,'mask_count':len(masks)},diff

def validate_visual(s):
    if not re.fullmatch(r'[a-f0-9]{32}',s.get('baseline_id','')) or not re.fullmatch(r'[a-f0-9]{64}',s.get('baseline_sha256','')):raise ValueError('Valid baseline ID and SHA256 required')
    tolerance=s.get('tolerance',0)
    if type(tolerance) not in (int,float) or not math.isfinite(tolerance) or not 0<=tolerance<=1:raise ValueError('Pixel tolerance must be between 0 and 1')
    if s.get('capture_kind') not in ('viewport','full-page','component'):raise ValueError('Invalid screenshot scope')
    if s.get('masks'):
        if s['capture_kind']!='viewport' or not isinstance(s.get('mask_justification'),str) or not s['mask_justification'].strip() or s.get('mask_noncritical_confirm') is not True:raise ValueError('Viewport-only reviewed dynamic mask required')
        validate_masks(s['masks'])
    if s['capture_kind']=='component' and (not isinstance(s.get('selector'),str) or not s['selector'].strip() or s['selector'].strip() in ('body','html','*',':root')):raise ValueError('Component comparison requires specific selector')
    if s['capture_kind']!='component' and s.get('frame_path'):raise ValueError('Frame path only for component screenshots')

def compare_page(page,s,evidence=None):
    validate_visual(s)
    path=os.environ.get('TESTHERO_VISUAL_DIR')
    if not path:raise AuditUnknown({'probe':'visual','reason':'Private approved baseline directory missing'})
    basefile=Path(path)/(s['baseline_id']+'.png')
    if not basefile.is_file() or basefile.is_symlink():raise AuditUnknown({'probe':'visual','reason':'Approved baseline unavailable'})
    raw=basefile.read_bytes()
    if sha(raw)!=s['baseline_sha256']:raise AuditUnknown({'probe':'visual','reason':'Approved baseline integrity failure'})
    _,base=normalize(raw)
    # Strictly bound font readiness. Capture no trace or screenshot file without separately opted-in evidence.
    ready=page.evaluate("() => Promise.race([document.fonts.ready.then(()=>true),new Promise(r=>setTimeout(()=>r(false),2000))])")
    if not ready:raise AuditUnknown({'probe':'visual','reason':'Fonts not ready'})
    opts={'animations':'disabled','caret':'hide','scale':'css','timeout':5000}
    if s['capture_kind']=='component':
        from components import element_scope
        loc=element_scope(page,s.get('frame_path',[])).locator(s['selector'])
        if loc.count()!=1:raise AuditUnknown({'probe':'visual','reason':'Component not unique'})
        actual=loc.screenshot(**opts)
    else:actual=page.screenshot(full_page=s['capture_kind']=='full-page',**opts)
    actual,img=normalize(actual);comparison,diff=comparison_metrics(base,img,s.get('masks',[]));fraction=comparison['changed_fraction']
    metrics={'probe':'visual','baseline_id':s['baseline_id'],'changed_fraction':fraction,'tolerance':s.get('tolerance',0),'dimension_change':base.size!=img.size,'actual_sha256':sha(actual),**comparison}
    if evidence:evidence(actual,diff)
    if base.size!=img.size or fraction>s.get('tolerance',0):raise AuditFailure(metrics)
    return metrics
