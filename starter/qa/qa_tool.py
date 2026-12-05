"""Illustrative catalog validation and explicit dependency impact. No AI required."""
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(path,key):
    rows=json.loads(Path(path).read_text())[key]
    ids=[x['id'] for x in rows]
    if len(ids)!=len(set(ids)): raise ValueError(f'duplicate IDs in {path}')
    return {x['id']:x for x in rows}
def validate(req,cases):
    errors=[]; covered=set()
    for rid,r in req.items():
        for dep in r.get('depends_on',[]):
            if dep not in req: errors.append(f'{rid}: unknown dependency {dep}')
    for cid,c in cases.items():
        if c.get('status')=='retired':
            if not c.get('retirement_approval'): errors.append(f'{cid}: missing retirement approval')
            continue
        if not c.get('requirements'): errors.append(f'{cid}: missing requirements')
        if c.get('automation')=='automated' and not c.get('runner'): errors.append(f'{cid}: missing runner mapping')
        for rid,rev in c.get('requirements',{}).items():
            if rid not in req: errors.append(f'{cid}: orphan {rid}')
            elif rev!=req[rid]['revision']: errors.append(f'{cid}: stale {rid} revision {rev}')
            else: covered.add(rid)
    errors.extend(f'{rid}: no current mapped case' for rid in sorted(req.keys()-covered))
    return errors
def impact(old,new,cases):
    added=new.keys()-old.keys(); removed=old.keys()-new.keys()
    changed={k for k in old.keys()&new.keys() if old[k]!=new[k]}
    impacted=set(added|removed|changed)
    while True:
        expanded=impacted|{k for source in (old,new) for k,r in source.items() if set(r.get('depends_on',[]))&impacted}
        if expanded==impacted: break
        impacted=expanded
    rows=[]
    for cid,c in sorted(cases.items()):
        if c.get('status')=='retired': continue
        links=set(c['requirements'])
        action='REVIEW' if links&impacted else 'RETAIN'
        if links&removed: action='REVIEW_REMOVED_REQUIREMENT'
        rows.append({'case':cid,'action':action,'impacted_requirements':sorted(links&impacted)})
    return {'added':sorted(added),'changed':sorted(changed),'removed':sorted(removed),'impacted':sorted(impacted),'cases':rows,'new_requirements_need_coverage':sorted(added),'warnings':[f'{k}: changed content without revision bump' for k in sorted(changed) if old[k]['revision']==new[k]['revision']], 'limitation':'Explicit requirement dependency impact only; review code, domain rules, roles and integrations separately.'}
def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['validate','impact']); p.add_argument('--baseline',default=ROOT/'requirements/baseline.json'); p.add_argument('--current',default=ROOT/'requirements/baseline.json'); p.add_argument('--catalog',default=ROOT/'catalog.json'); a=p.parse_args()
    try:
        req=load(a.current,'requirements'); cases=load(a.catalog,'cases')
        if a.mode=='validate':
            errors=validate(req,cases); print(json.dumps({'errors':errors,'count':len(errors)},indent=2)); return int(bool(errors))
        print(json.dumps(impact(load(a.baseline,'requirements'),req,cases),indent=2)); return 0
    except (ValueError,KeyError,OSError) as e: print(str(e),file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
