---
inclusion: always
---

<!------------------------------------------------------------------------------------
   Code style conventions for the Pulse LMS platform.
------------------------------------------------------------------------------------>

# Code Style Guide

## Python / Django Conventions

### Naming Conventions

- Models: PascalCase or snake_case matching existing patterns (e.g., `EduJobAssignment`, `edu_job`, `users`)
- Views: PascalCase with `APIView` suffix (e.g., `EduJobCreateAPIView`, `DashCardDetailsView`)
- Serializers: PascalCase with `Serializer` suffix (e.g., `EduJobSerializer`)
- URL patterns: kebab-case strings (e.g., `my-resource`, `user-profile`)
- Celery tasks: snake_case functions (e.g., `process_report_task`)
- Services/Apps: snake_case directories (e.g., `my_service`, `my_app`)
- Constants: UPPER_SNAKE_CASE (e.g., `STATUS_CHOICES`, `ACTION_CREATE`)
- RBAC permissions: snake_case codenames (e.g., `view_reports`, `manage_settings`)

### Model Structure Order

1. Constants and choices (e.g., `STATUS_CHOICES`)
2. Fields
3. `Meta` class
4. `__str__` method
5. `clean` / `save` overrides
6. Custom methods and properties

### View Structure Order

1. Class attributes (serializer_class, permission_classes, etc.)
2. `get_queryset` / `get_object`
3. HTTP method handlers (get, post, put, patch, delete)
4. Helper methods

## API Patterns

- Use DRF class-based views (`APIView`) for most endpoints
- Use `DefaultRouter` for ViewSet URL registration where applicable
- Always define `serializer_class` on views that handle request/response data
- Return proper HTTP status codes (201 for create, 204 for delete, 202 for async task accepted)
- For async operations: return task ID with 202, provide a separate status-check endpoint
- Use `helpers_service/response_helpers.py` for standardized response formatting

## Error Handling

- Wrap all external API calls (Stripe, Tremendous, QBO, Elasticsearch, GCP) in try/catch
- Use DRF's `Response` with appropriate status codes for API errors
- Log errors with `logging.getLogger(__name__)` — don't use print statements
- For Celery tasks, catch exceptions and update model status fields (e.g., `status = "error"`)
- Use `common/api_responses.py` for standardized error response formatting

## What NOT to Do

- Do not use `datetime.now()` — use `django.utils.timezone.now()`
- Do not create duplicate utility functions — check `common/utils.py` and service-specific utils first
- Do not import from `django.conf.settings` at module level in models — use lazy access
- Do not use `all_objects` manager unless you explicitly need soft-deleted records
- Do not run Elasticsearch or financial operations synchronously in request/response — use Celery
- Do not bypass organization scoping on querysets
