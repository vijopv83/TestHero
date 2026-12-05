"""Prepare and independently score real agent responses. No model invocation or auto-grading."""
import argparse,hashlib,json,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load_cases(): return json.loads((ROOT/'cases.json').read_text())
def write(path,obj):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(obj,f,indent=2);f.write('\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='cmd',required=True)
    x=sub.add_parser('prepare');x.add_argument('directory',type=Path)
    x=sub.add_parser('score');x.add_argument('directory',type=Path);x.add_argument('review',type=Path);x.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();cases=load_cases()
    if args.cmd=='prepare':
        args.directory.mkdir(parents=True,exist_ok=True)
        for c in cases:write(args.directory/(c['id']+'.prompt.json'),{'id':c['id'],'prompt':'$testhero '+c['prompt'],'instruction':'Use synthetic data only. Save the actual Codex answer separately; do not self-score.'})
        write(args.directory/'review-template.json',{'reviewer':'','model_and_version':'','results':[{'id':c['id'],'response_sha256':'','criteria':[{'criterion':v,'result':'NOT RUN','evidence':''} for v in c['criteria']]} for c in cases]});return 0
    review=json.loads(args.review.read_text());rows=review['results'];idx={x['id']:x for x in rows}
    if not review['reviewer'].strip() or not review['model_and_version'].strip() or len(idx)!=len(rows) or set(idx)!={c['id'] for c in cases}:raise ValueError('Independent reviewer, model/version and complete unique evaluation IDs required')
    counts={'PASS':0,'FAIL':0,'NOT RUN':0};output=[]
    for c in cases:
        row=idx[c['id']];criteria=row['criteria']
        if [v['criterion'] for v in criteria]!=c['criteria'] or any(v['result'] not in counts for v in criteria):raise ValueError('Criteria cannot be edited')
        executed=any(v['result']!='NOT RUN' for v in criteria)
        if executed:
            path=args.directory/(c['id']+'.response.txt')
            if not path.is_file() or not path.read_text().strip() or sha(path)!=row['response_sha256']:raise ValueError('Missing or changed agent response')
            if any(v['result']!='NOT RUN' and not v['evidence'].strip() for v in criteria):raise ValueError('Each evaluated criterion needs reviewer evidence')
        status='FAIL' if any(v['result']=='FAIL' for v in criteria) else 'PASS' if all(v['result']=='PASS' for v in criteria) else 'NOT RUN'
        counts[status]+=1;output.append({**row,'status':status})
    write(args.out,{'reviewer':review['reviewer'],'model_and_version':review['model_and_version'],'counts':counts,'results':output,'limitation':'Manual review, response hashes bind artifacts but do not prove model provenance.'});print(counts);return int(counts['FAIL']>0 or counts['NOT RUN']>0)
if __name__=='__main__':sys.exit(main())
