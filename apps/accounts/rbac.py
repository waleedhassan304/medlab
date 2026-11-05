"""
MedLab LIMS — Enterprise Role-Based Access Control (RBAC) System
Defines system groups, permissions, and automatic synchronization matching 
Section 0.3.3 of lab_screen_specifications.md.
"""

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from apps.accounts.models import RoleChoices

ROLE_PERMISSIONS_MAP = {
    RoleChoices.SUPER_ADMIN: '__all__',
    RoleChoices.LAB_ADMIN: [
        'view_user', 'view_branch', 'change_branch',
        'view_department', 'view_profile', 'view_analyte',
        'view_patient', 'change_patient',
        'view_diagnosticorder', 'change_diagnosticorder',
        'view_specimen', 'change_specimen',
        'view_result', 'change_result',
        'view_invoice', 'view_payment',
        'view_shiftroster', 'add_shiftroster', 'change_shiftroster',
        'view_qualitycontrolrun', 'change_qualitycontrolrun',
        'view_adverseincident', 'add_adverseincident', 'change_adverseincident',
    ],
    RoleChoices.PATHOLOGIST: [
        'view_patient', 'view_diagnosticorder', 'view_specimen',
        'view_result', 'change_result',  # Verification and signing
        'view_profile', 'view_analyte',
        'view_qualitycontrolrun',
        'view_adverseincident', 'add_adverseincident',
    ],
    RoleChoices.TECHNOLOGIST: [
        'view_patient', 'view_diagnosticorder', 'change_diagnosticorder',
        'view_specimen', 'change_specimen',
        'view_result', 'add_result', 'change_result',
        'view_profile', 'view_analyte',
        'view_qualitycontrolrun', 'add_qualitycontrolrun', 'change_qualitycontrolrun',
        'view_shiftroster',
    ],
    RoleChoices.TECHNICIAN: [
        'view_diagnosticorder',
        'view_specimen', 'change_specimen',
        'view_result', 'add_result', 'change_result',
        'view_profile', 'view_analyte',
        'view_shiftroster',
    ],
    RoleChoices.RECEPTIONIST: [
        'view_patient', 'add_patient', 'change_patient',
        'view_diagnosticorder', 'add_diagnosticorder', 'change_diagnosticorder',
        'view_specimen', 'add_specimen',
        'view_invoice', 'add_invoice', 'change_invoice',
        'view_payment', 'add_payment',
        'view_profile', 'view_analyte',
    ],
    RoleChoices.PHLEBOTOMIST: [
        'view_patient',
        'view_diagnosticorder',
        'view_specimen', 'add_specimen', 'change_specimen',  # Sample collection & draw confirmation
        'view_shiftroster',
    ],
    RoleChoices.REFERRING_DOCTOR: [
        'view_patient',
        'view_diagnosticorder', 'add_diagnosticorder',
        'view_result',
        'view_doctorcommissionentry',
    ],
    RoleChoices.PATIENT: [
        'view_diagnosticorder',
        'view_result',
        'view_invoice',
    ],
}

def setup_rbac_roles():
    """
    Creates Django Groups for every RoleChoice and assigns their granular model permissions.
    """
    for role_code, role_label in RoleChoices.choices:
        group, _ = Group.objects.get_or_create(name=role_code)
        perms_list = ROLE_PERMISSIONS_MAP.get(role_code, [])

        if perms_list == '__all__':
            # Super admin gets all permissions
            all_perms = Permission.objects.all()
            group.permissions.set(all_perms)
        else:
            perms_to_add = []
            for codename in perms_list:
                try:
                    p = Permission.objects.get(codename=codename)
                    perms_to_add.append(p)
                except Permission.DoesNotExist:
                    pass
            group.permissions.set(perms_to_add)

def assign_user_role_rbac(user):
    """
    Synchronizes user's Django Group memberships based on their assigned role.
    """
    if not user.role:
        return
    
    # Ensure role group exists
    group, _ = Group.objects.get_or_create(name=user.role)
    
    # Clear existing role groups and add the target one
    role_group_names = [c[0] for c in RoleChoices.choices]
    user.groups.remove(*Group.objects.filter(name__in=role_group_names))
    user.groups.add(group)

    # Set staff access for roles that access management interfaces
    if user.role in [RoleChoices.SUPER_ADMIN, RoleChoices.LAB_ADMIN]:
        user.is_staff = True
    if user.role == RoleChoices.SUPER_ADMIN:
        user.is_superuser = True

