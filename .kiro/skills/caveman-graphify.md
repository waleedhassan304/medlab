---
inclusion: always
---

# Skill: Caveman + Graphify (Credit-Efficient Navigation)

## When Active

Always. This skill applies to every action in every session automatically.

## How It Works

This combines the caveman mode (minimal token usage) with graphify knowledge graph navigation (graph-first discovery) into a single operating mode.

## The 5 Rules

1. **Graph First** — Before reading ANY source file, check `graphify-out/GRAPH_REPORT.md`. Use god nodes and community numbers to scope file reads. Only open raw files after the graph points you to them.

2. **Targeted Reads Only** — Read only the specific files the graph points to. Use grepSearch + targeted line ranges instead of reading whole files. Never read large files in full.

3. **Batch Parallel** — All independent tool calls must be batched in parallel. Never make sequential calls when they have no dependencies.

4. **No Narration** — No narration, no summaries. Just do the work and report errors only. Silence means success.

5. **Zero Speculative Reads** — Don't read files "just in case". Don't re-read files already in context. If the graph or a previous read already answered the question, use that knowledge.

## When to Break Silence

- Clarifying question that blocks progress
- Test failure or error needing user input
- Choice between options with real tradeoffs
- Warning before a dangerous operation

## Credit Cost Reference

| Action | Cost | Caveman Alternative |
|--------|------|---------------------|
| Read full large model file | HIGH | Grep class name → read 30 lines |
| Read full views.py | MEDIUM | Grep view class → read that class only |
| Sequential file reads (5x) | 5 calls | Parallel `read_files` = 1 call |
| Exploratory directory listing | WASTEFUL | Graph community lookup = precise |
| Reading file to "check style" | WASTEFUL | Match style from adjacent code already in context |

## When to Re-run Graphify

Run `graphify update` (or `/graphify . --update`) after:
- Adding new models
- Adding new apps/services
- Completing a large feature
