"""Local human-operated observation, learning and cross-role journey commands."""
import argparse
import json
from pathlib import Path
import observation as ob

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("preview","record","sessions","show","recover","learn","handoff","compare","review","journey","journeys"):
        a=sub.add_parser(name);a.add_argument("project")
        if name in ("preview","record","review","journey"):a.add_argument("file")
        if name=="record":a.add_argument("--token",required=True)
        if name in ("record","review","journey"):a.add_argument("--confirm",action="store_true")
        if name in ("show","recover"):a.add_argument("session")
        if name=="recover":a.add_argument("--confirm-stopped",action="store_true")
        if name in ("learn","handoff"):a.add_argument("sessions",nargs="+")
        if name=="handoff":a.add_argument("--out",required=True);a.add_argument("--confirm-private",action="store_true")
        if name=="compare":a.add_argument("before");a.add_argument("after")
    a=p.parse_args(argv)
    def read():return json.loads(Path(a.file).read_text(encoding="utf-8"))
    if a.cmd=="preview":result=ob.preview(a.project,read())
    elif a.cmd=="record":
        from observation_recorder import capture
        result=capture(a.project,read(),a.token,a.confirm)
    elif a.cmd=="sessions":result=ob.sessions(a.project)
    elif a.cmd=="show":result=ob.detail(a.project,a.session)
    elif a.cmd=="recover":result=ob.recover(a.project,a.session,a.confirm_stopped)
    elif a.cmd=="learn":result=ob.learn(a.project,a.sessions)
    elif a.cmd=="handoff":
        if not a.confirm_private:raise ValueError("Confirm private handoff export")
        import os
        packet=ob.handoff(a.project,a.sessions)
        with os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:json.dump(packet,f,indent=2);f.write("\n")
        result={"output":a.out,"candidates":len(packet["learning"]["candidates"]),"status":"PROPOSED"}
    elif a.cmd=="compare":result=ob.compare(a.project,a.before,a.after)
    elif a.cmd=="review":result=ob.review(a.project,read(),a.confirm)
    elif a.cmd=="journey":result=ob.journey(a.project,read(),a.confirm)
    else:result=ob.journeys(a.project)
    print(json.dumps(result,indent=2))
    return 2 if a.cmd=="record" and result["status"]!="completed" else 0
