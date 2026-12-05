"""Persistent local Dual discussion bridge. No model invocation."""
import argparse
import json
import os
from pathlib import Path
import dual_agent as d

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("start","threads","show","message","checkpoint","respond","review","preview-design","save-design","export-design"):
        a=sub.add_parser(name);a.add_argument("project")
        if name not in ("start","threads"):a.add_argument("thread")
        if name in ("start","message","respond","review","preview-design","save-design"):a.add_argument("file")
        if name in ("start","message","review","save-design"):a.add_argument("--confirm",action="store_true")
        if name=="checkpoint":a.add_argument("--version",type=int,required=True)
        if name=="save-design":a.add_argument("--token",required=True)
        if name=="export-design":a.add_argument("design")
        if name in ("checkpoint","export-design"):a.add_argument("--confirm-private",action="store_true");a.add_argument("--out")
    a=p.parse_args(argv)
    def read():return json.loads(Path(a.file).read_text(encoding="utf-8"))
    pid=a.project
    if a.cmd=="start":r=d.start(pid,read(),a.confirm)
    elif a.cmd=="threads":r=d.list_threads(pid)
    elif a.cmd=="show":r=d.show(pid,a.thread)
    elif a.cmd=="message":r=d.message(pid,a.thread,read(),a.confirm)
    elif a.cmd=="checkpoint":r=d.checkpoint(pid,a.thread,a.version,a.confirm_private)
    elif a.cmd=="respond":r=d.respond(pid,a.thread,read())
    elif a.cmd=="review":r=d.review_claim(pid,a.thread,read(),a.confirm)
    elif a.cmd=="preview-design":r=d.preview_design(pid,a.thread,read())
    elif a.cmd=="save-design":r=d.save_design(pid,a.thread,read(),a.token,a.confirm)
    else:r=d.export_design(pid,a.thread,a.design,a.confirm_private)
    if getattr(a,"out",None):
        with os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:json.dump(r,f,indent=2);f.write("\n")
        print(json.dumps({"output":a.out,"private":True}))
    else:print(json.dumps(r,indent=2))
    return 0
