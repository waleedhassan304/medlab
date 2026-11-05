from django.contrib import admin
from apps.branches.models import Branch

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'branch_type', 'city', 'phone', 'phc_license_number', 'daily_capacity', 'is_active')
    list_filter = ('branch_type', 'city', 'is_active')
    search_fields = ('code', 'name', 'city', 'phc_license_number', 'phone')
    ordering = ('code',)

