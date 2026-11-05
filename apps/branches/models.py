from django.db import models

class BranchType(models.TextChoices):
    MAIN_HUB = 'MAIN_HUB', 'Main Processing Hub'
    REGIONAL_HUB = 'REGIONAL_HUB', 'Regional Reference Hub'
    SATELLITE = 'SATELLITE', 'Satellite Testing Lab'
    COLLECTION_CENTER = 'COLLECTION_CENTER', 'Collection Center / Kiosk'

class Branch(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)
    branch_type = models.CharField(max_length=30, choices=BranchType.choices, default=BranchType.MAIN_HUB)
    city = models.CharField(max_length=100)
    address = models.TextField()
    phone = models.CharField(max_length=50)
    email = models.EmailField(blank=True, null=True)
    phc_license_number = models.CharField(max_length=100, blank=True, null=True)
    phc_license_expiry = models.DateField(blank=True, null=True)
    daily_capacity = models.IntegerField(default=500)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.code} - {self.name} ({self.city})"
