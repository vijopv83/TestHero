"""P13-P18: bounded reviewed workflow exploration. No model calls or test approval."""
import json
import random
import re
from collections import Counter
import core
import business_coverage as bc
import observation as ob
from dual_agent import private_text

require=bc.require
RISK={"critical":0,"high":1,"medium":2,"low":3}
VARIANTS=("nominal","minimum","maximum","below-minimum","above-maximum")
MAX_STEPS=40

def tables(c):
    bc.tables(c)
    c.execute("CREATE TABLE IF NOT EXISTS explore_runs(project TEXT NOT NULL,id TEXT NOT NULL,status TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id))")
    c.execute("CREATE TABLE IF NOT EXISTS explore_events(project TEXT NOT NULL,run TEXT NOT NULL,seq INTEGER NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,run,seq))")
    c.execute("CREATE TABLE IF NOT EXISTS explore_reviews(project TEXT NOT NULL,run TEXT NOT NULL,id TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,run,id))")

def no_active(c):
    tables(c)
    require(not c.execute("SELECT 1 FROM explore_runs WHERE status='running'").fetchone(),"Finish or explicitly recover active Auto Explore",409)

def integer(v,lo,hi):
    require(type(v) is int and lo<=v<=hi,"Invalid bounded integer")
    return v

def selector(v):
    require(isinstance(v,str) and ob.SELECTOR.fullmatch(v),"Approved static ID or data-testid selector required")
    require(not re.search(r"password|passwd|secret|token|otp|pin|login|username|credential|auth",v,re.I),"Sensitive/authentication control prohibited")
    return v

def index(items,limit):
    out={}
    for x in ob.rows(items,limit):
        require(isinstance(x,dict),"Object required")
        key=ob.alias(x.get("id"));require(key not in out,"Duplicate alias")
        out[key]=x
    return out

def synthetic(fields,seed,variant):
    integer(seed,0,2147483647);require(variant in VARIANTS,"Unknown data variant")
    out={}
    for key,f in index(fields,30).items():
        ob.keys(f,("id","kind","options","min","max"))
        rng=random.Random(bc.hash_obj([seed,key]))
        if f["kind"]=="integer":
            require(f["options"]==[],"Integer options must be empty")
            lo=integer(f["min"],0,1000000);hi=integer(f["max"],lo,1000000)
            out[key]=str({"nominal":rng.randint(lo,hi),"minimum":lo,"maximum":hi,"below-minimum":lo-1,"above-maximum":hi+1}[variant])
        elif f["kind"]=="enum":
            require(f["min"] is None and f["max"] is None,"Enum has no numeric bounds")
            opts=ob.rows(f["options"],20);require(bool(opts),"Enum needs options")
            for v in opts:ob.alias(v)
            require(len(set(opts))==len(opts),"Duplicate option")
            out[key]=rng.choice(opts)
        elif f["kind"]=="reference":
            require(f["options"]==[] and f["min"] is None and f["max"] is None,"Synthetic reference has no options or bounds")
            out[key]="TH-"+bc.hash_obj([seed,key])[:16].upper()
        else:require(False,"Only bounded integer, enum and synthetic reference data supported")
    return out

def coverage_context(c,pid,s):
    bc.tables(c);m=bc.current(c,pid)
    if not m:return None,None,{"project_version":s["version"],"map_revision":None,"fingerprint":None,"review_id":None}
    r=bc.calculate(c,pid,s,m,bc.last_review(c,pid,m["revision"]))
    return m,r,{"project_version":s["version"],"map_revision":m["revision"],"fingerprint":r["fingerprint"],"review_id":r["review_id"]}

def validate_plan(plan,s,m):
    ob.keys(plan,("schema_version","operator","build","fixture","seed","variant","fields","actors","states","actions","initial","max_steps","minutes","allow_writes"))
    require(type(plan["schema_version"]) is int and plan["schema_version"]==1,"Unknown plan schema")
    for k in ("operator","build","fixture"):ob.alias(plan[k])
    integer(plan["max_steps"],1,MAX_STEPS);integer(plan["minutes"],1,30)
    require(type(plan["allow_writes"]) is bool,"Explicit write mode required")
    core.safe_project(s["project"])
    accounts={x["id"]:x for x in s["project"]["accounts"]};apps={x["id"]:x for x in s["project"]["applications"]}
    data=synthetic(plan["fields"],plan["seed"],plan["variant"])
    actors=index(plan["actors"],8);states=index(plan["states"],80);actions=index(plan["actions"],120)
    require(actors and states and actions and plan["initial"] in states,"Plan requires initial state, actors and actions")
    from auth_session import auth_mode
    used_accounts=set()
    for aid,a in actors.items():
        ob.keys(a,("id","account","identity_path","identity_selector","identity_text"))
        ac=accounts.get(a["account"]);require(ac and a["account"] not in used_accounts,"Actor needs unique configured account")
        used_accounts.add(a["account"])
        require(auth_mode(ac) in ("anonymous","session"),"Use anonymous synthetic account or approved account-bound session; form sign-in must be captured separately")
        ob.exact_path(a["identity_path"]);selector(a["identity_selector"]);ob.alias(a["identity_text"])
        require(a["identity_text"]==ac["role"] or auth_mode(ac)=="session","Anonymous role marker must match configured role")
    for sid,state in states.items():
        ob.keys(state,("id","actor","path","probes"))
        require(state["actor"] in actors,"Unknown state actor")
        ob.exact_path(state["path"])
        probes=ob.rows(state["probes"],8);require(bool(probes),"Independent state predicate required")
        for p in probes:
            ob.keys(p,("selector","kind","expected"))
            selector(p["selector"])
            require(p["kind"] in ("text","reference","visible","hidden"),"Unsupported probe")
            if p["kind"]=="text":ob.alias(p["expected"])
            elif p["kind"]=="reference":require(p["expected"] in data and data[p["expected"]].startswith("TH-"),"Probe must refer to generated synthetic reference")
            else:require(p["expected"] is None,"Visibility probe expects null")
    req=bc.requirements_of(s)
    obs={x["id"]:x for x in m["document"]["obligations"]} if m else {}
    for aid,a in actions.items():
        ob.keys(a,("id","from","to","kind","selector","fills","write_path","risk","obligation_ids","requirements","oracle_source","hypothesis"))
        require(a["from"] in states and a["to"] in states,"Unknown action state")
        src,dst=states[a["from"]],states[a["to"]]
        require(a["kind"] in ("navigate","inspect","submit","handoff"),"Unknown action")
        require(a["risk"] in RISK,"Unknown risk")
        private_text(a["hypothesis"],"candidate hypothesis",1000);private_text(a["oracle_source"],"independent expected source",1000)
        require(isinstance(a["requirements"],dict) and bool(a["requirements"]) and all(type(v) is int and req.get(k)==v for k,v in a["requirements"].items()),"Link current requirement revisions")
        bc.refs(a["obligation_ids"],obs,"obligation references",False)
        require(all(a["requirements"].get(k)==v for oid in a["obligation_ids"] for k,v in obs[oid]["requirements"].items()),"Link obligation requirement revisions")
        fills=ob.rows(a["fills"],10)
        if a["kind"] in ("navigate","handoff"):
            require(a["selector"] is None and not fills and a["write_path"] is None,"Navigation/handoff has no click or write")
            require((src["actor"]!=dst["actor"])==(a["kind"]=="handoff"),"Explicit handoff required for actor change")
            if a["kind"]=="handoff":
                require(any(p["kind"]=="reference" for p in src["probes"]) and any(p["kind"]=="reference" for p in dst["probes"]),"Handoff requires shared synthetic reference probes")
                require({p["expected"] for p in src["probes"] if p["kind"]=="reference"} & {p["expected"] for p in dst["probes"] if p["kind"]=="reference"},"Handoff requires same synthetic reference")
        elif a["kind"]=="inspect":
            selector(a["selector"]);require(src["actor"]==dst["actor"] and src["path"]==dst["path"] and not fills and a["write_path"] is None,"Inspect only same-route tab/expander/dialog")
        else:
            require(plan["allow_writes"] and src["actor"]==dst["actor"],"Explicit synthetic submit permission required")
            selector(a["selector"]);ob.exact_path(a["write_path"])
            require(not re.search(r"login|logout|auth|password|token|secret|reset|delete|purge|payment|transfer|withdraw",a["write_path"],re.I),"Unsupported or sensitive write endpoint")
            seen=set()
            for f in fills:
                ob.keys(f,("selector","field"))
                selector(f["selector"]);require(f["field"] in data and f["selector"] not in seen,"Invalid or duplicate fill")
                seen.add(f["selector"])
    # Reject disconnected or unbounded plan topology; cycles are allowed but each edge attempted once.
    reachable={plan["initial"]}
    while True:
        expanded=reachable|{x["to"] for x in actions.values() if x["from"] in reachable}
        if expanded==reachable:break
        reachable=expanded
    require(reachable==set(states) and all(x["from"] in reachable for x in actions.values()),"Unreachable reviewed state")
    return data

def _preview(c,pid,plan):
    s=core.load(c,pid);m,report,ctx=coverage_context(c,pid,s);data=validate_plan(plan,s,m)
    uncovered={x["id"]:x["risk"] for x in report["obligations"] if x["applicability"]=="applicable" and not x["design"]} if report else {}
    scores={}
    for a in plan["actions"]:
        risks=[RISK[a["risk"]]]+[RISK[uncovered[k]] for k in a["obligation_ids"] if k in uncovered]
        scores[a["id"]]={"risk":min(risks),"uncovered":sorted(set(a["obligation_ids"])&set(uncovered))}
    result={"project":pid,"context":ctx,"scope_digest":core.scope_digest(s["project"]),"plan":plan,"data":data,"priorities":scores,
            "coverage_scope_current":bool(report and report["scope_current"]),"note":"Preview only. Reviewed candidate transitions, not exhaustive exploration or approved tests. Exact fixture and write authorization required."}
    return {**result,"token":bc.hash_obj(result)}

def preview(pid,plan):
    with core.db() as c:
        c.execute("BEGIN");tables(c);return _preview(c,pid,plan)

def begin(pid,plan,token,confirm=False,confirm_writes=False):
    require(confirm is True,"Explicit authorized isolated synthetic fixture and manual cleanup confirmation required")
    require(not plan.get("allow_writes") or confirm_writes is True,"Separate synthetic write authorization required")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);ob.no_active(c)
        s=core.load(c,pid)
        from environments import check
        check(c,s,session_check=True)
        require(not c.execute("SELECT 1 FROM runs WHERE status='running'").fetchone() and not c.execute("SELECT 1 FROM discoveries WHERE status='running'").fetchone(),"Finish active local browser jobs",409)
        p=_preview(c,pid,plan);require(token==p["token"],"Plan or coverage context changed; preview again",409)
        if plan["allow_writes"]:
            for row in c.execute("SELECT data FROM explore_runs WHERE project=?",(pid,)):
                prior=json.loads(row["data"])
                require(not (prior["plan"]["allow_writes"] and prior["plan"]["fixture"]==plan["fixture"]),"Write fixture alias already used; operator must independently reset/provision and assign new fixture alias",409)
        run={**p,"id":core.uid(),"created":core.now(),"status":"running","event_count":0,"current_state":None,"in_flight":None,
             "cleanup":"operator-reset-required" if plan["allow_writes"] else "operator-verify-fixture"}
        c.execute("INSERT INTO explore_runs VALUES(?,?,?,?)",(pid,run["id"],"running",core.dump(run)));return run

def load(c,pid,rid):
    row=c.execute("SELECT data FROM explore_runs WHERE project=? AND id=?",(pid,rid)).fetchone()
    require(row is not None,"Exploration not found",404);return json.loads(row["data"])

def save(c,r):
    c.execute("UPDATE explore_runs SET status=?,data=? WHERE project=? AND id=?",(r["status"],core.dump(r),r["project"],r["id"]))

def events(c,pid,rid):
    return [json.loads(x["data"]) for x in c.execute("SELECT data FROM explore_events WHERE project=? AND run=? ORDER BY seq",(pid,rid))]

def check_current(c,r):
    s=core.load(c,r["project"]);_,_,ctx=coverage_context(c,r["project"],s)
    require(ctx==r["context"] and core.scope_digest(s["project"])==r["scope_digest"],"Project or business coverage context changed; stop exploration",409)
    from environments import check
    check(c,s,session_check=False)

def pick(run,history,state):
    used={x["action"] for x in history if x["kind"]=="transition"}
    options=[x for x in run["plan"]["actions"] if x["from"]==state and x["id"] not in used]
    def key(x):
        score=run["priorities"][x["id"]]
        visited={v.get("observed_state") for v in history}
        return (score["risk"],not bool(score["uncovered"]),x["to"] in visited,x["kind"]=="submit",x["id"])
    return min(options,key=key) if options else None

def start_transition(pid,rid,action_id):
    """Durable intent before touching a reviewed target. Never resume/retry an uncertain attempt."""
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);r=load(c,pid,rid)
        require(r["status"]=="running" and r["current_state"] is not None and r["in_flight"] is None,"No eligible active transition or uncertain in-flight action",409)
        check_current(c,r)
        history=events(c,pid,rid);a=pick(r,history,r["current_state"])
        require(a and a["id"]==action_id and len(history)<=r["plan"]["max_steps"],"Transition outside reviewed scheduler or budget")
        r["in_flight"]={"action":action_id,"from":a["from"],"to":a["to"],"kind":a["kind"],"started":core.now()}
        save(c,r);return r["in_flight"]

def record(pid,rid,event):
    """Internal runner ledger only; no arbitrary event ingestion API."""
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);r=load(c,pid,rid);require(r["status"]=="running","Exploration finalized",409)
        context_current=True
        try:check_current(c,r)
        except core.CoreError:context_current=False
        ob.keys(event,("kind","action","expected_state","observed_state","outcome","reason","writes"))
        history=events(c,pid,rid)
        require(event["outcome"] in ("matched","mismatch","blocked","ambiguous") and event["reason"] in ("predicate-match","predicate-mismatch","ambiguous-state","browser-blocked","unexpected-write","deadline","identity-failed"),"Invalid event")
        integer(event["writes"],0,1)
        if event["kind"]=="initial":
            require(not history and event["action"] is None and event["expected_state"]==r["plan"]["initial"] and event["writes"]==0,"Invalid initial state")
        else:
            require(event["kind"]=="transition" and r["current_state"] is not None and len(history)<=r["plan"]["max_steps"],"Transition outside plan or budget")
            a=pick(r,history,r["current_state"])
            require(a and r["in_flight"] and r["in_flight"]["action"]==a["id"] and event["action"]==a["id"] and event["expected_state"]==a["to"] and (not event["writes"] or a["kind"]=="submit"),"Transition must match durable reviewed scheduler intent")
        state_ids={x["id"] for x in r["plan"]["states"]}
        require(event["observed_state"] is None or event["observed_state"] in state_ids,"Unknown observed state")
        if event["outcome"]=="matched":require(event["observed_state"]==event["expected_state"],"Matched requires exact predicate")
        if event["outcome"]!="matched":require(event["observed_state"]!=event["expected_state"],"Invalid nonmatching outcome")
        r["event_count"]+=1
        item={**event,"seq":r["event_count"],"time":core.now(),"context_current":context_current}
        c.execute("INSERT INTO explore_events VALUES(?,?,?,?)",(pid,rid,item["seq"],core.dump(item)))
        r["current_state"]=event["observed_state"] if event["outcome"]=="matched" and context_current else None
        r["in_flight"]=None
        save(c,r);return item

def finish(pid,rid,status,reason):
    require(status in ("completed","blocked","interrupted") and reason in ("frontier-exhausted","step-limit","time-limit","unexpected-state","browser-error","operator-stop","scope-changed","operator-recovery"),"Invalid final status")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);r=load(c,pid,rid);require(r["status"]=="running","Already finalized",409)
        if status=="completed":
            require(r["in_flight"] is None and r["current_state"] is not None,"Cannot complete uncertain exploration",409)
            try:check_current(c,r)
            except core.CoreError:status="interrupted";reason="scope-changed"
        r.update(status=status,stop_reason=reason,finished=core.now());save(c,r);return r

def recover(pid,rid,confirm=False):
    require(confirm is True,"Verify all browser processes stopped and inspect/reset isolated fixture before recovery")
    return finish(pid,rid,"interrupted","operator-recovery")

def listing(pid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid)
        return [json.loads(x["data"]) for x in c.execute("SELECT data FROM explore_runs WHERE project=? ORDER BY rowid DESC",(pid,))]

def findings(run,history):
    actions={x["id"]:x for x in run["plan"]["actions"]}
    seen=set();out=[]
    for event in history:
        if event["kind"]!="transition":continue
        a=actions[event["action"]];seen.add(a["id"])
        typ="observed-path" if event["outcome"]=="matched" else "candidate-defect" if event["outcome"]=="mismatch" else "blocked-or-ambiguous"
        out.append({"id":"EXP-"+bc.hash_obj([run["id"],a["id"],typ])[:24],"action":a["id"],"kind":typ,"risk":a["risk"],"hypothesis":a["hypothesis"],"event_seq":event["seq"],"status":"PROPOSED","obligation_ids":a["obligation_ids"],"requirements":a["requirements"]})
    for a in actions.values():
        if a["id"] not in seen:out.append({"id":"EXP-"+bc.hash_obj([run["id"],a["id"],"unexplored"])[:24],"action":a["id"],"kind":"unexplored","risk":a["risk"],"hypothesis":a["hypothesis"],"event_seq":None,"status":"PROPOSED","obligation_ids":a["obligation_ids"],"requirements":a["requirements"]})
    return sorted(out,key=lambda x:(RISK[x["risk"]],x["kind"],x["id"]))

def detail(pid,rid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid);r=load(c,pid,rid);h=events(c,pid,rid)
        reviews=[json.loads(x["data"]) for x in c.execute("SELECT data FROM explore_reviews WHERE project=? AND run=? ORDER BY rowid",(pid,rid))]
        latest={x["finding_id"]:x for x in reviews};out=findings(r,h)
        for x in out:x["review"]=latest.get(x["id"])
        return {"run":r,"events":h,"findings":out,"counts":dict(Counter(x["kind"] for x in out)),"reviews":reviews,"note":"Exploration evidence only. No canonical test result, defect confirmation or coverage credit."}

def review(pid,rid,b,confirm=False):
    require(confirm is True,"Explicit human finding review required")
    ob.keys(b,("finding_id","previous_review_id","reviewer","decision","reason"))
    ob.alias(b["reviewer"]);private_text(b["reason"],"review rationale",1000)
    require(b["decision"] in ("investigate","propose-test","reject","defer"),"Unknown review decision")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);r=load(c,pid,rid)
        require(r["status"]!="running","Finish exploration before review",409)
        h=events(c,pid,rid);f=next((x for x in findings(r,h) if x["id"]==b["finding_id"]),None);require(f is not None,"Unknown finding",404)
        reviews=[json.loads(x["data"]) for x in c.execute("SELECT data FROM explore_reviews WHERE project=? AND run=? ORDER BY rowid",(pid,rid))]
        old=next((x for x in reversed(reviews) if x["finding_id"]==b["finding_id"]),None)
        require(b["previous_review_id"]==(old["id"] if old else None),"Review changed",409)
        v={**b,"id":core.uid(),"time":core.now(),"context":r["context"],"finding":f}
        c.execute("INSERT INTO explore_reviews VALUES(?,?,?,?)",(pid,rid,v["id"],core.dump(v)));return v

def handoff(pid,rid,confirm_private=False):
    require(confirm_private is True,"Confirm private learning handoff")
    d=detail(pid,rid);require(d["run"]["status"]!="running","Finish exploration first")
    with core.db() as c:
        c.execute("BEGIN");tables(c);r=load(c,pid,rid)
        s=core.load(c,pid);_,_,ctx=coverage_context(c,pid,s)
        current=ctx==r["context"] and core.scope_digest(s["project"])==r["scope_digest"]
    selected=[x for x in d["findings"] if x["review"] and x["review"]["decision"]=="propose-test"]
    actions={a["id"]:a for a in r["plan"]["actions"]};states={s["id"]:s for s in r["plan"]["states"]}
    drafts=[]
    if current and r["status"] in ("completed","blocked"):
        for x in selected:
            if r["status"]=="blocked" and x["kind"]!="candidate-defect":continue
            a=actions[x["action"]];drafts.append({"finding_id":x["id"],"title":"Verify "+a["hypothesis"],"requirements":a["requirements"],"priority":a["risk"].title(),"source_hint":a["oracle_source"],
                  "precondition":states[a["from"]],"action":a,"expected_state":states[a["to"]],"synthetic_data":r["data"],
                  "status":"UNAPPROVED DESIGN CANDIDATE"})
    return {"run":r["id"],"context_current":current,"findings":d["findings"],"draft_candidates":drafts,
            "note":"Use existing independent source, canonical coverage and case draft review; source hints not verified. Historical/interrupted runs do not export draft candidates; blocked runs export reviewed observed mismatch candidates only. No test insertion or approval."}
