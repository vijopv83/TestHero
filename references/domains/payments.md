# Payments and reconciliation

**Actors/entities:** Payer, payee, issuer, acquirer, settlement operator; instruction, authorization, ledger entry, settlement, refund.

**Lifecycle hypothesis:** Initiated → authorized → posted → settled; failed/pending/reversed/disputed paths.

**Candidate invariants:** No duplicate economic effect on replay; debit/credit and settlement control totals reconcile; state transitions traceable.

**High-value scenarios:** Timeout with eventual success, duplicate callback, partial refund, chargeback, missing settlement, fees, value date, cut-off, concurrent debit, failed reversal, reconciliation breaks.

**Source discovery:** Scheme rulebook, processor contract, RBI/NPCI (https://www.npci.org.in/) as applicable. Check exact rail and version.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
