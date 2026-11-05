from django.db import models

class ShiftType(models.TextChoices):
    MORNING = 'MORNING', 'Morning (07:00 - 15:00)'
    EVENING = 'EVENING', 'Evening (15:00 - 23:00)'
    NIGHT = 'NIGHT', 'Night (23:00 - 07:00)'
    CUSTOM = 'CUSTOM', 'Custom Rotation'

class ShiftRoster(models.Model):
    staff_member = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='scheduled_shifts')
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='shift_rosters')
    department = models.ForeignKey('catalog.Department', on_delete=models.CASCADE)
    date = models.DateField(db_index=True)
    shift_type = models.CharField(max_length=20, choices=ShiftType.choices, default=ShiftType.MORNING)
    bench_name = models.CharField(max_length=100, default='Hematology Station 1')
    is_published = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.staff_member.username} on {self.date} ({self.shift_type})"

class ShiftAttendance(models.Model):
    roster = models.OneToOneField(ShiftRoster, on_delete=models.CASCADE, related_name='attendance')
    clock_in_time = models.DateTimeField(null=True, blank=True)
    clock_out_time = models.DateTimeField(null=True, blank=True)
    is_late = models.BooleanField(default=False)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    handover_notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Attendance for {self.roster.staff_member.username} ({self.clock_in_time})"

