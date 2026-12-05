"""Operator-only, headed session capture. No automated MFA or credential handling."""
import argparse, json, os, sys
from pathlib import Path
import core as m
from auth_session import auth_mode, save_session, verify_session
from webqa import origin
from playwright.sync_api import sync_playwright, expect

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project');p.add_argument('account');p.add_argument('--out',required=True);p.add_argument('--hours',type=float,default=4);p.add_argument('--confirm',action='store_true');a=p.parse_args()
    if not a.confirm: p.error('Operator must explicitly authorize login')
    state=m.get(a.project)
    if state.get('environment_issues'):p.error('Current environment profile approval and synchronization required')
    config=state['project'];m.safe_project(config)
    ac=next(x for x in config['accounts'] if x['id']==a.account);app=next(x for x in config['applications'] if x['id']==ac['application'])
    if auth_mode(ac)!='session': p.error('Configure session authentication first')
    if Path(a.out).expanduser().exists(): p.error('Choose a new private file; existing state never overwritten')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=False,**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
        try:
            ctx=browser.new_context(accept_downloads=False);page=ctx.new_page();page.goto(app['url'])
            input('Complete authorized SSO/MFA manually in the browser, then return here and press Enter. Do not enter secrets into the terminal. ')
            verify_session(page,ac,app,origin,expect)
            save_session(a.out,ac,app,origin,ctx.storage_state(),a.hours)
        finally: browser.close()
    print('Private session captured. Set the configured environment variable locally to the session file path.')
if __name__=='__main__':
    try:main()
    except Exception as exc: print('Capture blocked: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
