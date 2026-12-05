# Fund Administration — DOM-16

Common administrator and fund-house operations across PE, VC, hedge funds, private credit, real estate, infrastructure, fund of funds and multi-strategy structures. Select actual fund-type guidance separately (DOM-02 / DOM-03 where applicable); do not assume their rules transfer. Other structures require approved governing documents and SME validation.

## Discovery and roles
Fund house/entity hierarchy, multiple funds, domicile, currency, governing documents, investor/class/series, service scope, accounting source, staff/fund manager/investor permissions, approvals, reconciliation and reporting. Confirm which actor owns each step.

## Workflow and rule model
Fund setup → investor onboarding → fund-specific dealing/capital activity → accounting/valuation → reconciliation → review/reporting. Select only relevant FA overlays. Confirm actual LPA/offering documents, side letters, allocation, fees, effective dates, precision and approval. Separate operational workflow from accounting system of record. No generic catch-up, NAV or waterfall rule is approved by this pack.

## Screen archetypes and reuse
Fund switcher, fund workspace, investor register, task and approval queue, financial allocation/reconciliation, report library and portal. Operate / Ledger clarity or Controlled workflow; PH-104, PH-108, PH-110, PH-111 are existing example markup only.

## Synthetic fixtures and acceptance
Two synthetic fund types and investor records; verify fund context isolation, role restriction, applicable approved calculation, rejection/retry, reconciliation, date boundary and no data leakage across fund context in the simulated UI. Mock permission is not production security; no live fund accounting validation.

## Evidence and output
Governing documents, administrator SOP, authoritative accounting and integration contracts, applicable regulators and named rule owners. Trace requirement/rule/screen/test; retain unknowns and test actual HTML. See [catalogue](README.md). No new runtime dependency or real credentials.
