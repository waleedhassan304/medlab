from django.contrib import admin
from apps.compliance.models import QualityControlRun, AdverseIncident

@admin.register(QualityControlRun)
class QualityControlRunAdmin(admin.ModelAdmin):
    list_display = ('analyte', 'control_lot_number', 'control_level', 'target_mean', 'standard_deviation', 'measured_value', 'z_score', 'is_in_control', 'technician', 'created_at')
    list_filter = ('is_in_control', 'control_level', 'analyte__department')
    search_fields = ('analyte__name', 'control_lot_number')
    ordering = ('-created_at',)

@admin.register(AdverseIncident)
class AdverseIncidentAdmin(admin.ModelAdmin):
    list_display = ('incident_number', 'branch', 'severity', 'title', 'reported_by', 'is_resolved', 'created_at')
    list_filter = ('severity', 'is_resolved', 'branch')
    search_fields = ('incident_number', 'title', 'description')
    ordering = ('-created_at',)

