---
inclusion: manual
---

# Skill: Multi-Tenant Organization Scoping

## When to Use

When creating any API endpoint, queryset, or data operation that touches tenant-specific data. This is required for every model that has an Organization foreign key.

## Pattern 1: Scoping in APIView

```python
class MyDataAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = request.user.organization
        if not org:
            return Response({"error": "No organization context"}, status=403)
        items = MyModel.objects.filter(organization=org)
        return Response(MySerializer(items, many=True).data)
```

## Pattern 2: Scoped Create with Audit Fields

```python
class MyCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        org = request.user.organization
        serializer = MyWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(
            organization=org,
            created_by=request.user.id,
            updated_by=request.user.id,
        )
        return Response(serializer.data, status=201)
```

## Pattern 3: Superadmin Bypass

```python
def get(self, request):
    user = request.user
    if user.is_superuser:
        items = MyModel.objects.all()
    elif user.organization:
        items = MyModel.objects.filter(organization=user.organization)
    else:
        items = MyModel.objects.none()
    return Response(MySerializer(items, many=True).data)
```

## Pattern 4: Using request.tenant (Set by Middleware)

```python
class MyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tenant = request.tenant
        if not tenant and not request.user.is_superuser:
            return Response({"error": "No organization context"}, status=403)
        items = MyModel.objects.filter(organization=tenant)
        return Response(MySerializer(items, many=True).data)
```

## Pattern 5: Soft Delete Awareness

```python
# Correct — excludes soft-deleted records
items = MyModel.objects.filter(organization=org)

# Only when you explicitly need deleted records
items = MyModel.all_objects.filter(organization=org)
```

## Rules

- EVERY queryset touching tenant data MUST filter by organization
- Use `request.tenant` or `request.user.organization` for auth context
- Superusers bypass org scoping — intentional for admin operations
- Always use `.objects` (not `.all_objects`) unless you need soft-deleted records
- Financial data MUST be org-scoped
- Test org scoping explicitly: verify queries return only data for the authenticated org
