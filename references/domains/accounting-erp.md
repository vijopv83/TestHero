# Accounting, ERP and reporting

**Actors/entities:** Accountant, approver, controller; journal, invoice, GL, subledger, period, report.

**Lifecycle hypothesis:** Capture → validate → approve → post → reconcile → close/report.

**Candidate invariants:** Journal balances under approved accounting model; subledger/control accounts reconcile; period lock and audit trail maintained.

**High-value scenarios:** FX, rounding, accrued/prepaid, reversal, backdating, duplicate invoice, migration opening balance, late event, ETL completeness, drilldown to transactions.

**Source discovery:** Applicable accounting standards, chart of accounts, entity policy and API contract. Confirm reporting basis and currency.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
