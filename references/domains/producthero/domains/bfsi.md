# BFSI intelligence pack

**Discovery:** Institution type, jurisdiction, product, borrower, CBS/LOS/LMS, reporting date, regulator; KYC/CKYC/AML, loans, deposits, gold loans, collections, audit, payments. Ask which apply and record unresolved issues.

**Rule modeling:** Define identity, consent, underwriting, interest and fees, repayment, LTV/purity/deductions, DPD/arrears, audit rating, maker-checker, exception and escalation policy. Never assume rules apply to all institutions. Confirm product policy, circular effective dates, data retention and reporting obligations.

**Personas:** Customer, branch officer, appraiser, credit officer, reviewer, auditor, compliance, HO. Define role-specific tasks, permissions, goals and evidence.

**Minimum scenario families:** Invalid KYC, duplicate application, stale gold rate, rounding, partial payment, overdue transition, role restriction, audit evidence and rejected ATR; reconcile balances and event history.

**Research starting points:** RBI https://www.rbi.org.in/ ; FIU-IND https://fiuindia.gov.in/ ; UIDAI https://uidai.gov.in/ ; CERSAI https://www.cersai.org.in/ ; SEBI https://www.sebi.gov.in/. These are suggested sources, not a claim that a current rule has been verified. Check effective dates, geography, contract precedence and applicability at use time. Capture exact source/section and date before marking any requirement verified.

**Outputs:** glossary, business rules and exceptions, role matrix, decision tables, synthetic fixtures, expected outcomes, source ledger and expert validation checklist. If another domain applies, combine relevant rules only after resolving conflicts.
**Design profile:** Prefer task-first work queues, maker-checker review screens, evidence panels, status/SLA visibility, audit timelines and masked identifiers. Use compact but readable tables for operational work; keep approvals and rejection reasons explicit. Avoid decorative gradients and color-only statuses.


## Screen archetypes and state coverage
- Archetypes: branch operations work queue, loan application detail, maker-checker review, gold appraisal assessment, audit observation/evidence panel, ATR verification, collections case and regulatory exception register.
- States: draft, submitted, pending review, approved, rejected, resubmitted, overdue, breached, partially paid, reversed, expired, locked, not applicable and evidence pending.
- UX rules: show institution/product applicability, maker vs checker identity, amount/currency/DPD/LTV precision, evidence provenance, SLA and audit history. A denied action must explain the permission or control rule without exposing sensitive data.

## Optional specialist overlays
Choose only applicable BFSI overlays from the [catalogue](README.md) via [domain composition](../references/domain-composition.md). Parent controls remain applicable according to actual institution policy.
