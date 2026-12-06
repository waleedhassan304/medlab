---
inclusion: always
---

<!------------------------------------------------------------------------------------
   Parallel task execution strategy for the Pulse LMS platform.
------------------------------------------------------------------------------------>

# Parallel Task Execution Strategy

## Overview

When executing implementation tasks from `tasks.md`, maximize throughput by delegating independent tasks to sub-agents running in parallel. This reduces total implementation time while maintaining correctness.

## When to Use Parallel Execution

- Multiple tasks in `tasks.md` that touch different files or different services
- Tasks that are independent (no shared model, no shared file, no migration ordering dependency)
- Test writing tasks for different services or modules

## When NOT to Use Parallel Execution

- Tasks that modify the same file (e.g., two tasks both editing `common/models.py`)
- Tasks with migration dependencies (model creation must precede FK references)
- Tasks where one task's output is another task's input
- Tasks modifying danger zone files (`common/models.py`, `common/models_dtc.py`, `common/models_staff.py`, `common/models_tenant.py`, `common/authentication.py`, `common/permissions_rbac.py`, `common/middleware/tenant_scope.py`, `common/settings/base.py`, etc.)
- Tasks involving financial logic (Dash disbursement, token operations, DTC subscriptions) — these need sequential verification

## Execution Flow

### Step 1: Dependency Analysis

Before executing any tasks, analyze the full task list:

1. Map each task to the files it will create or modify
2. Identify shared file dependencies between tasks
3. Identify data dependencies (e.g., Task B needs the model created in Task A)
4. Group tasks into execution batches where all tasks in a batch are independent

### Step 2: Batch Formation

Organize tasks into ordered batches:

```
Batch 1: [Task A, Task C, Task E]  ← all independent, run in parallel
Batch 2: [Task B, Task D]          ← depend on Batch 1 outputs, run in parallel
Batch 3: [Task F]                  ← depends on Batch 2, run alone
```

### Step 3: Parallel Dispatch

For each batch:

1. Invoke one sub-agent per task using `general-task-execution`
2. Include in each sub-agent prompt:
   - The specific task description and acceptance criteria
   - Relevant sections from `requirements.md` and `design.md`
   - File paths the task should modify
   - Any constraints from steering files
3. Wait for ALL sub-agents in the batch to complete before starting the next batch

### Step 4: Integration Verification

After each batch completes:

1. Run `getDiagnostics` on all modified files
2. Check for import conflicts or duplicate definitions
3. If conflicts exist, resolve them before proceeding to the next batch

After ALL batches complete:

1. Run `make test-{service}` for all affected services
2. Verify no cross-file integration issues

## Sub-Agent Prompt Template

When delegating a task to a sub-agent, include:

```
Task: {task description from tasks.md}
Spec: {path to spec directory}
Design context: {relevant section from design.md}
Files to modify: {list of files}
Constraints:
- Follow code-style.md conventions
- Follow karpathy-guidelines.md (surgical changes, simplicity first)
- Use existing utilities in common/ before creating new ones
- Ensure organization scoping where applicable
- Use .objects (not .all_objects) unless soft-deleted records are needed
```

## Common Parallel Batching Patterns

### New Feature (typical)

```
Batch 1: Model creation in common/models.py + Serializer in common/serializers.py (if independent)
Batch 2: View creation in service + URL routing (view depends on serializer)
Batch 3: Celery task creation (may depend on model)
Batch 4: Test writing (all test files independent, parallel per service)
Batch 5: Verification tasks
```

### Multi-Service Feature

```
Batch 1: Model changes in common/models.py (sequential — single file)
Batch 2: Serializer + view changes across services (parallel per service)
Batch 3: Test writing (parallel per service)
Batch 4: Integration verification
```

## Limitations

- Kiro's model selection is controlled at the IDE/platform level, not per sub-agent
- Sub-agents share the same model configuration as the parent agent
- Maximum parallelism depends on the task independence — some features are inherently sequential
- `common/models.py` is a bottleneck — model changes must be sequential since most models live in one file (additional models in `models_dtc.py`, `models_staff.py`, `models_tenant.py`)
