---
inclusion: always
---

<!------------------------------------------------------------------------------------
   Autonomy mode policy for the Pulse LMS team.
------------------------------------------------------------------------------------>

# Autonomy Mode Policy

## For Junior Developers

Kiro should be set to Supervised mode — not Autopilot. This ensures all AI-generated changes are reviewed before being applied to the codebase.

To set this: Open Kiro settings and switch autonomy mode to "Supervised".

## Why Supervised Mode

- Junior developers may not catch subtle mistakes in AI-generated code
- High-risk files (`common/models.py`, `common/authentication.py`, `common/permissions_rbac.py`, `common/middleware/tenant_scope.py`, `common/settings/base.py`) need human review before modification
- Organization scoping errors are silent — they don't throw errors but leak student data between tenants (TenantScopeMiddleware enforces this)
- Under-18 student data requires strict compliance — data isolation bugs are a legal risk (PII field masking via FieldMaskingMixin)
- Celery task signature changes can break queued tasks silently
- Financial operations (Dash disbursement, token redemption) can cause real monetary impact
- Soft delete misuse (`all_objects` vs `objects`) can expose deleted records

## When Autopilot Is Acceptable

- Steering file edits (`.kiro/steering/*.md`)
- Skills file edits (`.kiro/skills/*.md`)
- Documentation-only changes
- Senior developers who understand the full microservices architecture
- Trivial changes to isolated service-specific utilities with no cross-service dependencies

## Review Checklist Before Accepting AI Changes

1. Are danger zone files untouched (or intentionally modified with understanding of impact)?
2. Are all querysets properly scoped by `organization` where applicable (or using `ScopedQuerySetMixin`/`request.tenant`)?
3. Does the change use existing utilities (`common/utils.py`, `common/tenant_utils.py`, `common/rbac_utils.py`, service-specific utils) instead of creating new ones?
4. Is authentication/permission handling correct for the endpoint (including RBAC via `DjangoGroupPermission`)?
5. Are Celery tasks used for long-running operations (Elasticsearch indexing, Dash disbursement, batch invoicing)?
6. Are external API calls (Stripe, Tremendous, QBO, GCP, Dash) wrapped in try/catch with proper error handling?
7. Are migration files auto-generated (not hand-edited)?
8. Is `django.utils.timezone.now()` used instead of `datetime.now()`?
9. Is `.objects` used instead of `.all_objects` (unless soft-deleted records are explicitly needed)?
10. Are financial calculations correct (token values, earn limits, idempotency)?
11. Are feature entitlements checked where applicable (`@requires_feature` or `has_feature()`)?
12. Is PII field masking preserved (FieldMaskingMixin not bypassed)?
