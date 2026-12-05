# Hedge Funds intelligence pack

**Discovery:** Domicile, fund structure, share classes/series, dealing frequency, cutoffs, NAV source, base currencies, offering documents and fee policy. Ask which apply and record unresolved issues.

**Rule modeling:** Confirm valuation hierarchy, subscriptions/redemptions, gates/lockups, notice, high-water marks, hurdles, crystallization, equalization/series allocations, FX, exposure, liquidity and reconciliation. Avoid assuming PE commitment/capital call rules apply.

**Personas:** Investor, transfer agent, fund accountant, portfolio manager, risk manager, NAV reviewer. Define role-specific tasks, permissions, goals and evidence.

**Minimum scenario families:** Late dealing request, partial redemption/gate, price restatement, high-water mark loss/recovery, FX rounding, fee crystallization, illiquid valuation, NAV signoff and trade reconciliation.

**Research starting points:** AIMA https://www.aima.org/ ; fund offering documents, valuation and fee policies; applicable accounting and regulator sources. These are suggested sources, not a claim that a current rule has been verified. Check effective dates, geography, contract precedence and applicability at use time. Capture exact source/section and date before marking any requirement verified.

**Outputs:** glossary, business rules and exceptions, role matrix, decision tables, synthetic fixtures, expected outcomes, source ledger and expert validation checklist. If another domain applies, combine relevant rules only after resolving conflicts.
**Design profile:** Prefer NAV workbenches, share-class/series context, dealing cut-off queues, reconciliation views, valuation exceptions and risk/exposure dashboards. Use tabular numerals and precise dates/currencies; keep liquidity terms and valuation status visible.


## Screen archetypes and state coverage
- Archetypes: NAV close workbench, dealing/cut-off queue, subscription/redemption review, price/valuation exception, share-class/series allocation, fee crystallization, exposure dashboard and reconciliation.
- States: received, late, eligible, ineligible, pending price, price stale, valuation exception, unreconciled, under review, approved, published, restated, gated, partially redeemed, rejected and cancelled.
- UX rules: surface valuation date, dealing cut-off/time zone, fund/share class/series, base currency, FX rate, price source, high-water mark and reviewer sign-off. Preserve calculation lineage and restatement history.
