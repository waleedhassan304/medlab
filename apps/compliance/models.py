from django.db import models

class QualityControlRun(models.Model):
    analyte = models.ForeignKey('catalog.Analyte', on_delete=models.CASCADE, related_name='qc_runs')
    control_lot_number = models.CharField(max_length=60, default='PC-9912')
    control_level = models.CharField(max_length=50, default='Level 2 (Normal/Target)')
    target_mean = models.DecimalField(max_digits=10, decimal_places=3)
    standard_deviation = models.DecimalField(max_digits=10, decimal_places=3)
    measured_value = models.DecimalField(max_digits=10, decimal_places=3)
    z_score = models.DecimalField(max_digits=6, decimal_places=2)
    westgard_rule_evaluation = models.CharField(max_length=200, default='All rules passed')
    is_in_control = models.BooleanField(default=True)
    technician = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    corrective_action = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"QC for {self.analyte.name}: {self.measured_value} (Z={self.z_score})"

class IncidentSeverity(models.TextChoices):
    MINOR = 'MINOR', 'Minor (Near-Miss)'
    MODERATE = 'MODERATE', 'Moderate (Delayed Report / Redraw)'
    CRITICAL = 'CRITICAL', 'Critical (Adverse Clinical Deviation)'

class AdverseIncident(models.Model):
    incident_number = models.CharField(max_length=50, unique=True)
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE)
    severity = models.CharField(max_length=30, choices=IncidentSeverity.choices, default=IncidentSeverity.MINOR)
    title = models.CharField(max_length=250)
    description = models.TextField()
    immediate_action_taken = models.TextField()
    root_cause_analysis = models.TextField(blank=True, null=True)
    capa_plan = models.TextField(blank=True, null=True)
    reported_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    assigned_to = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_incidents')
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.incident_number}: {self.title} ({self.severity})"



class AuditLog(models.Model):
    """Insert-only record of security and business actions (spec page 6)."""
    actor = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_entries')
    actor_role = models.CharField(max_length=30, blank=True)
    action = models.CharField(max_length=60, db_index=True)
    entity_type = models.CharField(max_length=60, blank=True)
    entity_id = models.CharField(max_length=60, blank=True)
    detail = models.JSONField(default=dict, blank=True)
    branch = models.ForeignKey('branches.Branch', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.action} {self.entity_type}:{self.entity_id}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("AuditLog entries are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("AuditLog entries cannot be deleted.")


class InventoryItem(models.Model):
    """Reagent or consumable lot held at a branch (page 17). One row per lot."""
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='inventory_items')
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=60)
    lot_number = models.CharField(max_length=60, blank=True, default='')
    unit = models.CharField(max_length=30, default='unit')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reorder_level = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expiry_date = models.DateField(null=True, blank=True)
    requires_cold_chain = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['branch', 'sku', 'lot_number'], name='unique_lot_per_branch')]

    def __str__(self):
        return f"{self.name} ({self.lot_number})"


class CriticalNotification(models.Model):
    """Legal record that a critical result was phoned or emailed and read back (pages 27 and 52)."""
    result = models.ForeignKey('clinical.Result', on_delete=models.CASCADE, related_name='critical_notifications')
    notified_user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='critical_alerts_received')
    recipient_name = models.CharField(max_length=200, blank=True)
    notified_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, related_name='critical_alerts_sent')
    method = models.CharField(max_length=20, choices=[('PHONE', 'Telephone'), ('EMAIL', 'Email'), ('IN_PERSON', 'In person')], default='PHONE')
    read_back_confirmed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Critical result {self.result_id} notified via {self.method}"


class Equipment(models.Model):
    """Analyser or instrument at a branch. Result entry for its department is blocked when no unit is calibrated."""
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='equipment')
    department = models.ForeignKey('catalog.Department', on_delete=models.PROTECT, related_name='equipment')
    name = models.CharField(max_length=150)
    serial_number = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['branch', 'serial_number'], name='unique_equipment_serial_per_branch')]

    def __str__(self):
        return f"{self.name} ({self.serial_number})"


class CalibrationLog(models.Model):
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='calibrations')
    performed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    performed_at = models.DateTimeField()
    passed = models.BooleanField(default=True)
    next_due = models.DateField()
    notes = models.CharField(max_length=300, blank=True, default='')


class SopDocument(models.Model):
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='sops')
    title = models.CharField(max_length=200)
    version = models.CharField(max_length=20, default='1.0')
    body = models.TextField()
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['branch', 'title', 'version'], name='unique_sop_version_per_branch')]


class SopAcknowledgement(models.Model):
    sop = models.ForeignKey(SopDocument, on_delete=models.CASCADE, related_name='acknowledgements')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    acknowledged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['sop', 'user'], name='one_ack_per_user_per_sop')]


class StaffCredential(models.Model):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='credentials')
    title = models.CharField(max_length=150)
    number = models.CharField(max_length=80, blank=True, default='')
    expiry_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
