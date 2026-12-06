---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   Project structure for the Pulse project.
------------------------------------------------------------------------------------>

# Project Structure

## Overview

Pulse is a Django project. The exact service layout is being defined in the WBS. This file will be updated as the architecture solidifies.

## Expected Directory Layout

```
pulse-api/
  {service_or_app}/       — Django apps (defined during implementation)
  common/                 — Shared code (models, auth, middleware, utilities)
  tests/                  — Cross-cutting tests
  deploy/                 — Deployment scripts
  terraform/              — Infrastructure as Code (GCP)
  docs/                   — Project documentation
  wbs/                    — Work Breakdown Structure
  docker-compose.yml      — Service orchestration
  requirements.txt        — Python dependencies
  pytest.ini              — Pytest configuration
  nginx.conf              — API gateway config
```

## Shared Code (`common/`)

When created, the common app will contain:

- Shared models
- Authentication backends
- Permission system (RBAC)
- Middleware (tenant scoping, feature gates)
- Shared serializers
- Utility functions
- Celery task modules
- External service integrations

## Naming Conventions

- Apps/services: snake_case directories
- Models: PascalCase classes
- Views: PascalCase with `APIView` or `ViewSet` suffix
- Serializers: PascalCase with `Serializer` suffix
- URL patterns: kebab-case strings
- Celery tasks: snake_case functions
- Constants: UPPER_SNAKE_CASE
- RBAC permissions: snake_case codenames

## Key Configuration Files

- `{app}/{app}/settings.py` — Django settings
- `common/settings/base.py` — Shared base settings (when created)
- `docker-compose.yml` — Service orchestration
- `requirements.txt` — Python dependencies
- `pytest.ini` — Pytest configuration
- `nginx.conf` — Nginx gateway config
