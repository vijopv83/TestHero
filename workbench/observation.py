"""P5-P8 local observation ledger and deterministic learning. No model or browser calls."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from urllib.parse import urlsplit
import core
import business_coverage as bc

ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
PATH=re.compile(r"/(?:[A-Za-z][A-Za-z_-]{0,63}/)*[A-Za-z][A-Za-z_-]{0,63}/?\Z|/\Z")
SELECTOR=re.compile(r'#[A-Za-z][A-Za-z_-]{0,63}\Z|\[data-testid="[A-Za-z][A-Za-z_-]{0,63}"\]\Z')
SEMANTICS={
    "view":("access_control","state_visibility"),
    "create":("invalid_input","duplicate","permission","boundary"),
    "edit":("concurrency","validation","permission"),
    "submit":("duplicate","validation","forbidden_transition"),
    "approve":("self_approval","unauthorized_role","duplicate","state_transition"),
    "reject":("mandatory_reason","resubmission","forbidden_transition"),
    "cancel":("reversal","reconciliation","notification","forbidden_transition"),
    "delete":("dependency","permission","referential_integrity"),
    "search":("filter_boundary","tenant_isolation","pagination"),
    "export":("reconciliation","permissions","completeness"),
    "calculate":("independent_oracle","rounding","boundary"),
    "integrate":("timeout","retry","idempotency","reconciliation"),
    "schedule":("date_boundary","duplicate","notification"),
    "reopen":("permission","state_transition","audit_history"),
}
HIGH={"permission","permissions","unauthorized_role","self_approval","tenant_isolation","reversal","reconciliation","independent_oracle","idempotency","forbidden_transition"}
METHODS={"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"}
BUCKETS={"1xx","2xx","3xx","4xx","5xx","other"}
MAX_EVENTS=5000
MAX_SESSIONS=50
require=bc.require

def alias(v):
    require(isinstance(v,str) and ID.fullmatch(v),"Use a synthetic semantic alias (letters, digits, underscore, hyphen)")
    return v

def exact_path(v):
    require(isinstance(v,str) and PATH.fullmatch(v),"Use an explicitly approved static path; no IDs, URL, query or fragment")
    return v

def keys(v,fields):
    require(isinstance(v,dict) and set(v)==set(fields),"Unexpected or missing observation fields")

def rows(v,limit):
    require(isinstance(v,list) and len(v)<=limit,"Invalid or oversized observation list")
    return v

def hash_obj(v):
    return hashlib.sha256(core.dump(v).encode()).hexdigest()

def tables(c):
    c.execute("CREATE TABLE IF NOT EXISTS obs_sessions(project TEXT NOT NULL,id TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id))")
    c.execute("CREATE TABLE IF NOT EXISTS obs_events(project TEXT NOT NULL,session TEXT NOT NULL,seq INTEGER NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,session,seq))")
    c.execute("CREATE TABLE IF NOT EXISTS obs_reviews(project TEXT NOT NULL,id TEXT NOT NULL,candidate TEXT NOT NULL,created TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id))")
    c.execute("CREATE TABLE IF NOT EXISTS obs_journeys(project TEXT NOT NULL,id TEXT NOT NULL,created TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id))")
    c.execute("CREATE INDEX IF NOT EXISTS obs_session_status ON obs_sessions(status)")
    c.execute("CREATE INDEX IF NOT EXISTS obs_review_candidate ON obs_reviews(project,candidate)")

def no_active(c):
    tables(c)
    from auto_explore import no_active as no_explorer
    no_explorer(c)
    require(not c.execute("SELECT 1 FROM obs_sessions WHERE status='running'").fetchone(),"Finish or explicitly recover the active observation session first",409)

def validate_plan(plan,s):
    keys(plan,("schema_version","account","mode","build","operator","minutes","max_events","routes","controls","endpoints"))
    require(type(plan["schema_version"]) is int and plan["schema_version"]==1,"Unsupported observation plan")
    require(plan["mode"] in ("shadow","dual"),"Choose shadow or dual")
    for key in ("account","build","operator"):alias(plan[key])
    require(type(plan["minutes"]) is int and 1<=plan["minutes"]<=60,"Session limit 1–60 minutes")
    require(type(plan["max_events"]) is int and 1<=plan["max_events"]<=MAX_EVENTS,"Event limit 1–5000")
    core.safe_project(s["project"])
    accounts={x["id"]:x for x in s["project"]["accounts"]}
    account=accounts.get(plan["account"])
    require(account is not None,"Configure an explicit synthetic account alias")
    app=next(x for x in s["project"]["applications"] if x["id"]==account["application"])
    from auth_session import auth_mode
    require(auth_mode(account) in ("anonymous","session","form"),"Unsupported authentication")
    rs={};paths=set()
    for r in rows(plan["routes"],100):
        keys(r,("id","path"));alias(r["id"]);exact_path(r["path"])
        require(r["id"] not in rs and r["path"] not in paths,"Duplicate route alias/path")
        rs[r["id"]]=r;paths.add(r["path"])
    require(bool(rs),"At least one explicitly reviewed static route required")
    cs={};selectors=set()
    for r in rows(plan["controls"],300):
        keys(r,("id","route","selector","semantic","event"));alias(r["id"])
        require(r["route"] in rs and r["semantic"] in SEMANTICS and r["event"] in ("click","change","submit"),"Invalid control mapping")
        require(isinstance(r["selector"],str) and SELECTOR.fullmatch(r["selector"]),"Only approved static ID or data-testid selectors supported")
        require(not re.search(r"password|passwd|secret|token|otp|pin|login|username|credential|auth",r["selector"],re.I),"Authentication/sensitive selectors prohibited")
        sig=(r["route"],r["selector"],r["event"])
        require(r["id"] not in cs and sig not in selectors,"Duplicate control mapping")
        cs[r["id"]]=r;selectors.add(sig)
    ep={};matches=set()
    for r in rows(plan["endpoints"],100):
        keys(r,("id","path","method"));alias(r["id"]);exact_path(r["path"])
        require(r["method"] in METHODS,"Invalid endpoint method")
        sig=(r["path"],r["method"])
        require(r["id"] not in ep and sig not in matches,"Duplicate endpoint mapping")
        require(not re.search(r"password|secret|token|otp|login|auth|session|credential",r["path"],re.I),"Authentication endpoints prohibited")
        ep[r["id"]]=r;matches.add(sig)
    # Only the operator-selected app is observable. Config may contain private refs;
    # persist only its digest, not the project object or session storage.
    profile=(s.get("managed_environment") or {}).get("profile")
    vocabulary=hash_obj({"app":app["id"],"role":account["role"],"routes":sorted(rs.values(),key=lambda r:r["id"]),"controls":sorted(cs.values(),key=lambda r:r["id"]),"endpoints":sorted(ep.values(),key=lambda r:r["id"])})
    return {"application":app["id"],"role":account["role"],"environment":s["project"]["environment"],"profile":profile,"vocabulary":vocabulary,
            "configuration_digest":core.scope_digest(s["project"]),"plan_digest":hash_obj(plan)},account,app

def preview(pid,plan):
    with core.db() as c:
        s=core.load(c,pid);meta,_,_=validate_plan(plan,s)
        return {**meta,"project_version":s["version"],"token":hash_obj([pid,s["version"],meta,plan]),
                "note":"Preview only; no navigation or recording. Review static aliases and synthetic scope."}

def begin(pid,plan,token,confirm=False):
    require(confirm is True,"Explicit operator consent and synthetic non-production scope required")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");no_active(c);s=core.load(c,pid)
        from environments import check
        check(c,s,session_check=True)
        meta,_,_=validate_plan(plan,s)
        require(token==hash_obj([pid,s["version"],meta,plan]),"Configuration or plan changed; preview again",409)
        require(not c.execute("SELECT 1 FROM runs WHERE status='running'").fetchone() and not c.execute("SELECT 1 FROM discoveries WHERE status='running'").fetchone(),"Finish existing local browser jobs",409)
        sid=core.uid();data={"id":sid,"project":pid,"created":core.now(),"status":"running","plan":plan,**meta,"event_count":0,
                            "note":"Human-operated synthetic observation; not a test result or proof of intended behaviour."}
        c.execute("INSERT INTO obs_sessions VALUES(?,?,?,?,?)",(pid,sid,"running",data["created"],core.dump(data)))
        return data

def load(c,pid,sid):
    row=c.execute("SELECT data FROM obs_sessions WHERE project=? AND id=?",(pid,sid)).fetchone()
    require(row is not None,"Observation session not found",404)
    return json.loads(row["data"])

def save(c,session):
    c.execute("UPDATE obs_sessions SET status=?,data=? WHERE project=? AND id=?",(session["status"],core.dump(session),session["project"],session["id"]))

def validate_event(event,session):
    require(isinstance(event,dict),"Invalid event")
    kind=event.get("kind")
    plan=session["plan"]
    route_ids={r["id"] for r in plan["routes"]}
    controls={r["id"]:r for r in plan["controls"]}
    endpoints={r["id"]:r for r in plan["endpoints"]}
    if kind=="navigation":
        keys(event,("kind","tab","route"))
        require(event["route"] in route_ids,"Unapproved route alias")
    elif kind=="action":
        keys(event,("kind","tab","route","control","event"))
        ctl=controls.get(event["control"])
        require(ctl and ctl["route"]==event["route"] and ctl["event"]==event["event"],"Unapproved control event")
    elif kind=="response":
        keys(event,("kind","tab","endpoint","bucket"))
        require(event["endpoint"] in endpoints and event["bucket"] in BUCKETS,"Unapproved endpoint response")
    else:
        require(False,"Unknown event type")
    require(type(event["tab"]) is int and 1<=event["tab"]<=4,"Tab outside bounded scope")
    return event

def append(pid,sid,events):
    """Internal recorder-only API. Never expose arbitrary event ingestion over HTTP."""
    rows(events,100)
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);session=load(c,pid,sid)
        require(session["status"]=="running","Session no longer active",409)
        require(session["event_count"]+len(events)<=session["plan"]["max_events"],"Session event limit")
        for event in events:validate_event(event,session)
        for event in events:
            session["event_count"]+=1
            c.execute("INSERT INTO obs_events VALUES(?,?,?,?)",(pid,sid,session["event_count"],core.dump(event)))
        save(c,session)
        return session["event_count"]

def finish(pid,sid,status,reason,counts=None,identity=None):
    require(status in ("completed","interrupted","blocked"),"Invalid observation final status")
    require(reason in ("operator_stop","time_limit","event_limit","browser_closed","setup_failed","capture_failed","operator_recovery","configuration_changed"),"Invalid stop reason")
    counts=counts or {}
    allowed={"unknown_route","unknown_control","blocked_origin","unsupported_frame","untracked_tab","dropped_event"}
    require(set(counts)<=allowed and all(type(v) is int and 0<=v<=1000000 for v in counts.values()),"Invalid diagnostic counts")
    require(identity in (None,"anonymous","verified_session","operator_attested"),"Invalid identity evidence")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);session=load(c,pid,sid)
        require(session["status"]=="running","Session already finalized",409)
        s=core.load(c,pid)
        if core.scope_digest(s["project"])!=session["configuration_digest"]:
            status="interrupted";reason="configuration_changed"
        session.update(status=status,stop_reason=reason,finished=core.now(),diagnostics=counts,identity=identity)
        save(c,session);return session

def recover(pid,sid,confirm_stopped=False):
    require(confirm_stopped is True,"Verify the observer process and browser are stopped before recovery")
    return finish(pid,sid,"interrupted","operator_recovery")

def _events(c,pid,sid):
    return [{"seq":r["seq"],**json.loads(r["data"])} for r in c.execute("SELECT seq,data FROM obs_events WHERE project=? AND session=? ORDER BY seq",(pid,sid))]

def sessions(pid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid)
        return [json.loads(r["data"]) for r in c.execute("SELECT data FROM obs_sessions WHERE project=? ORDER BY rowid DESC",(pid,))]

def detail(pid,sid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid);session=load(c,pid,sid)
        return {"session":session,"events":_events(c,pid,sid)}

def _signatures(session,events):
    control={x["id"]:x for x in session["plan"]["controls"]}
    actions=Counter();edges=Counter();previous={}
    for event in events:
        tab=event["tab"]
        if event["kind"]=="navigation":sig=("route",event["route"])
        elif event["kind"]=="action":sig=("action",event["route"],event["control"],control[event["control"]]["semantic"])
        else:continue
        # Navigation/interaction adjacency, not proof of state changes or causality.
        actions[sig]+=1
        if tab in previous and previous[tab]!=sig:edges[(previous[tab],sig)]+=1
        previous[tab]=sig
    return actions,edges

def candidate_id(session,control,kind):
    return "OBS-"+hash_obj([session["vocabulary"],session["application"],session["role"],session["plan"]["account"],session["environment"],session["profile"],session["configuration_digest"],control["route"],control["id"],kind])[:24]

def suggestions(session,events):
    """Deterministic semantic prompts, not live AI, verified rules, tests or defects."""
    ctl={x["id"]:x for x in session["plan"]["controls"]}
    out={}
    for event in events:
        if event["kind"]!="action":continue
        control=ctl[event["control"]]
        for kind in SEMANTICS[control["semantic"]]:
            key=candidate_id(session,control,kind)
            if key not in out:
                out[key]={"id":key,"kind":kind,"risk":"high" if kind in HIGH else "medium","application":session["application"],"role":session["role"],
                          "route":control["route"],"control":control["id"],"semantic":control["semantic"],
                          "question":"Independently confirm the "+kind.replace("_"," ")+" expectation for "+control["semantic"]+"; what required outcomes, data and negative paths apply?",
                          "status":"PROPOSED","evidence":[]}
            out[key]["evidence"].append({"session":session["id"],"seq":event["seq"]})
    return list(out.values())

def _decision(c,pid,key):
    row=c.execute("SELECT data FROM obs_reviews WHERE project=? AND candidate=? ORDER BY rowid DESC LIMIT 1",(pid,key)).fetchone()
    return json.loads(row["data"]) if row else None

def _learning(c,pid,session_ids):
    selected=rows(session_ids,MAX_SESSIONS)
    require(bool(selected) and all(isinstance(x,str) for x in selected) and len(set(selected))==len(selected),"Select unique sessions")
    s=core.load(c,pid);bc.tables(c);m=bc.current(c,pid)
    current_rev=m["revision"] if m else None
    by={};groups=defaultdict(list);excluded=[];event_budget=0
    for sid in selected:
        session=load(c,pid,sid)
        if session["status"]!="completed" or not session["event_count"]:
            excluded.append({"session":sid,"reason":"Not a completed nonempty session"});continue
        event_budget+=session['event_count']
        require(event_budget<=25000,'Select fewer sessions; maximum 25000 stored events per learning request')
        events=_events(c,pid,sid)
        scope=(session["application"],session["role"],session["environment"],session["profile"],session["vocabulary"],session["configuration_digest"],session["plan"]["account"])
        groups[scope].append(sid)
        for item in suggestions(session,events):
            prior=by.get(item["id"])
            if prior:prior["evidence"].extend(item["evidence"])
            else:by[item["id"]]=item
    for item in by.values():
        decision=_decision(c,pid,item["id"]);item["observations"]=len(item["evidence"])
        item["session_count"]=len({x["session"] for x in item["evidence"]})
        item["review"]=decision
        item["review_current"]=bool(decision and decision["evidence_digest"]==hash_obj(sorted(item["evidence"],key=lambda x:(x["session"],x["seq"]))) and decision["map_revision"]==current_rev)
        item["status"]="REVIEWED CANDIDATE" if item["review_current"] else "PROPOSED"
        item["evidence_digest"]=hash_obj(sorted(item["evidence"],key=lambda x:(x["session"],x["seq"])))
    return {"sessions":selected,"excluded_sessions":excluded,"map_revision":current_rev,
            "groups":[{"application":k[0],"role":k[1],"environment":k[2],"profile":k[3],"vocabulary":k[4],"account":k[6],"sessions":v} for k,v in groups.items()],
            "candidates":sorted(by.values(),key=lambda x:(x["risk"]!="high",-x["session_count"],x["id"])),
            "note":"Observed hypotheses only; no coverage credit, automatic requirement confirmation or executable tests."}

def learn(pid,session_ids):
    with core.db() as c:
        c.execute("BEGIN");tables(c);return _learning(c,pid,session_ids)

def handoff(pid,session_ids):
    """Private review packet for the existing LEARN/MAP/DESIGN workflow, not a new test catalogue."""
    with core.db() as c:
        c.execute("BEGIN");tables(c);result=_learning(c,pid,session_ids)
        m=bc.current(c,pid)
        scenarios=[{"id":x["id"],"revision":x["revision"],"title":x["title"],"risk":x["risk"]} for x in m["document"]["scenarios"]] if m else []
        pending=[x for x in result["candidates"] if not x["review_current"] or x["review"]["decision"] in ("propose-new","defer")]
        selected=set(session_ids)-{x["session"] for x in result["excluded_sessions"]}
        linked_journeys=[j for row in c.execute("SELECT data FROM obs_journeys WHERE project=? ORDER BY rowid",(pid,)) if set((j:=json.loads(row["data"]))["session_ids"])<=selected]
        return {"learning":result,"existing_scenarios":scenarios,"candidate_gap_ids":[x["id"] for x in pending],"reviewed_journeys":linked_journeys,
                "instructions":["Treat observations as as-is only. Independently confirm intended behaviour and applicable source.",
                    "Review candidate gaps and map to current scenarios; derive missing obligations and negative/boundary paths independently.",
                    "Use existing coverage preview/import/review and canonical draft case workflow; never count this packet as coverage, approval or executed evidence."],
                "note":"Private, unapproved proposal inputs; no coverage write or test generation."}

def compare(pid,before,after):
    require(before!=after,"Choose two distinct sessions")
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid)
        a,b=load(c,pid,before),load(c,pid,after)
        require(all(x["status"]=="completed" and x["event_count"] for x in (a,b)),"Compare completed nonempty sessions")
        fields=("application","role","account","environment","profile","vocabulary","configuration_digest")
        # Account is kept in plan, not top-level metadata.
        require(a["plan"]["account"]==b["plan"]["account"] and all(a.get(k)==b.get(k) for k in fields if k!="account"),"Sessions require identical account, scope and capture vocabulary")
        aa,ae=_signatures(a,_events(c,pid,before));ba,be=_signatures(b,_events(c,pid,after))
        def delta(x,y):
            return {"newly_observed":[{"signature":v,"count":y[v]} for v in sorted(set(y)-set(x))],
                    "not_reobserved":[{"signature":v,"count":x[v]} for v in sorted(set(x)-set(y))],
                    "shared":[{"signature":v,"before":x[v],"after":y[v]} for v in sorted(set(x)&set(y))]}
        return {"before":before,"after":after,"builds":[a["plan"]["build"],b["plan"]["build"]],
                "activities":delta(aa,ba),"transitions":delta(ae,be),
                "learning":_learning(c,pid,[before,after]),"note":"Not reobserved never means removed; session duration, operator and sampling differ. No coverage or regression changes."}

def review(pid,body,confirm=False):
    require(confirm is True,"Explicit human learning review required")
    keys(body,("session_ids","candidate_id","evidence_digest","map_revision","previous_review_id","reviewer","decision","reason","scenario_id"))
    alias(body["reviewer"]);bc.words(body["reason"],"review reason",1000)
    require(body["decision"] in ("link-existing","propose-new","reject","defer"),"Invalid learning decision")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);result=_learning(c,pid,body["session_ids"])
        item=next((x for x in result["candidates"] if x["id"]==body["candidate_id"]),None)
        require(item is not None and item["evidence_digest"]==body["evidence_digest"] and result["map_revision"]==body["map_revision"],"Candidate evidence or map revision changed",409)
        prior=item["review"]
        require(body["previous_review_id"]==(prior["id"] if prior else None),"Learning review changed",409)
        if body["decision"]=="link-existing":
            m=bc.current(c,pid)
            require(m and body["scenario_id"] in {x["id"] for x in m["document"]["scenarios"]},"Select a current business scenario")
        else:require(body["scenario_id"] is None,"Scenario ID only for link-existing")
        record={**body,"id":core.uid(),"created":core.now(),"note":"Observation provenance only; no map mutation or coverage approval"}
        c.execute("INSERT INTO obs_reviews VALUES(?,?,?,?,?)",(pid,record["id"],item["id"],record["created"],core.dump(record)))
        return record

def journey(pid,body,confirm=False):
    """Explicit human linking across roles/portals; no raw correlation IDs."""
    require(confirm is True,"Explicit synthetic journey correlation review required")
    keys(body,("alias","session_ids","reviewer","handoffs"))
    alias(body["alias"]);alias(body["reviewer"])
    ids=rows(body["session_ids"],12)
    require(2<=len(ids) and all(isinstance(x,str) for x in ids) and len(set(ids))==len(ids),"Select 2–12 unique ordered sessions")
    handoffs=rows(body["handoffs"],11)
    require(len(handoffs)==len(ids)-1,"Review each adjacent handoff")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);core.load(c,pid)
        ss=[load(c,pid,x) for x in ids]
        require(all(x["status"]=="completed" and x["event_count"] for x in ss),"Journey requires completed nonempty observations")
        require(len({x["role"] for x in ss})>=2,"Cross-role journey needs at least two configured roles")
        require(len({(x["environment"],x["profile"],x["plan"]["build"],x["configuration_digest"]) for x in ss})==1,"Journey needs identical environment, profile, build and configuration")
        for a,b,h in zip(ss,ss[1:],handoffs):
            keys(h,("from_session","to_session","synthetic_correlation_confirmed","outcome","reason"))
            require(a["finished"]<=b["created"] and h["from_session"]==a["id"] and h["to_session"]==b["id"],"Invalid chronological handoff")
            require(h["synthetic_correlation_confirmed"] is True and h["outcome"] in ("observed","unresolved"),"Explicit synthetic handoff correlation required")
            bc.words(h["reason"],"handoff evidence rationale",1000)
        journey_id=core.uid()
        item={"id":journey_id,"created":core.now(),**body,
              "roles":[{"session":x["id"],"role":x["role"],"application":x["application"]} for x in ss],
              "candidate_checks":[{"id":"JNY-"+hash_obj([journey_id,a["id"],b["id"],kind])[:24],"from_session":a["id"],"to_session":b["id"],"kind":kind,"risk":"high","status":"PROPOSED"} for a,b in zip(ss,ss[1:]) for kind in ("unauthorized_handoff","duplicate_handoff","interrupted_handoff","state_reconciliation","tenant_isolation")],
              "note":"Human-attested synthetic correlation; not machine-verified entity identity, state equivalence, or successful end-to-end test"}
        c.execute("INSERT INTO obs_journeys VALUES(?,?,?,?)",(pid,item["id"],item["created"],core.dump(item)))
        return item

def journeys(pid):
    with core.db() as c:
        c.execute("BEGIN");tables(c);core.load(c,pid)
        return [json.loads(x["data"]) for x in c.execute("SELECT data FROM obs_journeys WHERE project=? ORDER BY rowid DESC",(pid,))]
