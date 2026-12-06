from django.db import models

class Patient(models.Model):
    mr_number = models.CharField(max_length=50, unique=True, blank=True)
    full_name = models.CharField(max_length=200)
    father_or_husband_name = models.CharField(max_length=200, blank=True, null=True)
    gender = models.CharField(max_length=10, choices=[('M', 'Male'), ('F', 'Female'), ('O', 'Other')])
    date_of_birth = models.DateField(null=True, blank=True)
    age_years = models.IntegerField(default=0)
    cnic = models.CharField(max_length=30, blank=True, null=True, db_index=True)
    phone_number = models.CharField(max_length=30, db_index=True)
    secondary_phone = models.CharField(max_length=30, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, default='Lahore')
    known_allergies = models.TextField(blank=True, null=True)
    clinical_history = models.TextField(blank=True, null=True)
    registered_branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='patients', blank=True, null=True)
    user_account = models.OneToOneField('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='patient_profile')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.mr_number} - {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.registered_branch_id:
            from apps.branches.models import Branch
            self.registered_branch = Branch.objects.first()
        if self.mr_number:
            return super().save(*args, **kwargs)
        # MR number follows the primary key. A count based number collided as soon as a patient was deleted.
        import uuid
        from django.db import IntegrityError, transaction
        self.mr_number = f"TMP-{uuid.uuid4().hex}"
        super().save(*args, **kwargs)
        n = self.pk
        for _ in range(50):
            try:
                with transaction.atomic():
                    self.mr_number = f"MR-{n:06d}"
                    super().save(update_fields=['mr_number'])
                return
            except IntegrityError:  # number already used by an older record
                n += 1
        raise RuntimeError('Could not allocate an MR number.')

class OrderPriority(models.TextChoices):
    ROUTINE = 'ROUTINE', 'Routine'
    URGENT = 'URGENT', 'Urgent'
    STAT = 'STAT', 'STAT (Emergency)'

class OrderStatus(models.TextChoices):
    ORDERED = 'ORDERED', 'Ordered'
    COLLECTED = 'COLLECTED', 'Sample Collected'
    IN_PROCESS = 'IN_PROCESS', 'In Laboratory Process'
    VERIFIED = 'VERIFIED', 'Verified & Ready'
    DELIVERED = 'DELIVERED', 'Delivered to Patient'
    CANCELLED = 'CANCELLED', 'Cancelled'

class DiagnosticOrder(models.Model):
    order_number = models.CharField(max_length=50, unique=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='orders')
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='orders')
    referring_doctor = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='referred_orders')
    doctor_name_free_text = models.CharField(max_length=200, blank=True, null=True)
    priority = models.CharField(max_length=20, choices=OrderPriority.choices, default=OrderPriority.ROUTINE)
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.ORDERED)
    clinical_notes = models.TextField(blank=True, null=True)
    icd10_code = models.CharField(max_length=50, blank=True, null=True)
    profiles = models.ManyToManyField('catalog.Profile', blank=True)
    analytes = models.ManyToManyField('catalog.Analyte', blank=True)
    security_code = models.CharField(max_length=14, unique=True, null=True, blank=True, help_text='Public verification code MED-XXXX-XXXX, set when the report is signed')
    report_hash = models.CharField(max_length=64, blank=True, default='', help_text='SHA-256 of the signed result snapshot')
    narrative_report = models.TextField(blank=True, default='', help_text='Pathologist narrative or morphology comment printed on the report')
    order_items_json = models.JSONField(default=list, blank=True, help_text="Line-item test profiles with individual fees, discount percentages, and net prices")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    net_payable = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    agent = models.ForeignKey('finance.CommissionAgent', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    assigned_phlebotomist = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders_to_draw')
    assigned_technician = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders_to_run')
    assigned_pathologist = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders_to_sign')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.order_number} ({self.patient.full_name})"

class SpecimenStatus(models.TextChoices):
    PENDING_DRAW = 'PENDING_DRAW', 'Pending Blood Draw'
    COLLECTED = 'COLLECTED', 'Collected by Phlebotomist'
    RECEIVED_BENCH = 'RECEIVED_BENCH', 'Accessioned at Bench'
    REJECTED = 'REJECTED', 'Specimen Rejected'
    PROCESSED = 'PROCESSED', 'Processed & Stored'

class Specimen(models.Model):
    barcode = models.CharField(max_length=60, unique=True)
    order = models.ForeignKey(DiagnosticOrder, on_delete=models.CASCADE, related_name='specimens')
    tube_type = models.CharField(max_length=100, default='EDTA Whole Blood')
    department = models.ForeignKey('catalog.Department', on_delete=models.CASCADE)
    collector = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='collected_specimens')
    collected_at = models.DateTimeField(null=True, blank=True)
    received_at_bench = models.DateTimeField(null=True, blank=True)
    technician_receiver = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='received_specimens')
    status = models.CharField(max_length=30, choices=SpecimenStatus.choices, default=SpecimenStatus.PENDING_DRAW)
    rejection_reason = models.CharField(max_length=250, blank=True, null=True)
    rejection_code = models.CharField(max_length=50, blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='aliquots')
    storage_location = models.CharField(max_length=60, blank=True, default='')
    stored_at = models.DateTimeField(null=True, blank=True)
    retain_until = models.DateField(null=True, blank=True)
    disposed_at = models.DateTimeField(null=True, blank=True)
    disposed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='disposed_specimens')
    
    def __str__(self):
        return f"{self.barcode} ({self.tube_type})"

class SpecimenEvent(models.Model):
    """One row per hand-over of a tube: chain of custody (idea.md 3.1)."""
    EVENTS = [('COLLECTED', 'Collected'), ('RECEIVED', 'Received at bench'), ('REJECTED', 'Rejected'), ('ALIQUOTED', 'Aliquoted'),
              ('STORED', 'Stored'), ('DISPOSED', 'Disposed')]
    specimen = models.ForeignKey(Specimen, on_delete=models.CASCADE, related_name='events')
    event = models.CharField(max_length=20, choices=EVENTS)
    actor = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    location = models.CharField(max_length=60, blank=True, default='')
    note = models.CharField(max_length=250, blank=True, default='')
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['at', 'id']


class Result(models.Model):
    specimen = models.ForeignKey(Specimen, on_delete=models.CASCADE, related_name='results')
    analyte = models.ForeignKey('catalog.Analyte', on_delete=models.CASCADE)
    measured_value = models.CharField(max_length=100)
    numeric_value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    unit = models.CharField(max_length=50, blank=True, null=True)
    reference_range_display = models.CharField(max_length=150, blank=True, null=True)
    is_critical_high = models.BooleanField(default=False)
    is_critical_low = models.BooleanField(default=False)
    is_abnormal = models.BooleanField(default=False)
    delta_flag = models.BooleanField(default=False)
    delta_previous_value = models.CharField(max_length=100, blank=True, null=True)
    technician = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='entered_results')
    verified_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_results')
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.analyte.name}: {self.measured_value} {self.unit or ''}"


class HomeCollectionRequest(models.Model):
    """Home sampling visit booked by a patient (pages 45, 46, 53, 54)."""
    STATUS_CHOICES = [('REQUESTED', 'Requested'), ('ASSIGNED', 'Assigned'), ('EN_ROUTE', 'En route'), ('ARRIVED', 'Arrived'),
                      ('COLLECTED', 'Collected'), ('CANCELLED', 'Cancelled')]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='home_collections')
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='home_collections')
    order = models.OneToOneField(DiagnosticOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name='home_collection')
    address = models.TextField()
    scheduled_slot = models.DateTimeField(db_index=True)
    phlebotomist = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='home_visits')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='REQUESTED')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Home visit {self.pk} {self.scheduled_slot:%Y-%m-%d %H:%M} {self.status}"


class PatientDocument(models.Model):
    """Identity card, insurance card or other paper uploaded by the patient or the front desk (idea.md 8.2.5)."""
    KINDS = [('ID_CARD', 'ID card'), ('INSURANCE', 'Insurance card'), ('OTHER', 'Other')]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='documents')
    kind = models.CharField(max_length=20, choices=KINDS, default='ID_CARD')
    file = models.FileField(upload_to='patient_docs/')
    original_name = models.CharField(max_length=200)
    uploaded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.kind} for {self.patient_id}"
