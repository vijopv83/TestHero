"""Fail-closed trace sharing: counts only, never raw events, URLs, images or values."""
import json, os, zipfile
from pathlib import Path
from collections import Counter
ALLOWED={'before','after','action','event','console','frame-snapshot','resource-snapshot','screencast-frame','context-options','error','log'}
def trace_summary(src,out,confirm=False):
    if not confirm:raise ValueError('Confirm aggregate-only trace export')
    counts=Counter();unknown=0;total=0
    with zipfile.ZipFile(src) as z:
        members=[x for x in z.infolist() if x.filename.endswith(('.trace','.network')) and not x.is_dir()]
        if not members or len(members)>100 or sum(x.file_size for x in members)>50_000_000:raise ValueError('Unsupported or oversized trace')
        for info in members:
            with z.open(info) as f:
                for line in f:
                    total+=1
                    if total>500000 or len(line)>2_000_000:raise ValueError('Trace event budget exceeded')
                    event=json.loads(line);kind=event.get('type') if isinstance(event,dict) else None
                    if isinstance(kind,str) and kind in ALLOWED:counts[kind]+=1
                    else:unknown+=1
    result={'format':'testhero-trace-aggregate-v1','event_counts':dict(sorted(counts.items())),'unrecognized_events':unknown,'total_events':total,'raw_payload_exported':False,'note':'Counts only; not a replayable or fully redacted trace.'}
    fd=os.open(Path(out),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
    return result

def safe_png(src,out,regions,confirm=False):
    """Default deny pixels: only explicit public regions survive; metadata stripped."""
    from ui_baselines import read_png,put
    from PIL import Image
    from io import BytesIO
    if not confirm or not isinstance(regions,list) or len(regions)>10:raise ValueError('Confirm at most ten reviewed public rectangles')
    _,im=read_png(src);im=im.convert('RGB');clean=Image.new('RGB',im.size,'black')
    for r in regions:
        if not isinstance(r,list) or len(r)!=4 or any(type(v) is not int for v in r) or not 0<=r[0]<r[2]<=im.width or not 0<=r[1]<r[3]<=im.height:raise ValueError('Invalid public rectangle')
        clean.paste(im.crop(tuple(r)),(r[0],r[1]))
    buf=BytesIO();clean.save(buf,format='PNG');put(Path(out),buf.getvalue())
    return {'regions':len(regions),'review_required':True,'raw_metadata_exported':False,'note':'All other pixels removed. Inspect approved regions before sharing; not visual regression evidence.'}
