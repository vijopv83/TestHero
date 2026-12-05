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
print(f'{len(list((root/"references/domains").glob("*.md")))-1} domain packs; {len(cases)} planned evaluations; {len(errors)} structural errors')
for e in errors: print(e)
raise SystemExit(bool(errors))
