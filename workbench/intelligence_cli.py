"""Local P19-P30 analysis and reviewed draft generation; no browser/model invocation."""
import argparse
import json
import os
from pathlib import Path
import test_intelligence as ti

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("inspect","matrix","oracle","campaign-preview","campaign-save","campaigns","campaign-show","reserve-branch","resolve-branch","generate-preview","generate-save","batches","batch-show","batch-review","export"):
        a=sub.add_parser(name)
        if name not in ("matrix","oracle"):a.add_argument("project")
        if name=="inspect":a.add_argument("discovery")
        if name in ("campaign-show","reserve-branch","resolve-branch"):a.add_argument("campaign")
        if name=="resolve-branch":a.add_argument("fixture")
        if name in ("batch-show","batch-review","export"):a.add_argument("batch")
        if name in ("matrix","oracle","campaign-preview","campaign-save","reserve-branch","resolve-branch","generate-preview","generate-save","batch-review"):a.add_argument("file")
        if name in ("campaign-save","generate-save"):a.add_argument("--token",required=True)
        if name in ("campaign-save","reserve-branch","resolve-branch","generate-save","batch-review"):a.add_argument("--confirm",action="store_true")
        if name in ("inspect","export"):a.add_argument("--confirm-private",action="store_true")
        a.add_argument("--out")
    a=p.parse_args(argv)
    def read():return json.loads(Path(a.file).read_text(encoding="utf-8"))
    cmd=a.cmd;pid=getattr(a,"project",None)
    if cmd=="inspect":r=ti.inspect(pid,a.discovery,a.confirm_private)
    elif cmd=="matrix":
        b=read();r=ti.matrix(b["fields"],b["constraints"],b.get("limit",50))
    elif cmd=="oracle":
        b=read();r={"expected":ti.expected(b["spec"],b["values"]),"status":"PROPOSED INDEPENDENT EXPECTATION"}
    elif cmd=="campaign-preview":r=ti.campaign_preview(pid,read())
    elif cmd=="campaign-save":r=ti.campaign_save(pid,read(),a.token,a.confirm)
    elif cmd=="campaigns":r=ti.campaigns(pid)
    elif cmd=="campaign-show":r=ti.campaign_show(pid,a.campaign)
    elif cmd=="reserve-branch":r=ti.reserve_branch(pid,a.campaign,read(),a.confirm)
    elif cmd=="resolve-branch":r=ti.resolve_branch(pid,a.campaign,a.fixture,read(),a.confirm)
    elif cmd=="generate-preview":r=ti.generate_preview(pid,read())
    elif cmd=="generate-save":r=ti.generate_save(pid,read(),a.token,a.confirm)
    elif cmd=="batches":r=ti.batches(pid)
    elif cmd=="batch-show":r=ti.batch_show(pid,a.batch)
    elif cmd=="batch-review":r=ti.batch_review(pid,a.batch,read(),a.confirm)
    else:r=ti.export_batch(pid,a.batch,a.confirm_private)
    if a.out:
        with os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:json.dump(r,f,indent=2);f.write("\n")
        print(json.dumps({"output":a.out,"private":True}))
    else:print(json.dumps(r,indent=2))
    return 0
