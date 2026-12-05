"""Fail closed on loss of audit IDs, module paths or baseline files; tests establish behaviour separately."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
ref=root/'references/ui-ux-audit';policy=json.loads((ref/'preservation.json').read_text());rows=json.loads((ref/'checks.json').read_text());actual={r['id']:r['title'] for r in rows};errors=[]
for p in policy['required_baseline_paths']+policy['required_audit_modules']:
    if not (root/p).is_file():errors.append('Missing required file: '+p)
for k,v in policy['required_audit_checks'].items():
    if actual.get(k)!=v:errors.append('Missing or changed core audit check: '+k)
if len(rows)!=len(actual) or len(actual)!=100:errors.append('Expected exactly 100 distinct core checks; add extensions separately')
print(json.dumps({'checks':len(actual),'errors':errors},indent=2));sys.exit(bool(errors))
