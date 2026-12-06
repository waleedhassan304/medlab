---
inclusion: manual
---

# Skill: DRF API Endpoint Scaffolding

## When to Use

When creating a new REST API endpoint in the Pulse project.

## Step 1: Define the Model (in common/models.py or app-specific)

```python
class MyResource(SafeDeleteModel):
    _safedelete_policy = SOFT_DELETE_CASCADE
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "Organization", on_delete=models.SET_NULL,
        related_name="my_resources", null=True, blank=True,
    )
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, default='active')
    created_by = models.UUIDField(null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_by = models.UUIDField(null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
```

Then run: `python manage.py makemigrations`

## Step 2: Create Serializers

```python
class MyResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = MyResource
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at", "created_by", "updated_by"]
```

## Step 3: Create the View

```python
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema

@extend_schema(tags=["My Feature"])
class MyResourceListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = request.user.organization
        if not org:
            return Response({"error": "No organization context"}, status=403)
        items = MyResource.objects.filter(organization=org)
        return Response(MyResourceSerializer(items, many=True).data)

    def post(self, request):
        serializer = MyResourceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(
            created_by=request.user.id,
            updated_by=request.user.id,
            organization=request.user.organization,
        )
        return Response(serializer.data, status=201)
```

## Step 4: Register URLs

```python
urlpatterns = [
    path("my-resources/", MyResourceListCreateAPIView.as_view(), name="my-resources"),
]
```

## Rules

- Use `SafeDeleteModel` with `SOFT_DELETE_CASCADE` for soft delete support
- Use UUID primary keys
- Always scope querysets by `request.user.organization` or `request.tenant`
- Always set `created_by`/`updated_by` in create/update operations
- Add `@extend_schema(tags=[...])` for Swagger documentation
- URL patterns use kebab-case
- Run `python manage.py makemigrations` after model changes
