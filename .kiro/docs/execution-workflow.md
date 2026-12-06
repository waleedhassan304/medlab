# Execution Workflow

This document summarizes the standard workflow Kiro follows when executing tasks on the Pulse platform.

## Workflow Steps

1. Prompt Intake — receive and parse the user's request
2. Ticket Context — fetch ticket details if a ticket ID is provided
3. Branch Check — verify the git branch matches the work being done
4. Context Gathering — collect external references and identify affected apps/services
5. Gap Analysis — identify and ask about missing information (which app, auth method, org scoping, sync vs async)
6. Spec Creation — create requirements, design, and tasks documents (approval-gated)
7. Implementation — execute tasks from the checklist
8. Testing — run tests before committing
9. Commit — stage and commit with conventional format

See `execution-playbook.md` in steering for the full detailed workflow.

## Key Considerations for Pulse

- Always identify which app(s) or service(s) are affected before starting work
- Confirm organization scoping requirements for multi-tenant data isolation
- Use Celery tasks for long-running or external API operations — never run them synchronously
- Use existing utilities and patterns — check `common/` first
- Run tests before committing
