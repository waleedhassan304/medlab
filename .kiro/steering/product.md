---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   Product overview for the Pulse project.
------------------------------------------------------------------------------------>

# Product Overview

Pulse is a new Django-based platform built by Wertec. The project is in early development — services, models, and architecture are being defined as part of the work breakdown structure (WBS).

## Architecture

- Django REST Framework (DRF) backend
- PostgreSQL database
- Celery for async task processing
- Redis for caching and message brokering
- Docker / Docker Compose for local development
- Google Cloud Platform (GCP) for deployment

## Key Design Principles

- Multi-tenant organization scoping (data isolation per tenant)
- RBAC (Role-Based Access Control) via Django Groups
- Feature entitlements per organization
- Soft deletes on critical models
- JWT authentication as primary auth method
- Async processing for long-running operations
- Approval-gated spec-driven development workflow

## Project Status

This is a greenfield project. Refer to the `wbs/` directory for the work breakdown structure defining what will be built.
