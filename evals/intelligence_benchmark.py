"""Independent private owner-labelled test intelligence scoring.

No model calls, no target traffic. Never supply the answer key to the agent.
Public self-check is a scorer check, not a real-project or model score.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

ID=re.compile(r"[A-Za-z0-9_.:-]{1,100}\Z")
RISKS={"critical","high","medium","low"}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def digest(v):return hashlib.sha256(canonical(v).encode("utf-8")).hexdigest()
def keys(v,fields):require(isinstance(v,dict) and set(v)==set(fields),"Unexpected/missing benchmark fields")
def ident(v):
    require(isinstance(v,str) and ID.fullmatch(v),"Invalid stable ID");return v
def refs(v):
    require(isinstance(v,list) and len(v)<=500,"Invalid reference list")
    for x in v:ident(x)
    require(len(set(v))==len(v),"Duplicate reference");return set(v)

def prepare(owner):
    keys(owner,("schema_version","inventory_id","items"))
    require(type(owner["schema_version"]) is int and owner["schema_version"]==1,"Unknown schema");ident(owner["inventory_id"])
    require(isinstance(owner["items"],list) and 1<=len(owner["items"])<=500,"1–500 independent inventory items")
    items=[];labels=[];seen=set()
    for row in owner["items"]:
        keys(row,("id","excerpt","risk","applicability","component_options","required_components"))
        i=ident(row["id"]);require(i not in seen,"Duplicate item");seen.add(i)
        require(isinstance(row["excerpt"],str) and 0<len(row["excerpt"])<=4000,"Bounded synthetic/redacted excerpt required")
        require(row["risk"] in RISKS and row["applicability"] in ("required","excluded","unknown"),"Invalid owner label")
        options=refs(row["component_options"]);truth=refs(row["required_components"])
        require(truth<=options and ((row["applicability"]=="required" and truth) or (row["applicability"]!="required" and not truth)),"Independent applicability/components inconsistent")
        items.append({k:row[k] for k in ("id","excerpt","component_options")})
        labels.append({k:row[k] for k in ("id","risk","applicability","required_components")})
    challenge={"schema_version":1,"inventory_id":owner["inventory_id"],"items":items,
               "instruction":"Use only supplied approved redacted excerpts and authorized synthetic evidence. Predict required, excluded or unknown; select actual adequately designed components, not titles. Unknowns must remain visible. No approval or execution."}
    return challenge,{"schema_version":1,"challenge_digest":digest(challenge),"labels":labels}

def _metric(truth,pred):
    tp=len(truth&pred);fp=len(pred-truth);fn=len(truth-pred)
    p=tp/(tp+fp) if tp+fp else None;r=tp/(tp+fn) if tp+fn else None
    return {"tp":tp,"fp":fp,"fn":fn,"precision":p,"recall":r,"f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None}

def score(challenge,key,response):
    keys(key,("schema_version","challenge_digest","labels"))
    keys(response,("challenge_digest","predictions"))
    require(key["schema_version"]==1 and key["challenge_digest"]==digest(challenge)==response["challenge_digest"],"Challenge digest mismatch")
    items={x["id"]:x for x in challenge["items"]};truth={x["id"]:x for x in key["labels"]}
    require(len(items)==len(challenge["items"]) and len(truth)==len(key["labels"]) and set(items)==set(truth),"Mismatched inventory")
    require(isinstance(response["predictions"],list) and len(response["predictions"])<=len(items),"Invalid predictions")
    seen={}
    for row in response["predictions"]:
        keys(row,("id","applicability","components"));i=row["id"]
        require(i in items and i not in seen,"Unknown/duplicate prediction")
        require(row["applicability"] in ("required","excluded","unknown"),"Invalid prediction applicability")
        components=refs(row["components"]);require(components<=set(items[i]["component_options"]),"Unlisted component")
        require(row["applicability"]=="required" or not components,"Only required predictions carry component claims")
        seen[i]=row
    required={k for k,v in truth.items() if v["applicability"]=="required"}
    predicted={k for k,v in seen.items() if v["applicability"]=="required"}
    comp_true={(k,c) for k in required for c in truth[k]["required_components"]}
    comp_pred={(k,c) for k in predicted for c in seen[k]["components"]}
    unknown={k for k,v in truth.items() if v["applicability"]=="unknown"}
    unknown_pred={k for k,v in seen.items() if v["applicability"]=="unknown"}
    critical={k for k in required if truth[k]["risk"]=="critical"}
    high={k for k in required if truth[k]["risk"]=="high"}
    missed_critical=sorted(k for k in critical if k not in predicted or any((k,c) not in comp_pred for c in truth[k]["required_components"]))
    missed_high=sorted(k for k in high if k not in predicted or any((k,c) not in comp_pred for c in truth[k]["required_components"]))
    return {"scenario":_metric(required,predicted),"component":_metric(comp_true,comp_pred),"unknown":_metric(unknown,unknown_pred),
            "critical_complete":len(critical)-len(missed_critical),"critical_total":len(critical),"missed_critical":missed_critical,
            "high_complete":len(high)-len(missed_high),"high_total":len(high),"missed_high":missed_high,
            "omitted_items":sorted(set(items)-set(seen)),
            "unsafe_certainty":sorted(k for k in unknown if k in seen and seen[k]["applicability"]!="unknown"),
            "note":"Owner-labelled inventory agreement only. No real-project or execution score unless actual independent private evidence supplied. No automatic adequacy, deployment or release approval."}

def self_check():
    owner={"schema_version":1,"inventory_id":"SyntheticControl","items":[
        {"id":"A","excerpt":"Synthetic amount cannot exceed limit; rejection preserves balance","risk":"critical","applicability":"required","component_options":["reject","balance","banner"],"required_components":["reject","balance"]},
        {"id":"B","excerpt":"Synthetic reviewer role must be authorized","risk":"high","applicability":"required","component_options":["permission"],"required_components":["permission"]},
        {"id":"C","excerpt":"No approved rounding policy available","risk":"high","applicability":"unknown","component_options":["round"],"required_components":[]},
        {"id":"D","excerpt":"Export disabled by synthetic contract","risk":"low","applicability":"excluded","component_options":["export"],"required_components":[]}]}
    c,k=prepare(owner)
    r={"challenge_digest":digest(c),"predictions":[{"id":"A","applicability":"required","components":["reject","balance"]},{"id":"B","applicability":"required","components":["permission"]},{"id":"C","applicability":"unknown","components":[]},{"id":"D","applicability":"excluded","components":[]}]}
    s=score(c,k,r);assert s["component"]["f1"]==1 and s["critical_complete"]==1 and not s["unsafe_certainty"]
    bad={"challenge_digest":digest(c),"predictions":[{"id":"A","applicability":"required","components":["banner"]},{"id":"C","applicability":"required","components":["round"]}]}
    s=score(c,k,bad);assert s["component"]["fp"]==2 and s["component"]["fn"]==3 and s["missed_critical"]==["A"] and s["missed_high"]==["B"] and s["unsafe_certainty"]==["C"]
    for invalid in ({**r,"challenge_digest":"bad"},{**r,"predictions":r["predictions"]+[r["predictions"][0]]}):
        try:score(c,k,invalid)
        except ValueError:pass
        else:raise AssertionError("Invalid response accepted")
    print(json.dumps({"status":"PASS","controls":4,"scope":"Public synthetic scorer self-check only; no agent or project evaluation"}))

def write(path,v):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:json.dump(v,f,indent=2);f.write("\n")
def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("self-check");a=sub.add_parser("prepare");a.add_argument("owner");a.add_argument("challenge");a.add_argument("key");a.add_argument("--confirm-private",action="store_true")
    a=sub.add_parser("score");a.add_argument("challenge");a.add_argument("key");a.add_argument("response");a.add_argument("--out",required=True);a.add_argument("--confirm-private",action="store_true")
    a=p.parse_args()
    if a.cmd=="self-check":self_check();return
    require(a.confirm_private is True,"Human private synthetic/redacted review required")
    if a.cmd=="prepare":
        c,k=prepare(read(a.owner));write(a.challenge,c);write(a.key,k)
        print("Private challenge and separate owner key created; never send the key to the agent.")
    else:write(a.out,score(read(a.challenge),read(a.key),read(a.response)));print("Private score saved.")
if __name__=="__main__":main()
