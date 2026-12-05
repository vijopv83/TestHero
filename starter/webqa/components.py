"""Bounded component targeting. Only unique explicit selectors and same-origin frames."""
import re
from urllib.parse import urlsplit
EXACT=re.compile(r'#[A-Za-z][A-Za-z0-9_-]{0,63}|\[(?:data-testid|name|aria-label)="[A-Za-z][A-Za-z0-9 _-]{0,63}"\]')

def validate_frame_path(path):
    if not isinstance(path,list) or len(path)>4 or any(not isinstance(s,str) or not EXACT.fullmatch(s) for s in path):
        raise ValueError('Frame path requires up to four explicit unique selectors')
    return path

def target_key(account, control):
    return account, tuple(validate_frame_path(control.get('frame_path',[]))), control.get('selector')

def same_scope(url,base):
    if url=='about:srcdoc': return True
    u,b=urlsplit(url),urlsplit(base)
    return u.scheme in ('http','https') and (u.scheme,u.netloc.lower())==(b.scheme,b.netloc.lower()) and not u.username and not u.password

def get_frame(parent, selector, base):
    loc=parent.locator(selector)
    if loc.count()!=1 or not loc.is_visible(): raise ValueError('Frame selector must identify one visible element')
    handle=loc.element_handle(timeout=5000)
    if not handle or not handle.evaluate('e => e.tagName === "IFRAME" && (!e.hasAttribute("sandbox") || e.sandbox.contains("allow-same-origin"))'):
        raise ValueError('Unsupported or sandbox-isolated frame')
    frame=handle.content_frame()
    if not frame or not same_scope(frame.url,base): raise ValueError('Frame outside account origin or not ready')
    return frame

def element_scope(page,path):
    parent=page
    for selector in validate_frame_path(path): parent=get_frame(parent,selector,page.url)
    return parent

def collect_components(page,script,base,max_frames=12):
    """Collect visible same-origin frame controls; never follow their links as top-level routes."""
    root=page.evaluate(script); controls=list(root['controls']); gaps=[]; count=0
    def visit(parent,raw,path):
        nonlocal count
        for selector in raw.get('frames',[]):
            if not selector or count>=max_frames or len(path)>=4:
                gaps.append('Frame not inventoried: missing unique selector or discovery bound'); continue
            count+=1
            try:
                child=get_frame(parent,selector,base); sub=child.evaluate(script); fp=path+[selector]
                controls.extend({**c,'href':None,'frame_path':fp} for c in sub['controls'])
                visit(child,sub,fp)
            except Exception as exc: gaps.append('Frame not inventoried: '+type(exc).__name__)
    visit(page,root,[])
    return {**root,'controls':controls,'component_gaps':gaps}
