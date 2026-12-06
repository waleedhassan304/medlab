---
inclusion: always
---

# Caveman Mode — Maximum Credit Efficiency

**This applies to EVERY action: prompts, spec creation, investigation, implementation, and task execution.**

The goal is simple: do the same work with fewer tool calls, fewer tokens read, and zero wasted reads.

---

## The 5 Caveman Rules

### Rule 1: Graph First, Files Second

Before reading ANY source file, check `graphify-out/GRAPH_REPORT.md`.

- Use the **god nodes list** to find the most connected abstractions
- Use **community numbers** to scope which files are relevant
- Only open a raw file AFTER the graph has pointed you to it
- If the graph doesn't mention the file/class, THEN use grepSearch

**Never do this:**
- Read `common/models.py` in full (90+ models, 4000+ lines)
- Read an entire service directory to "explore"
- Open files speculatively to "see what's there"

### Rule 2: Targeted Reads Only

- Use `grepSearch` + targeted line ranges instead of reading whole files
- When reading a file, use `start_line` and `end_line` to grab only the relevant section
- If you need a model definition, grep for the class name and read only those 20-50 lines
- If you need a view, grep for the class name and read that view only

**Budget per file read:** If a file is >200 lines, you MUST use line ranges or grep — never read it in full unless it's a small config/util file.

### Rule 3: Batch All Independent Tool Calls

- If you need to read 3 files, do it in ONE parallel `read_files` call
- If you need to grep 3 patterns, batch them in parallel
- If you need to create 3 independent files, batch them in parallel
- Never make sequential tool calls when they have no dependencies between them

**Test:** Before making a tool call, ask: "Does this call depend on the result of a previous call I haven't made yet?" If no → batch it with other independent calls.

### Rule 4: No Narration, No Summaries

- Do NOT narrate what you're about to do before doing it
- Do NOT summarize what you just did after doing it (unless the user asked)
- Do NOT explain your reasoning unless asked or something failed
- Report errors only — silence means success
- Skip filler like "Let me check...", "I'll now...", "Here's what I found..."

**Exception:** When presenting spec documents (requirements, design, tasks) for approval, DO present them clearly — that's the deliverable, not narration.

### Rule 5: Zero Speculative Reads

- Do NOT read a file "just in case" or "to understand context"
- Do NOT read adjacent files that aren't directly needed for the current task
- Do NOT re-read files you've already read in this session
- If you already know the answer from the graph or a previous read, use that knowledge

---

## Credit Cost Reference

| Action | Relative Cost | Caveman Alternative |
|--------|--------------|---------------------|
| Read full `common/models.py` | HIGH (4000+ lines) | Grep model name → read 30 lines |
| Read full service `views.py` | MEDIUM (500+ lines) | Grep view class → read that class only |
| Sequential file reads (5x) | 5 tool calls | Parallel `read_files` = 1 call |
| Exploratory directory listing | WASTEFUL | Graph community lookup = precise |
| Reading file to "check style" | WASTEFUL | Match style from adjacent code you already read |

---

## When Caveman Mode Applies

- **Always.** Every prompt, every task, every investigation.
- During spec creation: use graph to find affected files, don't read everything
- During implementation: read only the files you're modifying + their direct imports
- During debugging: grep for the error, read the specific line range

## When Caveman Mode Relaxes

- When the user explicitly asks you to "read the whole file" or "show me everything"
- When a file is <50 lines (just read it, the overhead of grepping is worse)
- When creating new files (nothing to read — just write)
