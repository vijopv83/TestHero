"""Native CLI: explicit reviewed Auto Explore plans and private findings."""
import argparse
import json
import os
from pathlib import Path
import auto_explore as ex

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("preview","run","list","show","recover","review","handoff"):
        a=sub.add_parser(name);a.add_argument("project")
        if name in ("show","recover","review","handoff"):a.add_argument("run")
        if name in ("preview","run","review"):a.add_argument("file")
        if name=="run":a.add_argument("--token",required=True);a.add_argument("--confirm-writes",action="store_true")
        if name in ("run","review"):a.add_argument("--confirm",action="store_true")
        if name=="recover":a.add_argument("--confirm-stopped",action="store_true")
        if name=="handoff":a.add_argument("--out",required=True);a.add_argument("--confirm-private",action="store_true")
    a=p.parse_args(argv);pid=a.project
    def read():return json.loads(Path(a.file).read_text(encoding="utf-8"))
    if a.cmd=="preview":r=ex.preview(pid,read())
    elif a.cmd=="run":
        from auto_explore_browser import run
        r=run(pid,read(),a.token,a.confirm,a.confirm_writes)
    elif a.cmd=="list":r=ex.listing(pid)
    elif a.cmd=="show":r=ex.detail(pid,a.run)
    elif a.cmd=="recover":r=ex.recover(pid,a.run,a.confirm_stopped)
    elif a.cmd=="review":r=ex.review(pid,a.run,read(),a.confirm)
    else:
        r=ex.handoff(pid,a.run,a.confirm_private)
        with os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:json.dump(r,f,indent=2);f.write("\n")
        r={"output":a.out,"private":True,"draft_candidates":len(r["draft_candidates"])}
    print(json.dumps(r,indent=2))
    return 2 if a.cmd=="run" and r["status"]!="completed" else 0
