"""Real Chromium in-memory component and business-oracle checks; not HTTP acceptance."""
import os,sys,json,html
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core as m
from components import collect_components
from discovery import DOM_SCRIPT,observe
from execution import run_element_step,initial_variables
from webqa import run_case
from test_v10 import ORACLES
with sync_playwright() as pw:
    browser=pw.chromium.launch(**({'executable_path':os.environ['TESTHERO_CHROMIUM']} if os.getenv('TESTHERO_CHROMIUM') else {}))
    try:
        page=browser.new_page()
        inner='<output id="amount">42</output><div id="host"></div><script>document.querySelector("#host").attachShadow({mode:"open"}).innerHTML=`<button id="shadow">Verify</button>`</script>'
        outer='<iframe id="inner" srcdoc="'+html.escape(inner,quote=True)+'"></iframe>'
        page.set_content('<output id="amount">99</output><iframe id="outer" srcdoc="'+html.escape(outer,quote=True)+'"></iframe><iframe id="opaque" sandbox srcdoc="<h1>Restricted</h1>"></iframe><div id="root"></div><script>document.querySelector("#root").attachShadow({mode:"open"}).innerHTML=`<output id="top-shadow">7</output>`</script>')
        page.frame_locator('#outer').frame_locator('#inner').locator('#amount').wait_for()
        raw=collect_components(page,DOM_SCRIPT,'https://qa.example.test/'); screen,_=observe(raw,'https://qa.example.test/','app','a',True)
        assert any(c['selector']=='#top-shadow' for c in screen['controls'])
        assert any(c['selector']=='#amount' and c.get('frame_path')==['#outer','#inner'] for c in screen['controls'])
        assert any(c['selector']=='#shadow' and c.get('frame_path')==['#outer','#inner'] for c in screen['controls'])
        assert screen.get('component_gaps'),screen
        for s in [{'action':'assert_decimal','selector':'#amount','expected':'42','frame_path':['#outer','#inner']},{'action':'assert_visible','selector':'#shadow','frame_path':['#outer','#inner']},{'action':'assert_decimal','selector':'#top-shadow','expected':'7'},{'action':'assert_decimal','selector':'#amount','expected':'99'}]:run_element_step(page,s,{},expect)
        try:run_element_step(page,{'action':'assert_visible','selector':'h1','frame_path':['#opaque']},{},expect)
        except ValueError:pass
        else:raise AssertionError('Opaque sandbox not blocked')
        outcomes=[]
        for name,inputs,good,bad in ORACLES:
            case={'id':name,'revision':1,'automation':'automated','oracle_variables':{'value':{'kind':name,'inputs':inputs,'policy_source':'Synthetic test policy'}},'steps':[{'account':'a','action':'assert_decimal','selector':'#amount','expected':'${value}'}]}
            for actual,expected in [(good,'PASS'),(good,'PASS'),(bad,'FAIL')]:
                page.set_content('<output id="amount">'+actual+'</output>');r=run_case(case,lambda s,v:run_element_step(page,s,v,expect),initial_variables(case));assert r['status']==expected,(name,r);outcomes.append(r['status'])
        print(json.dumps({'component_checks':'PASS','known_good_reruns':outcomes.count('PASS'),'seeded_defects_detected':outcomes.count('FAIL'),'scope':'in-memory DOM only'},indent=2))
    finally:browser.close()
