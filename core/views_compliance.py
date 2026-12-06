"""Compliance hub (idea.md 8.4): equipment and calibration, SOPs with read receipts, staff credentials, PHC audit bundle."""
import io
import json
import zipfile
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.accounts.models import User
from apps.accounts.permissions import BranchScopedMixin, RoleAccess, is_super
from apps.compliance.audit import log_action
from apps.compliance.models import AdverseIncident, CalibrationLog, Equipment, SopAcknowledgement, SopDocument, StaffCredential
from core.views_labadmin import ADMINS, PhcReadinessView, resolve_branch
STAFF = ['SUPER_ADMIN', 'LAB_ADMIN', 'PATHOLOGIST', 'TECHNOLOGIST', 'TECHNICIAN', 'RECEPTIONIST', 'PHLEBOTOMIST', 'FINANCE']


class CalibrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalibrationLog
        fields = ['id', 'performed_at', 'passed', 'next_due', 'notes']


class EquipmentSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    status = serializers.SerializerMethodField()
    last_calibration = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = ['id', 'branch', 'department', 'department_name', 'name', 'serial_number', 'is_active', 'status', 'last_calibration']
        read_only_fields = ['branch']

    def _last(self, obj):
        return obj.calibrations.order_by('-performed_at', '-id').first()

    def get_last_calibration(self, obj):
        c = self._last(obj)
        return CalibrationSerializer(c).data if c else None

    def get_status(self, obj):
        c = self._last(obj)
        if not obj.is_active:
            return 'Retired'
        if not c:
            return 'Never calibrated'
        if not c.passed:
            return 'Calibration failed'
        return 'Calibration overdue' if c.next_due < timezone.localdate() else 'Calibrated'


class EquipmentViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Equipment.objects.select_related('department').order_by('name')
    serializer_class = EquipmentSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ADMINS + ['PATHOLOGIST', 'TECHNOLOGIST', 'TECHNICIAN']
    write_roles = ADMINS
    action_roles = {'calibrate': ADMINS + ['TECHNOLOGIST', 'TECHNICIAN']}
    branch_field = 'branch'

    def perform_create(self, serializer):
        item = serializer.save(branch=resolve_branch(self.request))
        log_action(self.request, 'equipment.create', item)

    @action(detail=True, methods=['post'])
    def calibrate(self, request, pk=None):
        eq = self.get_object()
        s = CalibrationSerializer(data={**request.data, 'performed_at': request.data.get('performed_at') or timezone.now().isoformat()})
        s.is_valid(raise_exception=True)
        c = s.save(equipment=eq, performed_by=request.user)
        log_action(request, 'equipment.calibrate', eq, {'passed': c.passed})
        return Response(EquipmentSerializer(eq).data, status=status.HTTP_201_CREATED)


class SopSerializer(serializers.ModelSerializer):
    acknowledged = serializers.SerializerMethodField()
    ack_count = serializers.SerializerMethodField()

    class Meta:
        model = SopDocument
        fields = ['id', 'branch', 'title', 'version', 'body', 'created_at', 'acknowledged', 'ack_count']
        read_only_fields = ['branch']

    def get_acknowledged(self, obj):
        return obj.acknowledgements.filter(user=self.context['request'].user).exists()

    def get_ack_count(self, obj):
        return obj.acknowledgements.count()


class SopViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = SopDocument.objects.order_by('title', '-created_at')
    serializer_class = SopSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = STAFF
    write_roles = ADMINS
    action_roles = {'acknowledge': STAFF}
    branch_field = 'branch'

    def perform_create(self, serializer):
        sop = serializer.save(branch=resolve_branch(self.request), created_by=self.request.user)
        log_action(self.request, 'sop.create', sop)

    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        sop = self.get_object()
        SopAcknowledgement.objects.get_or_create(sop=sop, user=request.user)
        return Response({'acknowledged': True})


class CredentialSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source='user.get_full_name', read_only=True)

    class Meta:
        model = StaffCredential
        fields = ['id', 'user', 'staff_name', 'title', 'number', 'expiry_date']


class CredentialViewSet(viewsets.ModelViewSet):
    serializer_class = CredentialSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = STAFF
    write_roles = ADMINS

    def get_queryset(self):
        u = self.request.user
        qs = StaffCredential.objects.select_related('user').order_by('expiry_date')
        if is_super(u):
            return qs
        if u.role == 'LAB_ADMIN':
            return qs.filter(user__assigned_branch=u.assigned_branch_id)
        return qs.filter(user=u)

    def perform_create(self, serializer):
        owner = serializer.validated_data['user']
        u = self.request.user
        if not is_super(u) and owner.assigned_branch_id != u.assigned_branch_id:
            raise ValidationError({'user': 'This person is not in your branch.'})
        log_action(self.request, 'credential.create', serializer.save())


class PhcBundleView(PhcReadinessView):
    """Audit bundle: readiness, roster, credentials, equipment, SOP acknowledgement matrix and incidents as one ZIP."""
    def get(self, request):
        b = resolve_branch(request)
        staff = User.objects.filter(assigned_branch=b, is_active=True).exclude(role__in=['PATIENT', 'REFERRING_DOCTOR'])
        sops = SopDocument.objects.filter(branch=b)
        parts = {
            'readiness.json': self._checks(b),
            'staff.json': [{'username': u.username, 'name': u.get_full_name(), 'role': u.role, 'council_registration': u.council_registration_number or ''} for u in staff],
            'credentials.json': [{'staff': c.user.username, 'title': c.title, 'number': c.number, 'expiry': str(c.expiry_date)} for c in StaffCredential.objects.filter(user__in=staff)],
            'equipment.json': EquipmentSerializer(Equipment.objects.filter(branch=b), many=True).data,
            'sop_acknowledgements.json': [{'sop': f'{s.title} v{s.version}', 'acknowledged': sorted(a.user.username for a in s.acknowledgements.select_related('user')),
                                           'pending': sorted(u.username for u in staff if not s.acknowledgements.filter(user=u).exists())} for s in sops],
            'incidents.json': [{'number': i.incident_number, 'severity': i.severity, 'title': i.title, 'resolved': i.is_resolved,
                                'assigned_to': i.assigned_to.username if i.assigned_to else None, 'capa_plan': i.capa_plan or ''} for i in AdverseIncident.objects.filter(branch=b)],
        }
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, data in parts.items():
                z.writestr(name, json.dumps(data, indent=2, default=str))
        resp = HttpResponse(buf.getvalue(), content_type='application/zip')
        resp['Content-Disposition'] = f'attachment; filename="phc-audit-bundle-{b.code}.zip"'
        log_action(request, 'phc.bundle', b)
        return resp
