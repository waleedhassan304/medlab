---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   Codebase discovery guide for the Pulse project.
------------------------------------------------------------------------------------>

# Codebase Discovery Guide

## How to Find Things

### Finding API Endpoints

- Per-app URL config: `{app_name}/urls.py`
- Swagger docs: `http://localhost:{port}/docs/`
- Nginx gateway routes: `nginx.conf`

### Finding Models & Database Schema

- Shared models: `common/models.py` (when created)
- App-specific models: `{app_name}/models.py`
- Migrations: `{app_name}/migrations/` — auto-generated, never edit manually

### Finding Authentication & Authorization

- Auth backends: `common/authentication.py`
- RBAC permissions: `common/permissions_rbac.py`
- RBAC utilities: `common/rbac_utils.py`

### Finding Multi-Tenancy & Feature Gates

- Tenant scoping middleware: `common/middleware/tenant_scope.py`
- Feature gate middleware: `common/middleware/feature_gate.py`
- Tenant utilities: `common/tenant_utils.py`

### Finding Celery Tasks

- App-specific tasks: `{app_name}/tasks.py`
- Shared tasks: `common/tasks/`

### Finding Utility Functions

- Common utilities: `common/utils.py`
- App-specific utilities: `{app_name}/utils.py`

### Finding Tests

- Cross-cutting tests: `tests/`
- Shared tests: `common/tests/`
- App-specific tests: `{app_name}/tests/`
- Pytest config: `pytest.ini`

## Key Patterns

- Multi-tenant scoping via middleware (sets `request.tenant`)
- Soft deletes via `SafeDeleteModel`
- RBAC via Django Groups + custom permissions
- Async task pattern: API view enqueues Celery task → returns task ID → client polls status
- DRF serializers handle request/response validation
- Audit fields: `created_at`, `updated_at`, `created_by`, `updated_by` on models
- UUID primary keys on all models
