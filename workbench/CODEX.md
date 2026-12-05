# Codex-first TestHero — standalone edition

Codex is the semantic analyst; Python/Playwright is the deterministic executor. Use either the CLI or the local web workbench with the same private SQLite database. No external graph service, skill, model endpoint or MCP integration is supported. Codex itself may require network access and a signed-in account. Never share production passwords, customer data, or browser session state in Codex. Only use approved test environments and synthetic or explicitly approved data.

## Install on macOS / Linux
From the extracted archive directory, install into the user skill directory (if a prior skill exists, back it up first and replace only the skill code; keep project databases separate).

```bash
mkdir -p "$HOME/.agents/skills"
# For first installation only (if destination exists, stop and back it up).
test ! -e "$HOME/.agents/skills/testhero" && cp -R testhero "$HOME/.agents/skills/testhero"
export TH="$HOME/.agents/skills/testhero"
python3 -m venv "$HOME/.venvs/testhero"
source "$HOME/.venvs/testhero/bin/activate"
python -m pip install -r "$TH/starter/webqa/requirements.txt"
# Optional visual UI only: python -m pip install -r "$TH/workbench/requirements.txt"
python -m playwright install chromium
```

In your **private application QA workspace**, set a shared database path:

```bash
mkdir -p .testhero-private
chmod 700 .testhero-private
export TESTHERO_DB="$PWD/.testhero-private/workbench.sqlite3"
# Add .testhero-private/ to .gitignore; never commit database, secrets, auth state or evidence.
python "$TH/workbench/codex_cli.py" init "My QA project"
```

Keep `TESTHERO_DB` set in each shell, including any workbench server and Codex session. Start Codex in the workspace and invoke:

```text
$testhero ONBOARD — I have website URLs and authorized test accounts. Configure a persistent QA project using the Codex-first workflow. Do not execute transactional tests without my approval. Ask for missing login mappings, scope and independent business decisions. Use the local CLI and preserve test IDs and history.
```

You can also start the optional workbench (`python "$TH/workbench/app.py"`) at `http://127.0.0.1:8000`. Both interfaces share the database. Use only one local server; do not restart it during running jobs. The local operator and Codex have the same machine access; approval flags are workflow safeguards, not a security boundary.

## Terminal workflow

Set `PID` to the project ID, `RID` to a completed discovery ID. `project.json` follows `starter/webqa/project.json` but `requirements` may be empty. The runner uses environment-variable credential references and explicit login selectors. Enter secrets in your local shell or secret manager, not the AI prompt or a committed file.

```bash
python "$TH/workbench/codex_cli.py" projects
python "$TH/workbench/codex_cli.py" configure "$PID" project.json
# Operator confirms scope before running. --labels only for reviewed synthetic data.
python "$TH/workbench/codex_cli.py" discover "$PID" --max-pages 15 --labels --confirm
python "$TH/workbench/codex_cli.py" discoveries "$PID"
python "$TH/workbench/codex_cli.py" packet "$PID" "$RID" --out packet.json --confirm
```

In Codex:

```text
$testhero DESIGN — Read packet.json and the relevant domain references. Explain the business and unknowns, propose risk-ranked cases using the exact evidence IDs and supported step actions, write proposal.json using the Codex contract. Do not approve, commit, or execute anything. Where independent expectations are missing, ask me to confirm them.
```

Codex response contract example (replace identifiers with exact values from packet.json):

```json
{
  "format": "testhero-codex-v1",
  "project_id": "<packet project_id>",
  "version": 3,
  "discovery_id": "<packet discovery_id>",
  "snapshot": "<packet snapshot>",
  "workflows": [{
    "id": "account-heading",
    "title": "Approved account module label",
    "expected": "Accounts",
    "question": "Is this the approved label for this role?",
    "screen_ids": ["<observed screen id>"],
    "case": {
      "title": "Verify account module label",
      "priority": "Medium",
      "automation": "automated",
      "steps": [
        {"account": "public:app", "action": "goto", "path": "/"},
        {"account": "public:app", "action": "assert_text", "selector": "#heading", "expected": "Accounts"}
      ]
    }
  }]
}
```

The supported steps and optional case fields are defined in `starter/webqa/execution.py` and `workbench/codex_flow.py`. `setup_steps`, `cleanup_steps`, `variables`, `datasets`, `fixture_isolation_reason`, `manual_steps` and `priority` are optional. Manual cases use an empty executable `steps` array and may include `manual_steps`. New proposal steps must use observed account/selector/route references. Unsupported or dynamic routes may be authored later through the test editor with human review. Preview output contains draft cases and a proposal digest, not approval. The packet omits credential mappings and field values but is not a DLP tool; human review remains mandatory. Do not share the full project export with a model unless approved.

```bash
python "$TH/workbench/codex_cli.py" preview "$PID" "$RID" proposal.json --out preview.json
```

**Human operator:** review every generated step and independent rule. Write `review.json` yourself, copying the digest from `preview.json` and including only confirmed workflows. If an expectation changes, edit `proposal.json` and preview again using a new output file.

```json
{
  "proposal_digest": "<exact preview digest>",
  "decisions": {
    "account-heading": {
      "confirm": true,
      "expected": "Accounts",
      "source": "Approved synthetic business specification, section 2"
    }
  }
}
```

```bash
python "$TH/workbench/codex_cli.py" commit "$PID" "$RID" proposal.json review.json --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" project "$PID"
# Review/edit in the Workbench, or use CLI cases / retire with confirmed review.
# Only the human operator executes this approval, after reviewing the exact case snapshot.
python "$TH/workbench/codex_cli.py" approve "$PID" "$CASE_ID" --reviewer "Human QA" --confirm
python "$TH/workbench/codex_cli.py" run "$PID" --ids "$CASE_ID" --build QA-001 --confirm
python "$TH/workbench/codex_cli.py" runs "$PID"
```

Repeat `run` against future builds with unchanged approved tests (no model call). For changed requirements, increment revisions in the project config, use the existing case edit workflow and reapprove affected cases. `graph PID RID --out graph.json` exports the evidence-to-requirement-to-case relationships. Discovery/run commands execute synchronously and return nonzero when incomplete/non-passing; inspect results, do not interpret exit code alone as business correctness. If you interrupt the process, inspect jobs, verify no affected process is running, then explicitly invoke `codex_cli.py recover PID --confirm-stopped`. Recovery marks jobs interrupted, not passed; verify cleanup.

Automatic interactive discovery is opt-in: `auto_interactive:true` enables bounded tabs; `auto_expand:true` additionally enables explicit ARIA expander/dialog buttons. Both can have GET side effects; authorize only disposable QA environments. The crawler follows links observed in these states, at most ten interactive attempts per route, depth two. Guided discovery accepts safe exact ID/name/testid/aria-label selectors. It cannot exhaust arbitrary complex SPAs, dynamic routes, iframe, SSO, MFA or custom widgets. Do not bypass policy when blocked.

## Acceptance and evaluations

```bash
cd "$TH/workbench"
python -m unittest discover -s tests -p 'test_*.py' -v
python tests/browser_v08.py
python tests/browser_live_v6.py
python tests/browser_smoke.py
```

`browser_v08.py` validates the compiler with a synthetic proposal and real in-memory Chromium elements. Live tests exercise actual HTTP and require local browser navigation permission. The actual Codex session, business understanding accuracy, and live browser tests must be verified separately; do not call a fixture or a mocked proposal a real agent evaluation.

OpenAI reference: [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills) (Codex `$` skill invocation, project skill folder, and structured output evaluation). The user's Codex session is the model; no nested `codex exec` or paid secondary API is required by TestHero.

Run `python tests/browser_live_v08.py` for the full local fixture chain: URL-only authenticated discovery, evidence-linked synthetic workflow proposal, simulated human decisions, approval, and two deterministic cross-portal reruns. This uses a known fixture proposal, not actual model inference. The script reports BLOCKED with a nonzero status if discovery fails.

## v0.9 execution extension
See [EXECUTION-v09.md](EXECUTION-v09.md) for account-bound operator-completed SSO/MFA session capture, deeper bounded same-route discovery, executable independent domain oracles, and local acceptance plus real-agent evaluation procedures. These extend the v0.8 CLI; existing commands are unchanged.

## v0.10 component-aware workflows and actual evaluation

When a discovered control has `frame_path`, preserve the entire path in every generated step targeting it. Use the advanced JSON editor or the visual frame-path field. Do not use framed targets with legacy single-control draft generation or automated healing. See `../references/core/acceptance-v010.md` for bounds, new business oracles, actual Codex batch capture and independent review commands. Continue to use the ordinary Codex skill directly for application analysis and the reviewed CLI for regression execution.

## Guided first invocation and resume

In a QA workspace, invoke `$testhero GUIDED`. See `../references/core/guided-tester.md`. For direct human terminal onboarding run `python guided.py start --workspace /path/to/qa-workspace`. Set `export TESTHERO_DB=/path/to/qa-workspace/.testhero/workbench.sqlite3` (use your real private path). Run `python guided.py preflight PROJECT_ID --check-browser` before discovery and `python guided.py status PROJECT_ID` to resume. Use this same DB for every existing `codex_cli.py` command and optional Workbench. If using an existing database, keep its original path. Do not write actual passwords into chat, config, test scripts or Git. For forms, unknown selectors can be deferred pending authorized public sign-in page inspection. Guided mode is a human-reviewed state machine, not permission to run or approve tests automatically.

## Business-first coverage (P1–P4)

Use the existing private project database and `python codex_cli.py coverage --help`. The [coverage CLI guide](../references/core/business-coverage-cli.md) documents the draft preview/import, human review, status, gap disposition, impact, snapshot and report commands. Use the default skill workflow automatically for new/changed scope and existing-suite review; no extra prompt is needed. Unchanged approved direct regression stays unchanged. The [Business coverage Workbench and QA Manager binding](../references/core/business-coverage-workbench.md) enforce review, plan and attached assertion evidence for new mapped releases; explicitly scoped diagnostic subsets are permitted with a reason. The [blinded benchmark](../references/core/business-coverage-evaluation.md) measures gap and link precision/recall only after independent response scoring. Runtime and actual agent acceptance pending.

## Shadow and Dual learning (P5–P8)
Use `python codex_cli.py observe --help`. Read the [operator guide](../references/core/observation-learning.md). Preview plans, then have the human explicitly launch and arm the recorder in their terminal; never pipe ARM or pass confirmation for them. Use completed sessions for learn/compare/handoff; link cross-role journeys only after explicit synthetic correlation. Integrate via existing draft map/case commands, no automatic coverage credit or execution. Runtime acceptance remains pending.

## Conversational Dual QA copilot (P9–P12)
Read [Dual copilot](../references/core/dual-copilot.md) and `python codex_cli.py dual --help`. In the active Codex chat, act as the QA conversational partner. Use the human-authorized private session/thread, record actual operator statements, checkpoint, reason, reply naturally, and record grounded assistant drafts. Do not pass human consent/review flags without specific authorization or impersonate the reviewer. Present ranked review actions and independently sourced proposed designs, never approve/execute automatically. No model call from the local UI.

## Intelligent Auto Explore (P13–P18)
Read [the exploration guide](../references/core/auto-explore.md) and use `python codex_cli.py explore --help`. In the active chat use existing discovery and independent business sources to propose a finite state/action graph; review exact synthetic data, independent probes and role/account boundaries. Preview without target traffic. The human starts the reviewed plan in a terminal and separately authorizes any write transition. Do not invent consent or re-run a failed write. Read findings and review candidates; pass private handoff into existing coverage/draft workflow. No external model, arbitrary clicks, automatic approval or execution from the Workbench.

## Explore-to-test intelligence (P19–P30)
Read [test intelligence](../references/core/test-intelligence.md) and use `python codex_cli.py intelligence --help`. Start with authorized discovery and independently reviewed business map, propose explicit scenario contracts and synthetic data constraints, inspect exact draft preview, obtain human batch review and export unapproved cases/candidate mappings. Use existing canonical review/import/approval; do not auto-run, approve or overwrite cases. Only observed read-only paths compile automatically. For branch exploration reserve/attest fresh fixtures and use the native Auto Explore operator terminal. Independent owner key stays private and outside active model context.
