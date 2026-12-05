"""Static dependency gate for supported runtime paths; not a sandbox or network proof."""
import ast,sys,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
paths=list((ROOT/'workbench').glob('*.py'))+[p for p in (ROOT/'starter/webqa').glob('*.py') if p.name!='demo_sites.py']
errors=[]
for p in paths:
    for n in ast.walk(ast.parse(p.read_text())):
        names=[a.name for a in n.names] if isinstance(n,ast.Import) else [n.module or ''] if isinstance(n,ast.ImportFrom) else []
        for name in names:
            top=name.split('.')[0]
            if top in {'ollama','graphify','graphifyy','mcp','openai','anthropic','google','browser_use','httpx','requests','http'} or (top in {'fastapi','uvicorn','app'} and p.name!='app.py' and p.parent.name=='workbench'):errors.append(f'{p.relative_to(ROOT)}:{n.lineno}: forbidden import {name}')
    if re.search(r'11434|api\.graphify\.com|/api/chat|local_model\(',p.read_text(),re.I):errors.append(f'{p.relative_to(ROOT)}: external model/graph endpoint')
js=(ROOT/'workbench/static/app.js').read_text()
if re.search(r'11434|localAnalysis|Ollama|Graphify',js,re.I):errors.append('Active UI integration remains')
for f in (ROOT/'workbench/requirements.txt',ROOT/'starter/webqa/requirements.txt'):
    for line in f.read_text().splitlines():
        if line and not re.match(r'^(fastapi|uvicorn|playwright|Pillow)([<>=!~].*)?$',line):errors.append('Unexpected dependency: '+line)
print(json.dumps({'scope':'runtime modules and UI; excludes test fixtures, operator-only eval harness and historical reports','files_checked':len(paths),'errors':errors},indent=2));sys.exit(bool(errors))
