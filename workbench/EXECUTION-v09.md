# TestHero v0.9 — executable oracles and acceptance

## SSO and MFA session reuse (operator only)

Add an account to the project JSON (synthetic example; adapt to the authorized non-production site):

```json
{
  "id": "maker",
  "application": "staff",
  "role": "Maker",
  "auth_mode": "session",
  "session_env": "QA_MAKER_SESSION_FILE",
  "session_check": {
    "path": "/dashboard",
    "selector": "#identity",
    "expected": "QA Maker 01"
  }
}
```

The identity check must identify the exact test account and role, not merely a generic welcome heading. Use synthetic identifiers, not customer data. Session state is credential-equivalent. Do not give it to Codex or commit it.

In a private terminal with `TESTHERO_DB` set to the existing project database, the **operator** runs:

```bash
mkdir -p "$HOME/.testhero-sessions"
chmod 700 "$HOME/.testhero-sessions"
python "$TH/workbench/session_capture.py" "$PID" maker \
  --out "$HOME/.testhero-sessions/maker-01.json" --hours 4 --confirm
export QA_MAKER_SESSION_FILE="$HOME/.testhero-sessions/maker-01.json"
```

Complete SSO/MFA manually in the headed browser. TestHero does not intercept or bypass MFA. Capture requires a successful identity check, saves a new 0600 file, and retains only exact-host cookies and application-origin storage. File binding includes account, application, role, origin and identity check. Local maximum validity is 12 hours; the server may invalidate state earlier. On each new execution context, TestHero verifies identity before running steps. When a session expires, capture a fresh file and update the local environment reference, not the test case. Separate browser contexts are used per case/dataset/account. Refresh tokens, federated parent-domain cookies, IdP cookies, sessionStorage, device-bound credentials and other provider-specific login flows may require custom adapters. Session files are not encrypted by this skill; rely on an approved private filesystem/secret storage and delete them when no longer required. Do not use this mode where policy disallows session export. Cookies cannot isolate ports on the same host; use separate hosts for security-sensitive test environments.

## Bounded nested discovery

Optional project settings (defaults retain v0.8 behavior):

```json
{"auto_interactive": true, "auto_expand": false, "discovery_depth": 5, "discovery_state_budget": 40}
```

The limits are per route per account. `auto_expand` additionally allows eligible expansion/dialog controls. Use only explicitly authorized non-production environments. Forms, arbitrary buttons, transactional submissions, cross-origin links, unobserved routes, complex widgets and frame/shadow DOM interactions remain restricted or require guided/manual testing. Not all SPAs are discoverable. Changes to discovery settings invalidate older scope packets. No source code required.

## Independent computed variables

Add to an automated test case or a Codex workflow draft:

```json
{
  "variables": {"principal": "100000", "rate": "12", "days": "30"},
  "oracle_variables": {
    "interest": {
      "kind": "simple_interest_actual_365",
      "inputs": {"principal": "${principal}", "annual_percent": "${rate}", "days": "${days}"},
      "policy_source": "Approved synthetic ACT/365 simple-interest policy, revision 1"
    }
  },
  "datasets": [{"id": "30-days", "variables": {"days": "30"}}, {"id": "60-days", "variables": {"days": "60"}}],
  "steps": [{"account": "maker", "action": "assert_decimal", "selector": "#interest", "expected": "${interest}", "tolerance": "0.00"}]
}
```

Add normal login/navigation, fixture setup, cleanup, independent requirements and approval before running. Variables are computed once per dataset from fixture variables and literals, never captured application output. Existing `net_weight`, `remaining_commitment`, `percentage_allocation` remain available. New examples: `simple_interest_actual_365` (principal, annual_percent, days), `gold_ltv_limit` (gross, deduction, purity_percent, pure_gold_rate, ltv_percent), `nav_per_unit` (assets, liabilities, units), `reconciliation_difference` (ledger, external). Monetary examples use two decimal places, ROUND_HALF_UP, except reconciliation preserves exact decimal difference. These are illustrative policy-specific formula models, not RBI rules, approved valuation methods, full fund equalization/accounting engines or universal interest conventions. Independently review the input values, formula and rounding policy. Workbench case editor supports the same JSON definitions.

## Acceptance

```bash
python "$TH/scripts/acceptance.py" --live --out acceptance-001.json
```

`--live` authorizes only the bundled disposable local fixture (ports 8765/8766/8870 must be free). A nonzero exit is expected while any gate is FAIL, BLOCKED or NOT RUN. It does not self-certify a release. Browser and domain benchmarks are synthetic; actual customer acceptance requires an independently inventoried target. Run real Codex evaluations separately:

```bash
python "$TH/evals/review.py" prepare agent-eval-001
```

For each generated prompt, run the installed skill in Codex, capture the actual response in `E01.response.txt` etc., and have an independent reviewer record each criterion, evidence and SHA-256 of its response in a copy of `review-template.json`. Set model/version and reviewer. Score:

```bash
python "$TH/evals/review.py" score agent-eval-001 reviewed.json --out evaluation-results.json
```

Do not score an unevaluated scenario as PASS. The reviewer and hashes are audit metadata, not proof that Codex generated the response. No automatic model invocation, no model self-grading. Preserve results separately from skill source.
