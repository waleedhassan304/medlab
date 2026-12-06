from django.db import models
from django.contrib.auth.models import AbstractUser

class RoleChoices(models.TextChoices):
    SUPER_ADMIN = 'SUPER_ADMIN', 'Super Administrator'
    LAB_ADMIN = 'LAB_ADMIN', 'Lab Administrator / Manager'
    PATHOLOGIST = 'PATHOLOGIST', 'Consultant Pathologist'
    TECHNOLOGIST = 'TECHNOLOGIST', 'Medical Technologist / Senior'
    TECHNICIAN = 'TECHNICIAN', 'Laboratory Technician'
    RECEPTIONIST = 'RECEPTIONIST', 'Front Desk Receptionist'
    FINANCE = 'FINANCE', 'Corporate Finance Officer'
    PHLEBOTOMIST = 'PHLEBOTOMIST', 'Phlebotomist / Collector'
    REFERRING_DOCTOR = 'REFERRING_DOCTOR', 'Referring Doctor'
    PATIENT = 'PATIENT', 'Patient'

class User(AbstractUser):
    role = models.CharField(max_length=30, choices=RoleChoices.choices, default=RoleChoices.TECHNICIAN)
    employee_id = models.CharField(max_length=50, blank=True, null=True, unique=True)
    cnic = models.CharField(max_length=20, blank=True, null=True)
    council_registration_number = models.CharField(max_length=50, blank=True, null=True, help_text="PMDC, PMF or Nursing Registration")
    bank_account_title = models.CharField(max_length=120, blank=True, default="")
    bank_iban = models.CharField(max_length=34, blank=True, default="", help_text="Used for referral commission payouts")
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    assigned_branch = models.ForeignKey('branches.Branch', on_delete=models.SET_NULL, null=True, blank=True, related_name='staff_members')
    is_mfa_enforced = models.BooleanField(default=False)
    digital_signature = models.ImageField(upload_to='signatures/', null=True, blank=True)
    mfa_secret = models.CharField(max_length=200, blank=True, default='', help_text='Signed TOTP secret, empty when MFA is not enabled')
    preferences = models.JSONField(default=dict, blank=True)
    
    def save(self, *args, **kwargs):
        if self.role == RoleChoices.SUPER_ADMIN:
            self.is_staff = True
            self.is_superuser = True
        elif self.role == RoleChoices.LAB_ADMIN:
            self.is_staff = True
        super().save(*args, **kwargs)
        try:
            from apps.accounts.rbac import assign_user_role_rbac
            assign_user_role_rbac(self)
        except Exception:
            pass

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"
