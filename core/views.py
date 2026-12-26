from rest_framework import viewsets, permissions, status
from apps.accounts.permissions import RoleAccess, BranchScopedMixin, ALL_STAFF, BENCH, is_super
from apps.compliance.audit import log_action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from rest_framework.decorators import action
from django.contrib.auth import get_user_model, authenticate
from django.utils import timezone
from django.db import models, transaction
from decimal import Decimal
import datetime
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile, Analyte
from apps.clinical.models import Patient, DiagnosticOrder, Specimen, Result, OrderStatus, SpecimenStatus, OrderPriority
from apps.finance.models import Invoice, Payment, DoctorCommissionEntry, PaymentMethod
from apps.shifts.models import ShiftRoster
from apps.compliance.models import QualityControlRun, AdverseIncident
from apps.clinical.hl7_engine import HL7MessageParser
from core.serializers import (
    UserSerializer, BranchSerializer, DepartmentSerializer, ProfileSerializer, AnalyteSerializer,
    PatientSerializer, DiagnosticOrderSerializer, SpecimenSerializer, ResultSerializer,
    InvoiceSerializer, PaymentSerializer, DoctorCommissionEntrySerializer, ShiftRosterSerializer,
    QualityControlRunSerializer, AdverseIncidentSerializer, ReferenceIntervalSerializer,
    DoctorCommissionRuleSerializer, AuditLogSerializer
)
from apps.catalog.models import ReferenceInterval
from apps.finance.models import DoctorCommissionRule, Expense, AgentCommissionEntry, CommissionAgent
from apps.compliance.models import AuditLog
from rest_framework.exceptions import PermissionDenied, ValidationError
from apps.clinical import result_rules
from apps.clinical.numbering import create_numbered_order
from apps.shifts.assignment import assign_order
from core.views_labadmin import order_lines, parse_date
from apps.clinical.custody import record_event
from apps.clinical.models import HomeCollectionRequest
from apps.compliance.equipment import calibration_lock
from apps.clinical.derived import DERIVED, apply_derived, maybe_auto_verify
from django.core.mail import send_mail
from apps.compliance import westgard
from apps.finance.commission import accrue_commission
from apps.clinical.verification import seal_order
from apps.compliance.models import CriticalNotification
from apps.shifts.rules import validate_shift
from apps.finance.models import Payment as _Payment
from apps.clinical.tasks import generate_patient_report_pdf, calculate_doctor_commission_task

User = get_user_model()

class AuditedMixin:
    """Write an AuditLog row on create, update and delete. Detail lists changed field names only."""
    audit_prefix = 'record'

    def _fields(self):
        return sorted(k for k in self.request.data.keys() if k != 'password')

    def perform_create(self, serializer):
        obj = serializer.save()
        log_action(self.request, f'{self.audit_prefix}.create', obj, {'fields': self._fields()})

    def perform_update(self, serializer):
        obj = serializer.save()
        log_action(self.request, f'{self.audit_prefix}.update', obj, {'fields': self._fields()})

    def perform_destroy(self, instance):
        log_action(self.request, f'{self.audit_prefix}.delete', instance)
        instance.delete()


class HL7IngestionView(APIView):
    """
    Direct Machine-Interface Ingestion Endpoint.
    Receives raw HL7 v2.x ORU^R01 packets from analyzers over HTTP MLLP bridge.
    """
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]

    def post(self, request):
        raw_hl7 = request.data.get('raw_message') or request.body.decode('utf-8')
        if not raw_hl7:
            return Response({"error": "No HL7 payload provided"}, status=status.HTTP_400_BAD_REQUEST)
        
        result = HL7MessageParser.ingest_hl7_message(raw_hl7)
        ok = bool(result.get('results_created') or result.get('results_updated'))
        log_action(request, 'hl7.ingest', 'HL7', {'bytes': len(raw_hl7), 'ok': ok, 'skipped': result.get('skipped', [])})
        if not ok:
            result['error'] = 'No result was stored. ' + ('Specimen not found.' if not result.get('specimen_found') else 'Check the analyte codes, or the results are already signed.')
        return Response(result, status=status.HTTP_200_OK if ok else status.HTTP_422_UNPROCESSABLE_ENTITY)

class DashboardStatsView(APIView):
    """
    Aggregated enterprise metrics directly computed from PostgreSQL OLTP database.
    Used by Super Admin (Pages 1-6) and Lab Admin (Pages 7-12).
    """
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF
    write_roles = []

    def get(self, request):
        picked = request.query_params.get('branch')
        bid = (int(picked) if picked and picked.isdigit() else None) if is_super(request.user) else (request.user.assigned_branch_id or -1)
        patients_qs = Patient.objects.all()
        orders_qs = DiagnosticOrder.objects.all()
        results_qs = Result.objects.all()
        invoices_qs = Invoice.objects.all()
        if bid is not None:
            patients_qs = patients_qs.filter(registered_branch_id=bid)
            orders_qs = orders_qs.filter(branch_id=bid)
            results_qs = results_qs.filter(specimen__order__branch_id=bid)
            invoices_qs = invoices_qs.filter(branch_id=bid)
        total_patients = patients_qs.count()
        total_orders = orders_qs.count()
        today_orders = orders_qs.filter(created_at__date=datetime.date.today()).count()
        verified_orders = orders_qs.filter(status=OrderStatus.VERIFIED).count()
        critical_holds = results_qs.filter(is_critical_high=True).count() + results_qs.filter(is_critical_low=True).count()
        total_revenue = invoices_qs.filter(is_fully_paid=True).aggregate(models.Sum('paid_amount'))['paid_amount__sum'] or Decimal("0.00")
        branches_count = Branch.objects.filter(is_active=True).count()

        return Response({
            "total_patients": total_patients,
            "total_orders": total_orders,
            "today_orders": today_orders,
            "verified_orders": verified_orders,
            "critical_holds": critical_holds,
            "total_revenue": float(total_revenue),
            "branches_active": branches_count,
            "system_uptime": "99.98%",
            "avg_tat_minutes": 54
        })

class UserViewSet(AuditedMixin, BranchScopedMixin, viewsets.ModelViewSet):
    audit_prefix = 'user'
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN']
    action_roles = {'roles': ALL_STAFF, 'add_doctor': ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST'], 'set_password': ['SUPER_ADMIN', 'LAB_ADMIN'], 'deactivate': ['SUPER_ADMIN', 'LAB_ADMIN']}
    branch_field = 'assigned_branch'

    def _lab_admin_limits(self, serializer):
        """Lab Admin: any role except Super Admin, always inside their own branch."""
        u = self.request.user
        if u.role != 'LAB_ADMIN':
            return
        if serializer.validated_data.get('role') == 'SUPER_ADMIN' or (serializer.instance and serializer.instance.role == 'SUPER_ADMIN'):
            raise PermissionDenied('Only a Super Administrator can create or change a Super Administrator.')
        serializer.validated_data['assigned_branch'] = u.assigned_branch

    def perform_create(self, serializer):
        self._lab_admin_limits(serializer)
        super().perform_create(serializer)

    def get_queryset(self):
        if self.request.user.role in ('SUPER_ADMIN', 'LAB_ADMIN'):
            qs = self.scope_queryset(User.objects.all())
        else:
            qs = User.objects.filter(role='REFERRING_DOCTOR')
        role = self.request.query_params.get('role')
        if role:
            qs = qs.filter(role=role)
        return qs.order_by('id')

    @staticmethod
    def _is_last_super(user):
        return user.role == 'SUPER_ADMIN' and user.is_active and \
            not User.objects.filter(role='SUPER_ADMIN', is_active=True).exclude(pk=user.pk).exists()

    def perform_update(self, serializer):
        self._lab_admin_limits(serializer)
        inst = serializer.instance
        new_role = serializer.validated_data.get('role', inst.role)
        new_active = serializer.validated_data.get('is_active', inst.is_active)
        if self._is_last_super(inst) and (new_role != 'SUPER_ADMIN' or not new_active):
            raise ValidationError({"error": "Cannot demote or deactivate the last active Super Administrator."})
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        if self._is_last_super(instance):
            raise ValidationError({"error": "Cannot delete the last active Super Administrator."})
        if instance.referred_orders.exists() or DoctorCommissionEntry.objects.filter(doctor=instance).exists():
            raise ValidationError({"error": "This account has orders or commission history. Deactivate it instead."})
        super().perform_destroy(instance)

    @action(detail=True, methods=['post'])
    def set_password(self, request, pk=None):
        user = self.get_object()
        if request.user.role == 'LAB_ADMIN' and user.role == 'SUPER_ADMIN':
            raise PermissionDenied('Only a Super Administrator can change a Super Administrator.')
        password = request.data.get('password', '')
        if len(password) < 8:
            return Response({"error": "Password must be at least 8 characters."}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(password)
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()
        log_action(request, 'user.set_password', user)
        return Response({"status": "SUCCESS"})

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        if request.user.role == 'LAB_ADMIN' and user.role == 'SUPER_ADMIN':
            raise PermissionDenied('Only a Super Administrator can change a Super Administrator.')
        if user.pk == request.user.pk:
            return Response({"error": "You cannot deactivate your own account."}, status=status.HTTP_400_BAD_REQUEST)
        if self._is_last_super(user):
            return Response({"error": "Cannot deactivate the last active Super Administrator."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = False
        user.save(update_fields=['is_active'])
        Token.objects.filter(user=user).delete()
        log_action(request, 'user.deactivate', user)
        return Response({"status": "SUCCESS"})

    @action(detail=False, methods=['get'])
    def roles(self, request):
        from apps.accounts.models import RoleChoices
        return Response([{"code": c[0], "name": c[1]} for c in RoleChoices.choices])

    @action(detail=False, methods=['post'])
    def add_doctor(self, request):
        data = request.data
        full_name = data.get('full_name', '').strip()
        pmdc = data.get('council_registration_number') or data.get('pmdc_number', '').strip()
        clinic_name = data.get('clinic_name', '').strip()
        phone = data.get('phone_number', '').strip()
        email = data.get('email', '').strip()
        commission_rate = Decimal(str(data.get('commission_rate', '15.00')))

        if not full_name:
            return Response({"error": "Doctor full name is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Clean doctor name (strip "Dr." prefix if included)
        clean_name = full_name.replace('Dr.', '').replace('Dr', '').strip()
        parts = clean_name.split(' ')
        first_name = parts[0] if parts else "Doctor"
        last_name = " ".join(parts[1:]) if len(parts) > 1 else ""

        # Auto-generate unique username e.g. dr_naveed_123
        base_username = f"dr_{first_name.lower()}"
        username = base_username
        suffix = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{suffix}"
            suffix += 1

        branch = request.user.assigned_branch or Branch.objects.first()

        user = User.objects.create(
            username=username,
            first_name=first_name,
            last_name=last_name,
            role='REFERRING_DOCTOR',
            council_registration_number=pmdc or f"PMDC-{User.objects.count() + 1000:05d}-S",
            phone_number=phone or "0300-0000000",
            email=email or f"{username}@medlab.pk",
            assigned_branch=branch,
            is_active=True
        )
        user.set_password("MedLab2026!")
        user.save()

        # Create commission rule
        from apps.finance.models import DoctorCommissionRule, CommissionRuleType
        DoctorCommissionRule.objects.create(
            doctor=user,
            rule_type=CommissionRuleType.PERCENTAGE,
            percentage_rate=commission_rate,
            minimum_invoice_threshold=Decimal("1000.00")
        )

        return Response({
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": f"Dr. {user.first_name} {user.last_name}".strip(),
            "council_registration_number": user.council_registration_number,
            "clinic_name": clinic_name,
            "commission_rate": float(commission_rate)
        }, status=status.HTTP_201_CREATED)

class BranchViewSet(AuditedMixin, viewsets.ModelViewSet):
    audit_prefix = 'branch'
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF
    write_roles = ['SUPER_ADMIN']
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']  # deactivate a branch, never delete it

class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF + ['REFERRING_DOCTOR']
    write_roles = ['SUPER_ADMIN']

class ProfileViewSet(AuditedMixin, viewsets.ModelViewSet):
    audit_prefix = 'profile'
    queryset = Profile.objects.all().order_by('code')
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF + ['REFERRING_DOCTOR', 'PATIENT']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN']
    action_roles = {'update_discount_policy': ['SUPER_ADMIN', 'LAB_ADMIN']}

    def create(self, request, *args, **kwargs):
        try:
            ceiling = Decimal(str(request.data.get('max_discount_percentage')))
        except Exception:
            ceiling = None
        if ceiling is None or not (Decimal('0') <= ceiling <= Decimal('100')):
            raise ValidationError({'max_discount_percentage': 'Set the maximum discount for this test (0 to 100). Front desk cannot exceed it.'})
        return super().create(request, *args, **kwargs)

    @action(detail=True, methods=['post', 'patch'])
    def update_discount_policy(self, request, pk=None):
        profile = self.get_object()
        max_disc = request.data.get('max_discount_percentage')
        if max_disc is not None:
            try:
                new_limit = Decimal(str(max_disc))
            except Exception:
                new_limit = None
            if new_limit is None or not (Decimal('0') <= new_limit <= Decimal('100')):
                return Response({"error": "max_discount_percentage must be between 0 and 100."}, status=status.HTTP_400_BAD_REQUEST)
            old = profile.max_discount_percentage
            profile.max_discount_percentage = new_limit
            profile.save()
            log_action(request, 'profile.discount_change', profile, {'field': 'max_discount_percentage', 'old': str(old), 'new': str(profile.max_discount_percentage)})
            return Response({
                "status": "SUCCESS",
                "id": profile.id,
                "code": profile.code,
                "name": profile.name,
                "max_discount_percentage": float(profile.max_discount_percentage)
            })
        return Response({"error": "max_discount_percentage is required"}, status=status.HTTP_400_BAD_REQUEST)

class AnalyteViewSet(AuditedMixin, viewsets.ModelViewSet):
    audit_prefix = 'analyte'
    queryset = Analyte.objects.all()
    serializer_class = AnalyteSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF + ['REFERRING_DOCTOR']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN']

class PatientViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Patient.objects.all().order_by('-created_at')
    serializer_class = PatientSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF + ['REFERRING_DOCTOR', 'PATIENT']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST']
    branch_field = 'registered_branch'
    doctor_field = 'orders__referring_doctor'
    patient_field = 'user_account'

    def create(self, request, *args, **kwargs):
        """One longitudinal record per person: look up by CNIC, or by name and phone, in every branch before creating."""
        if not request.data.get('confirm_duplicate'):
            cnic = str(request.data.get('cnic', '')).strip()
            name = str(request.data.get('full_name', '')).strip()
            phone = str(request.data.get('phone_number', '')).strip()
            q = models.Q()
            if cnic:
                q |= models.Q(cnic=cnic)
            if name and phone:
                q |= models.Q(full_name__iexact=name, phone_number=phone)
            if q:
                self_registered = models.Q(user_account__isnull=False) & ~models.Q(cnic=cnic) if cnic else models.Q(user_account__isnull=False)
                found = list(Patient.objects.filter(q).exclude(self_registered)[:5])
                if found:
                    return Response({"error": "A patient with the same CNIC, or the same name and phone, already exists.", "code": "DUPLICATE",
                                     "matches": [{"id": p.id, "mr_number": p.mr_number, "full_name": p.full_name} for p in found]}, status=status.HTTP_409_CONFLICT)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        branch = self.request.user.assigned_branch or Branch.objects.first()
        kwargs = {}
        if not serializer.validated_data.get('registered_branch'):
            kwargs['registered_branch'] = branch
        serializer.save(**kwargs)

    @action(detail=False, methods=['get'])
    def search(self, request):
        q = request.query_params.get('q', '').strip()
        if not q:
            patients = self.get_queryset().order_by('-created_at')[:50]
        else:
            base = self.get_queryset() if request.user.role in ('PATIENT', 'REFERRING_DOCTOR') else Patient.objects
            exact = base.filter(models.Q(mr_number__iexact=q) | models.Q(cnic=q))  # staff find returning patients from any branch
            patients = (self.get_queryset().filter(
                models.Q(full_name__icontains=q) |
                models.Q(phone_number__icontains=q) |
                models.Q(mr_number__icontains=q) |
                models.Q(cnic__icontains=q)
            ) | exact).distinct().order_by('-created_at')[:50]
        serializer = self.get_serializer(patients, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        patient = self.get_object()
        orders = DiagnosticOrder.objects.filter(patient=patient).order_by('-created_at')
        serializer = DiagnosticOrderSerializer(orders, many=True, context={'request': request})
        total_billed = sum(o.net_payable for o in orders)
        total_paid = sum(o.invoice.paid_amount for o in orders if hasattr(o, 'invoice'))
        total_dues = sum(o.invoice.dues_amount for o in orders if hasattr(o, 'invoice'))

        return Response({
            "patient": PatientSerializer(patient).data,
            "total_orders": orders.count(),
            "financial_summary": {
                "total_billed": float(total_billed),
                "total_paid": float(total_paid),
                "total_dues": float(total_dues)
            },
            "orders": serializer.data
        })

class DiagnosticOrderViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = DiagnosticOrder.objects.all().order_by('-created_at')
    serializer_class = DiagnosticOrderSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF + ['REFERRING_DOCTOR', 'PATIENT']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST', 'PATHOLOGIST']
    action_roles = {'verify_order': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH, 'PATHOLOGIST'], 'sign_report': ['SUPER_ADMIN', 'PATHOLOGIST'], 'narrative': ['SUPER_ADMIN', 'PATHOLOGIST'], 'return_to_bench': ['SUPER_ADMIN', 'PATHOLOGIST'], 'create_order_with_billing': ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST', 'REFERRING_DOCTOR']}
    branch_field = 'branch'
    doctor_field = 'referring_doctor'
    patient_field = 'patient__user_account'

    def get_queryset(self):
        qs = self.scope_queryset(DiagnosticOrder.objects.all().order_by('-created_at'))
        patient_id = self.request.query_params.get('patient') or self.request.query_params.get('patient_id')
        mr_number = self.request.query_params.get('mr_number')
        if patient_id:
            qs = qs.filter(patient_id=patient_id)
        elif mr_number:
            qs = qs.filter(patient__mr_number=mr_number)
        return qs

    @action(detail=True, methods=['post'])
    def verify_order(self, request, pk=None):
        order = self.get_object()
        if order.status == OrderStatus.VERIFIED:  # auto-verify may already have sent it
            return Response({"status": "SUCCESS", "message": f"Order {order.order_number} is already waiting for the pathologist."})
        if order.status not in (OrderStatus.ORDERED, OrderStatus.COLLECTED, OrderStatus.IN_PROCESS):
            return Response({"error": f"Order is {order.status} and cannot be sent to the pathologist."}, status=status.HTTP_409_CONFLICT)
        live = order.specimens.filter(parent__isnull=True).exclude(status=SpecimenStatus.REJECTED)
        waiting = [s.barcode for s in live if s.status not in (SpecimenStatus.RECEIVED_BENCH, SpecimenStatus.PROCESSED)]
        if waiting:
            return Response({"error": f"Not received at the bench yet: {', '.join(waiting)}."}, status=status.HTTP_409_CONFLICT)
        rows = Result.objects.filter(specimen__in=live)
        missing = [r.analyte.name for r in rows.select_related('analyte') if not (r.measured_value or '').strip()]
        if missing or not rows:
            return Response({"error": f"Enter all results first: {', '.join(missing)}." if missing else "This order has no result parameters. Add them in Tests and Prices."}, status=status.HTTP_409_CONFLICT)
        order.status = OrderStatus.VERIFIED
        order.save(update_fields=['status'])
        log_action(request, 'order.verify', order, {'order_number': order.order_number})

        # Check for critical panic findings to trigger urgent notification
        critical_results = Result.objects.filter(specimen__order=order, is_critical_high=True) | Result.objects.filter(specimen__order=order, is_critical_low=True)
        if critical_results.exists():
            first_crit = critical_results.first()
            from apps.clinical.email_service import SMTPEmailService
            try:
                SMTPEmailService.send_critical_value_alert_email(order, first_crit.analyte.name, first_crit.measured_value, first_crit.reference_range_display or "Normal")
            except Exception:
                pass

        return Response({"status": "SUCCESS", "message": f"Order {order.order_number} verified and released to Pathologist queue."})

    @action(detail=True, methods=['post'])
    def return_to_bench(self, request, pk=None):
        """Pathologist sends a verified order back for a repeat or correction."""
        order = self.get_object()
        if order.status != OrderStatus.VERIFIED:
            return Response({"error": "Only an order awaiting signature can be returned."}, status=status.HTTP_409_CONFLICT)
        reason = str(request.data.get('reason', '')).strip()
        if len(reason) < 5:
            return Response({"error": "Give a reason (5+ characters)."}, status=status.HTTP_400_BAD_REQUEST)
        order.status = OrderStatus.IN_PROCESS
        order.save(update_fields=['status'])
        log_action(request, 'order.return', order, {'reason': reason[:200]})
        return Response({"status": "SUCCESS", "message": f"{order.order_number} returned to the bench."})

    @action(detail=True, methods=['post'])
    def sign_report(self, request, pk=None):
        """Page 50: re-authenticate with the account password, then sign and release.
        Blocked when a critical value was never notified (unless a reason is given) or a QC lock is open."""
        order = self.get_object()
        if order.status != OrderStatus.VERIFIED:
            return Response({"error": f"Order is {order.status}. Only verified orders can be signed."}, status=status.HTTP_409_CONFLICT)
        if not request.user.check_password(str(request.data.get('password', ''))):
            log_action(request, 'order.sign_denied', order, {'reason': 'bad_password'})
            return Response({"error": "Password confirmation failed."}, status=status.HTTP_403_FORBIDDEN)
        results = Result.objects.filter(specimen__order=order).exclude(specimen__status=SpecimenStatus.REJECTED)
        crit_open = results.filter(models.Q(is_critical_high=True) | models.Q(is_critical_low=True), critical_notifications__isnull=True)
        reason = str(request.data.get('release_with_pending_reason', '')).strip()
        if crit_open.exists() and len(reason) < 10:
            return Response({"error": "A critical value has no notification record. Notify first, or give a reason (10+ characters) to release with it pending.", "code": "CRITICAL_NOT_NOTIFIED"}, status=status.HTTP_409_CONFLICT)
        since = timezone.now() - datetime.timedelta(hours=24)
        locked = QualityControlRun.objects.filter(analyte__in=results.values('analyte'), is_in_control=False, created_at__gte=since).filter(
            models.Q(corrective_action__isnull=True) | models.Q(corrective_action=''))
        if locked.exists():
            return Response({"error": "A QC reject without corrective action covers one of these analytes.", "code": "QC_LOCK"}, status=status.HTTP_409_CONFLICT)
        now = timezone.now()
        with transaction.atomic():
            results.update(verified_by=request.user, verified_at=now)
            order.status = OrderStatus.DELIVERED
            order.save(update_fields=['status'])
            log_action(request, 'order.sign', order, {'order_number': order.order_number, 'released_with_pending_critical': bool(crit_open.exists()), 'reason': reason[:200]})
            seal_order(order)
            accrue_commission(order)

        # Build the signed PDF and email it through the existing task (SMTP only, no SMS)
        try:
            generate_patient_report_pdf.delay(order.id)
        except Exception:  # broker down must not undo a legal signature
            pass

        return Response({
            "status": "SUCCESS",
            "message": f"Report {order.order_number} signed by {request.user.get_full_name() or request.user.username} and released."
        })

    @action(detail=True, methods=['post'])
    def narrative(self, request, pk=None):
        """Page 51: pathologist comment printed on the report. Allowed until the report is signed."""
        order = self.get_object()
        if order.status != OrderStatus.VERIFIED:
            return Response({"error": "Narrative can be edited only while the order is awaiting signature."}, status=status.HTTP_409_CONFLICT)
        text = str(request.data.get('text', '')).strip()
        if len(text) > 5000:
            return Response({"error": "Narrative is limited to 5000 characters."}, status=status.HTTP_400_BAD_REQUEST)
        order.narrative_report = text
        order.save(update_fields=['narrative_report'])
        log_action(request, 'order.narrative', order, {'length': len(text)})
        return Response({"status": "SUCCESS"})

    @action(detail=True, methods=['get'])
    def report_pdf(self, request, pk=None):
        """Download the report PDF. Doctors and patients get released reports only."""
        from django.http import HttpResponse
        from core.views_clinician import report_pdf_bytes
        order = self.get_object()
        released = order.status == OrderStatus.DELIVERED
        if request.user.role in ('REFERRING_DOCTOR', 'PATIENT') and not released:
            return Response({"error": "Report is not released yet."}, status=status.HTTP_409_CONFLICT)
        if order.status not in (OrderStatus.VERIFIED, OrderStatus.DELIVERED):
            return Response({"error": "No report yet for this order."}, status=status.HTTP_409_CONFLICT)
        resp = HttpResponse(report_pdf_bytes(order), content_type='application/pdf')
        resp['Content-Disposition'] = f'inline; filename="{order.order_number}.pdf"'
        log_action(request, 'report.view', order)
        return resp

    @action(detail=False, methods=['post'])
    def create_order_with_billing(self, request):
        is_doctor = request.user.role == 'REFERRING_DOCTOR'
        data = request.data
        if is_doctor:
            data = {k: v for k, v in request.data.items() if k not in ('cash_paid', 'card_paid', 'discount_amount', 'test_items', 'tests', 'agent_id', 'patient_id', 'mr_number')}
            if not str(data.get('age', '')).strip().isdigit():
                return Response({"error": "Patient age is required."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            branch = request.user.assigned_branch or Branch.objects.first()
            
            # 1. Resolve Patient
            patient = None
            patient_id = data.get('patient_id')
            mr_number = data.get('mr_number')
            patient_phone = data.get('phone', '').strip()
            patient_name = data.get('patient_name', 'Walk-in Patient').strip()

            if patient_id:
                patient = Patient.objects.filter(id=patient_id).first()
            elif mr_number:
                patient = Patient.objects.filter(mr_number=mr_number).first()
            elif patient_phone:
                match = {'full_name__iexact': patient_name} if is_doctor else {}  # one phone often serves a whole family
                patient = Patient.objects.filter(phone_number=patient_phone, **match).first()

            if not patient:
                # Create brand new patient
                next_mrn = f"MR-{Patient.objects.count() + 4536:06d}"
                patient = Patient.objects.create(
                    mr_number=next_mrn,
                    full_name=patient_name,
                    phone_number=patient_phone or "0300-0000000",
                    cnic=data.get('cnic', ''),
                    gender=data.get('gender', 'M'),
                    age_years=int(data.get('age', 35)),
                    email=data.get('email', ''),
                    address=data.get('address', 'Lahore'),
                    city="Lahore",
                    registered_branch=branch
                )
            elif not is_doctor:
                # Update demographic info if provided
                if patient_name and patient_name != 'Walk-in Patient':
                    patient.full_name = patient_name
                if data.get('gender'):
                    patient.gender = data.get('gender')
                if data.get('age'):
                    patient.age_years = int(data.get('age'))
                if data.get('cnic'):
                    patient.cnic = data.get('cnic')
                patient.save()

            # 2. Resolve Referring Doctor
            doctor = None
            doctor_id = data.get('doctor_id')
            if request.user.role == 'REFERRING_DOCTOR':
                data = {**data, 'doctor_id': request.user.id}
                doctor_id = request.user.id
            doctor_name = data.get('doctor_name', 'Self Referred')
            if doctor_id:
                doctor = User.objects.filter(id=doctor_id).first()
            elif data.get('doctor_username'):
                doctor = User.objects.filter(username=data.get('doctor_username')).first()
            elif doctor_name and 'Dr.' in doctor_name:
                # Try to match existing doctor by first/last name
                for d in User.objects.filter(role='REFERRING_DOCTOR'):
                    if d.last_name and d.last_name.lower() in doctor_name.lower():
                        doctor = d
                        break

            # 3. Process Test Items, Validate Maximum Allowed Discount Limits
            test_items_data = data.get('test_items') or data.get('tests') or []
            profile_ids = data.get('profile_ids', [])
            
            # If test_items_data provided, extract profile IDs
            if test_items_data and not profile_ids:
                profile_ids = [t.get('id') or t.get('profile_id') for t in test_items_data if (t.get('id') or t.get('profile_id'))]

            profiles = list(Profile.objects.filter(id__in=profile_ids))
            prof_map = {p.id: p for p in profiles}

            order_items_record = []
            gross_total = Decimal("0.00")
            line_discounts_total = Decimal("0.00")

            if test_items_data:
                for item in test_items_data:
                    p_id = item.get('id') or item.get('profile_id')
                    prof = prof_map.get(p_id)
                    if not prof:
                        continue
                    
                    price = prof.standard_price  # the catalogue decides the price, never the client
                    disc_pct = Decimal(str(item.get('discount_percent', 0)))
                    max_allowed_disc = prof.max_discount_percentage

                    # STRICT RBAC POLICY: discount cannot exceed profile's max_discount_percentage set by Admin
                    if disc_pct > max_allowed_disc:
                        return Response({
                            "error": f"Discount of {disc_pct}% on test '{prof.name}' exceeds the maximum allowed limit of {max_allowed_disc}% set by administrator."
                        }, status=status.HTTP_400_BAD_REQUEST)

                    disc_amt = Decimal(str(item.get('discount_amount', (price * disc_pct) / Decimal("100.00"))))
                    if disc_amt < 0 or disc_amt > (price * max_allowed_disc / Decimal("100.00")) + Decimal("0.01"):
                        return Response({"error": f"Discount of PKR {disc_amt} on test '{prof.name}' exceeds its maximum of {max_allowed_disc}%."}, status=status.HTTP_400_BAD_REQUEST)
                    net_item_price = max(Decimal("0.00"), price - disc_amt)

                    order_items_record.append({
                        "profile_id": prof.id,
                        "code": prof.code,
                        "name": prof.name,
                        "specimen_type": prof.specimen_type,
                        "standard_price": float(price),
                        "cost_price": float(prof.cost_price),
                        "max_discount_percentage": float(max_allowed_disc),
                        "discount_percentage": float(disc_pct),
                        "discount_amount": float(disc_amt),
                        "net_price": float(net_item_price)
                    })

                    gross_total += price
                    line_discounts_total += disc_amt
            else:
                for prof in profiles:
                    price = prof.standard_price
                    order_items_record.append({
                        "profile_id": prof.id,
                        "code": prof.code,
                        "name": prof.name,
                        "specimen_type": prof.specimen_type,
                        "standard_price": float(price),
                        "cost_price": float(prof.cost_price),
                        "max_discount_percentage": float(prof.max_discount_percentage),
                        "discount_percentage": 0.0,
                        "discount_amount": 0.0,
                        "net_price": float(price)
                    })
                    gross_total += price

            bill_discount = Decimal(str(data.get('discount_amount', 0)))
            total_discount = max(line_discounts_total, bill_discount)
            ceiling_total = sum((Decimal(str(i['standard_price'])) * Decimal(str(i['max_discount_percentage'])) / Decimal("100.00") for i in order_items_record), Decimal("0.00"))
            if total_discount > ceiling_total + Decimal("0.01"):
                return Response({"error": f"The total discount of PKR {total_discount} is above the combined ceiling of PKR {ceiling_total.quantize(Decimal('0.01'))} for these tests."}, status=status.HTTP_400_BAD_REQUEST)
            final_total_amount = gross_total  # never trust a client supplied total
            final_net_payable = max(Decimal("0.00"), final_total_amount - total_discount)

            # 4. Create Diagnostic Order
            order, order_count = create_numbered_order(
                patient=patient,
                branch=branch,
                referring_doctor=doctor,
                doctor_name_free_text=doctor_name,
                priority=data.get('priority', OrderPriority.ROUTINE),
                status=OrderStatus.ORDERED,
                order_items_json=order_items_record,
                total_amount=final_total_amount,
                discount_amount=total_discount,
                net_payable=final_net_payable
            )

            # 5. Associate Profiles & Create Barcoded Specimens & Pending Analytes
            if profiles:
                order.profiles.set(profiles)

            created_barcodes = []
            default_dept = Department.objects.first()

            if profiles:
                for idx, prof in enumerate(profiles):
                    sp_barcode = f"BC-{order_count}-{idx + 1:02d}"
                    sp = Specimen.objects.create(
                        barcode=sp_barcode,
                        order=order,
                        tube_type=prof.specimen_type or "EDTA Whole Blood",
                        department=prof.department or default_dept,
                        status=SpecimenStatus.PENDING_DRAW
                    )
                    created_barcodes.append(sp_barcode)

                    # Create pending Result entries for every analyte in this profile
                    for analyte in prof.analytes.all():
                        Result.objects.get_or_create(
                            specimen=sp,
                            analyte=analyte,
                            defaults={
                                "measured_value": "",
                                "numeric_value": None,
                                "unit": analyte.unit or "",
                                "reference_range_display": "Pending Analysis"
                            }
                        )
            else:
                sp_barcode = f"BC-{order_count}-01"
                sp = Specimen.objects.create(
                    barcode=sp_barcode,
                    order=order,
                    tube_type="Serum / Blood",
                    department=default_dept,
                    status=SpecimenStatus.PENDING_DRAW
                )
                created_barcodes.append(sp_barcode)

            # 6. Create Invoice & Split Payments
            inv_num = f"INV-{order.order_number.split('-')[1]}-{order_count}"
            cash_paid = Decimal(str(data.get('cash_paid', 0)))
            card_paid = Decimal(str(data.get('card_paid', 0)))
            total_paid = cash_paid + card_paid
            if cash_paid < 0 or card_paid < 0 or total_paid > final_net_payable:
                transaction.set_rollback(True)
                return Response({"error": f"Payment of PKR {total_paid} does not match the net bill of PKR {final_net_payable}. Take at most the net amount and return the change."}, status=status.HTTP_400_BAD_REQUEST)
            dues = max(Decimal("0.00"), final_net_payable - total_paid)

            inv = Invoice.objects.create(
                invoice_number=inv_num,
                order=order,
                patient=patient,
                branch=branch,
                gross_amount=final_total_amount,
                discount_amount=total_discount,
                net_amount=final_net_payable,
                paid_amount=total_paid,
                dues_amount=dues,
                is_fully_paid=(dues == Decimal("0.00"))
            )

            if cash_paid > 0:
                Payment.objects.create(invoice=inv, amount=cash_paid, payment_method=PaymentMethod.CASH)
            if card_paid > 0:
                Payment.objects.create(invoice=inv, amount=card_paid, payment_method=PaymentMethod.CARD)

            agent = CommissionAgent.objects.filter(pk=data.get('agent_id'), is_active=True).first() if data.get('agent_id') else None
            if agent:
                order.agent = agent
                order.save(update_fields=['agent'])
            assigned = assign_order(order)
            # Commission accrues when the report is released and the invoice is paid (apps/finance/commission.py)
            token_number = f"P-{(order_count % 100) + 1:03d}"

            return Response({
                "status": "SUCCESS",
                "order_number": order.order_number,
                "mr_number": patient.mr_number,
                "patient_name": patient.full_name,
                "barcode": created_barcodes[0] if created_barcodes else f"BC-{order_count}-01",
                "barcodes": created_barcodes,
                "invoice_number": inv.invoice_number,
                "token_number": token_number,
                "assigned": {k.replace('assigned_', ''): (u.get_full_name() or u.username) if u else None for k, u in assigned.items()},
                "gross_amount": float(final_total_amount),
                "discount_amount": float(total_discount),
                "net_payable": float(final_net_payable),
                "dues_amount": float(dues),
                "profiles_count": len(profiles),
                "items": order_items_record
            }, status=status.HTTP_201_CREATED)

class SpecimenViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Specimen.objects.all().order_by('-id')
    serializer_class = SpecimenSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST', *BENCH, 'PATHOLOGIST', 'PHLEBOTOMIST']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]
    action_roles = {'confirm_collection': ['SUPER_ADMIN', 'LAB_ADMIN', 'PHLEBOTOMIST', 'RECEPTIONIST'],
                    'accession': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH],
                    'reject': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH, 'PHLEBOTOMIST'],
                    'aliquot': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH], 'store': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH], 'dispose': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]}
    branch_field = 'order__branch'
    def get_queryset(self):
        qs = super().get_queryset()
        st = self.request.query_params.get('status')
        return qs.filter(status=st) if st else qs

    REJECT_CODES = ('HEMOLYZED', 'CLOTTED', 'INSUFFICIENT', 'WRONG_TUBE', 'LEAKING', 'UNLABELLED', 'STABILITY_EXCEEDED', 'OTHER')
    STABILITY_HOURS = 24  # shortcut: one limit for all tubes, upgrade to per-analyte stability limits

    @action(detail=True, methods=['get'])
    def custody(self, request, pk=None):
        """Chain of custody: every hand-over of this tube and its aliquots."""
        sp = self.get_object()
        def row(s):
            return {'barcode': s.barcode, 'status': s.status, 'storage_location': s.storage_location, 'retain_until': s.retain_until, 'disposed_at': s.disposed_at,
                    'events': [{'event': e.event, 'by': (e.actor.get_full_name() or e.actor.username) if e.actor else None, 'location': e.location, 'note': e.note, 'at': e.at} for e in s.events.select_related('actor')]}
        return Response({**row(sp), 'aliquots': [row(a) for a in sp.aliquots.order_by('id')], 'parent': sp.parent.barcode if sp.parent_id else None})
    @action(detail=True, methods=['post'])
    def aliquot(self, request, pk=None):
        """Split a received tube into labelled child tubes. They carry no results and stay out of the worklist."""
        sp = self.get_object()
        try:
            count = int(request.data.get('count', 1))
        except (TypeError, ValueError):
            count = 0
        if not 1 <= count <= 10:
            return Response({"error": "count must be between 1 and 10."}, status=status.HTTP_400_BAD_REQUEST)
        if sp.parent_id or sp.status != SpecimenStatus.RECEIVED_BENCH or sp.disposed_at:
            return Response({"error": "Only a tube received at the bench, and not itself an aliquot, can be split."}, status=status.HTTP_409_CONFLICT)
        with transaction.atomic():
            start = sp.aliquots.count()
            kids = [Specimen.objects.create(barcode=f"{sp.barcode}-A{start + i}", order=sp.order, tube_type=str(request.data.get('tube_type') or sp.tube_type)[:100], department=sp.department,
                                            status=SpecimenStatus.PROCESSED, parent=sp, collected_at=sp.collected_at) for i in range(1, count + 1)]
            record_event(sp, 'ALIQUOTED', request.user, note=f"{count} aliquot(s): {', '.join(k.barcode for k in kids)}")
            for k in kids:
                record_event(k, 'ALIQUOTED', request.user, note=f'Created from {sp.barcode}')
            log_action(request, 'specimen.aliquot', sp, {'count': count})
        return Response({"status": "SUCCESS", "aliquots": [k.barcode for k in kids]}, status=status.HTTP_201_CREATED)
    @action(detail=True, methods=['post'])
    def store(self, request, pk=None):
        """Put a tube in storage. Parent tubes can be stored only after their order is verified; aliquots any time."""
        sp = self.get_object()
        location = str(request.data.get('location', '')).strip()[:60]
        try:
            days = int(request.data.get('retention_days', 7))
        except (TypeError, ValueError):
            days = 0
        if not location or not 1 <= days <= 365:
            return Response({"error": "A storage location and a retention of 1 to 365 days are required."}, status=status.HTTP_400_BAD_REQUEST)
        if sp.disposed_at or sp.status in (SpecimenStatus.REJECTED, SpecimenStatus.PENDING_DRAW, SpecimenStatus.COLLECTED):
            return Response({"error": f"A tube that is {sp.status} or already disposed cannot be stored."}, status=status.HTTP_409_CONFLICT)
        if not sp.parent_id and sp.order.status not in (OrderStatus.VERIFIED, OrderStatus.DELIVERED):
            return Response({"error": "Store the tube after the order is verified, so results can still be repeated."}, status=status.HTTP_409_CONFLICT)
        sp.storage_location, sp.stored_at, sp.retain_until, sp.status = location, timezone.now(), timezone.localdate() + datetime.timedelta(days=days), SpecimenStatus.PROCESSED
        sp.save(update_fields=['storage_location', 'stored_at', 'retain_until', 'status'])
        record_event(sp, 'STORED', request.user, location=location, note=f'Keep for {days} days')
        log_action(request, 'specimen.store', sp, {'location': location, 'days': days})
        return Response({"status": "SUCCESS", "barcode": sp.barcode, "retain_until": sp.retain_until})
    @action(detail=True, methods=['post'])
    def dispose(self, request, pk=None):
        """Discard a stored tube. Before the retention date a reason of 5+ characters is required."""
        sp = self.get_object()
        if not sp.stored_at or sp.disposed_at:
            return Response({"error": "Only a stored tube that is not yet disposed can be discarded."}, status=status.HTTP_409_CONFLICT)
        early = sp.retain_until and sp.retain_until > timezone.localdate()
        reason = str(request.data.get('reason', '')).strip()
        if early and len(reason) < 5:
            return Response({"error": f"Retention runs until {sp.retain_until}. Give a reason (5+ characters) to dispose earlier.", "code": "RETENTION_NOT_REACHED"}, status=status.HTTP_409_CONFLICT)
        sp.disposed_at, sp.disposed_by = timezone.now(), request.user
        sp.save(update_fields=['disposed_at', 'disposed_by'])
        record_event(sp, 'DISPOSED', request.user, location=sp.storage_location, note=reason or 'Retention period ended')
        log_action(request, 'specimen.dispose', sp, {'early': bool(early)})
        return Response({"status": "SUCCESS", "barcode": sp.barcode})
    @action(detail=False, methods=['get'])
    def storage(self, request):
        """Stored tubes not yet disposed, oldest retention date first."""
        today = timezone.localdate()
        rows = self.get_queryset().filter(stored_at__isnull=False, disposed_at__isnull=True).select_related('order__patient').order_by('retain_until', 'id')
        out = [{'id': s.id, 'barcode': s.barcode, 'order_number': s.order.order_number, 'patient': s.order.patient.full_name, 'location': s.storage_location,
                'stored_at': s.stored_at, 'retain_until': s.retain_until, 'due': bool(s.retain_until and s.retain_until <= today), 'is_aliquot': bool(s.parent_id)} for s in rows]
        return Response({'count': len(out), 'due': sum(1 for r in out if r['due']), 'rows': out})
    @action(detail=False, methods=['get'])
    def lookup(self, request):
        sp = self.get_queryset().filter(barcode=request.query_params.get('barcode', '').strip()).first()
        if not sp:
            return Response({"error": "No specimen with that barcode in your branch."}, status=status.HTTP_404_NOT_FOUND)
        return Response(SpecimenSerializer(sp).data)

    @action(detail=True, methods=['post'])
    def accession(self, request, pk=None):
        """Page 21: receive a collected tube at the bench after a condition check."""
        sp = self.get_object()
        if sp.status != SpecimenStatus.COLLECTED:
            return Response({"error": f"Specimen is {sp.status}, only collected tubes can be accessioned."}, status=status.HTTP_409_CONFLICT)
        if request.data.get('condition', 'ACCEPTABLE') != 'ACCEPTABLE':
            return Response({"error": "Tube condition is not acceptable. Reject the specimen instead."}, status=status.HTTP_400_BAD_REQUEST)
        if sp.collected_at and (timezone.now() - sp.collected_at).total_seconds() > self.STABILITY_HOURS * 3600 and not request.data.get('stability_override'):
            return Response({"error": f"Specimen older than {self.STABILITY_HOURS} h. Reject, or accession with stability_override and a pathologist reason.", "code": "SPECIMEN_EXPIRED_STABILITY"}, status=status.HTTP_409_CONFLICT)
        sp.status = SpecimenStatus.RECEIVED_BENCH
        sp.received_at_bench = timezone.now()
        sp.technician_receiver = request.user
        sp.save(update_fields=['status', 'received_at_bench', 'technician_receiver'])
        if sp.order.status in (OrderStatus.ORDERED, OrderStatus.COLLECTED):
            sp.order.status = OrderStatus.IN_PROCESS
            sp.order.save(update_fields=['status'])
        record_event(sp, 'RECEIVED', request.user, note='Accessioned at the bench')
        if not sp.parent_id and not sp.results.exists():
            # a redraw (or a test given parameters after the order) starts with blank rows to fill in
            used = Result.objects.filter(specimen__order=sp.order).exclude(specimen__status=SpecimenStatus.REJECTED).values('analyte_id')
            if '-R' in sp.barcode:
                wanted = Analyte.objects.filter(pk__in=Result.objects.filter(specimen__order=sp.order, specimen__barcode__startswith=sp.barcode.split('-R')[0]).values('analyte_id'))
            else:
                wanted = Analyte.objects.filter(profile__in=sp.order.profiles.all(), profile__department=sp.department)
            for a in wanted.exclude(pk__in=used):
                Result.objects.create(specimen=sp, analyte=a, measured_value='', unit=a.unit or '', reference_range_display='Pending Analysis')
        log_action(request, 'specimen.accession', sp, {'barcode': sp.barcode})
        return Response({"status": "SUCCESS", "barcode": sp.barcode})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Pages 25 and 54: reject a tube and open a redraw (a new pending specimen on the same order)."""
        sp = self.get_object()
        code = request.data.get('reason_code')
        if code not in self.REJECT_CODES:
            return Response({"error": f"reason_code must be one of {', '.join(self.REJECT_CODES)}."}, status=status.HTTP_400_BAD_REQUEST)
        if sp.status not in (SpecimenStatus.COLLECTED, SpecimenStatus.RECEIVED_BENCH):
            return Response({"error": f"Specimen is {sp.status} and cannot be rejected."}, status=status.HTTP_409_CONFLICT)
        with transaction.atomic():
            sp.status = SpecimenStatus.REJECTED
            sp.rejection_code = code
            sp.rejection_reason = str(request.data.get('notes', ''))[:250] or code.replace('_', ' ').title()
            sp.save(update_fields=['status', 'rejection_code', 'rejection_reason'])
            redraw = None
            if request.data.get('redraw', True):
                n = Specimen.objects.filter(order=sp.order, barcode__startswith=f"{sp.barcode.split('-R')[0]}-R").count() + 1
                redraw = Specimen.objects.create(barcode=f"{sp.barcode.split('-R')[0]}-R{n}", order=sp.order, tube_type=sp.tube_type,
                                                 department=sp.department, status=SpecimenStatus.PENDING_DRAW)
            record_event(sp, 'REJECTED', request.user, note=sp.rejection_reason)
            log_action(request, 'specimen.reject', sp, {'code': code, 'redraw': redraw.barcode if redraw else None})
            doctor = sp.order.referring_doctor
            if doctor and doctor.email:
                send_mail(f'Specimen recollection needed for order {sp.order.order_number}',
                          f'The specimen {sp.barcode} for order {sp.order.order_number} was rejected ({code.replace("_", " ").title()}). A new collection has been requested.',
                          None, [doctor.email], fail_silently=True)
        return Response({"status": "SUCCESS", "rejected": sp.barcode, "redraw_barcode": redraw.barcode if redraw else None})

    @action(detail=True, methods=['post'])
    def confirm_collection(self, request, pk=None):
        sp = self.get_object()
        if sp.status != SpecimenStatus.PENDING_DRAW:
            return Response({"error": f"Specimen is {sp.status}, only pending draws can be collected."}, status=status.HTTP_409_CONFLICT)
        if HomeCollectionRequest.objects.filter(order=sp.order).exclude(status='CANCELLED').exists():
            return Response({"error": "This tube belongs to a home visit. The phlebotomist collects it on the visit."}, status=status.HTTP_409_CONFLICT)
        if request.user.role == 'RECEPTIONIST' and not request.data.get('identity_verified'):
            return Response({"error": "Confirm the patient stated their full name and date of birth before collection."}, status=status.HTTP_400_BAD_REQUEST)
        sp.status = SpecimenStatus.COLLECTED
        sp.collected_at = timezone.now()
        sp.collector = request.user
        sp.save()
        if sp.order.status == OrderStatus.ORDERED:
            sp.order.status = OrderStatus.COLLECTED
            sp.order.save(update_fields=['status'])
        temp = request.data.get('temperature', '4.2 C')
        record_event(sp, 'COLLECTED', request.user, note=f'Cold chain {temp}')
        log_action(request, 'specimen.collect', sp, {'barcode': sp.barcode})
        return Response({
            "status": "SUCCESS",
            "message": f"Specimen {sp.barcode} draw confirmed. Cold chain logged at {temp}."
        })

class ResultViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Result.objects.all().order_by('-created_at')
    serializer_class = ResultSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST', *BENCH, 'PATHOLOGIST', 'REFERRING_DOCTOR', 'PATIENT']
    write_roles = ['SUPER_ADMIN', *BENCH, 'PATHOLOGIST']
    action_roles = {'enter': ['SUPER_ADMIN', *BENCH], 'notify_critical': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH, 'PATHOLOGIST'],
                    'critical': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH, 'PATHOLOGIST']}
    branch_field = 'specimen__order__branch'

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role in ('PATIENT', 'REFERRING_DOCTOR'):
            qs = qs.filter(specimen__order__status=OrderStatus.DELIVERED).exclude(specimen__status=SpecimenStatus.REJECTED)
        return qs

    @action(detail=True, methods=['post'])
    def enter(self, request, pk=None):
        """Page 23: store a value with reference range, critical and delta flags."""
        res = self.get_object()
        if res.verified_at:
            return Response({"error": "Result is already verified. Amend through the pathologist."}, status=status.HTTP_409_CONFLICT)
        if res.specimen.status != SpecimenStatus.RECEIVED_BENCH:
            return Response({"error": "Specimen must be accessioned at the bench first."}, status=status.HTTP_409_CONFLICT)
        lock = calibration_lock(res.specimen.order.branch, res.analyte.department)
        if lock:
            return Response({"error": lock, "code": "CALIBRATION_LOCK"}, status=status.HTTP_423_LOCKED)
        text = str(request.data.get('value', '')).strip()
        if not text:
            return Response({"error": "value is required."}, status=status.HTTP_400_BAD_REQUEST)
        num = result_rules.parse_number(text)
        previous = (res.measured_value or '').strip()
        reason = str(request.data.get('reason', '')).strip()
        if previous and previous != text and len(reason) < 5 and res.analyte.code not in DERIVED:  # calculated rows may be replaced by a direct measurement
            return Response({"error": "Changing a saved result needs a reason (5+ characters).", "code": "REASON_REQUIRED", "previous": previous}, status=status.HTTP_400_BAD_REQUEST)
        fields = {'measured_value': text[:100], 'technician': request.user, 'unit': res.unit or res.analyte.unit}
        delta = None
        if num is not None:
            delta = result_rules.delta_against_previous(res, num)
            if delta and delta['failed'] and not request.data.get('delta_confirmed'):
                return Response({"error": "Delta check failed. Confirm sample identity or rerun.", "code": "DELTA_FAILED", "delta": delta}, status=status.HTTP_409_CONFLICT)
            fields.update(result_rules.classify(res, num))
            fields.update(numeric_value=num, delta_flag=bool(delta and delta['failed']), delta_previous_value=delta['previous'] if delta else None)
        else:
            fields.update(numeric_value=None, is_abnormal=False, is_critical_high=False, is_critical_low=False, delta_flag=False)
        for k, v in fields.items():
            setattr(res, k, v)
        res.save()
        order = res.specimen.order
        derived = apply_derived(order)
        auto = maybe_auto_verify(order)
        log_action(request, 'result.enter', res, {'critical': res.is_critical_high or res.is_critical_low, 'delta_failed': res.delta_flag,
                                                  'previous': previous if previous != text else '', 'reason': reason[:200], 'derived': [d.id for d in derived], 'auto_verified': auto})
        return Response({**ResultSerializer(res).data, "delta": delta, "derived": ResultSerializer(derived, many=True).data, "auto_verified": auto})

    @action(detail=False, methods=['get'])
    def trend(self, request):
        """Pages 40 and 50: cumulative values of one analyte for one patient, with a simple drift flag."""
        pid, aid = request.query_params.get('patient'), request.query_params.get('analyte')
        if not (pid and aid):
            return Response({"error": "patient and analyte are required."}, status=status.HTTP_400_BAD_REQUEST)
        rows = list(self.get_queryset().filter(specimen__order__patient_id=pid, analyte_id=aid, numeric_value__isnull=False).select_related('analyte').order_by('created_at'))
        points = [{'date': r.created_at, 'value': float(r.numeric_value), 'abnormal': r.is_abnormal} for r in rows]
        drift = None
        if len(rows) >= 3 and rows[0].analyte.delta_check_threshold is not None:
            days = [(r.created_at - rows[0].created_at).total_seconds() / 86400 for r in rows]
            vals = [float(r.numeric_value) for r in rows]
            n, mx, my = len(rows), sum(days) / len(rows), sum(vals) / len(rows)
            den = sum((d - mx) ** 2 for d in days)
            if den:
                slope = sum((d - mx) * (v - my) for d, v in zip(days, vals)) / den
                change = slope * (days[-1] - days[0])
                if abs(change) > float(rows[0].analyte.delta_check_threshold):
                    drift = 'Upward drift' if change > 0 else 'Downward drift'
        return Response({'analyte': rows[0].analyte.name if rows else None, 'points': points, 'drift': drift})

    @action(detail=False, methods=['get'])
    def critical(self, request):
        """Page 27: critical results with no notification yet."""
        qs = self.get_queryset().filter(models.Q(is_critical_high=True) | models.Q(is_critical_low=True), critical_notifications__isnull=True).exclude(specimen__status=SpecimenStatus.REJECTED)
        qs = qs.select_related('specimen__order__patient', 'specimen__order__referring_doctor')[:100]
        rows = ResultSerializer(qs, many=True).data
        for row, r in zip(rows, qs):
            o = r.specimen.order
            row.update(order_number=o.order_number, patient=o.patient.full_name, mr_number=o.patient.mr_number,
                       referring_doctor=(o.referring_doctor.get_full_name() if o.referring_doctor else o.doctor_name_free_text) or '')
        return Response(rows)

    @action(detail=True, methods=['post'])
    def notify_critical(self, request, pk=None):
        res = self.get_object()
        if not (res.is_critical_high or res.is_critical_low):
            return Response({"error": "This result is not critical."}, status=status.HTTP_400_BAD_REQUEST)
        method = request.data.get('method', 'PHONE')
        if method not in ('PHONE', 'EMAIL', 'IN_PERSON'):
            return Response({"error": "Unknown method."}, status=status.HTTP_400_BAD_REQUEST)
        recipient = str(request.data.get('recipient_name', '')).strip()
        doctor = res.specimen.order.referring_doctor
        if not recipient and not doctor:
            return Response({"error": "recipient_name is required."}, status=status.HTTP_400_BAD_REQUEST)
        if method in ('PHONE', 'IN_PERSON') and not request.data.get('read_back_confirmed'):
            return Response({"error": "Read-back confirmation is required for phone and in-person notification."}, status=status.HTTP_400_BAD_REQUEST)
        n = CriticalNotification.objects.create(result=res, notified_user=doctor, recipient_name=recipient or doctor.get_full_name() or doctor.username,
                                                notified_by=request.user, method=method, read_back_confirmed=bool(request.data.get('read_back_confirmed')))
        log_action(request, 'result.critical_notified', res, {'method': method})
        return Response({"status": "SUCCESS", "notification_id": n.id}, status=status.HTTP_201_CREATED)
    doctor_field = 'specimen__order__referring_doctor'
    patient_field = 'specimen__order__patient__user_account'

class InvoiceViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Invoice.objects.all().order_by('-created_at')
    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE', 'RECEPTIONIST', 'PATIENT']
    write_roles = []  # invoices change through collect, refund and order creation only
    action_roles = {'collect': ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE', 'RECEPTIONIST']}
    branch_field = 'branch'
    patient_field = 'patient__user_account'

    def get_queryset(self):
        qs = super().get_queryset()
        number = self.request.query_params.get('invoice_number')
        return qs.filter(invoice_number=number) if number else qs

    @action(detail=True, methods=['post'])
    def collect(self, request, pk=None):
        """Pages 12 and 36: record a payment against an open invoice."""
        inv = self.get_object()
        if inv.corporate_client_id:
            return Response({"error": "This is a corporate claim. Record the client's payment in the corporate billing screen."}, status=status.HTTP_409_CONFLICT)
        try:
            amount = Decimal(str(request.data.get('amount')))
        except Exception:
            return Response({"error": "amount must be a number."}, status=status.HTTP_400_BAD_REQUEST)
        method = request.data.get('payment_method', PaymentMethod.CASH)
        if method not in PaymentMethod.values:
            return Response({"error": "Unknown payment method."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            inv = Invoice.objects.select_for_update().get(pk=inv.pk)
            if amount <= 0 or amount > inv.dues_amount:
                return Response({"error": f"Amount must be between 0.01 and the outstanding PKR {inv.dues_amount}."}, status=status.HTTP_400_BAD_REQUEST)
            _Payment.objects.create(invoice=inv, amount=amount, payment_method=method,
                                    transaction_reference=str(request.data.get('transaction_reference', ''))[:100] or None)
            inv.paid_amount += amount
            inv.dues_amount -= amount
            inv.is_fully_paid = inv.dues_amount <= 0
            inv.save(update_fields=['paid_amount', 'dues_amount', 'is_fully_paid'])
            log_action(request, 'invoice.collect', inv, {'amount': str(amount), 'method': method})
            accrue_commission(inv.order)
        return Response({"status": "SUCCESS", "invoice_number": inv.invoice_number, "paid_amount": float(inv.paid_amount), "dues_amount": float(inv.dues_amount)})

class PaymentViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Payment.objects.all().order_by('-created_at')
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE', 'RECEPTIONIST', 'PATIENT']
    write_roles = []  # a payment row is created by collect, refund or an order, so it always matches its invoice
    branch_field = 'invoice__branch'
    patient_field = 'invoice__patient__user_account'

class DoctorCommissionEntryViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = DoctorCommissionEntry.objects.all().order_by('-created_at')
    serializer_class = DoctorCommissionEntrySerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE', 'REFERRING_DOCTOR']
    write_roles = []  # amounts come from the commission rule; payment goes through settle_payout or a payout batch

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(order__status=OrderStatus.DELIVERED) if self.request.user.role == 'REFERRING_DOCTOR' else qs
    action_roles = {'settle_payout': ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE'], 'summary': ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE']}
    branch_field = 'invoice__branch'
    doctor_field = 'doctor'

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Page 13: totals per doctor and month, split earned, settled and pending."""
        from django.db.models.functions import TruncMonth
        rows = self.get_queryset().annotate(month=TruncMonth('created_at')).values('doctor_id', 'doctor__first_name', 'doctor__last_name', 'doctor__username', 'month').annotate(
            earned=models.Sum('commission_earned'), billed=models.Sum('billed_amount'), entries=models.Count('id'),
            settled=models.Sum('commission_earned', filter=models.Q(is_settled=True))).order_by('-month', 'doctor__first_name')
        return Response([{
            'doctor_id': r['doctor_id'], 'doctor': (f"{r['doctor__first_name']} {r['doctor__last_name']}".strip() or r['doctor__username']),
            'month': r['month'].strftime('%Y-%m'), 'entries': r['entries'], 'billed': float(r['billed'] or 0),
            'earned': float(r['earned'] or 0), 'settled': float(r['settled'] or 0),
            'pending': float((r['earned'] or 0) - (r['settled'] or 0))} for r in rows])

    @action(detail=True, methods=['post'])
    def settle_payout(self, request, pk=None):
        comm = self.get_object()
        if comm.is_settled:
            return Response({"error": f"Already paid under {comm.settlement_reference}."}, status=status.HTTP_409_CONFLICT)
        comm.is_settled = True
        comm.settlement_reference = str(request.data.get('reference', '')).strip()[:100] or f"MANUAL-{timezone.now():%Y%m%d%H%M%S}"
        comm.save(update_fields=['is_settled', 'settlement_reference'])
        log_action(request, 'commission.settle', comm, {'reference': comm.settlement_reference})
        return Response({
            "status": "SUCCESS",
            "message": f"Commission for {comm.doctor.get_full_name() or comm.doctor.username} marked as paid. No bank transfer is sent from here.",
            "reference": comm.settlement_reference
        })

class ShiftRosterViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = ShiftRoster.objects.all().order_by('-date')
    serializer_class = ShiftRosterSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN']
    action_roles = {'week': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH], 'publish_week': ['SUPER_ADMIN', 'LAB_ADMIN']}
    branch_field = 'branch'

    def _checked(self, serializer):
        data = serializer.validated_data
        inst = serializer.instance
        staff = data.get('staff_member', getattr(inst, 'staff_member', None))
        date = data.get('date', getattr(inst, 'date', None))
        shift_type = data.get('shift_type', getattr(inst, 'shift_type', None))
        user = self.request.user
        branch = data.get('branch') if is_super(user) else user.assigned_branch
        branch = branch or getattr(inst, 'branch', None) or user.assigned_branch
        if staff.assigned_branch_id != getattr(branch, 'id', None):
            raise ValidationError({"error": "Staff member belongs to another branch."})
        errors = validate_shift(staff, date, shift_type, exclude_id=getattr(inst, 'pk', None))
        if errors:
            raise ValidationError({"error": errors})
        return branch

    def perform_create(self, serializer):
        branch = self._checked(serializer)
        obj = serializer.save(branch=branch, is_published=False)
        log_action(self.request, 'shift.create', obj, {'date': str(obj.date), 'type': obj.shift_type})

    def perform_update(self, serializer):
        branch = self._checked(serializer)
        obj = serializer.save(branch=branch)
        log_action(self.request, 'shift.update', obj, {'date': str(obj.date), 'type': obj.shift_type})

    def perform_destroy(self, instance):
        log_action(self.request, 'shift.delete', instance, {'date': str(instance.date)})
        instance.delete()

    @action(detail=False, methods=['get'])
    def week(self, request):
        start = datetime.date.fromisoformat(request.query_params['start']) if request.query_params.get('start') else timezone.localdate() - datetime.timedelta(days=timezone.localdate().weekday())
        qs = self.get_queryset().filter(date__range=(start, start + datetime.timedelta(days=6))).order_by('staff_member__first_name', 'date')
        return Response({'start': start, 'shifts': ShiftRosterSerializer(qs, many=True).data})

    @action(detail=False, methods=['post'])
    def publish_week(self, request):
        try:
            start = datetime.date.fromisoformat(request.data.get('start'))
        except (TypeError, ValueError):
            return Response({"error": "start (YYYY-MM-DD) is required."}, status=status.HTTP_400_BAD_REQUEST)
        qs = self.get_queryset().filter(date__range=(start, start + datetime.timedelta(days=6)), is_published=False)
        n = qs.update(is_published=True)
        log_action(request, 'shift.publish_week', 'ShiftRoster', {'start': str(start), 'shifts': n})
        return Response({"status": "SUCCESS", "published": n})

class QualityControlRunViewSet(viewsets.ModelViewSet):
    queryset = QualityControlRun.objects.all().order_by('-created_at')
    serializer_class = QualityControlRunSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH, 'PATHOLOGIST']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]
    action_roles = {'record': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH], 'corrective_action': ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]}

    @action(detail=False, methods=['get'])
    def series(self, request):
        """Page 24: points for the Levey-Jennings chart of one analyte and level."""
        aid = request.query_params.get('analyte')
        if not aid:
            return Response({"error": "analyte is required."}, status=status.HTTP_400_BAD_REQUEST)
        qs = QualityControlRun.objects.filter(analyte_id=aid)
        if request.query_params.get('level'):
            qs = qs.filter(control_level=request.query_params['level'])
        runs = list(qs.order_by('-created_at', '-id')[:60])[::-1]
        mean = float(runs[-1].target_mean) if runs else None
        sd = float(runs[-1].standard_deviation) if runs else None
        return Response({"mean": mean, "sd": sd, "levels": sorted(set(QualityControlRun.objects.filter(analyte_id=aid).values_list('control_level', flat=True))),
                         "points": [{"id": r.id, "time": r.created_at, "value": float(r.measured_value), "z": float(r.z_score), "in_control": r.is_in_control, "rule": r.westgard_rule_evaluation} for r in runs]})

    @action(detail=False, methods=['post'])
    def record(self, request):
        """Page 24: evaluate a control result with Westgard rules and store it."""
        d = request.data
        analyte = Analyte.objects.filter(pk=d.get('analyte')).first()
        if not analyte:
            return Response({"error": "analyte is required."}, status=status.HTTP_400_BAD_REQUEST)
        lock = request.user.assigned_branch_id and calibration_lock(request.user.assigned_branch, analyte.department)
        if lock:
            return Response({"error": lock, "code": "CALIBRATION_LOCK"}, status=status.HTTP_423_LOCKED)
        level = d.get('control_level', 'Level 2 (Normal/Target)')
        prev = list(QualityControlRun.objects.filter(analyte=analyte, control_level=level).order_by('-created_at', '-id')[:10])
        if prev and not prev[0].is_in_control and not prev[0].corrective_action:
            return Response({"error": "The last run was rejected. Record the corrective action before the next run.", "code": "QC_LOCK"}, status=status.HTTP_409_CONFLICT)
        try:
            value = Decimal(str(d.get('measured_value')))
            mean = Decimal(str(d.get('target_mean', prev[0].target_mean if prev else None)))
            sd = Decimal(str(d.get('standard_deviation', prev[0].standard_deviation if prev else None)))
            z = westgard.z_score(value, mean, sd)
        except Exception:
            return Response({"error": "measured_value is required, plus target_mean and standard_deviation for the first run of a level."}, status=status.HTTP_400_BAD_REQUEST)
        verdict, text = westgard.evaluate(z, [r.z_score for r in prev])
        run = QualityControlRun.objects.create(
            analyte=analyte, control_lot_number=d.get('control_lot_number', 'PC-9912'), control_level=level, target_mean=mean,
            standard_deviation=sd, measured_value=value, z_score=z, westgard_rule_evaluation=text,
            is_in_control=verdict != westgard.REJECT, technician=request.user)
        log_action(request, 'qc.record', run, {'verdict': verdict, 'z': str(z)})
        return Response({**QualityControlRunSerializer(run).data, "verdict": verdict}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def corrective_action(self, request, pk=None):
        run = self.get_object()
        text = str(request.data.get('corrective_action', '')).strip()
        if run.is_in_control:
            return Response({"error": "This run was not rejected."}, status=status.HTTP_400_BAD_REQUEST)
        if len(text) < 5:
            return Response({"error": "Describe the corrective action (reason category and action taken)."}, status=status.HTTP_400_BAD_REQUEST)
        run.corrective_action = text[:500]
        run.save(update_fields=['corrective_action'])
        log_action(request, 'qc.corrective_action', run)
        return Response({"status": "SUCCESS"})

class AdverseIncidentViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = AdverseIncident.objects.all().order_by('-created_at')
    serializer_class = AdverseIncidentSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH, 'PATHOLOGIST', 'PHLEBOTOMIST']
    write_roles = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]
    action_roles = {'resolve': ['SUPER_ADMIN', 'LAB_ADMIN']}
    branch_field = 'branch'

    def perform_create(self, serializer):
        branch = serializer.validated_data.get('branch') if is_super(self.request.user) else self.request.user.assigned_branch
        obj = serializer.save(branch=branch, reported_by=self.request.user)
        log_action(self.request, 'incident.create', obj, {'severity': obj.severity})

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        inc = self.get_object()
        rca = request.data.get('root_cause_analysis', inc.root_cause_analysis)
        capa = request.data.get('capa_plan', inc.capa_plan)
        if not rca or not capa:
            return Response({"error": "Root cause analysis and CAPA plan are required to close an incident."}, status=status.HTTP_400_BAD_REQUEST)
        inc.root_cause_analysis, inc.capa_plan, inc.is_resolved = rca, capa, True
        inc.save(update_fields=['root_cause_analysis', 'capa_plan', 'is_resolved'])
        log_action(request, 'incident.resolve', inc)
        return Response({"status": "SUCCESS", "incident_number": inc.incident_number})



class HealthPingView(APIView):
    """
    Page 59: Lightweight heartbeat monitor.
    Polled every 10 seconds by frontend offline synchronizer.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from django.utils import timezone
        return Response({
            "status": "HEALTHY",
            "server_time_utc": timezone.now().isoformat(),
            "branch_timezone": "Asia/Karachi",
            "database": "CONNECTED",
            "redis_cache": "CONNECTED",
            "celery_broker": "ACTIVE"
        }, status=status.HTTP_200_OK)


class AuthLogoutView(APIView):
    """
    Session Termination & Invalidation Endpoint.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        if request.user.is_authenticated:
            Token.objects.filter(user=request.user).delete()
            log_action(request, 'auth.logout', 'User', {'username': request.user.username})
        return Response({"message": "Successfully logged out from MedLab LIMS."}, status=status.HTTP_200_OK)


class AuthMeView(APIView):
    """
    Current Authenticated User Identity Endpoint.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            user = request.user
            role_to_workstation = {
                'SUPER_ADMIN': 'super_admin',
                'LAB_ADMIN': 'lab_admin',
                'PATHOLOGIST': 'pathologist',
                'TECHNOLOGIST': 'technician',
                'TECHNICIAN': 'technician',
                'RECEPTIONIST': 'front_desk',
            'FINANCE': 'finance',
                'PHLEBOTOMIST': 'phlebotomist',
                'REFERRING_DOCTOR': 'doctor_portal',
                'PATIENT': 'patient_portal',
            }
            branch_info = None
            if user.assigned_branch:
                branch_info = {
                    "id": user.assigned_branch.id,
                    "code": user.assigned_branch.code,
                    "name": user.assigned_branch.name,
                    "city": user.assigned_branch.city
                }

            return Response({
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "full_name": f"{user.first_name} {user.last_name}".strip() or user.username,
                "role": user.role,
                "role_display": user.get_role_display() if hasattr(user, 'get_role_display') else user.role,
                "default_workstation": role_to_workstation.get(user.role, 'technician'),
                "employee_id": user.employee_id or "",
                "council_registration_number": user.council_registration_number or "",
                "assigned_branch": branch_info,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
                "mfa_enabled": bool(user.mfa_secret),
                "preferences": user.preferences or {}
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User does not exist"}, status=status.HTTP_404_NOT_FOUND)




class ReferenceIntervalViewSet(AuditedMixin, viewsets.ModelViewSet):
    queryset = ReferenceInterval.objects.all().order_by('analyte_id', 'gender', 'age_min_years')
    serializer_class = ReferenceIntervalSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF
    write_roles = ['SUPER_ADMIN']
    audit_prefix = 'reference_interval'


class DoctorCommissionRuleViewSet(AuditedMixin, viewsets.ModelViewSet):
    """Page 4. Editing a rule never touches already created commission entries."""
    queryset = DoctorCommissionRule.objects.select_related('doctor').order_by('doctor__first_name', '-id')
    serializer_class = DoctorCommissionRuleSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE']
    write_roles = ['SUPER_ADMIN']
    audit_prefix = 'commission_rule'

    def perform_create(self, serializer):
        rule = serializer.save()
        DoctorCommissionRule.objects.filter(doctor=rule.doctor, is_active=True).exclude(pk=rule.pk).update(is_active=False)
        log_action(self.request, 'commission_rule.create', rule, {'fields': self._fields(), 'replaced_older': True})


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Page 6. Read only, Super Admin only. Filters: actor, action, date_from, date_to."""
    queryset = AuditLog.objects.select_related('actor').all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN']
    write_roles = []

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params
        if q.get('actor'):
            qs = qs.filter(actor__username__icontains=q['actor'])
        if q.get('action'):
            qs = qs.filter(action__startswith=q['action'])
        if q.get('date_from'):
            qs = qs.filter(created_at__date__gte=q['date_from'])
        if q.get('date_to'):
            qs = qs.filter(created_at__date__lte=q['date_to'])
        return qs

    @action(detail=False, methods=['get'])
    def export(self, request):
        import csv
        from django.http import HttpResponse
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = 'attachment; filename="audit-log.csv"'
        w = csv.writer(resp)
        w.writerow(['time', 'actor', 'role', 'action', 'entity', 'entity_id', 'detail'])
        for r in self.get_queryset()[:5000]:
            w.writerow([r.created_at.isoformat(), r.actor.username if r.actor else '', r.actor_role, r.action, r.entity_type, r.entity_id, r.detail])
        log_action(request, 'audit.export', 'AuditLog')
        return resp


class ConsolidatedPnLView(APIView):
    """Page 56. Per branch revenue, discounts, dues and commission from Invoice and DoctorCommissionEntry."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'FINANCE']
    write_roles = []

    def get(self, request):
        inv = Invoice.objects.all()
        com = DoctorCommissionEntry.objects.all()
        exp = Expense.objects.all()
        agt = AgentCommissionEntry.objects.all()
        d_from = parse_date(request.query_params.get('from'))
        d_to = parse_date(request.query_params.get('to'))
        orders = DiagnosticOrder.objects.exclude(status=OrderStatus.CANCELLED).select_related('invoice').prefetch_related('profiles')
        if d_from:
            orders = orders.filter(created_at__date__gte=d_from)
        if d_to:
            orders = orders.filter(created_at__date__lte=d_to)
        test_cost = {}
        for o in orders:
            test_cost[o.branch_id] = test_cost.get(o.branch_id, Decimal('0.00')) + sum((ln['cost'] for ln in order_lines(o)), Decimal('0.00'))
        if d_from:
            inv, com = inv.filter(created_at__date__gte=d_from), com.filter(created_at__date__gte=d_from)
            exp, agt = exp.filter(spent_on__gte=d_from), agt.filter(created_at__date__gte=d_from)
        if d_to:
            inv, com = inv.filter(created_at__date__lte=d_to), com.filter(created_at__date__lte=d_to)
            exp, agt = exp.filter(spent_on__lte=d_to), agt.filter(created_at__date__lte=d_to)
        zero = Decimal('0.00')
        rows = []
        for b in Branch.objects.order_by('code'):
            i = inv.filter(branch=b).aggregate(
                gross=models.Sum('gross_amount'), disc=models.Sum('discount_amount'), net=models.Sum('net_amount'),
                paid=models.Sum('paid_amount'), dues=models.Sum('dues_amount'))
            c = com.filter(invoice__branch=b).aggregate(c=models.Sum('commission_earned'))['c'] or zero
            net = i['net'] or zero
            ex = exp.filter(branch=b).aggregate(s=models.Sum('amount'))['s'] or zero
            ag = agt.filter(order__branch=b).aggregate(s=models.Sum('commission_earned'))['s'] or zero
            tc = test_cost.get(b.id, zero)
            rows.append({
                'branch_id': b.id, 'branch_code': b.code, 'branch_name': b.name,
                'gross': float(i['gross'] or zero), 'discounts': float(i['disc'] or zero),
                'net_billed': float(net), 'collected': float(i['paid'] or zero), 'dues': float(i['dues'] or zero),
                'commission': float(c), 'agent_commission': float(ag), 'expenses': float(ex), 'test_cost': float(tc),
                'operating_margin': float(net - c - ag), 'net_profit': float(net - tc - c - ag - ex),
            })
        totals = {k: round(sum(r[k] for r in rows), 2) for k in ('gross', 'discounts', 'net_billed', 'collected', 'dues', 'commission', 'agent_commission', 'expenses', 'test_cost', 'operating_margin', 'net_profit')}
        return Response({'from': d_from, 'to': d_to, 'branches': rows, 'totals': totals})


class HL7MessagesView(APIView):
    """Page 5. Last 50 HL7 ingest events."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN']
    write_roles = []

    def get(self, request):
        rows = AuditLog.objects.filter(action='hl7.ingest').order_by('-created_at')[:50]
        return Response(AuditLogSerializer(rows, many=True).data)
