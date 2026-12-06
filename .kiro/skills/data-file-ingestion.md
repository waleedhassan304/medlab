---
inclusion: manual
---

# Skill: Data File Ingestion Pipeline

## When to Use

When building a feature that accepts file uploads (CSV, images, documents), parses them, validates data, and upserts to the database.

## Pipeline Steps

### Step 1: Accept File Upload

```python
from rest_framework.parsers import MultiPartParser, FormParser

class FileUploadAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response({"error": "No file provided"}, status=400)
        # Validate and enqueue
        task = process_file_task.delay(file_data, file.name, str(request.user.organization.id))
        return Response({"task_id": task.id, "status": "accepted"}, status=202)
```

### Step 2: Parse in Celery Task

```python
@shared_task(bind=True)
def process_file_task(self, file_path, original_filename, org_id):
    df = pd.read_csv(file_path)
    records = df.to_dict("records")
    # Process, validate, upsert...
    os.unlink(file_path)
    return {"created": created_count, "updated": updated_count, "errors": error_count}
```

## Rules

- Always process files in Celery tasks — never synchronously
- Always validate file type before processing
- Always clean up temp files after processing
- Always scope imported data by organization
- Use `update_or_create` for re-imports
- Log errors per-record, don't stop entire import on individual failures
