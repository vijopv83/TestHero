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
            require(re.fullmatch(r"-?\d{1,12}(?:\.\d{1,6})?",val) or ob.ID.fullmatch(val),"Synthetic number or alias required")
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


def _campaign(c,pid,cid):
    row=c.execute("SELECT data FROM intelligence_campaigns WHERE project=? AND id=?",(pid,cid)).fetchone()
    require(row is not None,"Campaign not found",404);return json.loads(row["data"])

def _fixtures(c,pid,cid):
    return [json.loads(x["data"]) for x in c.execute("SELECT data FROM intelligence_fixtures WHERE project=? AND campaign=? ORDER BY rowid",(pid,cid))]

def _campaign_context(c,pid,camp):
    s=core.load(c,pid);d=_discovery(c,pid,s,camp["discovery"]);_,_,ctx=ex.coverage_context(c,pid,s)
    require(ctx==camp["context"] and bc.hash_obj(d["screens"])==camp["snapshot"],"Campaign evidence changed; replan",409)
    return s

def campaign_preview(pid,b):
    ob.keys(b,("discovery","plan"))
    with core.db() as c:
        c.execute("BEGIN");tables(c);return _campaign_preview(c,pid,b)

def _campaign_preview(c,pid,b):
    s=core.load(c,pid);d=_discovery(c,pid,s,b["discovery"]);p=ex._preview(c,pid,b["plan"])
    # State and reference-entity graph: planned, never inferred state truth.
    plan=b["plan"];actors={x["id"]:x["account"] for x in plan["actors"]}
    nodes=[{"id":x["id"],"kind":"state","actor":x["actor"],"path":x["path"],"confidence":"reviewed-plan-candidate"} for x in plan["states"]]
    entities=[{"id":f["id"],"kind":"synthetic-reference-entity","states":[s["id"] for s in plan["states"] if any(v["kind"]=="reference" and v["expected"]==f["id"] for v in s["probes"])]} for f in plan["fields"] if f["kind"]=="reference"]
    links=[{"from":a["from"],"to":a["to"],"action":a["id"],"kind":a["kind"],"requirements":a["requirements"],"obligation_ids":a["obligation_ids"],"confidence":"planned"} for a in plan["actions"]]
    observed={(x["account"],urlsplit(x["url"]).path,v.get("selector")) for x in d["screens"] for v in x["controls"] if not v.get("frame_path")}
    unobserved=[]
    st={x["id"]:x for x in plan["states"]}
    for a in plan["actions"]:
        src=st[a["from"]]
        if a["selector"] and (actors[src["actor"]],src["path"],a["selector"]) not in observed:unobserved.append(a["id"])
    data={"discovery":b["discovery"],"snapshot":bc.hash_obj(d["screens"]),"context":p["context"],"plan":plan,
          "priorities":p["priorities"],"state_graph":{"nodes":nodes,"entities":entities,"edges":links},"unobserved_action_controls":unobserved,
          "branches":_paths(plan,p["priorities"]),"note":"Candidate paths only; review independently, separate fixture and authorization per branch; no browser activity."}
    return {**data,"token":bc.hash_obj(data)}

def campaign_save(pid,b,token,confirm=False):
    require(confirm is True,"Human campaign review required")
    ob.keys(b,("discovery","plan"))
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);p=_campaign_preview(c,pid,b)
        require(token==p["token"],"Campaign preview changed",409)
        item={**p,"id":core.uid(),"created":core.now(),"project":pid}
        c.execute("INSERT INTO intelligence_campaigns VALUES(?,?,?)",(pid,item["id"],core.dump(item)));return item

def campaign_show(pid,cid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid);camp=_campaign(c,pid,cid);f=_fixtures(c,pid,cid)
        try:_campaign_context(c,pid,camp);current=True
        except core.CoreError:current=False
        done={x["target"] for x in f}
        # Completed observations from exact attached branch runs avoid redundant target proposals.
        for item in f:
            if item.get("run"):
                r=ex.load(c,pid,item["run"])
                done.update(v["action"] for v in ex.events(c,pid,r["id"]) if v["kind"]=="transition")
        next_paths=_paths(camp["plan"],camp["priorities"],done) if current and not any(x["status"]=="reserved" for x in f) else []
        return {"campaign":camp,"fixtures":f,"current":current,"next_branches":next_paths,
                "note":"Attempted edges are not automatically replayed. Fresh independent reset/provision attestation for every branch."}

def reserve_branch(pid,cid,b,confirm=False):
    require(confirm is True,"Explicit human fixture provisioning/reset attestation required")
    ob.keys(b,("target","fixture","seed","variant","reviewer","isolation_reason"))
    ob.alias(b["fixture"]);ob.alias(b["reviewer"]);private_text(b["isolation_reason"],"fixture isolation/reset reference",1000)
    ex.integer(b["seed"],0,2147483647);require(b["variant"] in ex.VARIANTS,"Unknown data variant")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);ob.no_active(c);camp=_campaign(c,pid,cid);_campaign_context(c,pid,camp);f=_fixtures(c,pid,cid)
        require(not any(x["status"]=="reserved" for x in f),"Resolve previous fixture reservation first",409)
        require(not any(x["fixture"]==b["fixture"] or x["seed"]==b["seed"] for x in f),"Use new isolated fixture alias and seed",409)
        done={x["target"] for x in f}
        for item in f:
            if item.get("run"):done.update(x["action"] for x in ex.events(c,pid,item["run"]) if x["kind"]=="transition")
        path=next((x["path"] for x in _paths(camp["plan"],camp["priorities"],done,40) if x["target"]==b["target"]),None)
        require(path is not None,"Target is not eligible next branch")
        plan=branch_plan(camp["plan"],path,b["fixture"],b["seed"],b["variant"])
        preview=ex._preview(c,pid,plan)
        # No aliases already used by another reservation (including another campaign).
        for row in c.execute("SELECT data FROM intelligence_fixtures WHERE project=?",(pid,)):
            prior=json.loads(row["data"]);require(prior["fixture"]!=b["fixture"],"Fixture alias already reserved",409)
        for row in c.execute("SELECT data FROM explore_runs WHERE project=?",(pid,)):
            prior=json.loads(row["data"]);require(prior["plan"]["fixture"]!=b["fixture"],"Fixture alias already used",409)
        item={**b,"id":core.uid(),"path":path,"plan":plan,"preview_token":preview["token"],"status":"reserved","run":None,"created":core.now()}
        c.execute("INSERT INTO intelligence_fixtures VALUES(?,?,?,?)",(pid,cid,item["id"],core.dump(item)))
        return item

def resolve_branch(pid,cid,fid,b,confirm=False):
    require(confirm is True,"Human fixture disposition and cleanup attestation required")
    ob.keys(b,("run","decision","reviewer","cleanup_reason"))
    require(b["decision"] in ("attach","abandon"),"Invalid fixture disposition")
    ob.alias(b["reviewer"]);private_text(b["cleanup_reason"],"cleanup attestation",1000)
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);_campaign(c,pid,cid)
        item=next((x for x in _fixtures(c,pid,cid) if x["id"]==fid),None)
        require(item and item["status"]=="reserved","Fixture no longer reserved",409)
        if b["decision"]=="attach":
            r=ex.load(c,pid,b["run"])
            require(r["status"]!="running" and r["plan"]==item["plan"] and r["token"]==item["preview_token"],"Attach exact completed/stopped branch run")
            for row in c.execute("SELECT data FROM intelligence_fixtures WHERE project=?",(pid,)):
                require(json.loads(row["data"]).get("run")!=r["id"],"Run already attached",409)
        else:
            require(b["run"] is None,"Abandon without a run ID")
            for row in c.execute("SELECT data FROM explore_runs WHERE project=?",(pid,)):
                r=json.loads(row["data"]);require(r["plan"]["fixture"]!=item["fixture"],"Existing run must be attached, not abandoned",409)
        item.update(status="attached" if b["decision"]=="attach" else "abandoned",run=b["run"],disposition=b,finished=core.now())
        c.execute("UPDATE intelligence_fixtures SET data=? WHERE project=? AND campaign=? AND id=?",(core.dump(item),pid,cid,fid));return item

def campaigns(pid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid)
        return [{"id":x["id"],"created":x["created"],"discovery":x["discovery"],"context":x["context"]} for x in (json.loads(r["data"]) for r in c.execute("SELECT data FROM intelligence_campaigns WHERE project=? ORDER BY rowid DESC",(pid,)))]

def _observed_targets(d):
    result=defaultdict(list)
    for s in d["screens"]:
        for v in s["controls"]:
            if v.get("selector") and not v.get("frame_path"):
                result[(s["account"],urlsplit(s["url"]).path,v["selector"])].append(s["id"])
    return result

def _expected_type(kind,value,tolerance):
    require(kind in ("text","value","decimal","count","visible","hidden"),"Unsupported assertion kind")
    if kind in ("text","value"):
        require(isinstance(value,str),"Text/value expectation must be string")
    elif kind=="decimal":
        parse_decimal(value);parse_decimal(tolerance,True)
    elif kind=="count":
        require(type(value) is int and 0<=value<=1000000,"Bounded count required")
    else:require(value is True,"Visibility predicate must explicitly be true")
    if kind!="decimal":require(tolerance is None,"Tolerance only applies to decimal")

def _match_value(kind,actual,expected_value,tolerance):
    if kind=="decimal":
        try:assert_decimal(actual,expected_value,tolerance);return True
        except AssertionError:return False
    if kind=="count":return type(actual) is int and actual==expected_value
    if kind in ("visible","hidden"):return type(actual) is bool and actual==expected_value
    return type(actual) is str and actual==expected_value

def mutation_probe(kind,value,tolerance):
    """Synthetic comparator discrimination only, not application mutation testing."""
    _expected_type(kind,value,tolerance)
    if kind=="decimal":
        from decimal import localcontext
        with localcontext() as ctx:
            ctx.prec=64;d=parse_decimal(value);t=parse_decimal(tolerance,True);delta=t+Decimal("0.01")
            mutations=[format(d+delta,"f"),format(d-delta,"f")]
            # Some extreme decimal values exceed the runner's supported format.
            mutations=[v for v in mutations if re.fullmatch(r"-?\d{1,30}(?:\.\d{1,18})?",v)]
    elif kind=="count":mutations=[value+1]+([value-1] if value else [])
    elif kind in ("visible","hidden"):mutations=[False]
    else:mutations=[value+"-TH-MUTANT",value[:-1] if value else "TH-MUTANT"]
    baseline=_match_value(kind,value,value,tolerance)
    killed=sum(not _match_value(kind,x,value,tolerance) for x in mutations)
    return {"baseline_matches":baseline,"mutants":len(mutations),"killed":killed,"survived":len(mutations)-killed,
            "note":"Comparator-only synthetic faults; not mutation testing of target application or measured test effectiveness."}

def _signature(case):
    # Exact behavioural signature. Retired cases never resurrected; no semantic deduplication.
    return bc.hash_obj({k:case.get(k) for k in ("automation","requirements","expected","oracle_source","steps","setup_steps","cleanup_steps","variables","datasets","oracle_variables","manual_procedure","intelligence_read_only","ui_profile","network_rules","fixture_isolation_reason","audit","generation_data","generation_obligations")})

def _generation(c,pid,b):
    ob.keys(b,("discovery","plan","fields","constraints","max_datasets","scenarios"))
    s=core.load(c,pid);d=_discovery(c,pid,s,b["discovery"]);m,r,ctx=ex.coverage_context(c,pid,s)
    require(m and r["scope_current"],"Current independently reviewed business map required")
    review=bc.last_review(c,pid,m["revision"]);plan=b["plan"];data=ex.validate_plan(plan,s,m)
    # Independently reviewed finite data levels; actual output never supplies these inputs.
    mat=matrix(b["fields"],b["constraints"],b["max_datasets"])
    require(len(core.dump(b))<=2_000_000,"Generation input too large")
    fields={f["id"] for f in b["fields"]};require(not fields & {f["id"] for f in plan["fields"] if f["kind"]=="reference"},"Generated reference fields cannot be overridden")
    obligations={x["id"]:x for x in m["document"]["obligations"]};sources={x["id"]:x for x in m["document"]["sources"]}
    by_ob={x["id"]:x for x in r["obligations"]}
    states={x["id"]:x for x in plan["states"]};actions={x["id"]:x for x in plan["actions"]};actors={x["id"]:x for x in plan["actors"]}
    observed=_observed_targets(d);screens={(x["account"],urlsplit(x["url"]).path) for x in d["screens"]}
    existing={x["id"]:x for x in s["catalog"]["cases"]};signatures={_signature(x):x["id"] for x in existing.values() if x.get("status")=="active"}
    seen=set();results=[];duplicates=[];remaining=[];quality=[]
    specs=ex.index(b["scenarios"],30);require(specs,"At least one reviewed scenario contract required")
    require(len(specs)*len(mat["rows"])<=300,"Batch too large; partition scenarios or datasets")
    for sid,sc in specs.items():
        ob.keys(sc,("id","title","dimension","path","assertions","preconditions","cleanup"))
        title=private_text(sc["title"],"scenario title",180);ob.alias(sc["dimension"])
        for k in ("preconditions","cleanup"):
            require(bool(ob.rows(sc[k],20)),"Explicit "+k+" required")
            for val in sc[k]:private_text(val,k,1000)
        path=bc.refs(sc["path"],actions,"scenario path",False);require(len(path)<=plan["max_steps"],"Path exceeds reviewed action bound")
        order=[plan["initial"]]
        for aid in path:
            a=actions[aid];require(a["from"]==order[-1] and a["to"] not in order,"Noncontiguous or cyclic generation path");order.append(a["to"])
        assertions=ob.rows(sc["assertions"],30);require(assertions,"Independent business assertions required")
        req={};bindings=set();normalized=[]
        # Read-only canonical compiler supports navigation/handoff only; mutations/inspect remain complete manual drafts.
        auto=all(actions[k]["kind"] in ("navigate","handoff") for k in path)
        screen_ids=set()
        for stid in order:
            st=states[stid];ac=actors[st["actor"]]["account"]
            if (ac,st["path"]) not in screens:auto=False
            for probe in st["probes"]:
                key=(ac,st["path"],probe["selector"])
                if key not in observed:auto=False
                else:screen_ids.update(observed[key])
        for stid in order:
            a=actors[states[stid]["actor"]];key=(a["account"],a["identity_path"],a["identity_selector"])
            if key not in observed:auto=False
            else:screen_ids.update(observed[key])
        for x in assertions:
            ob.keys(x,("obligation","component","state","selector","kind","expected","tolerance","source_id"))
            oid=x["obligation"];o=obligations.get(oid)
            require(o and x["component"] in o["components"] and x["state"] in order,"Unknown obligation/component/state")
            require(by_ob[oid]["applicability"]=="applicable" and review["oracles"][oid]["decision"]=="confirmed" and all(review["rules"][k]["decision"]=="verified" for k in o["rule_ids"]),"Applicable reviewed oracle and verified rules required")
            source=sources.get(x["source_id"])
            require(source and x["source_id"] in o["source_ids"] and source["kind"] in ("requirement","contract","policy"),"Use linked independent requirement, contract or policy source")
            require(x["expected"]["source"]==source["reference"],"Expected source must match canonical source reference")
            require(o["requirements"],"Link current requirement revisions")
            for k,v in o["requirements"].items():
                require(bc.requirements_of(s).get(k)==v,"Stale obligation requirement");req[k]=v
            binding=(oid,x["component"]);require(binding not in bindings,"Duplicate obligation component within scenario");bindings.add(binding)
            ex.selector(x["selector"]);st=states[x["state"]];key=(actors[st["actor"]]["account"],st["path"],x["selector"])
            if key not in observed:auto=False
            else:screen_ids.update(observed[key])
            normalized.append(x)
        # Every action's independently reviewed requirement is included; do not drop action dependencies.
        for aid in path:
            req.update(actions[aid]["requirements"])
        priority=min((by_ob[x["obligation"]]["risk"] for x in normalized),key=lambda k:RISK[k])
        for ds in mat["rows"]:
            vals={**data,**ds["values"]}
            exp=[(x,expected(x["expected"],vals)) for x in normalized]
            for x,v in exp:_expected_type(x["kind"],v,x["tolerance"])
            source_text="; ".join(sorted({x["expected"]["source"] for x,v in exp}))
            expected_text="; ".join(f'{x["obligation"]}/{x["component"]}: {x["kind"]} = {json.dumps(v,ensure_ascii=False)}' for x,v in exp)
            cid="TC-INT-"+bc.hash_obj([pid,sid,path,sorted(bindings),ds["values"],data])[:24]
            require(cid not in existing and cid not in seen,"Generated stable case ID already exists; use canonical change review",409);seen.add(cid)
            case={"id":cid,"revision":1,"status":"active","title":title+" ["+ds["id"]+"]","priority":priority.title(),"requirements":req,
                  "expected":expected_text,"oracle_source":source_text,"automation":"automated" if auto else "manual","steps":[],
                  "screen_ids":sorted(screen_ids),"generation_data":vals,"generation_obligations":[list(v) for v in sorted(bindings)]}
            proposed_links=[];procedure={"preconditions":sc["preconditions"]+["Independently provision the isolated synthetic fixture for data "+core.dump(vals)],"steps":[],"cleanup":sc["cleanup"]}
            if auto:
                case["intelligence_read_only"]=True
                # Store procedure as manual guidance alongside automated read-only steps.
                checked_actors=set()
                for i,stid in enumerate(order):
                    st=states[stid];act=actors[st["actor"]];ac=act["account"]
                    if ac not in checked_actors:
                        case["steps"]+=[{"account":ac,"action":"goto","path":act["identity_path"]},{"account":ac,"action":"assert_text","selector":act["identity_selector"],"expected":act["identity_text"]}]
                        checked_actors.add(ac)
                    case["steps"]+=[{"account":ac,"action":"goto","path":st["path"]},{"account":ac,"action":"assert_url","path":st["path"]}]
                    for probe in st["probes"]:
                        step={"account":ac,"selector":probe["selector"],"action":"assert_text" if probe["kind"] in ("text","reference") else "assert_"+probe["kind"]}
                        if probe["kind"]=="text":step["expected"]=probe["expected"]
                        elif probe["kind"]=="reference":step["expected"]=vals[probe["expected"]]
                        case["steps"].append(step)
                    procedure["steps"].append("Navigate as "+ac+" to "+st["path"])
                    for x,value in exp:
                        if x["state"]!=stid:continue
                        step={"account":ac,"action":"assert_"+x["kind"],"selector":x["selector"]}
                        if x["kind"] not in ("visible","hidden"):step["expected"]=value
                        if x["kind"]=="decimal":step["tolerance"]=x["tolerance"]
                        case["steps"].append(step)
                        proposed_links.append({"obligation_id":x["obligation"],"component":x["component"],"case_id":cid,"case_revision":1,"assertion":len(case["steps"]),"datasets":[None],"status":"CANDIDATE"})
                        procedure["steps"].append("Verify "+x["component"]+" against independently sourced "+str(value))
            else:
                for i,stid in enumerate(order):
                    st=states[stid];ac=actors[st["actor"]]["account"]
                    if i==0:procedure["steps"].append("Establish reviewed state "+stid+" as "+ac+" at "+st["path"])
                    else:
                        a=actions[path[i-1]]
                        for f in a["fills"]:procedure["steps"].append("Set "+f["selector"]+" to synthetic "+vals[f["field"]])
                        procedure["steps"].append("As "+actors[states[a["from"]]["actor"]]["account"]+", perform reviewed "+a["kind"]+" "+a["id"]+"; expect "+stid)
                    for probe in st["probes"]:
                        want=vals[probe["expected"]] if probe["kind"]=="reference" else probe["expected"]
                        procedure["steps"].append("Check reviewed state predicate "+probe["selector"]+" "+probe["kind"]+" "+str(want))
                    for x,value in exp:
                        if x["state"]!=stid:continue
                        procedure["steps"].append("Verify "+x["selector"]+" "+x["kind"]+" = "+str(value)+" using "+x["expected"]["source"])
                        proposed_links.append({"obligation_id":x["obligation"],"component":x["component"],"case_id":cid,"case_revision":1,"assertion":"expected","datasets":[None],"status":"CANDIDATE"})
            case["manual_procedure"]=procedure
            core.checked(core.safe_case,case);core.checked(core.validate,s["project"],{"cases":[case]})
            sig=_signature(case)
            if sig in signatures:
                duplicates.append({"candidate":cid,"existing":signatures[sig],"reason":"Exact behavioural signature; review mapping separately","links":proposed_links});continue
            signatures[sig]=cid
            quality.extend({"case_id":cid,"obligation":x["obligation"],"component":x["component"],**mutation_probe(x["kind"],v,x["tolerance"])} for x,v in exp)
            results.append({"case":case,"links":proposed_links,"scenario":sid,"dataset":ds["id"],"synthetic_data":vals,
                            "assertion_specs":normalized,"status":"UNAPPROVED DRAFT","automation_reason":"Observed exact selectors and read-only navigation" if auto else "Manual: mutating/interactive path or missing exact locator evidence"})
    # A proposal is not a canonical mapping. Preserve all outstanding components, including unknown scope.
    proposed={(x["obligation_id"],x["component"]) for row in results for x in row["links"]}
    for o in r["obligations"]:
        if o["applicability"]=="excluded":continue
        for part in o["missing_components"]:
            if (o["id"],part) not in proposed:remaining.append({"obligation":o["id"],"component":part,"risk":o["risk"],"applicability":o["applicability"]})
    pack={"project":pid,"context":ctx,"discovery":b["discovery"],"snapshot":bc.hash_obj(d["screens"]),"spec":b,
          "matrix":mat,"drafts":results,"duplicates":duplicates,"remaining_components":remaining,"quality":quality,
          "note":"Exact validated unapproved drafts; candidate links only. No coverage credit, case persistence, approval or target execution. Comparator faults are not application mutation scores."}
    require(len(core.dump(pack))<=10_000_000,"Generated packet too large")
    return {**pack,"token":bc.hash_obj(pack)}

def generate_preview(pid,b):
    with core.db() as c:
        c.execute("BEGIN");tables(c);return _generation(c,pid,b)

def generate_save(pid,b,token,confirm=False):
    require(confirm is True,"Explicit human exact generation preview review required")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);p=_generation(c,pid,b)
        require(p["token"]==token,"Generation preview changed",409)
        require(p["drafts"],"No distinct draft cases")
        item={**p,"id":core.uid(),"created":core.now()}
        c.execute("INSERT INTO intelligence_batches VALUES(?,?,?)",(pid,item["id"],core.dump(item)));return item

def _batch(c,pid,bid):
    row=c.execute("SELECT data FROM intelligence_batches WHERE project=? AND id=?",(pid,bid)).fetchone()
    require(row is not None,"Generation batch not found",404);return json.loads(row["data"])

def batches(pid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid)
        return [{"id":x["id"],"created":x["created"],"drafts":len(x["drafts"]),"duplicates":len(x["duplicates"]),"context":x["context"]} for x in (json.loads(r["data"]) for r in c.execute("SELECT data FROM intelligence_batches WHERE project=? ORDER BY rowid DESC",(pid,)))]

def batch_show(pid,bid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);s=core.load(c,pid);b=_batch(c,pid,bid);_,_,ctx=ex.coverage_context(c,pid,s)
        reviews=[json.loads(r["data"]) for r in c.execute("SELECT data FROM intelligence_reviews WHERE project=? AND batch=? ORDER BY rowid",(pid,bid))]
        return {"batch":b,"reviews":reviews,"current":ctx==b["context"]}

def batch_review(pid,bid,b,confirm=False):
    require(confirm is True,"Explicit independent test-design review required")
    ob.keys(b,("previous_review_id","reviewer","decisions"))
    ob.alias(b["reviewer"])
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);s=core.load(c,pid);p=_batch(c,pid,bid);_,_,ctx=ex.coverage_context(c,pid,s)
        require(ctx==p["context"],"Batch stale",409)
        require(bc.hash_obj(_discovery(c,pid,s,p["discovery"])["screens"])==p["snapshot"],"Discovery evidence changed",409)
        row=c.execute("SELECT data FROM intelligence_reviews WHERE project=? AND batch=? ORDER BY rowid DESC LIMIT 1",(pid,bid)).fetchone()
        previous=json.loads(row["data"]) if row else None
        require(b["previous_review_id"]==(previous["id"] if previous else None),"Review changed",409)
        ids={x["case"]["id"] for x in p["drafts"]}
        bc.decisions(b["decisions"],ids,{"accept-draft","reject","defer"},"draft")
        for d in b["decisions"].values():private_text(d["reason"],"review reason",1000)
        review={**b,"id":core.uid(),"created":core.now(),"token":p["token"],"context":ctx}
        c.execute("INSERT INTO intelligence_reviews VALUES(?,?,?,?)",(pid,bid,review["id"],core.dump(review)));return review

def export_batch(pid,bid,confirm_private=False):
    require(confirm_private is True,"Confirm private unapproved draft export")
    with core.db() as c:
        c.execute("BEGIN");tables(c);s=core.load(c,pid);b=_batch(c,pid,bid);_,_,ctx=ex.coverage_context(c,pid,s)
        require(ctx==b["context"],"Batch stale; regenerate in current context",409)
        require(bc.hash_obj(_discovery(c,pid,s,b["discovery"])["screens"])==b["snapshot"],"Discovery evidence changed",409)
        row=c.execute("SELECT data FROM intelligence_reviews WHERE project=? AND batch=? ORDER BY rowid DESC LIMIT 1",(pid,bid)).fetchone()
        require(row is not None,"Review batch before exporting")
        r=json.loads(row["data"]);require(r["token"]==b["token"],"Review mismatch",409)
        selected=[x for x in b["drafts"] if r["decisions"][x["case"]["id"]]["decision"]=="accept-draft"]
        require(selected,"No accepted draft design")
        existing={x["id"] for x in s["catalog"]["cases"]}
        require(not existing.intersection(x["case"]["id"] for x in selected),"Case ID now exists; use existing change review",409)
        return {"cases":[x["case"] for x in selected],"candidate_mappings":[v for x in selected for v in x["links"]],
                "provenance":{"batch":bid,"review":r["id"],"context":ctx,"discovery":b["discovery"]},"status":"UNAPPROVED DRAFTS",
                "note":"Import through existing canonical draft workflow; preview/review candidate mappings against imported exact revisions. Human approval and execution separate."}
