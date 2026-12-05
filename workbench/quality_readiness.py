"""Local capability inventory. Optional actual browser launches; no installation or target traffic."""
import hashlib,os,shutil,stat
from pathlib import Path

def inspect(launch=False):
    out=[]
    def add(name,status,detail):out.append({'capability':name,'status':status,'detail':detail})
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            for name in ('chromium','firefox','webkit'):
                engine=getattr(pw,name);override=os.getenv('TESTHERO_CHROMIUM') if name=='chromium' else None
                available=Path(override or engine.executable_path).is_file()
                if not available:add(name,'BLOCKED','Browser executable unavailable');continue
                if not launch:add(name,'AVAILABLE','Executable present; launch not verified');continue
                try:
                    b=engine.launch(headless=True,timeout=12000,**({'executable_path':override} if override else {}))
                    try:
                        p=b.new_page();p.set_content('<h1>TestHero local fixture</h1>');ok=p.locator('h1').inner_text()=='TestHero local fixture'
                        add(name,'PASS' if ok else 'FAIL','Actual in-memory browser smoke check; no live target verification')
                    finally:b.close()
                except Exception:add(name,'BLOCKED','Browser launch or in-memory check failed')
    except Exception:add('Playwright','BLOCKED','Local Playwright unavailable')
    add('Lighthouse','AVAILABLE' if shutil.which('lighthouse') else 'BLOCKED','Local CLI detected; actual measurement required' if shutil.which('lighthouse') else 'Local CLI unavailable')
    value=os.getenv('TESTHERO_AXE_JS','');f=Path(value) if value else None
    if f and f.is_file() and not f.is_symlink() and f.stat().st_size<=10_000_000:
        add('axe-core','AVAILABLE','Local script SHA-256: '+hashlib.sha256(f.read_bytes()).hexdigest()+'; verify approved pin and run actual scan')
    else:add('axe-core','BLOCKED','Approved local script unavailable')
    for name in ('Live authenticated targets','Browser HTTP/network/HAR','Actual browser zoom','Physical device / assistive technology','Continuous-session soak/load'):
        add(name,'NOT RUN','Requires separate authorized execution/evidence; no implied acceptance')
    return {'checks':out,'note':'Inventory is not release readiness. No automatic installs, credentials, external services or target traffic.'}
