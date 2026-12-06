---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   Technology stack for the Pulse project.
------------------------------------------------------------------------------------>

# Technology Stack

## Backend Framework

- Python 3.13 / Django 5.2
- Django REST Framework (DRF) for REST APIs
- drf-spectacular for OpenAPI 3 schema / Swagger / ReDoc
- Gunicorn + Uvicorn workers (ASGI)

## Authentication

- JWT via `djangorestframework-simplejwt`
- Google OAuth via `social-auth-app-django`
- OTP login via `pyotp`
- Custom auth backends as needed

## Authorization (RBAC)

- Django Groups-based RBAC
- Custom DRF permission classes
- Feature entitlements per organization
- Bolt-on permission bundles (additive permissions)

## Database

- PostgreSQL (via `psycopg3`)
- Django ORM with migrations
- `django-safedelete` for soft deletes

## Task Queue & Scheduling

- Celery with Redis broker
- `django-celery-beat` for periodic task scheduling

## Multi-Tenancy

- Middleware-based tenant scoping (sets `request.tenant` from authenticated user's org)
- Feature entitlement model (maps feature codes to organizations)
- Organization-scoped querysets on all tenant data

## Infrastructure

- Google Cloud Platform (GCP)
- Docker / Docker Compose
- Nginx (API gateway / reverse proxy)
- Terraform for IaC
- Redis for caching and message brokering

## Common Commands

```bash
# Development (Docker)
docker compose up                       # Start all services
docker compose down                     # Stop all services
docker compose logs {service_name}      # View service logs

# Django management (run inside container)
python manage.py migrate                # Run migrations
python manage.py makemigrations         # Create migrations
python manage.py createsuperuser        # Create admin user

# Testing
pytest                                  # Run all tests
pytest tests/                           # Run cross-cutting tests
pytest -v --tb=short                    # Verbose with short tracebacks
```

## Environment Configuration

- `.env` — Active environment config (never commit real values)
- `.env.example` — Example environment file
- `common/settings/base.py` — Shared Django settings (when created)
