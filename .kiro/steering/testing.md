---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   Testing policy for the Pulse project.
------------------------------------------------------------------------------------>

# Testing Policy

## Overview

All new code changes require local testing before committing. This project uses Django's test framework and pytest.

## Unit Tests — Django TestCase / pytest

- Write unit tests for utility functions, serializers, model methods, and business logic
- Test files go in `{app}/tests/` directory or `{app}/tests.py`
- Shared tests go in `common/tests/` (when created)
- Cross-cutting tests go in `tests/`
- File naming: `test_{module_name}.py`

### Running Tests

```bash
# Run all tests via pytest
pytest
pytest -v --tb=short

# Run specific test directories
pytest tests/

# Run inside a service container
docker compose exec {service_name} python manage.py test
```

### Unit Test Guidelines

- Use `django.test.TestCase` for tests that need database access
- Use `unittest.mock.patch` to mock external services
- Always mock Celery tasks in unit tests — don't trigger real async processing
- Test organization scoping — verify queries filter by organization correctly
- Test RBAC permissions — verify permission checks work as expected
- Test authentication — verify JWT and unauthenticated access
- Test serializer validation — verify required fields, data types, and edge cases
- Test soft delete behavior — verify `.objects` excludes deleted records
- Keep tests focused: one assertion per test when possible

### What to Test

- Model methods and custom `save()`/`clean()` logic
- Serializer validation (valid/invalid data)
- View permissions and authentication
- Celery task logic (mock external calls, verify model state changes)
- Utility functions
- Organization-scoped data isolation
- Feature entitlement checks
- Soft delete behavior
- Financial calculations (if applicable)

### What NOT to Test in Unit Tests

- Django framework internals (ORM, migrations, admin)
- Third-party library behavior (DRF, Celery, Stripe SDK, etc.)
- External API responses (mock these)

## Integration Tests

- For testing Celery task flows end-to-end, use `CELERY_ALWAYS_EAGER = True` in test settings
- For testing API endpoints, use DRF's `APIClient`

## Pre-Commit Testing Gate

- Do NOT commit code changes until all test cases pass locally
- Run tests before committing:
  1. `pytest` (all tests)
  2. Or service-specific: `docker compose exec {service_name} python manage.py test`
- If any test fails, fix the issue before committing
