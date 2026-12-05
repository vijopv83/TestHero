"""Business coverage CLI: preview, import, review, status, impact and export."""
import argparse
import json
from pathlib import Path
import business_coverage as bc
from coverage_report import export,aggregate


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("preview","import","review","status","gaps","impact","history","show","review-record","dispose-gap","snapshot","report"):
        a=sub.add_parser(name); a.add_argument("project")
        if name in ("preview","import","review","dispose-gap"): a.add_argument("file")
        if name=="import": a.add_argument("--token",required=True)
        if name in ("import","review","dispose-gap","snapshot"): a.add_argument("--confirm",action="store_true")
        if name in ("status","gaps","impact","snapshot","report"): a.add_argument("--build")
        if name=="show": a.add_argument("--revision",type=int)
        if name=="review-record": a.add_argument("review_id")
        if name=="status": a.add_argument("--public",action="store_true")
        if name=="report":
            a.add_argument("--out",required=True);a.add_argument("--format",choices=("html","json","csv"),default="html")
            a.add_argument("--snapshot");a.add_argument("--public",action="store_true");a.add_argument("--confirm-private",action="store_true")
    a=p.parse_args(argv)
    def read(): return json.loads(Path(a.file).read_text(encoding="utf-8"))
    if a.cmd=="preview": result=bc.preview(a.project,read())
    elif a.cmd=="import": result=bc.import_map(a.project,read(),a.token,a.confirm)
    elif a.cmd=="review": result=bc.review(a.project,read(),a.confirm)
    elif a.cmd=="dispose-gap": result=bc.dispose_gap(a.project,read(),a.confirm)
    elif a.cmd=="review-record": result=bc.review_record(a.project,a.review_id)
    elif a.cmd=="history": result=bc.history(a.project)
    elif a.cmd=="show": result=bc.show(a.project,a.revision)
    elif a.cmd=="snapshot": result=bc.snapshot(a.project,a.build,a.confirm)
    elif a.cmd=="report":
        if a.snapshot and a.build: raise ValueError("Choose snapshot or current build, not both")
        result=export(bc.stored_snapshot(a.project,a.snapshot) if a.snapshot else bc.status(a.project,a.build),a.out,a.format,a.public,a.confirm_private)
    else:
        result=bc.status(a.project,a.build)
        if "metrics" in result:
            if a.cmd=="gaps": result={k:result[k] for k in ("revision","scope_current","assessment","gaps")}
            elif a.cmd=="impact": result={k:result[k] for k in ("revision","scope_current","unrepresented_requirements","orphan_cases")}|{"stale_mappings":[x for x in result["mappings"] if x["stale"]],"gaps":result["gaps"]}
            elif a.cmd=="status" and a.public: result=aggregate(result)
        elif a.cmd=="status" and a.public: result=aggregate(result)
    print(json.dumps(result,indent=2));return 0
