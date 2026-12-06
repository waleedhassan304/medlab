---
inclusion: always
---

<!------------------------------------------------------------------------------------
   Spec Workflow for the Pulse LMS platform.
------------------------------------------------------------------------------------>

# Spec Workflow

## When to Use

When the user asks to "investigate", "create specs", "spec out", "plan", or "create tasks" for a feature, follow this workflow to scaffold a structured spec folder.

## Folder Structure

All specs live under `.kiro/specs/`. Each feature gets its own folder:

```
.kiro/specs/
  Pulse-1234/              # Named by ticket ID from branch (or branch name if no ticket ID)
    requirements.md       # Step 1: What to build
    design.md             # Step 2: How to build it
    tasks.md              # Step 3: Implementation checklist
```

### Folder Naming Rules

1. Run `git branch --show-current` to get the current branch name
2. Extract the ticket ID using your project's pattern (e.g., `Pulse-\d+`)
3. If no ticket ID is found, use the full branch name with slashes replaced by dashes
4. Create the folder at `.kiro/specs/{id}/`

## File Templates

### requirements.md (Step 1)

```markdown
# Requirements: {Feature Title}

**Spec ID:** {Ticket ID or branch name}
**Date:** {current date}
**Status:** Draft | In Review | Approved

## Summary

{One paragraph describing what this feature does and why it's needed}

## Affected Services

- {Which app(s) or service(s) are affected}

## User Stories

- As a {role}, I want to {action}, so that {benefit}

## Acceptance Criteria

- [ ] {Criterion 1}
- [ ] {Criterion 2}

## Scope

### In Scope

- {What's included}

### Out of Scope

- {What's explicitly excluded}

## Dependencies

- {Other features, services, or integrations this depends on}
- {External services: Stripe, Tremendous, QBO, Elasticsearch, GCP, etc.}

## References

- {Links to ticket, designs, docs, etc.}
- {Use #[[file:path]] to reference local files}
```

### design.md (Step 2)

```markdown
# Design: {Feature Title}

**Spec ID:** {Ticket ID or branch name}
**Date:** {current date}
**Status:** Draft | In Review | Approved

## Overview

{High-level technical approach}

## Database Changes

{New or modified models in common/models.py, fields, or schema changes}

## API Changes

{New or modified DRF endpoints — include service, URL pattern, view class, serializer, and HTTP methods}

## Celery Tasks

{New or modified async tasks — include task function, trigger, and status tracking}

## Elasticsearch Changes

{Changes to search indexing, document definitions, or query logic}

## Integration Changes

{Changes to Stripe, Tremendous, QBO, Dash, or other external service integrations}

## Permissions & Auth

{Which auth method applies, any new permission classes or organization scoping requirements}

## Backend Changes

{New or modified services, utilities, or business logic in common/services/ or service-specific code}
```

### tasks.md (Step 3)

```markdown
# Tasks: {Feature Title}

**Spec ID:** {Ticket ID or branch name}
**Date:** {current date}
**Status:** Not Started | In Progress | Complete

## Pre-Implementation

- [ ] Requirements reviewed and approved
- [ ] Design reviewed and approved
- [ ] Dependencies identified and available

## Model / Migration Tasks

- [ ] {Task 1}

## API / View Tasks

- [ ] {Task 1}

## Celery Task Tasks

- [ ] {Task 1}

## Integration Tasks

- [ ] {Task 1}

## Verification

- [ ] No diagnostics errors
- [ ] Organization scoping verified (no cross-tenant data leaks)
- [ ] Soft delete behavior verified (.objects excludes deleted records)
- [ ] Authentication/permissions tested for all applicable auth methods
- [ ] Celery tasks registered and callable
- [ ] All tests passing (`make test-{service}`)
```

## Workflow Order

1. **Investigate** — Explore the codebase using context-gatherer to understand affected areas
2. **Requirements** — Create `requirements.md` with user stories and acceptance criteria, present for review
3. **Design** — Create `design.md` with technical approach, present for review
4. **Tasks** — Create `tasks.md` with implementation checklist, present for review
5. **Implement** — Only after all three files are reviewed, work through tasks.md checklist

## Rules

- Always present each file for user review before moving to the next step
- Do not skip straight to tasks — requirements and design come first
- Reference existing codebase files using `#[[file:path]]` syntax in specs
- Keep specs concise — focus on decisions and changes, not restating obvious patterns
- Update task checkboxes as implementation progresses
- If the feature spans multiple tickets, create separate spec folders for each
