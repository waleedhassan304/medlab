from rest_framework.permissions import BasePermission, SAFE_METHODS

SUPER = 'SUPER_ADMIN'
ALL_STAFF = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE', 'RECEPTIONIST', 'TECHNICIAN', 'TECHNOLOGIST',
             'PATHOLOGIST', 'PHLEBOTOMIST']
BENCH = ['TECHNICIAN', 'TECHNOLOGIST']


class RoleAccess(BasePermission):
    """Role gate. A view sets read_roles, write_roles and optional action_roles = {action: roles}.
    A missing setting means deny, so no endpoint is open by omission."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        role = getattr(user, 'role', None)
        action = getattr(view, 'action', None)
        overrides = getattr(view, 'action_roles', {}) or {}
        if action in overrides:
            roles = overrides[action]
        elif request.method in SAFE_METHODS:
            roles = getattr(view, 'read_roles', None)
        else:
            roles = getattr(view, 'write_roles', None)
        if roles is None:
            return False
        return role in roles


def is_super(user):
    return getattr(user, 'role', None) == SUPER


class BranchScopedMixin:
    """Limit rows to the caller. Super Admin sees all. Staff see their assigned branch only.
    branch_field: ORM path to the branch. doctor_field / patient_field: own-record paths."""
    branch_field = None
    doctor_field = None
    patient_field = None

    def scope_queryset(self, qs):
        user = self.request.user
        role = getattr(user, 'role', None)
        if role == SUPER:
            bid = self.request.query_params.get('branch')
            if bid and bid.isdigit() and self.branch_field:
                return qs.filter(**{self.branch_field: int(bid)})
            return qs
        if role == 'REFERRING_DOCTOR':
            return qs.filter(**{self.doctor_field: user}).distinct() if self.doctor_field else qs.none()
        if role == 'PATIENT':
            return qs.filter(**{self.patient_field: user}) if self.patient_field else qs.none()
        if self.branch_field is None:
            return qs
        if not user.assigned_branch_id:
            return qs.none()
        return qs.filter(**{self.branch_field: user.assigned_branch_id})

    def get_queryset(self):
        return self.scope_queryset(super().get_queryset())
