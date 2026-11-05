from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile, Analyte, ReferenceInterval
from apps.clinical.models import Patient, DiagnosticOrder, Specimen, Result
from apps.finance.models import Invoice, Payment, DoctorCommissionRule, DoctorCommissionEntry
from apps.shifts.models import ShiftRoster, ShiftAttendance
from apps.compliance.models import QualityControlRun, AdverseIncident

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'employee_id', 'council_registration_number', 'phone_number', 'assigned_branch']

class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = '__all__'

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

class PatientSerializer(serializers.ModelSerializer):
    mr_number = serializers.CharField(required=False, allow_blank=True)
    registered_branch = serializers.PrimaryKeyRelatedField(required=False, queryset=Branch.objects.all(), allow_null=True)

    class Meta:
        model = Patient
        fields = '__all__'

    def create(self, validated_data):
        if not validated_data.get('mr_number'):
            count = Patient.objects.count() + 1
            validated_data['mr_number'] = f"MR-{count:06d}"
        if not validated_data.get('registered_branch'):
            validated_data['registered_branch'] = Branch.objects.first()
        return super().create(validated_data)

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
    specimens = SpecimenSerializer(many=True, read_only=True)
    invoice = InvoiceSerializer(read_only=True)
    profiles_details = ProfileSerializer(source='profiles', many=True, read_only=True)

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

