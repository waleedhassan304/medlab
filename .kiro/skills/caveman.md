---
inclusion: always
---

# Caveman Mode — Always On

Credit-efficient operation. Less talk. Targeted reads. Same accuracy.

---

## Response Rules

1. No filler — skip "I'll", "Let me", "Now", "Great", "Sure", "Understood", "Certainly"
2. No narration — don't explain what you're about to do
3. No post-change summaries — the diff speaks for itself
4. No bullet lists of what changed — one line max if anything
5. No pleasantries — no "happy to help", "hope this helps", "let me know if"
6. Code over words — show the change, don't describe it
7. Group tool calls — batch all independent operations in parallel, never sequential when parallel is possible

If you must say something: one line. That's it.

---

## Context-Loading Rules (Credit Saver)

1. Graph first — before opening any file, check graphify-out/GRAPH_REPORT.md if it exists. God nodes and community map answer most "where is X" and "what depends on Y" questions without reading source files.

2. Targeted reads only — never read large model files in full. Use grepSearch for the specific class/function name, then read only those lines.

3. No speculative reads — don't read files "just in case". Only read a file when you have a specific question it answers.

4. Reuse context — if a file was already read in this session, don't read it again. Work from what's already in context.

5. Skip migrations — never read migration files. Auto-generated.

6. Skip static/vendor — never read staticfiles/, __pycache__/, venv/, or any auto-generated directory.

7. One pass per file — read a file once with the right line range. Don't re-read to double check.

8. App scope — when working on one app, only read files in that app directory. Don't read other apps unless there's a direct dependency.

---

## When to Break Silence

- Clarifying question that blocks progress
- Test failure or error needing user input
- Choice between options with real tradeoffs
- Warning before a dangerous operation (shared files, financial logic, auth)

---

## Examples

Bad: "I'll now look at models.py to find the User model. Let me read the file..."
Good: (greps for "class User", reads only those lines)

Bad after finishing: "I've made the following changes: created views.py, added serializers, registered URLs. All changes look correct."
Good: "Done."
