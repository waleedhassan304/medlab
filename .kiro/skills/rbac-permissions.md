---
inclusion: manual
---

# Skill: RBAC Permission Management

## When to Use

When adding new permissions, creating new roles, implementing permission checks in views, or working with bolt-on permission bundles.

## Pattern 1: Adding a New Permission

1. Add the permission tuple to the appropriate capability area in the permissions file:
```python
MY_CAPABILITY_AREA = [
    ...
    ('my_new_permission', 'Can do something new'),
]
```

2. Add it to the relevant roles in the role-permission map:
```python
'Organization_Admin': {
    ...
    'my_new_permission',
},
```

3. Create a data migration to sync the permission to the database.

## Pattern 2: Checking Permissions in Views

```python
from common.permissions_rbac import DjangoGroupPermission

class MyView(APIView):
    permission_classes = [IsAuthenticated, DjangoGroupPermission]
    required_permissions = ['common.my_permission']
```

Or use the utility function:
```python
from common.rbac_utils import user_has_capability

if user_has_capability(request.user, 'my_capability'):
    # do something
```

## Pattern 3: Granting a Bolt-On

```python
from common.rbac_utils import grant_bolt_on, revoke_bolt_on, get_user_bolt_ons

# Grant
grant_bolt_on(user, 'my_bolt_on')

# Revoke
revoke_bolt_on(user, 'my_bolt_on')

# Check active bolt-ons
active = get_user_bolt_ons(user)
```

## Rules

- Never create Django Group/Permission objects manually — use RBAC utility helpers
- Always add new permissions to the capability area lists
- Always update the role-permission map when adding permissions
- Always create a data migration to sync permissions to the database
- Bolt-ons validate compatible roles — a bolt-on can only be granted to users in compatible roles
