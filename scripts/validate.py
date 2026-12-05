from pathlib import Path
import json, re, csv
root=Path(__file__).resolve().parents[1]
errors=[]
skill=(root/'SKILL.md').read_text()
if not re.match(r'^---\nname: testhero\ndescription: .+\n---\n',skill): errors.append('invalid frontmatter')
for rel in re.findall(r'`(references/[^`]+\.md|evals/cases\.json)`',skill):
    if not (root/rel).is_file(): errors.append('missing '+rel)
index=(root/'references/domains/index.md').read_text()
for rel in re.findall(r'`([^`]+\.md)`',index):
    if not (root/'references/domains'/rel).is_file(): errors.append('missing domain '+rel)
for f in (root/'templates').glob('*.csv'):
    with f.open() as h: row=next(csv.reader(h));
    if len(row)!=len(set(row)) or not all(row): errors.append('invalid CSV '+f.name)
cases=json.loads((root/'evals/cases.json').read_text())
if len({x['id'] for x in cases})!=len(cases) or any(not x['criteria'] for x in cases): errors.append('invalid evals')

# Extended domain references are immutable, source-pinned data, not runtime skills.
import hashlib
ph=root/'references/domains/producthero'
extended_count=0
try:
    qa=json.loads((ph/'qa-catalog.json').read_text(encoding='utf-8'))
    source=json.loads((ph/'domains/catalog.json').read_text(encoding='utf-8'))
    source_by_id={p['id']:p for p in source['packs']}
    qa_by_id={p['id']:p for p in qa['packs']}
    extended_count=len(qa_by_id)
    expected_counts={'domain':28,'bfsi':12,'fund':20,'business':16}
    if qa.get('schema')!=1 or qa.get('counts')!=expected_counts or extended_count!=76 or len(qa['packs'])!=76 or len(source['packs'])!=76 or set(source_by_id)!=set(qa_by_id):
        errors.append('invalid extended domain catalog inventory')
    manifest={p['path']:p for p in qa['source_files']}
    if len(manifest)!=79 or len(qa['source_files'])!=79 or set(manifest)!=({p['path'] for p in source['packs']}|{'domains/catalog.json','domains/README.md','ATTRIBUTION.md'}):
        errors.append('invalid extended source manifest inventory')
    for rel,m in manifest.items():
        f=(ph/rel).resolve()
        if ph.resolve() not in f.parents or not f.is_file():
            errors.append('missing or unsafe extended source '+rel)
            continue
        raw=f.read_bytes()
        sha=hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+bytes([0])+raw).hexdigest()
        if len(raw)!=m['size'] or sha!=m['sha']:
            errors.append('extended source checksum mismatch '+rel)
    for kind,count in expected_counts.items():
        if sum(p['kind']==kind for p in qa['packs'])!=count:
            errors.append('invalid extended domain count '+kind)
    for pid,p in qa_by_id.items():
        s=source_by_id.get(pid,{})
        parent={'bfsi':'DOM-01','fund':'DOM-16'}.get(p['kind'])
        if any(p.get(k)!=s.get(k) for k in ('id','kind','name','path')) or p.get('parent')!=parent or (parent and parent not in qa_by_id):
            errors.append('extended domain route mismatch '+pid)
        if p.get('source_blob_sha')!=manifest.get(p['path'],{}).get('sha') or p.get('status')!='PROPOSED' or not p.get('qa_focus') or not p.get('core_packs'):
            errors.append('extended QA mapping incomplete '+pid)
        for rel in p.get('core_packs',[]):
            f=(ph.parent/rel).resolve()
            if f.parent!=ph.parent.resolve() or not f.is_file() or f.suffix!='.md':
                errors.append('invalid core pack route '+pid+': '+rel)
except (OSError,ValueError,KeyError,TypeError) as exc:
    errors.append('extended domain validation error: '+str(exc))
print(f'{extended_count} extended reference packs; '+str(len(errors))+' structural errors so far')
print(f'{len(list((root/"references/domains").glob("*.md")))-1} domain packs; {len(cases)} planned evaluations; {len(errors)} structural errors')
for e in errors: print(e)
raise SystemExit(bool(errors))
