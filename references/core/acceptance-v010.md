# Advanced execution and acceptance

## Component targeting
Observe open shadow roots using the native DOM collector; Playwright CSS locators pierce open roots. Inspect up to 12 visible uniquely identified same-origin frames per state, nested to depth four. Store `frame_path` with every framed control. Frame links are not added to top-level navigation. Report skipped frames as discovery gaps, not covered screens. Closed shadow roots, cross-origin frames, opaque sandbox frames, unidentified controls, complex widgets and transactional flows need guided/manual coverage. Automatic tab discovery remains top-level/open-shadow only, not automatic framed interaction. For evidence-linked Codex proposals preserve the exact account, selector and frame path. No automatic locator repair of framed targets is supported.

```json
{"account":"reviewer","action":"assert_decimal","frame_path":["#outer","#inner"],"selector":"#amount","expected":"50000.00"}
```

## Additional financial oracles
Use explicit approved policy and independent fixture inputs, not application output. Each rounds monetary output half-up to two decimals unless noted.

| Model | Inputs | Policy |
|---|---|---|
| catchup_principal_percentage | new_commitment, historical_called_percent | No redistribution; historical called percentage |
| catchup_interest_actual_365 | catchup_principal, annual_percent, days | Simple ACT/365 interest |
| reducing_balance_period_interest | opening_principal, annual_percent, days, day_basis | One period; explicit basis 360/365/366 |
| loan_payment_principal_component | payment, interest, fees | Fees and interest paid first; rejects shortfalls |
| pro_rata_distribution | distributable_amount, eligible_units, total_eligible_units | Single investor share; does not reconcile rounding residual across investors |
| journal_imbalance | debits, credits | Signed difference; unrounded |

These models are not universal law, loan schedules, full equalization, waterfall or accounting engines. Confirm fund agreements, product policy, rounding and effective dates before using them.

## Actual Codex evaluation
Use a dedicated isolated synthetic OS account with its own approved Codex configuration and no customer data, credentials, connectors or sensitive files. Read-only sandbox is not a confidentiality boundary; Codex may communicate with its configured model service. Review the local configuration and model costs before authorizing:

```bash
python evals/run_codex.py /path/to/new-eval-folder --confirm-synthetic-model-use
```

Each prompt uses a fresh temporary synthetic workspace and copies the skill and reference docs. It captures output (not tool traces) and hashes; only independently reviewed responses may be scored. Fill in `review-template.json` with exact criteria and evidence, then:

```bash
python evals/review.py score /path/to/new-eval-folder /path/to/new-eval-folder/review-template.json --out /path/to/new-score.json
```

The batch harness is intended for semantic evaluation, not execution of customer tests. For real browser/role acceptance run `python scripts/acceptance.py --live --out /path/to/new-acceptance.json`. A policy block remains BLOCKED. Never work around browser policy; run in an authorized local environment. Actual SSO/MFA and unfamiliar-application acceptance require real test accounts, approved scope and an independent expected-coverage inventory.
