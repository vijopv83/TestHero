"""Business-first coverage: versioned private maps, human decisions and deterministic rollups.

The canonical project, case digest, approval and run records remain in core.
No target traffic, model calls, automatic case approval or release authorization.
"""
import hashlib
import json
import re
from collections import Counter, defaultdict
import core
from advanced import variants

SCHEMA = 1
KINDS = {"module": None, "process": "module", "use_case": "process"}
RISKS = {"critical", "high", "medium", "low"}
APPLICABILITY = {"applicable", "excluded", "unknown"}
MAP_DECISIONS = {"adequate", "partial", "weak", "rejected"}
RULE_DECISIONS = {"verified", "unverified", "conflicting"}
MAX_ROWS = 10000
ID = re.compile(r"[A-Za-z0-9_.:-]{1,100}\Z")


def require(ok, message, code=422):
    if not ok:
        raise core.CoreError(code, message)


def hash_obj(value):
    return hashlib.sha256(core.dump(value).encode("utf-8")).hexdigest()


def words(value, field, limit=4000):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit, "Invalid " + field)
    return value.strip()


def identifier(value):
    require(isinstance(value, str) and ID.fullmatch(value), "Invalid stable ID")
    return value


def revision(value):
    require(type(value) is int and value >= 1, "Positive revision required")
    return value


def array(value, field):
    require(isinstance(value, list) and len(value) <= MAX_ROWS, "Invalid list: " + field)
    return value


def indexed(value, field):
    rows = array(value, field)
    out = {}
    for row in rows:
        require(isinstance(row, dict), "Invalid row: " + field)
        key = identifier(row.get("id"))
        require(key not in out, "Duplicate ID in " + field + ": " + key)
        out[key] = row
    return out


def refs(value, allowed, field, nonempty=True):
    rows = array(value, field)
    require(all(isinstance(x, str) for x in rows), "Invalid reference: " + field)
    require((not nonempty or bool(rows)) and len(set(rows)) == len(rows) and set(rows) <= set(allowed),
            "Unknown, empty or duplicate reference: " + field)
    return rows


def check_keys(row, required, optional=()):
    require(isinstance(row, dict) and set(required) <= set(row) <= set(required) | set(optional),
            "Unexpected or missing fields: " + ", ".join(sorted(set(required) - set(row))) if isinstance(row, dict) else "Object required")


def tables(c):
    # Additive lazy migration, inside the existing private database transaction.
    c.execute("CREATE TABLE IF NOT EXISTS bc_maps(project TEXT NOT NULL, revision INTEGER NOT NULL, created TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(project,revision))")
    c.execute("CREATE TABLE IF NOT EXISTS bc_reviews(project TEXT NOT NULL, revision INTEGER NOT NULL, id TEXT NOT NULL, created TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(project,id))")
    c.execute("CREATE TABLE IF NOT EXISTS bc_snapshots(project TEXT NOT NULL, id TEXT NOT NULL, created TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(project,id))")
    c.execute("CREATE INDEX IF NOT EXISTS bc_review_scope ON bc_reviews(project,revision,created)")
    c.execute("CREATE TABLE IF NOT EXISTS bc_gap_reviews(project TEXT NOT NULL, revision INTEGER NOT NULL, id TEXT NOT NULL, gap_key TEXT NOT NULL, created TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(project,id))")


def current(c, pid, rev=None):
    if rev is None:
        row = c.execute("SELECT data FROM bc_maps WHERE project=? ORDER BY revision DESC LIMIT 1", (pid,)).fetchone()
    else:
        row = c.execute("SELECT data FROM bc_maps WHERE project=? AND revision=?", (pid, rev)).fetchone()
    return json.loads(row["data"]) if row else None


def last_review(c, pid, rev):
    row = c.execute("SELECT data FROM bc_reviews WHERE project=? AND revision=? ORDER BY rowid DESC LIMIT 1", (pid, rev)).fetchone()
    return json.loads(row["data"]) if row else None


def cases_of(s):
    return {x["id"]: x for x in s["catalog"]["cases"] if x.get("status") == "active" and not x.get("audit")}


def requirements_of(s):
    return {r["id"]: r["revision"] for r in s["project"]["requirements"]}


def case_digests(s):
    return {k: core.case_digest(s["project"], v) for k, v in cases_of(s).items()}


def fingerprint(s, doc):
    # Case approval and unrelated result collection do not change the fingerprint.
    return hash_obj({"map": doc, "project": s["project"], "cases": case_digests(s)})


def validate_doc(doc, s, old=None):
    """Validate complete proposal and pin references to the current canonical catalogue."""
    check_keys(doc, ("schema_version", "sources", "nodes", "rules", "scenarios", "obligations", "mappings", "unknown_scope", "requirement_exclusions"))
    require(type(doc["schema_version"]) is int and doc["schema_version"] == SCHEMA, "Unsupported coverage schema")
    require(len(core.dump(doc)) <= 5_000_000, "Coverage document too large")
    src = indexed(doc["sources"], "sources")
    nodes = indexed(doc["nodes"], "nodes")
    rules = indexed(doc["rules"], "rules")
    scenarios = indexed(doc["scenarios"], "scenarios")
    obligations = indexed(doc["obligations"], "obligations")
    mappings = indexed(doc["mappings"], "mappings")
    cat = cases_of(s)
    req = requirements_of(s)
    for row in src.values():
        check_keys(row, ("id", "revision", "reference", "version", "kind"))
        revision(row["revision"])
        for k in ("reference", "version"):
            words(row[k], k)
        require(row["kind"] in ("requirement", "contract", "policy", "domain", "observation", "defect", "other"), "Invalid source kind")
    for row in nodes.values():
        check_keys(row, ("id", "revision", "type", "parent_id", "title", "source_ids"))
        revision(row["revision"]); words(row["title"], "node title")
        require(row["type"] in KINDS, "Unknown node type")
        parent = KINDS[row["type"]]
        require((parent is None and row["parent_id"] is None) or
                (parent is not None and row["parent_id"] in nodes and nodes[row["parent_id"]]["type"] == parent),
                "Invalid parent hierarchy")
        refs(row["source_ids"], src, "node sources")
    for row in rules.values():
        check_keys(row, ("id", "revision", "statement", "source_ids"))
        revision(row["revision"]); words(row["statement"], "rule")
        refs(row["source_ids"], src, "rule sources")
    for row in scenarios.values():
        check_keys(row, ("id", "revision", "use_case_ids", "title", "risk", "applicability", "source_ids", "dimensions"))
        revision(row["revision"]); words(row["title"], "scenario title")
        refs(row["use_case_ids"], {k for k,v in nodes.items() if v["type"] == "use_case"}, "use cases")
        refs(row["source_ids"], src, "scenario sources")
        require(row["risk"] in RISKS and row["applicability"] in APPLICABILITY, "Invalid risk/applicability")
        require(isinstance(row["dimensions"], dict), "Dimensions must be an object")
        for k, vals in row["dimensions"].items():
            identifier(k); vals = array(vals, "dimensions")
            require(bool(vals) and all(isinstance(v, str) and 0 < len(v.strip()) <= 200 for v in vals) and len(set(vals)) == len(vals), "Invalid dimension values")
    for row in obligations.values():
        check_keys(row, ("id", "revision", "scenario_id", "expected", "oracle", "source_ids", "rule_ids", "requirements", "components"))
        revision(row["revision"]); words(row["expected"], "expected behavior"); words(row["oracle"], "independent oracle")
        require(row["scenario_id"] in scenarios, "Unknown scenario")
        refs(row["source_ids"], src, "obligation sources")
        refs(row["rule_ids"], rules, "obligation rules", False)
        require(isinstance(row["requirements"], dict) and all(type(v) is int and req.get(k) == v for k,v in row["requirements"].items()), "Unknown or stale requirement revision")
        parts = array(row["components"], "required components")
        require(bool(parts) and len(parts) <= 100, "At least one assertion component required")
        for part in parts: identifier(part)
        require(len(set(parts)) == len(parts), "Duplicate assertion component")
    signatures = set()
    pinned = {}
    for row in mappings.values():
        check_keys(row, ("id", "obligation_id", "component", "case_id", "case_revision", "assertion", "datasets", "rationale"))
        words(row["rationale"], "mapping rationale")
        ob = obligations.get(row["obligation_id"])
        case = cat.get(row["case_id"])
        require(ob is not None and row["component"] in ob["components"], "Unknown obligation/component")
        require(case is not None and type(row["case_revision"]) is int and case["revision"] == row["case_revision"], "Unknown or stale case revision")
        require(all(case.get("requirements", {}).get(k) == v for k,v in ob["requirements"].items()), "Case must link all obligation requirement revisions")
        assertion = row["assertion"]
        if case["automation"] == "manual":
            require(assertion == "expected", "Manual assertion must reference expected outcome")
        else:
            require(type(assertion) is int and 1 <= assertion <= len(case["steps"]) and
                    (str(case["steps"][assertion-1].get("action", "")).startswith("assert_") or case["steps"][assertion-1].get("action")=="api_assert"), "Use a real 1-based test assertion step")
        ds = array(row["datasets"], "mapping datasets")
        require(bool(ds) and all(d is None or isinstance(d,str) for d in ds) and len(set(ds)) == len(ds) and
                set(ds) <= {d for d,_ in variants(case)}, "Unknown or duplicate dataset")
        for dataset in ds:
            sig = (row["obligation_id"], row["component"], row["case_id"], assertion, dataset)
            require(sig not in signatures, "Duplicate assertion mapping/dataset")
            signatures.add(sig)
        pinned[row["id"]] = core.case_digest(s["project"], case)
    for item in array(doc["unknown_scope"], "unknown scope"): words(item, "unresolved scope")
    ex = doc["requirement_exclusions"]
    require(isinstance(ex,dict) and set(ex) <= set(req), "Unknown requirement exclusion")
    for k,v in ex.items():
        check_keys(v, ("revision","reason"))
        require(type(v["revision"]) is int and v["revision"] == req[k], "Stale excluded requirement")
        words(v["reason"], "exclusion reason")
    if old:
        # Stable business identities are retained; supersede rather than silently remove.
        for field in ("sources","nodes","rules","scenarios","obligations"):
            prior = indexed(old["document"][field], field)
            next_rows = indexed(doc[field], field)
            require(set(prior) <= set(next_rows), "Do not delete stable " + field + "; retain history and review applicability")
            for key, prev in prior.items():
                new = next_rows[key]
                require(new["revision"] >= prev["revision"] and (new == prev or new["revision"] > prev["revision"]), "Increment changed " + field + " revision: " + key)
                if field == "nodes":
                    require(new["type"] == prev["type"], "Node type is immutable")
        old_mappings = indexed(old["document"]["mappings"], "mappings")
        for k in set(old_mappings) & set(mappings):
            a,b = old_mappings[k],mappings[k]
            require(all(a[f] == b[f] for f in ("obligation_id","component","case_id")), "Mapping identity cannot be reassigned: " + k)
    return pinned


def proposal(c, pid, doc):
    s = core.load(c, pid)
    old = current(c, pid)
    pins = validate_doc(doc, s, old)
    if old:
        # A removed mapping ID cannot later identify a different semantic link.
        identities={x["id"]:(x["obligation_id"],x["component"],x["case_id"]) for x in doc["mappings"]}
        for row in c.execute("SELECT data FROM bc_maps WHERE project=?",(pid,)):
            prior=json.loads(row["data"])["document"]["mappings"]
            for mapping in prior:
                key=mapping["id"]
                if key in identities:
                    require(identities[key]==(mapping["obligation_id"],mapping["component"],mapping["case_id"]), "Historical mapping identity cannot be reassigned: "+key)
    return {"project": pid, "revision": (old["revision"] if old else 0)+1, "project_version": s["version"],
            "document": doc, "case_digests": pins, "project_digest": hash_obj(s["project"]),
            "requirements": requirements_of(s)}


def preview(pid, doc):
    with core.db() as c:
        c.execute("BEGIN"); tables(c)
        p = proposal(c, pid, doc)
        old = current(c, pid)
        previous = {r["id"] for r in old["document"]["mappings"]} if old else set()
        return {"revision": p["revision"], "project_version": p["project_version"], "token": hash_obj(p),
                "counts": {k: len(doc[k]) for k in ("sources","nodes","rules","scenarios","obligations","mappings")},
                "removed_mapping_ids": sorted(previous - {r["id"] for r in doc["mappings"]}),
                "note": "Draft only; no approval or execution"}


def import_map(pid, doc, token, confirm=False):
    require(confirm is True, "Explicit private draft import confirmation required")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE"); tables(c)
        p = proposal(c,pid,doc)
        require(token == hash_obj(p), "Preview changed; regenerate token", 409)
        p["created"] = core.now()
        c.execute("INSERT INTO bc_maps VALUES(?,?,?,?)",(pid,p["revision"],p["created"],core.dump(p)))
        return {"revision":p["revision"],"status":"DRAFT","note":"No mappings approved"}


def decisions(data, keys, allowed, field):
    require(isinstance(data,dict) and set(data) == set(keys), "Explicit decision for every " + field)
    for value in data.values():
        check_keys(value, ("decision","reason"))
        require(value["decision"] in allowed, "Invalid " + field + " decision")
        words(value["reason"], field + " review reason")
    return data


def review(pid, body, confirm=False):
    require(confirm is True, "Human review confirmation required")
    check_keys(body, ("revision","fingerprint","previous_review_id","reviewer","scope_confirmed","scope_reason","scenarios","rules","oracles","mappings","exclusions"))
    words(body["reviewer"], "reviewer", 120); words(body["scope_reason"], "scope review reason")
    require(type(body["scope_confirmed"]) is bool, "Explicit scope decision required")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE"); tables(c)
        s = core.load(c,pid); m = current(c,pid)
        require(m is not None and type(body["revision"]) is int and m["revision"] == body["revision"], "Map revision changed",409)
        old = last_review(c,pid,m["revision"])
        require(body["previous_review_id"] == (old["id"] if old else None) and body["fingerprint"] == fingerprint(s,m), "Review inputs changed; reload status",409)
        d=m["document"]
        sc=decisions(body["scenarios"],indexed(d["scenarios"],"scenarios"),APPLICABILITY,"scenario")
        rules=decisions(body["rules"],indexed(d["rules"],"rules"),RULE_DECISIONS,"rule")
        oracle=decisions(body["oracles"],indexed(d["obligations"],"obligations"),{"confirmed","unconfirmed"},"oracle")
        mp=decisions(body["mappings"],indexed(d["mappings"],"mappings"),MAP_DECISIONS,"mapping")
        ex=decisions(body["exclusions"],d["requirement_exclusions"],{"accepted","rejected"},"requirement exclusion")
        cur=case_digests(s); req=requirements_of(s)
        obligations=indexed(d["obligations"],"obligations")
        for x in d["mappings"]:
            if mp[x["id"]]["decision"] == "adequate":
                ob=obligations[x["obligation_id"]]
                require(cur.get(x["case_id"]) == m["case_digests"][x["id"]] and
                        all(req.get(k)==v for k,v in ob["requirements"].items()) and
                        oracle[ob["id"]]["decision"]=="confirmed" and
                        all(rules[k]["decision"]=="verified" for k in ob["rule_ids"]) and
                        sc[ob["scenario_id"]]["decision"]=="applicable",
                        "Adequate mapping requires current case, confirmed oracle, verified rules and applicable scenario")
        for k,v in ex.items():
            if v["decision"]=="accepted":
                require(not any(k in ob["requirements"] and sc[ob["scenario_id"]]["decision"]!="excluded" for ob in obligations.values()), "An applicable or unknown obligation cannot have its requirement excluded")
                require(req.get(k)==d["requirement_exclusions"][k]["revision"], "Excluded requirement changed")
        record={**body,"id":core.uid(),"created":core.now()}
        c.execute("INSERT INTO bc_reviews VALUES(?,?,?,?,?)",(pid,m["revision"],record["id"],record["created"],core.dump(record)))
        return {"id":record["id"],"revision":m["revision"],"status":"REVIEWED","note":"Not executable case approval or run authorization"}


def _metric(rows, name):
    if name in ("execution","verified") and any(r[name] is None for r in rows):
        return {"covered":None,"total":len(rows),"percent":None}
    n=sum(r[name] is True for r in rows)
    return {"covered":n,"total":len(rows),"percent":round(100*n/len(rows),2) if rows else None}


def metrics(rows, build):
    out={k:_metric(rows,k) for k in ("design","automation","execution","verified")}
    if not build:
        for k in ("execution","verified"):
            out[k]={"covered":None,"total":len(rows),"percent":None}
    return out


def _latest(c,pid,s,build,wanted):
    """Latest attempt per case/dataset on the exact selected build and profile.

    An incompatible, interrupted or missing latest attempt replaces an older pass.
    """
    if not build:
        return {}
    out={}
    profile=(s.get("managed_environment") or {}).get("profile")
    current_digests=case_digests(s)
    wanted_by_case=defaultdict(list)
    for case_id,ds in wanted: wanted_by_case[case_id].append(ds)
    for row in c.execute("SELECT id,time,status,data FROM runs WHERE project=? ORDER BY time,rowid",(pid,)):
        d=json.loads(row["data"])
        if d.get("build") != build or d.get("environment") != s["project"]["environment"] or d.get("environment_profile") != profile:
            continue
        snap=d.get("snapshot",{})
        snap_cases={x["id"]:x for x in snap.get("catalog",{}).get("cases",[])}
        results=defaultdict(list)
        for result in d.get("results",[]): results[(result.get("id"),result.get("dataset"))].append(result)
        for case_id in set(d.get("selected",[])) & set(wanted_by_case):
            x=snap_cases.get(case_id)
            compatible=bool(x and snap.get("project") and core.case_digest(snap["project"],x)==current_digests[case_id])
            for ds in wanted_by_case[case_id]:
                # Missing dataset in a newer attempt still invalidates an older pass.
                result=[v for v in results[(case_id,ds)] if x and v.get("revision")==x["revision"]]
                out[(case_id,ds)]={"run":row["id"],"compatible":compatible,"complete":row["status"]=="completed",
                                   "result":result[0] if len(result)==1 else None}
    return out


def _evidence(mapping, case, latest, approved):
    attempts=[]
    for ds in mapping["datasets"]:
        e=latest.get((case["id"],ds),{})
        r=e.get("result") or {}
        exercised=False; passed=False
        if approved and e.get("compatible") and e.get("complete"):
            if case["automation"]=="manual":
                exercised=(r.get("method")=="manual" and bool(r.get("evidence_note")) and r.get("status") in ("PASS","FAIL"))
                passed=exercised and r["status"]=="PASS"
            else:
                hits=[st for st in r.get("step_results",[]) if st.get("phase")=="test" and st.get("step")==mapping["assertion"] and st.get("action")==case["steps"][mapping["assertion"]-1]["action"]]
                exercised=len(hits)==1 and hits[0].get("status") in ("PASS","FAIL")
                passed=exercised and hits[0]["status"]=="PASS" and r.get("status")=="PASS"
        attempts.append({"dataset":ds,"run":e.get("run"),"executed":exercised,"verified":passed,
                         "status":r.get("status","NOT RUN") if e.get("compatible") and e.get("complete") else "UNRESOLVED"})
    return all(x["executed"] for x in attempts),all(x["verified"] for x in attempts),attempts


def calculate(c,pid,s,m,review_record,build=None):
    d=m["document"]; cat=cases_of(s); cur=case_digests(s); req=requirements_of(s)
    r=review_record or {}
    scope_current=bool(r and r["fingerprint"]==fingerprint(s,m))
    decisions_of=lambda field,key,default:r.get(field,{}).get(key,{}).get("decision",default)
    nodes=indexed(d["nodes"],"nodes"); sc=indexed(d["scenarios"],"scenarios")
    obs=indexed(d["obligations"],"obligations")
    grouped=defaultdict(list)
    for x in d["mappings"]: grouped[x["obligation_id"]].append(x)
    wanted={(x["case_id"],ds) for x in d["mappings"] if x["case_id"] in cat for ds in x["datasets"]}
    latest=_latest(c,pid,s,build,wanted)
    approved=set(core.valid_approvals(s)) if build else set()
    if build and s.get("managed_environment"):
        from environments import check as check_environment
        try: check_environment(c,s)
        except core.CoreError: approved=set()
    rows=[]; link_rows=[]; gaps=[]
    def gap(kind, oid, risk, detail):
        gaps.append({"type":kind,"id":oid,"risk":risk,"detail":detail})
    for ob in obs.values():
        scenario=sc[ob["scenario_id"]]; risk=scenario["risk"]
        app=decisions_of("scenarios",scenario["id"],"unknown" if scenario["applicability"]=="excluded" else scenario["applicability"])
        stale_req=any(req.get(k)!=v for k,v in ob["requirements"].items())
        oracle_ok=decisions_of("oracles",ob["id"],"unconfirmed")=="confirmed" and all(decisions_of("rules",k,"unverified")=="verified" for k in ob["rule_ids"])
        parts=defaultdict(list); stale=False
        for x in grouped[ob["id"]]:
            case=cat.get(x["case_id"]); decision=decisions_of("mappings",x["id"],"candidate")
            is_stale=stale_req or cur.get(x["case_id"])!=m["case_digests"][x["id"]]
            stale|=is_stale
            adequate=decision=="adequate" and not is_stale and oracle_ok and app=="applicable"
            executed=verified=False; attempts=[]
            if adequate and build:
                executed,verified,attempts=_evidence(x,case,latest,case["id"] in approved)
            link={**x,"decision":decision,"stale":is_stale,"adequate":adequate,"automated":bool(adequate and case["automation"]=="automated"),
                  "executed":executed if build else None,"verified":verified if build else None,"attempts":attempts}
            link_rows.append(link)
            if adequate: parts[x["component"]].append(link)
            if app!="excluded" and (is_stale or decision in ("weak","partial")):
                gap("stale_mapping" if is_stale else decision+"_mapping",ob["id"],risk,x["id"])
        missing=[p for p in ob["components"] if not parts[p]]
        design=app=="applicable" and not missing
        all_links=[l for p in ob["components"] for l in parts[p]]
        automation=design and all(l["automated"] for l in all_links)
        execution=design and all(l["executed"] for l in all_links) if build else None
        verified=design and all(l["verified"] for l in all_links) if build else None
        status=("EXCLUDED" if app=="excluded" else "UNKNOWN" if app=="unknown" else
                "STALE" if stale_req or (missing and stale) else "UNRESOLVED" if not oracle_ok else
                "COVERED" if design else "PARTIAL" if len(missing)<len(ob["components"]) else "MISSING")
        if app!="excluded":
            if app=="unknown": gap("unknown_applicability",ob["id"],risk,"Review scenario applicability")
            elif stale_req: gap("stale_requirement",ob["id"],risk,"Requirement revision changed")
            elif not oracle_ok: gap("unconfirmed_oracle",ob["id"],risk,"Confirm expected outcome and linked rules")
            for part in missing: gap("missing_component",ob["id"],risk,part)
        rows.append({"id":ob["id"],"scenario_id":scenario["id"],"risk":risk,"applicability":app,"status":status,
                     "expected":ob["expected"],"requirements":ob["requirements"],"rule_ids":ob["rule_ids"],
                     "design":design,"automation":automation,"execution":execution,"verified":verified,"missing_components":missing})
    applicable=[x for x in rows if x["applicability"]=="applicable"]
    # Scenario/use-case rollups include empty or unknown children as unresolved, never covered.
    scenario_rows=[]
    for sid,x in sc.items():
        children=[o for o in rows if o["scenario_id"]==sid]
        app=decisions_of("scenarios",sid,"unknown" if x["applicability"]=="excluded" else x["applicability"])
        def complete(key):
            if key in ("execution","verified") and not build: return None
            return app=="applicable" and bool(children) and all(o[key] is True for o in children)
        if app!="excluded" and not children: gap("empty_scenario",sid,x["risk"],"No obligations defined")
        scenario_rows.append({"id":sid,"title":x["title"],"risk":x["risk"],"applicability":app,"use_case_ids":x["use_case_ids"],
                              **{k:complete(k) for k in ("design","automation","execution","verified")}})
    use_rows=[]
    for k,n in nodes.items():
        if n["type"]!="use_case": continue
        children=[x for x in scenario_rows if k in x["use_case_ids"]]
        active=[x for x in children if x["applicability"]!="excluded"]
        app="excluded" if children and not active else "applicable" if any(x["applicability"]=="applicable" for x in active) else "unknown"
        if not children: gap("empty_use_case",k,"high","No scenarios defined")
        use_rows.append({"id":k,"title":n["title"],"applicability":app,**{metric:(None if metric in ("execution","verified") and not build else bool(active) and app=="applicable" and all(x[metric] is True for x in active)) for metric in ("design","automation","execution","verified")}})
    covered_requirements={k for o in rows if o["applicability"]=="applicable" for k,v in o["requirements"].items() if req.get(k)==v}
    excluded_requirements={k for k,v in d["requirement_exclusions"].items() if req.get(k)==v["revision"] and decisions_of("exclusions",k,"rejected")=="accepted" and k not in covered_requirements}
    unrepresented=sorted(set(req)-covered_requirements-excluded_requirements)
    for k in unrepresented: gap("unrepresented_requirement",k,"high","No current applicable obligation or reviewed exclusion")
    for x in d["unknown_scope"]: gap("unknown_scope",None,"high",x)
    mapped={x["case_id"] for x in link_rows if x["adequate"]}
    orphan=sorted(set(cat)-mapped)
    for k in orphan: gap("orphan_case",k,"medium","No adequate current mapping; review purpose")
    unknown_count=sum(x["applicability"]=="unknown" for x in scenario_rows)
    known_scope_complete=bool(scope_current and r.get("scope_confirmed") and not d["unknown_scope"] and not unknown_count and not unrepresented and use_rows and scenario_rows and applicable and not any(g["type"] in ("empty_scenario","empty_use_case") for g in gaps))
    critical=[x for x in applicable if x["risk"] in ("critical","high")]
    # Process and module rollups use unique children, including unresolved children.
    hierarchy={x["id"]:x for x in use_rows}
    for kind in ("process","module"):
        for n in nodes.values():
            if n["type"]!=kind: continue
            children=[hierarchy[k] for k,v in nodes.items() if v["parent_id"]==n["id"] and k in hierarchy]
            active=[x for x in children if x["applicability"]!="excluded"]
            app="excluded" if children and not active else "applicable" if any(x["applicability"]=="applicable" for x in active) else "unknown"
            hierarchy[n["id"]]={"id":n["id"],"title":n["title"],"applicability":app,**{metric:(None if metric in ("execution","verified") and not build else bool(active) and app=="applicable" and all(x[metric] is True for x in active)) for metric in ("design","automation","execution","verified")}}
            if not children: gap("empty_"+kind,n["id"],"high","No child business nodes")
    if any(g["type"] in ("empty_process","empty_module") for g in gaps): known_scope_complete=False
    scope_metrics={"obligations":metrics(applicable,build),"scenarios":metrics([x for x in scenario_rows if x["applicability"]=="applicable"],build),"use_cases":metrics([x for x in use_rows if x["applicability"]=="applicable"],build)}
    for kind in ("module","process"):
        scope_metrics[{"module":"modules","process":"processes"}[kind]]=metrics([v for k,v in hierarchy.items() if nodes[k]["type"]==kind and v["applicability"]=="applicable"],build)
    dimensions={"risk":{}}
    for risk in sorted(RISKS): dimensions["risk"][risk]=metrics([o for o in applicable if o["risk"]==risk],build)
    buckets=defaultdict(lambda:defaultdict(list))
    for o in applicable:
        for key,values in sc[o["scenario_id"]]["dimensions"].items():
            for value in values: buckets[key][value].append(o)
    dimensions.update({k:{v:metrics(items,build) for v,items in vals.items()} for k,vals in buckets.items() if k not in ("risk","rule","requirement")})
    dimensions["rule"]={k:metrics([o for o in applicable if k in o["rule_ids"]],build) for k in indexed(d["rules"],"rules")}
    dimensions["requirement"]={k:metrics([o for o in applicable if k in o["requirements"]],build) for k in req}
    fp=fingerprint(s,m)
    records={}
    for row in c.execute("SELECT data FROM bc_gap_reviews WHERE project=? AND revision=? ORDER BY rowid",(pid,m["revision"])):
        g=json.loads(row["data"]);records[g["gap_key"]]=g
    for g in gaps:
        g["key"]=hash_obj(g)
        previous=records.get(g["key"])
        g["disposition"]=previous if previous and previous["fingerprint"]==fp and previous["coverage_review_id"]==r.get("id") else None
    return {"schema_version":SCHEMA,"project":pid,"revision":m["revision"],"review_id":r.get("id"),"fingerprint":fingerprint(s,m),
            "build":build,"environment":s["project"]["environment"],"profile":(s.get("managed_environment") or {}).get("profile"),
            "scope_current":scope_current,"scope_complete_within_inventory":known_scope_complete,
            "assessment":"READY FOR HUMAN REVIEW" if known_scope_complete and all(x["design"] for x in critical) else "INSUFFICIENT COVERAGE EVIDENCE",
            "metrics":scope_metrics,"dimensions":dimensions,"nodes":d["nodes"],"hierarchy":list(hierarchy.values()),"scenarios":scenario_rows,"use_cases":use_rows,
            "obligations":rows,"mappings":link_rows,"gaps":sorted(gaps,key=lambda x:(["critical","high","medium","low"].index(x["risk"]),x["type"],x["id"] or "")),
            "unrepresented_requirements":unrepresented,"orphan_cases":orphan,
            "unknown_scenarios":unknown_count,"excluded_scenarios":sum(x["applicability"]=="excluded" for x in scenario_rows),
            "note":"Known mapped scope only. No exhaustive discovery, independent deployment attestation or release approval."}


def status(pid,build=None):
    if build is not None: words(build,"build",200)
    with core.db() as c:
        c.execute("BEGIN"); tables(c); s=core.load(c,pid); m=current(c,pid)
        if not m:
            return {"project":pid,"status":"NOT ASSESSED","note":"No business coverage map; existing regression unchanged"}
        return calculate(c,pid,s,m,last_review(c,pid,m["revision"]),build)


def history(pid):
    with core.db() as c:
        c.execute("BEGIN"); tables(c); core.load(c,pid)
        return {"maps":[{"revision":x["revision"],"created":x["created"]} for x in c.execute("SELECT revision,created FROM bc_maps WHERE project=? ORDER BY revision",(pid,))],
                "reviews":[dict(x) for x in c.execute("SELECT id,revision,created FROM bc_reviews WHERE project=? ORDER BY rowid",(pid,))],
                "snapshots":[dict(x) for x in c.execute("SELECT id,created FROM bc_snapshots WHERE project=? ORDER BY rowid",(pid,))],
                "gap_reviews":[dict(x) for x in c.execute("SELECT id,revision,gap_key,created FROM bc_gap_reviews WHERE project=? ORDER BY rowid",(pid,))]}


def show(pid,rev=None):
    with core.db() as c:
        c.execute("BEGIN"); tables(c); core.load(c,pid); m=current(c,pid,rev)
        require(m is not None,"Coverage map not found",404)
        return {"map":m,"review":last_review(c,pid,m["revision"])}


def snapshot(pid,build=None,confirm=False):
    require(confirm is True,"Confirm private snapshot")
    if build is not None: words(build,"build",200)
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE"); tables(c); s=core.load(c,pid); m=current(c,pid)
        require(m is not None,"Coverage map not found",404)
        report=calculate(c,pid,s,m,last_review(c,pid,m["revision"]),build)
        sid=core.uid(); stamp=core.now()
        c.execute("INSERT INTO bc_snapshots VALUES(?,?,?,?)",(pid,sid,stamp,core.dump(report)))
        return {"id":sid,"revision":m["revision"],"created":stamp,"digest":hash_obj(report)}


def stored_snapshot(pid,sid):
    with core.db() as c:
        c.execute("BEGIN"); tables(c); core.load(c,pid)
        row=c.execute("SELECT data FROM bc_snapshots WHERE project=? AND id=?",(pid,sid)).fetchone()
        require(row is not None,"Snapshot not found",404)
        return json.loads(row["data"])


def review_record(pid,rid):
    with core.db() as c:
        c.execute("BEGIN"); tables(c); core.load(c,pid)
        row=c.execute("SELECT data FROM bc_reviews WHERE project=? AND id=?",(pid,rid)).fetchone()
        require(row is not None,"Review not found",404)
        return json.loads(row["data"])


def dispose_gap(pid,body,confirm=False):
    """Review a current gap without changing coverage counts or waiving a gate."""
    require(confirm is True,"Confirm gap disposition")
    check_keys(body,("revision","fingerprint","coverage_review_id","gap_key","previous_disposition_id","reviewer","owner","decision","reason"))
    for key in ("reviewer","owner","reason"): words(body[key],key)
    require(body["decision"] in ("open","planned","accepted-risk"),"Invalid disposition; resolve through evidence and mapping revision")
    with core.db() as c:
        c.execute("BEGIN IMMEDIATE");tables(c);s=core.load(c,pid);m=current(c,pid)
        require(m is not None and m["revision"]==body["revision"],"Map revision changed",409)
        report=calculate(c,pid,s,m,last_review(c,pid,m["revision"]))
        require(report["fingerprint"]==body["fingerprint"] and report["review_id"]==body["coverage_review_id"],"Review changed",409)
        gap=next((g for g in report["gaps"] if g["key"]==body["gap_key"]),None)
        require(gap is not None,"Gap no longer current",409)
        require(body["previous_disposition_id"]==(gap["disposition"] or {}).get("id"),"Gap disposition changed",409)
        record={**body,"id":core.uid(),"created":core.now()}
        c.execute("INSERT INTO bc_gap_reviews VALUES(?,?,?,?,?,?)",(pid,m["revision"],record["id"],body["gap_key"],record["created"],core.dump(record)))
        return record
