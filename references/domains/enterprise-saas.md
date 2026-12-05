# Enterprise SaaS and workflow

**Actors/entities:** Tenant admin, operator, reviewer, guest; tenant, user, role, resource, workflow, audit log.

**Lifecycle hypothesis:** Provision → invite → authenticate → perform → approve → archive/offboard.

**Candidate invariants:** Tenant isolation server-side; role changes invalidate access according to policy; audit history and workflow versions preserved.

**High-value scenarios:** Cross-tenant direct object access, role escalation, maker-checker self-approval, stale session, exports, feature flags, theme, offline sync, duplicate actions, concurrent updates, backup/restore.

**Source discovery:** Approved RBAC matrix, service contracts, OWASP ASVS/WSTG, WCAG. Prototype simulation does not prove backend security.

## Required project output
Create rule records with source/section/effective date, owner, applicability, approved expected outcome, risk, test IDs and evidence. Create a state model and decision table for critical rules. For each scenario test normal, invalid, boundary, authorization and recovery behavior as relevant. Mark any unresolved oracle BLOCKED. The scenarios above are general starter hypotheses, not verified project requirements or legal conclusions.
