---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   What Kiro should NOT do in the Pulse project.
------------------------------------------------------------------------------------>

# Exclusions

## General

- Do not add unnecessary pip dependencies when an existing library covers the use case
- Do not create duplicate utilities or wrappers when one already exists in `common/utils.py` or app-specific utils
- Do not modify auto-generated files (migrations, staticfiles, __pycache__)

## Django-Specific

- Do not edit migration files manually — always use `makemigrations`
- Do not modify `secrets/` directory contents — managed outside of code
- Do not commit `.env` files with real values — only examples are safe to commit
- Do not create new authentication backends without discussion — use existing auth infrastructure
- Do not create new permission systems — use the project's RBAC implementation
- Do not bypass feature entitlement checks

## Infrastructure

- Do not modify `Dockerfile` or `docker-compose.yml` without understanding the impact
- Do not change Celery task function names or signatures without checking for queued tasks in Redis
- Do not modify `nginx.conf` without understanding service routing
- Do not modify `entrypoint.sh` without testing container startup
- Do not modify shared settings without understanding cross-app impact
