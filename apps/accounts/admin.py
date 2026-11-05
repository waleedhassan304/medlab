from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from apps.accounts.models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        'username', 'email', 'first_name', 'last_name', 
        'role', 'employee_id', 'assigned_branch', 
        'council_registration_number', 'is_staff', 'is_active'
    )
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'assigned_branch')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'employee_id', 'cnic', 'council_registration_number')
    ordering = ('username',)

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Clinical & Institutional Profile', {
            'fields': (
                'role', 'employee_id', 'cnic', 'phone_number',
                'council_registration_number', 'assigned_branch',
                'is_mfa_enforced', 'digital_signature'
            )
        }),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Clinical Profile', {
            'fields': (
                'role', 'employee_id', 'cnic', 'phone_number',
                'council_registration_number', 'assigned_branch'
            )
        }),
    )

