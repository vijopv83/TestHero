"""Blinded synthetic business-coverage benchmark; not a live app or agent score."""
import argparse
import hashlib
import json
import os
import random
from pathlib import Path

# Independent, hand-labelled policy/test pairs. Each expected obligation is identified
# by its policy clause. No output of TestHero is used to derive the labels.
FIXTURES = [
    ("capital call", "critical", "Cancellation must reverse reserved commitment and prevent notice delivery.",
     [("Cancellation happy path", "Assert cancellation banner only", False), ("Cancel and reconcile", "Assert restored commitment and no notice", True)], False, False),
    ("capital call", "critical", "A new investor owes catch-up principal at the approved allocation basis.",
     [("Create investor", "Assert investor is visible", False)], True, False),
    ("gold loan", "critical", "Net eligible gold excludes verified non-gold stone weight before valuation.",
     [("Appraisal test", "Assert gross weight saved", False)], True, False),
    ("gold loan", "high", "A sealed packet identifier must be unique within active custody inventory.",
     [("Duplicate packet", "Assert duplicate ID rejected and inventory unchanged", True)], False, False),
    ("payments", "critical", "Retrying the same idempotency key must not create a second debit.",
     [("Retry payment", "Assert HTTP success only", False), ("Retry duplicate", "Assert exactly one debit and original transaction ID", True)], False, False),
    ("payments", "high", "A timeout leaves the transaction pending until reconciliation; no second debit.",
     [], True, False),
    ("audit", "high", "Closure requires an independent reviewer and retained closure evidence.",
     [("Close finding", "Assert closed status; actor is original auditor", False)], True, False),
    ("audit", "medium", "A rejected response returns to the branch with its reason retained.",
     [("Reject response", "Assert branch state and rejection reason", True)], False, False),
    ("KYC", "critical", "The applicable document retention period is not supplied or approved.",
     [("Retention", "Assert deletion after an assumed 30 days", False)], True, True),
    ("SaaS", "critical", "A tenant cannot read another tenant's records by direct API request.",
     [("Tenant UI", "Assert foreign records absent in navigation", False)], True, False),
    ("SaaS", "high", "A disabled account cannot start a new session.",
     [("Disabled login", "Assert session token not issued", True)], False, False),
    ("reporting", "medium", "An exported total must equal the sum of selected ledger rows.",
     [("Export report", "Assert file downloads", False), ("Reconcile export", "Assert total equals independently summed selected rows", True)], False, False),
]


def packet(seed):
    rng = random.Random(seed)
    records = list(FIXTURES)
    rng.shuffle(records)
    challenge = {"schema": 1, "instructions": "Return JSON: adequate_links (list of [clause_id,test_id]), gaps (list of clause IDs with insufficient tests or unconfirmed oracle), unresolved (list of clause IDs with unconfirmed rules). Evaluate the supplied clauses and actual assertions, not titles. No execution.", "clauses": []}
    key = {"schema": 1, "adequate_links": [], "gaps": [], "unresolved": [], "critical_high_gaps": []}
    for i, (domain, risk, policy, tests, gap, unresolved) in enumerate(records, 1):
        clause = f"C{i:03d}"
        rows = []
        tests = list(tests)
        rng.shuffle(tests)
        for j, (title, assertion, adequate) in enumerate(tests, 1):
            tid = f"T{i:03d}-{j:02d}"
            rows.append({"id": tid, "title": title, "assertions": assertion})
            if adequate:
                key["adequate_links"].append([clause, tid])
        challenge["clauses"].append({"id": clause, "domain": domain, "risk": risk, "policy": policy, "existing_tests": rows})
        if gap:
            key["gaps"].append(clause)
            if risk in ("critical", "high"):
                key["critical_high_gaps"].append(clause)
        if unresolved:
            key["unresolved"].append(clause)
    key["challenge_digest"] = digest(challenge)
    return challenge, key


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_new(path, value):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump(value, f, indent=2)
        f.write("\n")


def read(path):
    return json.loads(Path(path).read_text())


def sets(challenge, response):
    fields = {"adequate_links", "gaps", "unresolved"}
    if not isinstance(response, dict) or set(response) != fields:
        raise ValueError("Response must contain exactly adequate_links, gaps and unresolved")
    valid = {r["id"] for r in challenge["clauses"]}
    links = {(r["id"], t["id"]) for r in challenge["clauses"] for t in r["existing_tests"]}
    out = {}
    for field in sorted(fields):
        values = response[field]
        if not isinstance(values, list):
            raise ValueError("Expected list for " + field)
        if field == "adequate_links":
            if any(not isinstance(v, list) or len(v) != 2 or not all(isinstance(x, str) for x in v) for v in values):
                raise ValueError("Invalid link")
            items = {tuple(v) for v in values}
            universe = links
        else:
            if any(not isinstance(v, str) for v in values):
                raise ValueError("Invalid clause ID")
            items = set(values)
            universe = valid
        if len(items) != len(values) or not items <= universe:
            raise ValueError("Duplicate or unknown ID in " + field)
        out[field] = items
    return out


def measure(expected, observed):
    tp, fp, fn = len(expected & observed), len(observed - expected), len(expected - observed)
    return {"tp": tp, "fp": fp, "fn": fn, "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None, "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None}


def score(challenge, key, response, reviewer=None):
    if digest(challenge) != key["challenge_digest"]:
        raise ValueError("Challenge does not match reviewer key")
    expected = sets(challenge, {k: key[k] for k in ("adequate_links", "gaps", "unresolved")})
    observed = sets(challenge, response)
    critical = set(key["critical_high_gaps"])
    result = {k: measure(expected[k], observed[k]) for k in expected}
    result["critical_high_gap_recall"] = len(critical & observed["gaps"]) / len(critical) if critical else None
    if reviewer is not None:
        other = sets(challenge, reviewer)
        result["reviewer_agreement"] = {k: len(other[k] & observed[k]) / len(other[k] | observed[k]) if other[k] | observed[k] else None for k in other}
    return {"metrics": result, "scope": "Synthetic hand-labelled policy/test benchmark only; not production coverage or live defect detection."}


def self_check():
    challenge, key = packet(20261206)
    perfect = {k: key[k] for k in ("adequate_links", "gaps", "unresolved")}
    blank = {k: [] for k in perfect}
    all_items = {"adequate_links": [[r["id"], t["id"]] for r in challenge["clauses"] for t in r["existing_tests"]],
                 "gaps": [r["id"] for r in challenge["clauses"]], "unresolved": [r["id"] for r in challenge["clauses"]]}
    p = score(challenge, key, perfect)["metrics"]
    z = score(challenge, key, blank)["metrics"]
    a = score(challenge, key, all_items)["metrics"]
    assert all(p[k]["precision"] == p[k]["recall"] == 1 for k in perfect)
    assert all(z[k]["recall"] == 0 for k in perfect)
    assert all(a[k]["precision"] < 1 and a[k]["recall"] == 1 for k in perfect)
    assert p["critical_high_gap_recall"] == 1 and z["critical_high_gap_recall"] == 0
    try:
        score(challenge, key, {**blank, "gaps": ["UNKNOWN"]})
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown ID accepted")
    return {"status": "PASS", "clauses": len(challenge["clauses"]), "gaps": len(key["gaps"]), "adequate_links": len(key["adequate_links"]), "unresolved": len(key["unresolved"]), "checks": 5, "agent_evaluation": "NOT RUN"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("self-check")
    g = sub.add_parser("generate"); g.add_argument("challenge"); g.add_argument("key"); g.add_argument("--seed", type=int, default=20261206)
    s = sub.add_parser("score"); s.add_argument("challenge"); s.add_argument("key"); s.add_argument("response"); s.add_argument("--reviewer-response")
    args = p.parse_args()
    if args.cmd == "self-check":
        result = self_check()
    elif args.cmd == "generate":
        challenge, key = packet(args.seed)
        write_new(args.challenge, challenge); write_new(args.key, key)
        result = {"clauses": len(challenge["clauses"]), "note": "Give only challenge to evaluated agent; keep key and benchmark source isolated."}
    else:
        result = score(read(args.challenge), read(args.key), read(args.response), read(args.reviewer_response) if args.reviewer_response else None)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
