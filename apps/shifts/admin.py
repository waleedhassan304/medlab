from django.contrib import admin
from apps.shifts.models import ShiftRoster, ShiftAttendance

class ShiftAttendanceInline(admin.StackedInline):
    model = ShiftAttendance
    extra = 0

@admin.register(ShiftRoster)
class ShiftRosterAdmin(admin.ModelAdmin):
    list_display = ('staff_member', 'branch', 'department', 'date', 'shift_type', 'bench_name', 'is_published')
    list_filter = ('shift_type', 'branch', 'department', 'is_published')
    search_fields = ('staff_member__username', 'bench_name')
    inlines = [ShiftAttendanceInline]
    ordering = ('-date',)

@admin.register(ShiftAttendance)
class ShiftAttendanceAdmin(admin.ModelAdmin):
    list_display = ('roster', 'clock_in_time', 'clock_out_time', 'is_late', 'overtime_hours')
    list_filter = ('is_late',)
    search_fields = ('roster__staff_member__username',)

