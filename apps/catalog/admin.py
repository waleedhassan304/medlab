from django.contrib import admin
from apps.catalog.models import Department, Profile, Analyte, ReferenceInterval

class ReferenceIntervalInline(admin.TabularInline):
    model = ReferenceInterval
    extra = 1

class AnalyteInline(admin.TabularInline):
    model = Analyte
    extra = 1
    fields = ('code', 'name', 'unit', 'loinc_code', 'default_price', 'delta_check_threshold')

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'head_of_department')
    search_fields = ('code', 'name')

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'standard_price', 'specimen_type', 'turnaround_minutes', 'is_auto_verify', 'is_active')
    list_filter = ('department', 'specimen_type', 'is_auto_verify', 'is_active')
    search_fields = ('code', 'name', 'loinc_code')
    inlines = [AnalyteInline]

@admin.register(Analyte)
class AnalyteAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'profile', 'unit', 'default_price', 'delta_check_threshold', 'loinc_code')
    list_filter = ('department', 'profile')
    search_fields = ('code', 'name', 'loinc_code')
    inlines = [ReferenceIntervalInline]

@admin.register(ReferenceInterval)
class ReferenceIntervalAdmin(admin.ModelAdmin):
    list_display = ('analyte', 'gender', 'age_min_years', 'age_max_years', 'normal_low', 'normal_high', 'critical_low', 'critical_high', 'text_range')
    list_filter = ('gender', 'analyte__department')
    search_fields = ('analyte__name', 'analyte__code')

