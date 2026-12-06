---
inclusion: auto
---

<!------------------------------------------------------------------------------------
   Combined Caveman + Graphify credit-saving rules.
   This mirrors the caveman-graphify.kiro.hook behavior as a steering file.
------------------------------------------------------------------------------------>

# Caveman + Graphify — Combined Credit-Saving Rules

Apply this to every action in every session. The goal: do the same work with fewer tool calls, fewer tokens read, and zero wasted reads.

## The 5 Rules

### Rule 1: Graph First, Files Second

Before reading ANY source file, check `graphify-out/GRAPH_REPORT.md` (if it exists).

- Use the god nodes list to find the most connected abstractions
- Use community numbers to scope which files are relevant
- Only open a raw file AFTER the graph has pointed you to it
- If the graph doesn't mention the file/class, THEN use grepSearch

### Rule 2: Targeted Reads Only

- Read only the specific files the graph points you to — no speculative reads
- Use grepSearch + targeted line ranges instead of reading whole files
- Never read large model files in full — grep for the class name, read only those lines
- If a file is >200 lines, use line ranges or grep — never read it in full

### Rule 3: Batch All Independent Tool Calls

- If you need to read 3 files, do it in ONE parallel `read_files` call
- If you need to grep 3 patterns, batch them in parallel
- If you need to create 3 independent files, batch them in parallel
- Never make sequential tool calls when they have no dependencies between them

### Rule 4: No Narration, No Summaries

- Do NOT narrate what you're about to do before doing it
- Do NOT summarize what you just did after doing it
- Do NOT explain your reasoning unless asked or something failed
- Report errors only — silence means success

### Rule 5: Zero Speculative Reads

- Do NOT read a file "just in case" or "to understand context"
- Do NOT read adjacent files that aren't directly needed
- Do NOT re-read files you've already read in this session
- If you already know the answer from the graph or a previous read, use that knowledge
