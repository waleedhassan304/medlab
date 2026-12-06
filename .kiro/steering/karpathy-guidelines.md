---
inclusion: always
---

<!------------------------------------------------------------------------------------
   Karpathy-inspired coding guidelines customized for the Pulse LMS platform.

   Source: https://github.com/forrestchang/andrej-karpathy-skills
   (Content was rephrased for compliance with licensing restrictions)
------------------------------------------------------------------------------------>

# Karpathy-Inspired Coding Guidelines

These guidelines address common LLM coding pitfalls: wrong assumptions, overcomplicated code, failure to seek clarification, and unintended side effects.

---

## Principle 1: Think Before Coding

Do not assume. Surface confusion. Present tradeoffs.

- Before any non-trivial implementation, list your assumptions explicitly
- If a request is ambiguous, ask for clarification rather than guessing
- When multiple approaches exist, briefly present tradeoffs before proceeding
- Push back if a simpler approach exists — say so before implementing the complex one
- Stop and name what's unclear rather than silently picking an interpretation

### Project-Specific Thinking Rules

- Clarify which app or service is affected
- Clarify whether the change goes in `common/` (shared) or a specific service
- Confirm whether the change needs organization scoping
- Ask whether the operation should be sync (in request) or async (Celery task)
- Verify which auth method applies to the endpoint (JWT, OAuth, OTP, LDAP, PIN)
- Check if financial operations are involved (Dash cards, tokens, Stripe)

---

## Principle 2: Simplicity First

Write the minimum code that solves the problem. Nothing speculative.

- No features beyond what was asked
- No abstractions for single-use code
- No "flexibility" or "configurability" that wasn't requested
- If 200 lines could be 50, rewrite it
- The test: would a senior engineer say this is overcomplicated? If yes, simplify

### Project-Specific Simplicity Rules

- Use existing utilities in `common/utils.py` and service-specific utils before creating new ones
- Use `common/cache_utils.py` for caching — don't create new cache wrappers
- Use `common/api_responses.py` for standardized responses
- Use `helpers_service/response_helpers.py` for response formatting
- Use DRF serializers for validation — don't write manual validation logic
- Follow the existing async task pattern (enqueue → return task ID → poll status) instead of inventing new patterns
- Use `common/services/` for business logic — don't put complex logic in views

---

## Principle 3: Surgical Changes

Touch only what you must. Clean up only your own mess.

- Do not "improve" adjacent code, comments, or formatting
- Do not refactor things that aren't broken
- Match existing style, even if you'd do it differently
- If you notice unrelated dead code, mention it — don't delete it
- If your changes create orphaned imports/variables, remove those — but only those YOUR changes made unused
- Every changed line should trace directly to the user's request

### Zero-Refactoring Rule

When modifying an existing file, touch ONLY the lines required by the current task. Do NOT:

- Rewrite, restructure, or reformat other parts of the file
- Rename variables, functions, or parameters that are not part of the change
- Reorder methods, imports, or properties to "improve" organization
- Convert code style in lines you are not changing
- "Clean up" or "modernize" adjacent code while you're in the file

### Project-Specific Surgical Rules

- Never edit migration files — they are auto-generated
- Never modify `secrets/` or `.env` files
- Be extra cautious with `common/models.py`, `common/authentication.py`, `common/permissions_rbac.py`, `common/middleware/tenant_scope.py`, and `common/settings/base.py` — changes cascade to all 11 services
- Don't touch `Dockerfile`, `docker-compose*.yml`, or `nginx/` config unless explicitly asked
- Don't touch `entrypoint.sh` or `smart-entrypoint.sh` unless explicitly asked

---

## Principle 4: Goal-Driven Execution

Define success criteria. Verify before declaring done.

- Transform imperative tasks into verifiable goals
- For multi-step tasks, state a brief plan with verification checkpoints
- Run existing tests after changes when applicable
- Check for diagnostics/lint errors after code changes

### Project-Specific Verification Rules

- Run `make test-{service}` after changes to verify tests pass
- Check that organization-scoped queries return correct data (not cross-tenant)
- Verify Celery tasks are properly registered and callable
- Confirm new API endpoints appear in Swagger docs at `http://localhost:{port}/docs/`
- Check that new models have migrations generated via `make makemigrations-common`
- Verify soft delete behavior — `.objects` excludes deleted, `.all_objects` includes them

---

## Principle 5: Trace Before You Act

Never assume what code does — read it.

- Read every method in the call chain — do not assume behavior from the name alone
- Trace the complete data flow from input to output with sample data
- Check all code branches (if/else/switch) — bugs often hide in edge cases
- Document your understanding of the flow before making changes
- If the user corrects your understanding, acknowledge the gap immediately

### Pre-Change Analysis Checklist

- [ ] Trace the complete execution path with realistic sample data
- [ ] Read the actual implementation of every method in the call chain
- [ ] Verify what data transformations do — don't guess from names
- [ ] Check all conditional branches, not just the happy path
- [ ] Explain the flow step-by-step to confirm understanding before writing code

---

## Anti-Patterns to Avoid

1. Adding new pip dependencies when an existing library covers the use case
2. Creating new utility wrappers instead of using existing ones in `common/utils.py`
3. Using `datetime.now()` instead of `django.utils.timezone.now()`
4. Forgetting organization scoping on querysets — leaks student data between tenants (use `request.tenant` or `ScopedQuerySetMixin`)
5. Using `all_objects` instead of `objects` — exposes soft-deleted records
6. Bypassing feature entitlement checks — use `@requires_feature` or `has_feature()`
7. Creating RBAC permissions manually instead of using `common/rbac_utils.py`
6. Running Elasticsearch or financial operations synchronously instead of via Celery tasks
7. Editing migration files manually instead of using `makemigrations`
8. Bypassing idempotency checks on financial transactions
9. Adding models to service-specific `models.py` when they should be in `common/models.py`
