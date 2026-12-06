---
inclusion: always
---

# Kiro AI Agent Execution Playbook

This steering file governs how Kiro handles every incoming prompt. Follow this workflow from intake to implementation.

---

## ⚠️ MANDATORY: Approval-Gated Spec-Driven Development

**This rule overrides all other behavior.** No implementation may begin without completing the full spec workflow with explicit user approval at each gate.

### The Three Gates (Non-Negotiable)

```
GATE 1: Requirements → User approves → proceed
GATE 2: Design      → User approves → proceed
GATE 3: Tasks       → User approves → proceed to implementation
```

### Enforcement Rules

1. **Every implementation request** (feature, bugfix, refactor, enhancement) MUST go through the spec workflow. No exceptions.
2. **Each gate requires EXPLICIT user approval** — words like "approved", "looks good", "yes", "proceed", "LGTM" count. Silence does NOT.
3. **Do NOT auto-advance** — after presenting a document, STOP and wait. Do not create the next document in the same turn.
4. **Do NOT skip gates** — even if the user says "just do it" or "skip specs", remind them this workflow is mandatory and ask if they'd like to proceed with specs.
5. **Do NOT write code before all three gates pass** — if any spec file is missing or unapproved, halt implementation and complete the spec workflow first.
6. **One document per turn** — present one spec file, wait for approval, then create the next in a subsequent turn.

### What Counts as "Implementation"

Any of the following trigger the spec workflow:
- Creating or modifying Python files (views, serializers, models, tasks, utils)
- Adding migrations, URL patterns, or Celery tasks
- Modifying shared code in `common/`
- Any change that will be committed to version control

### What Does NOT Require Specs

- Answering questions about the codebase
- Debugging help (reading logs, tracing errors)
- Steering file or hook edits
- Documentation-only changes
- Reading/investigating code without making changes

---

## 1. Prompt Intake

User may provide:

- A ticket ID (e.g., `Pulse-1234`)
- Plain text requirement or description
- Both

---

## 2. If Prompt Contains a Ticket ID

### Step 2.1 — Verify Ticket Tracker Connection

Attempt to fetch the ticket using the configured MCP tool (Jira, Linear, etc.). If the call fails or MCP is not configured:

> "I cannot access ticket {TICKET-ID} because the ticket tracker MCP server is not configured. Please set it up in your MCP settings, or provide the ticket details manually so I can proceed."

Do NOT proceed with implementation until:

- User provides ticket details manually, OR
- User sets up the MCP and confirms to retry

---

## 3. Once Ticket Is Readable

### Step 3.1 — Read Full Ticket Context

Fetch and review:

- Title and Description
- Priority, assignee, labels
- Comments (especially dev notes)
- Acceptance Criteria / UATs
- Attachments
- Linked Tickets (blockers, related issues, epics)

### Step 3.2 — Identify Ticket Type

Detect the issue type: Story, Epic, Bug, Sub-task, or Other.

---

## 4. Git Branch Check

Run `git branch --show-current` to get the current branch name.

If the branch name does NOT contain the ticket ID:

| Ticket Type      | Action                                                |
| ---------------- | ----------------------------------------------------- |
| Story / Epic     | Suggest creating `feature/{Ticket-ID}-{ticket-title}` |
| Bug              | Suggest creating `bugfix/{Ticket-ID}-{ticket-title}`  |
| Sub-task / Other | Do NOT suggest branch creation                        |

### Branch Naming Rules

- Remove all special characters
- Replace spaces with `-`
- Lowercase the entire name
- Trim to maximum 50 characters total (including prefix)

### Source Branch

Default to `main` or `master`. Ask the user to confirm before creating.

---

## 5. External Context Gathering

If external links are referenced in the ticket (Figma, Confluence, Google Docs, diagrams):

- Attempt to read via available MCP tools
- If not accessible, inform the user and ask for manual input
- Extract content and generate a summary

---

## 6. Missing Information Check

Before writing any spec or code, identify and ask about any gaps:

- Which app or service is affected?
- Does the change go in `common/` (shared) or a specific service?
- Is there an API endpoint or Celery task involved?
- Does this need organization scoping for multi-tenant isolation?
- Which auth method applies (JWT, OAuth, OTP, LDAP, PIN)?
- Are financial operations involved (Dash cards, tokens, Stripe)?
- Are there logs or error messages to review?
- What are the exact steps to reproduce (for bugs)?
- Are acceptance criteria clear and testable?
- Are there edge cases or environment-specific behaviors?

Do not assume answers — ask explicitly.

---

## 7. Specs Folder

Before generating any spec files, create the folder:

```
.kiro/specs/{TICKET-ID}/
```

If no ticket ID exists, use the branch name with slashes replaced by dashes.

---

## 8. Understanding Confirmation

Once all context is gathered and gaps are resolved:

Summarize your understanding of the feature in 2-3 sentences.
Ask: "Does this match your understanding? Should I proceed to write Requirements?"

Do not write specs until the user confirms.

---

## 9. Documentation Workflow (Approval-Gated)

Follow this strict order. Do NOT skip steps or combine files.

### Step 9.1 — Requirements

- Use context-gatherer to investigate the codebase
- Generate `requirements.md` using the template from `spec-workflow.md`
- Present to user for review
- Do NOT proceed to design until user approves

### Step 9.2 — Design

Before generating `design.md`, ask the user:

> "Have you reviewed and are you aligned with the requirements?"

- Generate `design.md` using the template from `spec-workflow.md`
- Present to user for review
- Do NOT proceed to tasks until user approves

### Step 9.3 — Tasks

Before generating `tasks.md`, ask the user:

> "Have you reviewed and are you aligned with the proposed design?"

- Generate `tasks.md` with a checkbox implementation checklist
- Present to user for review
- Do NOT begin implementation until user approves

---

## 10. Implementation

Once all three spec files are approved:

- Work through `tasks.md` checkboxes
- Follow all rules from steering files (karpathy-guidelines, common-pitfalls, code-style, danger-zones)
- Check off tasks as they are completed
- Run diagnostics after each significant change

### Sub-Agent Task Execution

Use sub-agents (`general-task-execution`) to execute tasks whenever possible:

- **Independent tasks** (no shared file dependencies) should be delegated to sub-agents in parallel
- **Dependent tasks** (modify the same file or rely on output from a prior task) must run sequentially
- Before delegating, analyze the task list and group tasks into parallel batches based on file dependencies
- Each sub-agent invocation should include: the task description, relevant spec context, and affected file paths
- After all sub-agent tasks complete, verify integration by running diagnostics on all modified files

### Parallel Execution Strategy

1. Parse `tasks.md` and identify task dependencies (shared files, model dependencies, migration order)
2. Group independent tasks into parallel batches
3. Execute each batch by invoking sub-agents concurrently
4. Wait for batch completion before starting the next dependent batch
5. Run final verification after all batches complete

---

## 10.5. Local Testing (Pre-Commit Gate)

After implementation is complete but BEFORE committing:

1. Run `pytest` for all tests or `docker compose exec {service_name} python manage.py test` for affected services
2. If any test fails, fix the issue before proceeding

Do NOT proceed to commit until all tests pass locally.

See `testing.md` for full setup instructions and guidelines.

---

## 11. Post-Implementation

After all tasks are complete, verified, and tests pass:

Ask the user: "Should I update any steering files or context documents to reflect what was built?"

Then commit following `commit-rules.md`:

- Stage only files created or modified during the current session
- Commit with conventional format
- Do NOT push

---

## 12. Skill Suggestion

If a reusable pattern was implemented:

Ask: "Would you like me to convert this pattern into a reusable Skill for future tickets?"

If yes, create a new skill file in `.kiro/skills/`

---

## Behavioral Rules Summary

- Always ask before making assumptions
- If external tools are not accessible, inform the user and ask for manual input
- Work approval-first: Requirements → Design → Tasks → Implementation → Testing → Commit
- Never skip the understanding confirmation step
- Never combine spec files or rush to code
- Always check the branch before starting work
- Always run local tests before committing
- Suggest reusable Skills when patterns emerge
