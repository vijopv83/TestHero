# v0.12 standalone implementation and verification

## P0 delivery

| ID | Result |
|---|---|
| TH-1201 | Standalone contract in SKILL.md and references/core/standalone.md |
| TH-1202 | Optional second-model adapter, endpoint calls and UI control removed; reviewed Codex import retained |
| TH-1203 | No external graph integration in current instructions or runtime; native graph retained |
| TH-1204 | Native graph with roles, controls, evidence-linked hypotheses, requirements, cases, mapped revisions, provenance and advisory traversal |
| TH-1205 | Framework-neutral core.py; app.py is a loopback UI adapter |
| TH-1206 | CLI, guided wizard and session capture import core directly; UI libraries optional |
| TH-1207 | Internal reference-based specialist routing |
| TH-1208 | Static runtime dependency audit and import-denial checks |
| TH-1209 | Local installer with backup/upgrade safeguards and guided quick start |
| TH-1210 | Database format, approval digests and stable IDs retained; compatibility test with actual v0.11 synthetic database passed |
| TH-1211 | Terminal-only review/export and real Chromium in-memory deterministic runs tested; UI/model imports denied |
| TH-1212 | Consolidated acceptance runner checkpoints each gate; see acceptance-v012.json for actual measured status |

The removed model adapter is an intentional retirement authorized by the standalone requirement. Existing hypotheses and provenance are not deleted. The previous model-protocol test is replaced by a removal/rejection test. The separate operator-only Codex evaluation harness remains for optional independent evaluations, not invoked by the skill. The dependency gate is static and does not constitute an OS sandbox or guarantee model compliance.

Fixed a baseline defect in both local and CI execution: the isolated runner bundle omitted components.py, which execution.py imports. The new isolated-bundle import regression verifies the required module is copied. Explicit operator recovery replaces unsafe implicit reset of running jobs when the UI restarts. Only recover after verifying the processes have stopped; interrupted tests cannot be marked passed.

Existing 109 baseline files retained; all 12 domain packs byte-identical. Actual customer sites not accessed. No GitHub publication. The local UI and CLI share the same database without a schema migration. Installer refuses upgrades when legacy sqlite3 data is still inside the skill installation. Keep project databases, session files and evidence private.

## Verification scope

- Structural validator: zero errors; 22 behavioural scenarios remain planned, not executed here.
- Runtime static audit: 16 inspected Python modules; zero errors; active UI checked separately; excludes synthetic fixture servers, operator-only evaluation and historical reports.
- 3 financial and 80 backend tests passed (including 8 new standalone tests).
- Actual v0.11 synthetic database created by original code and opened by v0.12 CLI: identical project state and approval.
- In-memory Chromium checks exercise deterministic DOM and compiled test execution, not successful live login or backend authorization.
- See consolidated report for exact browser status. Live HTTP navigation is subject to environment policy. Real Codex behaviour and identity-provider authentication cannot be verified in this container.

Release recommendation: not production-ready until live and real-agent gates pass. The implementation intentionally does not add external research tools: use current approved source excerpts and local documents to confirm business/regulatory expectations.

Final consolidated gate totals: {'PASS': 12, 'BLOCKED': 2, 'NOT RUN': 2, 'FAIL': 0}. All eight in-memory browser scripts passed; two live HTTP gates were blocked by browser policy. Actual Codex and SSO/MFA not run.
