"""Local observation aggregates; never substitute automation timing for user research."""
from collections import defaultdict
from statistics import median

def measurements(data):
    profiles=defaultdict(lambda:{'required':0,'conclusive':0,'failed':0});states=defaultdict(lambda:{'required':0,'conclusive':0});workflow=[];performance=[]
    for x in data['instances']:
        p=x['profile'];key=(x['screen_id'],x['role'],p.get('browser','chromium'),p.get('width'),p.get('height'),p.get('theme','default'));r=profiles[key];r['required']+=1;r['conclusive']+=x['status'] in ('Pass','Partial','Fail');r['failed']+=x['status']=='Fail'
        sk=(x['screen_id'],str(x.get('state_path',[]))+' / '+x.get('required_state','observed'));st=states[sk];st['required']+=1;st['conclusive']+=x['status'] in ('Pass','Partial','Fail')
        for result in x['results']:
            steps=[v for v in result.get('step_results',[]) if v['phase']=='test'];metrics=[v.get('audit_metrics',{}) for v in steps]
            if steps and x['check_id'].startswith(('UX-02','UX-07')):
                workflow.append({'case':x['id'],'status':result['status'],'clicks':sum(v['action']=='click' for v in steps),'navigation_steps':sum(v['action']=='goto' for v in steps),'input_steps':sum(v['action'] in ('fill','select','check','uncheck') for v in steps),'elapsed_ms':sum(v['elapsed_ms'] for v in steps),'scope':'automation steps attempted; not human usability or completion time'})
            for v in metrics:
                if v.get('probe') in ('navigation_budget','layout_shift_budget','dom_growth_budget','heap_growth_budget','workflow_endurance'):performance.append({'case':x['id'],'metrics':v})
    return {'responsive_role_matrix':[dict(zip(('screen','role','engine','width','height','theme'),key),**v) for key,v in profiles.items()],'observed_state_matrix':[{'screen':k[0],'state_path':k[1],**v} for k,v in states.items()],'workflow_observations':workflow,'performance_observations':performance,'note':'Coverage limited to configured plan and observed states; no complete device, role security, field Web Vitals or human usability claim.'}
