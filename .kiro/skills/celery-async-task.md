---
inclusion: manual
---

# Skill: Celery Async Task + Status Polling

## When to Use

When implementing any long-running operation: report generation, external API calls, bulk processing, or any operation that takes more than a few seconds.

## Pattern: Enqueue → Return Task ID → Poll Status

### Step 1: Define the Celery Task

```python
# {app_name}/tasks.py
import logging
import time
from celery import shared_task

logger = logging.getLogger(__name__)

@shared_task(bind=True)
def my_long_running_task(self, param1: str, param2: str) -> dict:
    """
    Describe what this task does.
    Always return a JSON-serializable dict.
    """
    start_time = time.perf_counter()
    try:
        result = do_something(param1, param2)
        elapsed = time.perf_counter() - start_time
        return {"status": "success", "result": result, "elapsed_time": elapsed}
    except Exception as e:
        logger.error("Task failed: %s", str(e), exc_info=True)
        return {"status": "error", "error": str(e), "elapsed_time": time.perf_counter() - start_time}
```

### Step 2: Enqueue from the View

```python
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .tasks import my_long_running_task

class MyTaskAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        param1 = request.data.get("param1")
        if not param1:
            return Response({"error": "param1 is required"}, status=status.HTTP_400_BAD_REQUEST)
        task = my_long_running_task.delay(param1, request.data.get("param2", ""))
        return Response({"task_id": task.id, "status": "accepted"}, status=status.HTTP_202_ACCEPTED)
```

### Step 3: Status Polling Endpoint

```python
from celery.result import AsyncResult

class CheckTaskStatusAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        result = AsyncResult(task_id)
        if result.state == "PENDING":
            return Response({"task_id": task_id, "status": "pending"})
        elif result.state == "SUCCESS":
            return Response({"task_id": task_id, "status": "completed", "result": result.result})
        elif result.state == "FAILURE":
            return Response({"task_id": task_id, "status": "failed", "error": str(result.result)}, status=500)
        else:
            return Response({"task_id": task_id, "status": result.state})
```

## Rules

- Always use `@shared_task(bind=True)` for tasks that need `self`
- Always return JSON-serializable dicts — Celery uses JSON serializer
- Never change task function names or argument signatures without checking Redis for queued tasks
- Use `select_related`/`prefetch_related` in tasks to avoid N+1 queries
- Long-running tasks should update a status field on the model so the frontend can poll
- Wrap external API calls in try/catch
- Use `logger.error()` with `exc_info=True`, never `print()`
- For financial tasks, use idempotency keys to prevent double-processing
