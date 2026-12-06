---
inclusion: auto
---

# Knowledge Graph Navigation (Pulse)

A pre-built knowledge graph of this project may live in `graphify-out/GRAPH_REPORT.md` (generated via the graphify skill).

## How to Use the Graph

If the graph exists, always check it before reading source files. Reading raw files without the graph wastes credits.

### Navigation Pattern
1. Open `graphify-out/GRAPH_REPORT.md`
2. Find the relevant community by topic
3. Identify the specific nodes (classes/functions) in that community
4. Open only those files, not the whole app

## Rules — Use the Graph First, Save Credits

BEFORE grepping or reading files:

1. "Where is model X defined?" — search god nodes in GRAPH_REPORT.md
2. "What apps use model Y?" — check Y's edge count; high edges means used across many apps
3. "Which app owns endpoint Z?" — find Z in the community list, then open only that app's views.py
4. "What does changing common/models.py affect?" — it is likely a god node; expect cross-app impact
5. Only open raw files when the graph points you to a specific file and you need implementation details

**Credit-saving pattern:**
- 1 graph read replaces 10-20 grep/file reads
- Never grep large model files for a class name — the graph already has all model nodes indexed

## When to Re-run Graphify
Run `graphify update` after adding new models, new apps, or completing a large feature.
