from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile, Analyte, ReferenceInterval
from apps.clinical.models import Patient, DiagnosticOrder, Specimen, Result
from apps.finance.models import Invoice, Payment, DoctorCommissionRule, DoctorCommissionEntry
from apps.shifts.models import ShiftRoster, ShiftAttendance
from apps.compliance.models import QualityControlRun, AdverseIncident, AuditLog, InventoryItem
from apps.finance.models import DailyCashClose, PayoutBatch
from django.utils import timezone

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)
    branch_name = serializers.CharField(source='assigned_branch.name', read_only=True, default=None)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'employee_id', 'council_registration_number', 'bank_account_title', 'bank_iban', 'phone_number', 'assigned_branch', 'branch_name', 'is_active', 'password']

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        user = User(**validated_data)
        user.set_password(password) if password else user.set_unusable_password()
        user.save()
        return user

    def update(self, instance, validated_data):
        validated_data.pop('password', None)
        return super().update(instance, validated_data)

    def validate(self, attrs):
        request = self.context.get('request')
        if self.instance is None or 'role' in attrs or 'assigned_branch' in attrs:
            role = attrs.get('role', getattr(self.instance, 'role', None))
            branch = attrs.get('assigned_branch', getattr(self.instance, 'assigned_branch', None))
            lab_admin = request is not None and getattr(request.user, 'role', None) == 'LAB_ADMIN'  # their branch is filled in by the view
            if not branch and not lab_admin and role not in ('SUPER_ADMIN', 'REFERRING_DOCTOR', 'PATIENT'):
                raise serializers.ValidationError({'assigned_branch': 'Staff need a branch, or their screens stay empty.'})
        return attrs

class BranchSerializer(serializers.ModelSerializer):
    phc_days_left = serializers.SerializerMethodField()

    class Meta:
        model = Branch
        fields = '__all__'

    def get_phc_days_left(self, obj):
        if not obj.phc_license_expiry:
            return None
        return (obj.phc_license_expiry - timezone.localdate()).days

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'

class AnalyteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Analyte
        fields = '__all__'

class ProfileSerializer(serializers.ModelSerializer):
    analytes = AnalyteSerializer(many=True, read_only=True)
    class Meta:
        model = Profile
        fields = '__all__'

    def validate_max_discount_percentage(self, v):
        if not (0 <= v <= 100):
            raise serializers.ValidationError('Use a value from 0 to 100.')
        return v

    def validate_cost_price(self, v):
        if v < 0:
            raise serializers.ValidationError('The cost cannot be negative.')
        return v

    def validate_standard_price(self, v):
        if v < 0:
            raise serializers.ValidationError('The price cannot be negative.')
        return v

    def to_representation(self, obj):
        data = super().to_representation(obj)
        request = self.context.get('request')
        if request is not None and getattr(request.user, 'role', None) in ('REFERRING_DOCTOR', 'PATIENT'):
            data.pop('max_discount_percentage', None)  # internal pricing policy
        if request is not None and getattr(request.user, 'role', None) not in ('SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE'):
            data.pop('cost_price', None)  # what a test costs the lab is management information
        return data

class PatientSerializer(serializers.ModelSerializer):
    mr_number = serializers.CharField(required=False, allow_blank=True)
    registered_branch = serializers.PrimaryKeyRelatedField(required=False, queryset=Branch.objects.all(), allow_null=True)

    class Meta:
        model = Patient
        fields = '__all__'

    def create(self, validated_data):
        if not validated_data.get('registered_branch'):
            validated_data['registered_branch'] = Branch.objects.first()
        return super().create(validated_data)  # the model assigns the MR number

class ResultSerializer(serializers.ModelSerializer):
    analyte_name = serializers.CharField(source='analyte.name', read_only=True)
    analyte_code = serializers.CharField(source='analyte.code', read_only=True)
    class Meta:
        model = Result
        fields = '__all__'

class SpecimenSerializer(serializers.ModelSerializer):
    results = ResultSerializer(many=True, read_only=True)
    class Meta:
        model = Specimen
        fields = '__all__'

class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = '__all__'

class DiagnosticOrderSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    patient_mrn = serializers.CharField(source='patient.mr_number', read_only=True)
    referring_doctor_name = serializers.CharField(source='referring_doctor.get_full_name', read_only=True)
    assigned_phlebotomist_name = serializers.CharField(source='assigned_phlebotomist.get_full_name', read_only=True, default=None)
    assigned_technician_name = serializers.CharField(source='assigned_technician.get_full_name', read_only=True, default=None)
    assigned_pathologist_name = serializers.CharField(source='assigned_pathologist.get_full_name', read_only=True, default=None)
    assignment_history = serializers.SerializerMethodField()
    specimens = SpecimenSerializer(many=True, read_only=True)
    invoice = InvoiceSerializer(read_only=True)
    profiles_details = ProfileSerializer(source='profiles', many=True, read_only=True)

    def to_representation(self, obj):
        data = super().to_representation(obj)
        request = self.context.get('request')
        if request is not None and getattr(request.user, 'role', None) in ('RECEPTIONIST', 'PATIENT', 'REFERRING_DOCTOR') and obj.status != 'DELIVERED':
            for sp in data['specimens']:  # unreleased results are not for the front desk
                for r in sp['results']:
                    r.update(measured_value='', numeric_value=None, is_abnormal=False, is_critical_high=False,
                             is_critical_low=False, delta_flag=False, delta_previous_value=None)
        return data

    def get_assignment_history(self, obj):
        rows = AuditLog.objects.filter(action='order.reassigned', entity_type='DiagnosticOrder', entity_id=str(obj.pk)).order_by('created_at')
        return [{'at': r.created_at, 'role': r.detail.get('field', '').replace('assigned_', ''), 'from': r.detail.get('from'), 'to': r.detail.get('to')} for r in rows]

    class Meta:
        model = DiagnosticOrder
        fields = '__all__'

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'

class DoctorCommissionEntrySerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.get_full_name', read_only=True)
    order_number = serializers.CharField(source='order.order_number', read_only=True)
    class Meta:
        model = DoctorCommissionEntry
        fields = '__all__'

class ShiftRosterSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source='staff_member.get_full_name', read_only=True)
    class Meta:
        model = ShiftRoster
        fields = '__all__'

class QualityControlRunSerializer(serializers.ModelSerializer):
    analyte_name = serializers.CharField(source='analyte.name', read_only=True)
    class Meta:
        model = QualityControlRun
        fields = '__all__'

class AdverseIncidentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdverseIncident
        fields = '__all__'



class ReferenceIntervalSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReferenceInterval
        fields = '__all__'


class DoctorCommissionRuleSerializer(serializers.ModelSerializer):
    doctor_name = serializers.SerializerMethodField()

    class Meta:
        model = DoctorCommissionRule
        fields = '__all__'

    def validate_percentage_rate(self, v):
        if v is not None and not 0 <= v <= 100:
            raise serializers.ValidationError('Use 0 to 100.')
        return v

    def get_doctor_name(self, obj):
        return obj.doctor.get_full_name() or obj.doctor.username


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source='actor.username', read_only=True, default='')

    class Meta:
        model = AuditLog
        fields = ['id', 'created_at', 'actor', 'actor_username', 'actor_role', 'action', 'entity_type', 'entity_id', 'detail', 'branch']
        read_only_fields = fields


class DailyCashCloseSerializer(serializers.ModelSerializer):
    branch_code = serializers.CharField(source='branch.code', read_only=True)
    closed_by_name = serializers.CharField(source='closed_by.username', read_only=True, default='')

    class Meta:
        model = DailyCashClose
        fields = ['id', 'branch', 'branch_code', 'business_date', 'expected_amount', 'counted_amount', 'variance', 'notes', 'closed_by_name', 'closed_at']
        read_only_fields = fields


class PayoutBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayoutBatch
        fields = ['id', 'reference', 'total_amount', 'entry_count', 'created_at']
        read_only_fields = fields


class InventoryItemSerializer(serializers.ModelSerializer):
    low_stock = serializers.SerializerMethodField()
    days_to_expiry = serializers.SerializerMethodField()

    class Meta:
        model = InventoryItem
        fields = ['id', 'branch', 'name', 'sku', 'lot_number', 'unit', 'quantity', 'reorder_level', 'expiry_date',
                  'requires_cold_chain', 'low_stock', 'days_to_expiry']
        read_only_fields = ['id', 'branch']

    def get_low_stock(self, obj):
        return obj.quantity <= obj.reorder_level

    def get_days_to_expiry(self, obj):
        return (obj.expiry_date - timezone.localdate()).days if obj.expiry_date else None