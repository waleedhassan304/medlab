from django.contrib import admin
from apps.clinical.models import Patient, DiagnosticOrder, Specimen, Result

class ResultInline(admin.TabularInline):
    model = Result
    extra = 0
    fields = ('analyte', 'measured_value', 'unit', 'is_critical_high', 'is_critical_low', 'is_abnormal', 'delta_flag', 'verified_by')

class SpecimenInline(admin.TabularInline):
    model = Specimen
    extra = 0
    fields = ('barcode', 'tube_type', 'department', 'status', 'collected_at', 'received_at_bench')

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('mr_number', 'full_name', 'gender', 'age_years', 'phone_number', 'cnic', 'city', 'registered_branch', 'created_at')
    list_filter = ('gender', 'registered_branch', 'city')
    search_fields = ('mr_number', 'full_name', 'cnic', 'phone_number')
    ordering = ('-created_at',)

@admin.register(DiagnosticOrder)
class DiagnosticOrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'patient', 'branch', 'priority', 'status', 'referring_doctor', 'net_payable', 'created_at')
    list_filter = ('status', 'priority', 'branch')
    search_fields = ('order_number', 'patient__full_name', 'patient__mr_number', 'referring_doctor__username')
    inlines = [SpecimenInline]
    ordering = ('-created_at',)

@admin.register(Specimen)
class SpecimenAdmin(admin.ModelAdmin):
    list_display = ('barcode', 'order', 'tube_type', 'department', 'status', 'collected_at', 'received_at_bench', 'collector')
    list_filter = ('status', 'department', 'tube_type')
    search_fields = ('barcode', 'order__order_number', 'order__patient__full_name')
    inlines = [ResultInline]
    ordering = ('-collected_at',)

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('specimen', 'analyte', 'measured_value', 'unit', 'is_critical_high', 'is_critical_low', 'is_abnormal', 'delta_flag', 'verified_by', 'verified_at')
    list_filter = ('is_critical_high', 'is_critical_low', 'is_abnormal', 'delta_flag', 'analyte__department')
    search_fields = ('specimen__barcode', 'analyte__name', 'specimen__order__patient__full_name')
    ordering = ('-created_at',)

