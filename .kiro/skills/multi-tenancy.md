---
inclusion: manual
---

# Skill: Multi-Tenancy & Feature Entitlements

## When to Use

When working with tenant configuration, feature entitlements, or tenant onboarding flows.

## Pattern 1: Feature-Gated View

```python
from common.middleware.feature_gate import requires_feature
from django.utils.decorators import method_decorator

@method_decorator(requires_feature('MY_FEATURE'), name='dispatch')
class MyFeatureView(APIView):
    permission_classes = [IsAuthenticated]
    # ...
```

## Pattern 2: Checking Feature Entitlement in Code

```python
from common.tenant_utils import has_feature, get_feature_config

if has_feature(request.tenant, 'MY_FEATURE'):
    config = get_feature_config(request.tenant, 'MY_FEATURE')
    max_items = config.get('max_items', 50)
```

## Pattern 3: Using Scoping Mixin

```python
from common.middleware.tenant_scope import ScopedQuerySetMixin

class MyView(ScopedQuerySetMixin, generics.ListAPIView):
    queryset = MyModel.objects.all()
    org_field = 'organization_id'
```

## Rules

- Always use `request.tenant` (set by tenant middleware) for org context in new code
- Use `@requires_feature` decorator for view-level feature gates
- Use `has_feature()` for code-level feature checks
- Superadmins can override org context via query parameter
