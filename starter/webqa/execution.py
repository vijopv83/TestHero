"""Deterministic case execution primitives. No AI, eval, or secret logging."""
import re, uuid
from decimal import Decimal, localcontext
from components import element_scope, validate_frame_path

VAR=re.compile(r'\$\{([A-Za-z][A-Za-z0-9_]{0,63})\}')
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')
ASSERTIONS={'assert_text','assert_visible','assert_url','assert_value','assert_count','assert_hidden','assert_enabled','assert_disabled','assert_decimal','assert_ui_audit','assert_ui_visual'}
ACTIONS=ASSERTIONS|{'goto','login','click','fill','select','check','uncheck','capture_text','capture_value'}
# Imported lazily by validation/runner to avoid circular imports.
from quality_actions import ACTIONS as QUALITY_ACTIONS, ASSERTIONS as QUALITY_ASSERTIONS
ACTIONS.update(QUALITY_ACTIONS); ASSERTIONS.update(QUALITY_ASSERTIONS)

def resolve(value, variables):
    if not isinstance(value,str): return value
    def replace(m):
        if m[1] not in variables: raise ValueError('Unresolved variable: '+m[1])
        return variables[m[1]]
    result=VAR.sub(replace,value)
    if '${' in result: raise ValueError('Invalid or nested variable reference')
    return result

def initial_variables(case,run_id=None):
    v={'RUN_ID':run_id or uuid.uuid4().hex}
    for key,value in case.get('variables',{}).items():
        v[key]=resolve(value,v) if isinstance(value,str) else str(value)
    from oracles import compute
    definitions=case.get('oracle_variables',{})
    if not isinstance(definitions,dict) or len(definitions)>30: raise ValueError('Invalid oracle variables')
    base=v.copy()
    for key,spec in definitions.items():
        if not NAME.fullmatch(key) or key in v or not isinstance(spec,dict) or not isinstance(spec.get('inputs'),dict) or not isinstance(spec.get('policy_source'),str) or not spec['policy_source'].strip(): raise ValueError('Oracle requires unique variable and independent policy source')
        if any(not isinstance(val,str) for val in spec['inputs'].values()): raise ValueError('Oracle inputs must be decimal strings or fixture variables')
        v[key]=compute(spec['kind'],{k:resolve(val,base) for k,val in spec['inputs'].items()},parse_decimal)
    return v

def validate_variables(case):
    variables=case.get('variables',{})
    if not isinstance(variables,dict): raise ValueError('variables must be an object')
    known={'RUN_ID'}
    for key,value in variables.items():
        if not NAME.fullmatch(key) or key in known or not isinstance(value,str): raise ValueError('Invalid variable definition')
        # Definitions are independent of JSON key order: only RUN_ID is supported here.
        resolve(value,{'RUN_ID':'example'}); known.add(key)
    computed=initial_variables(case,'test-run'); known.update(computed)
    setup=case.get('setup_steps',[]); cleanup=case.get('cleanup_steps',[])
    if not isinstance(setup,list) or not isinstance(cleanup,list): raise ValueError('setup_steps and cleanup_steps must be arrays')
    if setup and not cleanup and not str(case.get('fixture_isolation_reason','')).strip(): raise ValueError('Setup requires cleanup or documented isolation')
    initial=known.copy()
    for phase,steps in [('setup',setup),('test',case['steps']),('cleanup',cleanup)]:
        for s in steps:
            if s.get('action')=='assert_ui_audit':
                from ui_probes import validate_probe
                validate_probe(s)
            if s.get('action')=='assert_ui_visual':
                from ui_visual import validate_visual
                validate_visual(s)
            path=validate_frame_path(s.get('frame_path',[]))
            if path and s.get('action') in ('goto','login','assert_url'): raise ValueError('Frame path is only for element actions')
            if s.get('action') not in ACTIONS: raise ValueError('Unsupported action')
            for field in ('value','expected','path'):
                if isinstance(s.get(field),str): resolve(s[field],{k:'example' for k in known})
            if s['action'] in ('capture_text','capture_value'):
                key=s.get('variable','')
                if phase=='cleanup' or not isinstance(key,str) or not NAME.fullmatch(key) or key in known: raise ValueError('Capture variable must be unique and outside cleanup')
                known.add(key)
            if s['action']=='assert_decimal':
                if not isinstance(s.get('expected'),str) or not isinstance(s.get('tolerance','0'),str): raise ValueError('Decimal expectation and tolerance must be strings')
                parse_decimal(s.get('tolerance','0'),nonnegative=True)
                if any(m not in initial for m in VAR.findall(s['expected'])): raise ValueError('Decimal oracle cannot depend on captured application output')
                if not VAR.search(s['expected']): parse_decimal(s['expected'])
                elif 'RUN_ID' not in VAR.findall(s['expected']): parse_decimal(resolve(s['expected'],initial_variables(case,'test-run')))
    return initial

def parse_decimal(value,nonnegative=False):
    # Deliberately require explicit, locale-independent numeric format.
    if not isinstance(value,str) or not re.fullmatch(r'-?\d{1,30}(?:\.\d{1,18})?',value.strip()): raise ValueError('Decimal must use unformatted numeric text')
    d=Decimal(value.strip())
    if nonnegative and d<0: raise ValueError('Tolerance must not be negative')
    return d

def assert_decimal(actual,expected,tolerance='0'):
    try: a=parse_decimal(actual)
    except ValueError as e: raise AssertionError('Actual value is not a valid decimal') from e
    with localcontext() as ctx:
        ctx.prec=64
        if abs(a-parse_decimal(expected))>parse_decimal(tolerance,True): raise AssertionError('Decimal mismatch')

def run_element_step(page,s,variables,expect):
    action=s['action']
    if action=='assert_ui_audit':
        from ui_probes import audit
        return audit(page,s)
    if action=='assert_ui_visual':
        from ui_visual import compare_page
        return compare_page(page,s)
    loc=element_scope(page,s.get('frame_path',[])).locator(s['selector']); val=lambda k:resolve(s[k],variables)
    if action=='click': loc.click()
    elif action=='fill': loc.fill(val('value'))
    elif action=='select': loc.select_option(val('value'))
    elif action=='check': loc.check()
    elif action=='uncheck': loc.uncheck()
    elif action=='assert_enabled': expect(loc).to_be_enabled(timeout=5000)
    elif action=='assert_disabled': expect(loc).to_be_disabled(timeout=5000)
    elif action=='assert_text': expect(loc).to_have_text(val('expected'),timeout=5000)
    elif action=='assert_visible': expect(loc).to_be_visible(timeout=5000)
    elif action=='assert_hidden': expect(loc).to_be_hidden(timeout=5000)
    elif action=='assert_value': expect(loc).to_have_value(val('expected'),timeout=5000)
    elif action=='assert_count': expect(loc).to_have_count(s['expected'],timeout=5000)
    elif action=='assert_decimal': assert_decimal(loc.inner_text(timeout=5000),val('expected'),s.get('tolerance','0'))
    elif action in ('capture_text','capture_value'):
        if loc.get_attribute('type')=='password': raise ValueError('Password capture prohibited')
        value=loc.inner_text(timeout=5000) if action=='capture_text' else loc.input_value(timeout=5000)
        if len(value)>256 or not re.fullmatch(r'[A-Za-z0-9_. /:-]+',value): raise ValueError('Capture must be a bounded non-secret test value')
        variables[s['variable']]=value
    else: raise ValueError('Unsupported element action')
