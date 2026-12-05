"""Synthetic real DOM benchmark. No live HTTP, IdP, or actual Codex inference."""
import json,os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core as m
from discovery import observe_guided,DOM_SCRIPT,auto_tabs
from execution import initial_variables,run_element_step
from webqa import run_case

# independent synthetic expected outcomes, not extracted from the application
scenarios=[
 ('gold limit',{'kind':'gold_ltv_limit','inputs':{'gross':'25','deduction':'5','purity_percent':'90','pure_gold_rate':'10000','ltv_percent':'75'},'policy_source':'Synthetic gold policy'},'135000.00','150000.00'),
 ('interest',{'kind':'simple_interest_actual_365','inputs':{'principal':'100000','annual_percent':'12','days':'30'},'policy_source':'Synthetic ACT/365 policy'},'986.30','1000.00'),
 ('NAV',{'kind':'nav_per_unit','inputs':{'assets':'1100','liabilities':'100','units':'8'},'policy_source':'Synthetic NAV policy'},'125.00','137.50'),
 ('reconciliation',{'kind':'reconciliation_difference','inputs':{'ledger':'100','external':'101.50'},'policy_source':'Synthetic reconciliation policy'},'-1.50','0.00')]
with sync_playwright() as pw:
    browser=pw.chromium.launch(**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
    try:
        page=browser.new_page(); results=[]
        for title,spec,good,bad in scenarios:
            case={'id':title,'revision':1,'automation':'automated','oracle_variables':{'amount':spec},'steps':[{'account':'qa','action':'assert_decimal','selector':'#amount','expected':'${amount}'}]}
            for actual,expected in [(good,'PASS'),(good,'PASS'),(bad,'FAIL')]:
                page.set_content(f'<output id="amount">{actual}</output>')
                r=run_case(case,lambda s,v:run_element_step(page,s,v,expect),initial_variables(case));assert r['status']==expected,(title,r);results.append({'scenario':title,'expected':expected,'actual':r['status']})
        # actual browser interactions on same in-memory DOM, synthetic route metadata only
        page.set_content('''<button role="tab" id="one" onclick="document.getElementById('two').hidden=false">One</button><button role="tab" id="two" hidden onclick="document.getElementById('three').hidden=false">Two</button><button role="tab" id="three" hidden onclick="document.getElementById('out').hidden=false">Three</button><h2 id="out" hidden>Deep view</h2>''')
        class RouteMetadata:
            url='https://qa.example.test/'
            def __getattr__(self,k):return getattr(page,k)
        proxy=RouteMetadata(); app={'id':'qa','url':proxy.url};account={'id':'qa'}
        assert auto_tabs(page.evaluate(DOM_SCRIPT))==['#one']
        screen=observe_guided(proxy,app,account,['#one','#two','#three'],True)
        assert screen['state_path']==['#one','#two','#three'] and any(c['selector']=='#out' for c in screen['controls'])
        print(json.dumps({'scope':'in-memory real Chromium DOM; synthetic route metadata; no HTTP','executions':len(results),'known_good_passes':sum(x['expected']=='PASS' for x in results),'seeded_defects_detected':sum(x['actual']=='FAIL' for x in results),'nested_discovery_depth':3,'results':results},indent=2))
    finally:browser.close()
