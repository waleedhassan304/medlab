from django.db import models

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True, null=True)
    head_of_department = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    
    def __str__(self):
        return f"{self.name} ({self.code})"

class Profile(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='profiles')
    standard_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="What one test costs the lab (reagents, consumables). Used for profit reports only.")
    max_discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=20.00, help_text="Maximum allowed discount percentage set by Lab Admin / Super Admin")
    loinc_code = models.CharField(max_length=50, blank=True, null=True)
    specimen_type = models.CharField(max_length=100, default='EDTA Whole Blood')
    turnaround_minutes = models.IntegerField(default=120)
    is_auto_verify = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.code} - {self.name}"

class Analyte(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='analytes', null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='analytes')
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    unit = models.CharField(max_length=50, blank=True, null=True)
    loinc_code = models.CharField(max_length=50, blank=True, null=True)
    decimal_precision = models.IntegerField(default=1)
    default_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    delta_check_threshold = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    delta_timeframe_hours = models.IntegerField(default=72)
    
    def __str__(self):
        return f"{self.name} ({self.unit or 'No Unit'})"

class ReferenceInterval(models.Model):
    analyte = models.ForeignKey(Analyte, on_delete=models.CASCADE, related_name='reference_intervals')
    gender = models.CharField(max_length=10, choices=[('ALL', 'All'), ('M', 'Male'), ('F', 'Female')], default='ALL')
    age_min_years = models.IntegerField(default=0)
    age_max_years = models.IntegerField(default=120)
    normal_low = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    normal_high = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    critical_low = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    critical_high = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    text_range = models.CharField(max_length=150, blank=True, null=True)
    
    def __str__(self):
        return f"{self.analyte.name} ({self.gender} {self.age_min_years}-{self.age_max_years}y): {self.normal_low}-{self.normal_high}"
