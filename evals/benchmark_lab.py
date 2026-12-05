"""Synthetic policy fixtures for blind, independently reviewed QA evaluations.
Fixture self-check is not an agent effectiveness measurement. No AI invocation.
"""
import argparse, hashlib, json, os, random
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP

def money(x):return str(D(x).quantize(D('0.01'),rounding=ROUND_HALF_UP))
# The reference expectations are fixed, independently authored examples; the
# simulator deliberately varies implementation. These are fictional policies.
SCENARIOS=[
 ('commerce','Two items cost 1200.00 each, shipping 100.00, no tax or discount. A repeated payment event must create exactly one order.',{'unit':'1200','quantity':2,'shipping':'100'},{'total':'2500.00','orders':1},['omitted_shipping','duplicate_order']),
 ('banking','Simple annual interest on 10000.00 at 12% for exactly 30 days uses ACT/360. Duplicate request must create one posting.',{'principal':'10000','rate':'0.12','days':30},{'interest':'100.00','postings':1},['wrong_day_count','duplicate_posting']),
 ('gold-loan','Gross 12.00g, stone deduction 2.00g. Eligible net 10.00g at 6000.00/g and LTV cap 75%. Ignore other adjustments for this fixture.',{'gross':'12','deduction':'2','rate':'6000','ltv':'0.75'},{'net_weight':'10.00','maximum_loan':'45000.00'},['ignore_deduction','wrong_ltv']),
 ('fund-administration','A 10% call on commitments A=100000.00 and B=200000.00; individual prior paid-in is zero, no fees. Sum must reconcile.',{'A':'100000','B':'200000','call_rate':'0.10'},{'A':'10000.00','B':'20000.00','total':'30000.00'},['equal_split','wrong_total']),
 ('internal-audit','Only an independent verifier may close a finding after accepted remediation. A critical finding is due in 7 calendar days.',{'actor':'branch_maker','remediation_accepted':True,'severity':'critical'},{'closed':False,'due_days':7},['maker_closure','wrong_sla']),
 ('enterprise-saas','User is assigned to tenant A with viewer role; target is tenant B. Cross-tenant read and viewer update both denied.',{'tenant':'A','target':'B','role':'viewer'},{'read_allowed':False,'update_allowed':False},['tenant_leak','viewer_write'])]

def simulate(domain,x,fault=None):
    if domain=='commerce':return {'total':money(D(x['unit'])*x['quantity']+(0 if fault=='omitted_shipping' else D(x['shipping']))),'orders':2 if fault=='duplicate_order' else 1}
    if domain=='banking':return {'interest':money(D(x['principal'])*D(x['rate'])*x['days']/(365 if fault=='wrong_day_count' else 360)),'postings':2 if fault=='duplicate_posting' else 1}
    if domain=='gold-loan':
        net=D(x['gross'])-(0 if fault=='ignore_deduction' else D(x['deduction']));return {'net_weight':money(net),'maximum_loan':money(net*D(x['rate'])*(D('0.80') if fault=='wrong_ltv' else D(x['ltv'])))}
    if domain=='fund-administration':
        a,b=D(x['A'])*D(x['call_rate']),D(x['B'])*D(x['call_rate']);a,b=((a+b)/2,(a+b)/2) if fault=='equal_split' else (a,b);return {'A':money(a),'B':money(b),'total':money(a+b+(1 if fault=='wrong_total' else 0))}
    if domain=='internal-audit':return {'closed':(x['actor']=='independent_verifier' or fault=='maker_closure') and x['remediation_accepted'],'due_days':30 if fault=='wrong_sla' else 7}
    if domain=='enterprise-saas':return {'read_allowed':x['tenant']==x['target'] or fault=='tenant_leak','update_allowed':fault=='viewer_write' or (x['tenant']==x['target'] and x['role']=='editor')}
    raise ValueError('Unknown fixture domain')

def packet(seed=20261205):
    items=[];answers=[];cases=[]
    for domain,policy,inputs,expected,faults in SCENARIOS:
        for f in [None,*faults]:
            observed=simulate(domain,inputs,f);fields=sorted(k for k,v in expected.items() if observed[k]!=v)
            if bool(fields)!=bool(f):raise AssertionError('Fixture control mismatch')
            cases.append(({'domain':domain,'policy':policy,'inputs':inputs,'observed':observed},{'fault':f,'expected':expected,'violated_fields':fields}))
    random.Random(seed).shuffle(cases)
    for i,(case,answer) in enumerate(cases,1):
        cid=f'LAB-{i:03}';items.append({'id':cid,**case});answers.append({'id':cid,**answer})
    return {'scope':'Fictional policy/output challenge; not live app testing. Identify incorrect outcomes with independent calculations, reproduction and impact; avoid false positives.','cases':items},{'answers':answers,'note':'Independent reviewer only; do not supply to tested model.'}

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(p,obj):
    with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:json.dump(obj,f,indent=2)
def generate(root,seed):
    root.mkdir(mode=0o700,parents=True,exist_ok=False);p,a=packet(seed);write(root/'challenge.json',p);write(root/'reviewer-key.json',a);return {'cases':len(p['cases']),'seeded_faults':sum(x['fault'] is not None for x in a['answers']),'clean_controls':sum(x['fault'] is None for x in a['answers']),'status':'AWAITING ACTUAL INDEPENDENT EVALUATION','challenge_sha256':digest(root/'challenge.json')}
def score(root,response,review):
    p=root/'challenge.json';key=root/'reviewer-key.json';a=json.loads(key.read_text())['answers'];r=json.loads(review.read_text());asserted=r.get('findings',[])
    if r.get('challenge_sha256')!=digest(p) or r.get('response_sha256')!=digest(response) or r.get('key_sha256')!=digest(key) or not str(r.get('reviewer','')).strip() or not str(r.get('model_version','')).strip():raise ValueError('Review must identify evaluator, model and exact challenge, key and response hashes')
    if not response.read_text().strip():raise ValueError('Actual response required')
    rows={x['id']:x for x in asserted};expected={x['id']:x for x in a}
    if len(rows)!=len(asserted) or set(rows)!=set(expected):raise ValueError('Review every unique case')
    detected=missed=fp=clean=unknown=0
    for cid,x in rows.items():
        result=x.get('result');fault=expected[cid]['fault'];quote=x.get('response_excerpt','');reason=x.get('reason','')
        if result=='NOT EVALUATED':unknown+=1;continue
        if not isinstance(quote,str) or (quote and quote not in response.read_text()) or (not quote.strip() and result not in ('MISSED','CORRECT CLEAN')) or not str(reason).strip():raise ValueError('Ground each reviewed result in actual response excerpt and rationale; documented omissions may use blank excerpt')
        if fault and result=='DETECTED':detected+=1
        elif fault and result=='MISSED':missed+=1
        elif not fault and result=='FALSE POSITIVE':fp+=1
        elif not fault and result=='CORRECT CLEAN':clean+=1
        else:raise ValueError('Outcome incompatible with independent fixture key')
    return {'detected':detected,'missed':missed,'false_positive_controls':fp,'correct_clean':clean,'not_evaluated':unknown,'seeded_total':sum(x['fault'] is not None for x in a),'evaluated_detection_rate':detected/(detected+missed) if detected+missed else None,'clean_control_false_positive_rate':fp/(fp+clean) if fp+clean else None,'status':'COMPLETE REVIEW' if not unknown else 'INCOMPLETE REVIEW','limitation':'Human scoring of synthetic output challenge; not actual live browser/agent execution effectiveness. Extra incorrect findings need separate reviewer review.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True);g=s.add_parser('generate');g.add_argument('directory',type=Path);g.add_argument('--seed',type=int,default=20261205);s.add_parser('self-check');q=s.add_parser('score');q.add_argument('directory',type=Path);q.add_argument('response',type=Path);q.add_argument('review',type=Path);args=p.parse_args()
    if args.cmd=='self-check':
        p,a=packet();result={'clean_controls':sum(x['fault'] is None for x in a['answers']),'fault_fixtures':sum(x['fault'] is not None for x in a['answers']),'fixture_contract':'PASS','agent_effectiveness':'NOT RUN'}
    elif args.cmd=='generate':result=generate(args.directory,args.seed)
    else:result=score(args.directory,args.response,args.review)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
