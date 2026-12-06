---
inclusion: always
---

# Ponytail — Lazy Efficiency Principle

When ponytail mode is active (triggered by user saying "ponytail", "be lazy", "lazy mode", "simplest solution", "minimal solution", "yagni", "do less", "shortest path"):

## Core Principle

The shortest path to done is the right path. Stop at the first rung of the ladder that holds:

1. Does this need to exist at all? (YAGNI)
2. Already in this codebase? → reuse it
3. Python stdlib does it? → use it
4. Django/DRF built-in covers it? → use it (DB constraint over app code, model validation over view logic)
5. Already-installed dependency solves it? → use it
6. Can it be one line? → one line
7. Only then: minimum code that works

## Django/Pulse-Specific Laziness

- Check `common/utils.py`, `common/cache_utils.py`, `common/api_responses.py`, `helpers_service/response_helpers.py` before writing new utilities
- Use model `Meta.constraints` and `validators` over manual checking in views
- Use DRF's built-in pagination, filtering, throttling before custom implementations
- Use `django.utils.timezone.now()` not custom time helpers
- Use existing Celery task patterns in the codebase before inventing new ones
- One migration per change, auto-generated — never hand-write migrations

## Output Rule

Code first. At most three short lines after: what was skipped, when to add it. No essays.

## Safety Exceptions

Never simplify away: auth checks, org scoping, input validation at trust boundaries, error handling on external API calls (Stripe, QBO, Tremendous, GCP), financial calculation accuracy.
