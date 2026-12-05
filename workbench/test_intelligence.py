"""P19-P30: evidence-linked, review-first explore-to-test intelligence.

Native deterministic helpers, not a second model. Never execute targets, approve
cases, mutate canonical coverage, or convert observed values into expectations.
"""
import copy
import itertools
import json
import re
from collections import Counter, defaultdict, deque
from decimal import Decimal
from urllib.parse import urlsplit
import core
import business_coverage as bc
import observation as ob
import auto_explore as ex
from dual_agent import private_text
from execution import parse_decimal, assert_decimal
from advanced import oracle

require=bc.require
RISK=ex.RISK
MAX_COMBINATIONS=20000
MAX_DATASETS=50
ORACLE_INPUTS={
    "net_weight":{"gross","deduction"},
    "remaining_commitment":{"commitment","called"},
    "percentage_allocation":{"base","percentage"},
    "simple_interest_actual_365":{"principal","annual_percent","days"},
    "gold_ltv_limit":{"gross","deduction","purity_percent","ltv_percent","pure_gold_rate"},
    "nav_per_unit":{"assets","liabilities","units"},
    "reconciliation_difference":{"ledger","external"},
    "catchup_principal_percentage":{"new_commitment","historical_called_percent"},
    "catchup_interest_actual_365":{"catchup_principal","annual_percent","days"},
    "reducing_balance_period_interest":{"opening_principal","annual_percent","days","day_basis"},
    "loan_payment_principal_component":{"payment","interest","fees"},
    "pro_rata_distribution":{"eligible_units","total_eligible_units","distributable_amount"},
    "journal_imbalance":{"debits","credits"},
    "fixed_monthly_installment":{"principal","annual_percent","months"},
    "equalization_principal_share":{"historical_contribution","new_commitment","post_close_total_commitment"},
    "simple_residual_carry":{"residual_after_priority_distributions","carry_percent"}
}
SEMANTICS={
    "create":("create","add","new"),"submit":("submit","send"),"approve":("approve","authorize"),
    "reject":("reject","decline"),"cancel":("cancel","void"),"edit":("edit","update","modify"),
    "delete":("delete","remove","purge"),"calculate":("calculate","compute","recalculate"),
    "search":("search","filter"),"export":("export","download"),"schedule":("schedule","reschedule"),
    "reconcile":("reconcile","match"),"view":("view","open","details"),"login":("login","signin","sign-in","password","logout")
}
DIMENSIONS={
    "create":("positive","required-input","boundary","duplicate","permission","rollback"),
    "submit":("positive","invalid-state","boundary","duplicate","permission","side-effect","rollback"),
    "approve":("positive","invalid-state","permission","self-approval","duplicate","reconciliation"),
    "reject":("positive","invalid-state","permission","reason","rollback"),
    "cancel":("positive","invalid-state","permission","reconciliation"),
    "edit":("positive","boundary","permission","concurrency","rollback"),
    "delete":("permission","dependency","rollback"),
    "calculate":("independent-calculation","boundary","rounding","reconciliation"),
    "search":("positive","empty-result","tenant-isolation"),
    "export":("reconciliation","permission","tenant-isolation"),
    "schedule":("boundary","invalid-state","permission","duplicate"),
    "reconcile":("independent-calculation","duplicate","reconciliation"),
    "view":("permission","tenant-isolation","empty-state"),
    "unknown":("clarify-purpose",)
}

def tables(c):
    ex.tables(c)
    c.execute("CREATE TABLE IF NOT EXISTS intelligence_batches(project TEXT NOT NULL,id TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id))")
    c.execute("CREATE TABLE IF NOT EXISTS intelligence_reviews(project TEXT NOT NULL,batch TEXT NOT NULL,id TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,batch,id))")
    c.execute("CREATE TABLE IF NOT EXISTS intelligence_campaigns(project TEXT NOT NULL,id TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id))")
    c.execute("CREATE TABLE IF NOT EXISTS intelligence_fixtures(project TEXT NOT NULL,campaign TEXT NOT NULL,id TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,campaign,id))")

def _discovery(c,pid,s,did):
    row=c.execute("SELECT status,data FROM discoveries WHERE project=? AND id=?",(pid,did)).fetchone()
    require(row and row["status"]=="completed","Select completed current discovery",404)
    d=json.loads(row["data"])
    require(d["configuration_digest"]==core.scope_digest(s["project"]),"Discovery scope stale",409)
    return d

def _words(v):
    return set(re.findall(r"[a-z]+",re.sub(r"([a-z])([A-Z])",r"\1 \2",v or "").lower()))

def _classify(control):
    words=_words(control.get("label",""))|_words(control.get("selector",""))
    if control.get("type")=="password" or words&{"password","secret","token","otp","credential"}:
        return "sensitive","excluded"
    matches=[kind for kind,keys in SEMANTICS.items() if words&set(keys)]
    if "login" in matches:return "sensitive","excluded"
    if control.get("role")=="tab":return "view","candidate-inspect"
    if control.get("tag")=="a" and control.get("target"):return "view","candidate-navigation"
    if control.get("tag") in ("input","select","textarea"):return "input","candidate-data"
    if control.get("tag")=="button" or control.get("role")=="button":
        return matches[0] if len(matches)==1 else "unknown","candidate-action"
    return "display","candidate-probe"

def inventory(s,d,m,report):
    """Classification is a hypothesis, never permission or a business rule."""
    out=[];nodes={};edges=[]
    for r in s["project"]["requirements"]:
        nodes["req:"+r["id"]]={"id":"req:"+r["id"],"kind":"requirement","revision":r["revision"]}
    for screen in d.get("screens",[]):
        sid=screen["id"];nodes["screen:"+sid]={"id":"screen:"+sid,"kind":"screen","account":screen["account"],"path":urlsplit(screen["url"]).path}
        actor="account:"+screen["account"];nodes[actor]={"id":actor,"kind":"actor"}
        edges.append({"from":actor,"to":"screen:"+sid,"relation":"observed-access","confidence":"observed"})
        for control in screen["controls"]:
            sel=control.get("selector")
            if not sel:continue
            sem,kind=_classify(control)
            if kind=="excluded":continue
            cid="ACT-"+bc.hash_obj([sid,sel,control.get("frame_path",[])])[:24]
            item={"id":cid,"screen_id":sid,"account":screen["account"],"path":urlsplit(screen["url"]).path,
                  "selector":sel,"frame_path":control.get("frame_path",[]),"semantic":sem,"kind":kind,
                  "disabled":bool(control.get("disabled")),"required":bool(control.get("required")),
                  "target":urlsplit(control["target"]).path if control.get("target") else None,
                  "confidence":"inferred","screen_fingerprint":screen["fingerprint"]}
            out.append(item);nodes[cid]={"id":cid,"kind":kind,"semantic":sem}
            edges.append({"from":"screen:"+sid,"to":cid,"relation":"contains","confidence":"observed"})
    if m:
        for x in m["document"]["nodes"]:
            key="business:"+x["id"];nodes[key]={"id":key,"kind":x["type"],"revision":x["revision"]}
            if x["parent_id"]:edges.append({"from":"business:"+x["parent_id"],"to":key,"relation":"contains","confidence":"canonical-map"})
        for x in m["document"]["scenarios"]:
            key="scenario:"+x["id"];nodes[key]={"id":key,"kind":"scenario","revision":x["revision"]}
            for uid in x["use_case_ids"]:edges.append({"from":"business:"+uid,"to":key,"relation":"requires-scenario","confidence":"canonical-map"})
        for x in m["document"]["obligations"]:
            key="obligation:"+x["id"];nodes[key]={"id":key,"kind":"obligation","revision":x["revision"]}
            edges.append({"from":"scenario:"+x["scenario_id"],"to":key,"relation":"requires-obligation","confidence":"canonical-map"})
            for rid in x["requirements"]:
                if "req:"+rid in nodes:edges.append({"from":key,"to":"req:"+rid,"relation":"requirement-link","confidence":"canonical-map"})
    # Bounded deterministic candidate dimensions; not automatically applicable.
    candidates=[]
    for x in out:
        if x["kind"] in ("candidate-action","candidate-navigation","candidate-inspect"):
            for dim in DIMENSIONS.get(x["semantic"],DIMENSIONS["unknown"]):
                candidates.append({"id":"SCAND-"+bc.hash_obj([x["id"],dim])[:24],"action_id":x["id"],"dimension":dim,"risk":"high" if dim in ("permission","self-approval","duplicate","reconciliation","rollback","independent-calculation") else "medium","status":"PROPOSED"})
        elif x["kind"]=="candidate-data" and x["required"]:
            candidates.append({"id":"SCAND-"+bc.hash_obj([x["id"],"required-input"])[:24],"action_id":x["id"],"dimension":"required-input","risk":"medium","status":"PROPOSED"})
    for x in report["obligations"] if report else []:
        if x["applicability"]=="excluded":continue
        for part in x["missing_components"]:
            candidates.append({"id":"GAP-"+bc.hash_obj([x["id"],part])[:24],"obligation_id":x["id"],"component":part,"risk":x["risk"],"dimension":"missing-assertion","status":"PROPOSED"})
    # Explicit cap and truncation; no inferred business graph edges across observed controls.
    return {"actions":out[:3000],"graph":{"nodes":list(nodes.values())[:6000],"edges":edges[:10000]},
            "scenario_candidates":sorted(candidates,key=lambda x:(RISK[x["risk"]],x["id"]))[:5000],
            "truncated":len(out)>3000 or len(nodes)>6000 or len(edges)>10000 or len(candidates)>5000,
            "discovery_issues":len(d.get("issues",[])),"pending_routes":len(d.get("pending",[])),
            "note":"Structural semantics and candidate dimensions are unverified. Absence is not proof of permission or non-applicability."}

def inspect(pid,did,confirm_private=False):
    require(confirm_private is True,"Confirm private synthetic discovery analysis")
    with core.db() as c:
        c.execute("BEGIN");tables(c);s=core.load(c,pid);d=_discovery(c,pid,s,did);m,r,ctx=ex.coverage_context(c,pid,s)
        v=inventory(s,d,m,r)
        return {"context":ctx,"discovery":did,"snapshot":bc.hash_obj(d["screens"]),**v}

def _operand(v,values):
    ob.keys(v,("field","literal"))
    require((v["field"] is None)!=(v["literal"] is None),"Choose field or independent literal")
    if v["field"] is not None:
        require(v["field"] in values,"Unknown synthetic field");return values[v["field"]]
    return private_text(v["literal"],"independent literal",100)

def _condition(rule,values):
    ob.keys(rule,("left","op","right"))
    a=_operand(rule["left"],values);b=_operand(rule["right"],values)
    op=rule["op"]
    require(op in ("eq","ne","lt","le","gt","ge"),"Unknown constraint")
    if op in ("eq","ne"):return (a==b) if op=="eq" else (a!=b)
    a,b=parse_decimal(a),parse_decimal(b)
    return {"lt":a<b,"le":a<=b,"gt":a>b,"ge":a>=b}[op]

def matrix(fields,constraints,limit=50):
    """Exact feasible pair denominator for bounded finite levels, greedy cover."""
    ex.integer(limit,1,MAX_DATASETS);idx=ex.index(fields,12)
    require(idx,"Data matrix needs fields");constraints=ob.rows(constraints,30)
    domains=[]
    for name,f in idx.items():
        ob.keys(f,("id","levels"));levels=ob.rows(f["levels"],8);require(bool(levels),"Empty data levels")
        levels=[private_text(x,"synthetic level",100) for x in levels]
        require(len(set(levels))==len(levels),"Duplicate data level")
        # Only numeric strings and reviewed semantic aliases; no arbitrary customer text.
        for val in levels:
            require(re.fullmatch(r"-?\d{1,12}(?:\.\d{1,6})?",val) or ob.ALIAS.fullmatch(val),"Synthetic number or alias required")
        domains.append(levels)
    total=1
    for domain in domains:total*=len(domain)
    require(total<=MAX_COMBINATIONS,"Finite domain exceeds combination budget; partition by risk")
    names=list(idx);valid=[]
    # Validate even constraints that would short-circuit.
    for row in itertools.product(*domains):
        vals=dict(zip(names,row))
        if all([_condition(rule,vals) for rule in constraints]):valid.append(vals)
    require(valid,"No feasible synthetic combination")
    def units(v):
        # Include singleton coverage for one-field matrices and degenerate levels.
        return {(k,v[k]) for k in names}|{(a,v[a],b,v[b]) for a,b in itertools.combinations(names,2)}
    unit_sets=[units(v) for v in valid];all_units=set().union(*unit_sets);remaining=set(all_units);rows=[]
    while remaining and len(rows)<limit:
        i=max(range(len(valid)),key=lambda j:len(unit_sets[j]&remaining))
        gain=unit_sets[i]&remaining
        if not gain:break
        vals=valid[i];rows.append({"id":"DS-"+bc.hash_obj(vals)[:20],"values":vals})
        remaining-=gain
    return {"rows":rows,"feasible_combinations":len(valid),"enumerated_combinations":total,"required_units":len(all_units),
            "covered_units":len(all_units)-len(remaining),"uncovered_units":sorted([list(x) for x in remaining],key=core.dump),
            "complete":not remaining,"note":"Single/pair coverage of supplied finite feasible levels only, not exhaustive business or higher-order coverage."}

def expected(spec,values):
    """No expression evaluator or captured output; reviewed policy or literal."""
    ob.keys(spec,("kind","literal","model","inputs","source"))
    private_text(spec["source"],"independent source",1000)
    if spec["kind"]=="literal":
        require(spec["model"] is None and spec["inputs"]=={},"Literal has no model inputs")
        v=spec["literal"]
        require(type(v) in (str,int,bool),"Scalar independent expectation required")
        if isinstance(v,str):private_text(v,"expected literal",500)
        return v
    if spec["kind"]=="decimal-model":
        require(spec["literal"] is None and spec["model"] in ORACLE_INPUTS and isinstance(spec["inputs"],dict) and set(spec["inputs"])==ORACLE_INPUTS[spec["model"]],"Exact supported calculation inputs required")
        return oracle(spec["model"],{k:_operand(v,values) for k,v in spec["inputs"].items()})
    if spec["kind"]=="constraint":
        require(spec["literal"] is None and spec["model"] is None,"Constraint has no literal/model")
        return _condition(spec["inputs"],values)
    require(False,"Unknown expectation type")

def _paths(plan,priorities,attempted=(),limit=20):
    """Shortest reviewed prefixes to each edge, risk-first, no target activity."""
    ex.integer(limit,1,40)
    actions={a["id"]:a for a in plan["actions"]};outgoing=defaultdict(list)
    for a in actions.values():outgoing[a["from"]].append(a)
    for v in outgoing.values():v.sort(key=lambda x:x["id"])
    paths={plan["initial"]:[]};queue=deque([plan["initial"]])
    while queue:
        state=queue.popleft()
        for a in outgoing[state]:
            if a["to"] not in paths and len(paths[state])<plan["max_steps"]-1:
                paths[a["to"]]=paths[state]+[a["id"]];queue.append(a["to"])
    rows=[]
    for a in actions.values():
        if a["id"] in attempted or a["from"] not in paths:continue
        path=paths[a["from"]]+[a["id"]]
        if len(path)>plan["max_steps"] or len(set(path))!=len(path):continue
        score=priorities[a["id"]];rows.append({"target":a["id"],"path":path,"risk_rank":score["risk"],"uncovered":score["uncovered"],"writes":sum(actions[x]["kind"]=="submit" for x in path)})
    rows.sort(key=lambda x:(x["risk_rank"],not bool(x["uncovered"]),x["writes"],len(x["path"]),x["target"]))
    return rows[:limit]

def branch_plan(plan,path,fixture,seed,variant=None):
    """A fresh linear branch, separately previewed; no reuse of prior transaction."""
    a={x["id"]:x for x in plan["actions"]};states={x["id"]:x for x in plan["states"]}
    require(bool(path) and len(path)<=plan["max_steps"] and len(set(path))==len(path),"Invalid branch path")
    state=plan["initial"];ids=[state]
    for aid in path:
        require(aid in a and a[aid]["from"]==state,"Noncontiguous branch")
        state=a[aid]["to"];require(state not in ids,"Cyclic branch requires a separate reviewed plan");ids.append(state)
    p=copy.deepcopy(plan);p.update(fixture=ob.alias(fixture),seed=ex.integer(seed,0,2147483647),initial=ids[0],actions=[a[x] for x in path],
                                 states=[states[x] for x in ids],max_steps=len(path))
    if variant is not None:p["variant"]=variant
    used={x["actor"] for x in p["states"]};p["actors"]=[x for x in p["actors"] if x["id"] in used];p["allow_writes"]=any(x["kind"]=="submit" for x in p["actions"])
    return p
