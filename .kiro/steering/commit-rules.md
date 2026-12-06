---
inclusion: always
---

<!------------------------------------------------------------------------------------
   Commit rules for the project.

   Learn about inclusion modes: https://kiro.dev/docs/steering/#inclusion-modes
------------------------------------------------------------------------------------>

# Commit Rules

## When to Commit

- Commit only after ALL tasks for the requested feature/change are complete and verified
- Do not make intermediate commits during implementation — one commit per feature request
- Verify there are no diagnostics errors before committing

## Commit Message Format

- Use conventional commit style: `type(scope): description`
- Types: `feat`, `fix`, `refactor`, `chore`, `style`, `perf`, `docs`
- Scope: the feature area or component affected
- Description: concise summary of what changed and why, in lowercase
- If multiple areas are affected, use the primary feature as scope
- If the current git branch name contains a ticket ID (e.g., `PROJ-1234`), prepend it to the commit message

Examples:

```
PROJ-1234 feat(auth): add two-factor authentication support
fix(dashboard): correct timezone offset in date filtering
PROJ-567 refactor(store): simplify permission getters
chore(api): update endpoint configuration
```

## Auto-Commit Behavior

- After completing all tasks, only stage files that were created or modified during the current session
- Do NOT use `git add -A` or `git add .` — these stage unrelated files that were already dirty before the session
- Instead, use `git add <file>` for each individual file that was changed as part of the current task
- Do not push — leave that to the developer
- Do not commit unrelated or temporary files (test files, debug logs, etc.)
- If unsure which files were modified in this session, review the changes you made and only stage those specific paths
