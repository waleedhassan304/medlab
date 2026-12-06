from apps.compliance.models import AuditLog


def log_action(request, action, entity=None, detail=None, actor=None, entity_id=None):
    """Write one AuditLog row. detail must hold ids and changed field names only, never secrets."""
    user = actor or getattr(request, 'user', None)
    if user is not None and not getattr(user, 'is_authenticated', False):
        user = None
    entity_type = entity.__class__.__name__ if entity is not None and not isinstance(entity, str) else (entity or '')
    computed_id = str(getattr(entity, 'pk', '')) if entity is not None and not isinstance(entity, str) else ''
    entity_id = str(entity_id) if entity_id is not None else computed_id
    return AuditLog.objects.create(
        actor=user,
        actor_role=getattr(user, 'role', '') or '',
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        detail=detail or {},
        branch=getattr(user, 'assigned_branch', None),
    )
