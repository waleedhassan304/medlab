"""Doctor pages 38 to 43 and pathologist pages 49 to 52, plus the shared profile and signature upload."""
import datetime
import io
import zipfile
from decimal import Decimal

from django.db import models
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import permissions, serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.shifts.assignment import name_of
from apps.accounts.permissions import RoleAccess, BENCH, is_super
from apps.clinical.models import DiagnosticOrder, OrderStatus, Result
from apps.compliance.audit import log_action
from apps.compliance.models import CriticalNotification
from apps.finance.models import DoctorCommissionEntry

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    REPORTLAB = True
except ImportError:  # pragma: no cover
    REPORTLAB = False

DOCTOR = ['REFERRING_DOCTOR']
PATH_ROLES = ['SUPER_ADMIN', 'LAB_ADMIN', 'PATHOLOGIST']
ZERO = Decimal('0.00')


class DoctorView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = DOCTOR
    write_roles = DOCTOR

    def orders(self, request):
        return DiagnosticOrder.objects.filter(referring_doctor=request.user)


def month_start(d):
    return d.replace(day=1)


class DoctorDashboardView(DoctorView):
    """Page 38."""

    def get(self, request):
        today = timezone.localdate()
        orders = self.orders(request)
        month = orders.filter(created_at__date__gte=month_start(today))
        crit = Result.objects.filter(specimen__order__referring_doctor=request.user).filter(
            models.Q(is_critical_high=True) | models.Q(is_critical_low=True)).filter(created_at__date__gte=today - datetime.timedelta(days=30))
        com = DoctorCommissionEntry.objects.filter(doctor=request.user, order__status=OrderStatus.DELIVERED, created_at__date__gte=month_start(today))
        earned = com.aggregate(s=models.Sum('commission_earned'))['s'] or ZERO
        pending = com.filter(is_settled=False).aggregate(s=models.Sum('commission_earned'))['s'] or ZERO
        return Response({
            'patients_referred_this_month': month.values('patient').distinct().count(),
            'orders_this_month': month.count(),
            'reports_ready': orders.filter(status=OrderStatus.DELIVERED).count(),
            'reports_in_progress': orders.exclude(status__in=[OrderStatus.DELIVERED, OrderStatus.CANCELLED]).count(),
            'critical_results_30d': crit.count(),
            'critical_not_yet_notified': crit.filter(critical_notifications__isnull=True).count(),
            'commission_earned_mtd': float(earned), 'commission_pending_mtd': float(pending),
        })


class DoctorRosterView(DoctorView):
    """Page 40: referred patients with their latest order and result flags."""

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        qs = self.orders(request).select_related('patient').prefetch_related('profiles', 'specimens__results').order_by('-created_at')
        if q:
            qs = qs.filter(models.Q(patient__full_name__icontains=q) | models.Q(patient__mr_number__icontains=q) | models.Q(order_number__icontains=q))
        rows = []
        for o in qs[:200]:
            results = [r for s in o.specimens.all() if s.status != 'REJECTED' for r in s.results.all()]
            rows.append({'order_id': o.id, 'order_number': o.order_number, 'patient_id': o.patient_id, 'patient': o.patient.full_name,
                         'mr_number': o.patient.mr_number, 'ordered_at': o.created_at, 'status': o.status, 'priority': o.priority,
                         'tests': [p.name for p in o.profiles.all()], 'report_ready': o.status == OrderStatus.DELIVERED,
                         'abnormal': sum(1 for r in results if r.is_abnormal) if o.status == OrderStatus.DELIVERED else 0,
                         'critical': sum(1 for r in results if r.is_critical_high or r.is_critical_low) if o.status == OrderStatus.DELIVERED else 0})
        return Response(rows)


class DoctorAnalyticsView(DoctorView):
    """Page 42: referral volume by month, top tests and abnormal rate. No cross-doctor data."""

    def get(self, request):
        orders = self.orders(request)
        since = month_start(timezone.localdate()) - datetime.timedelta(days=150)
        monthly = orders.filter(created_at__date__gte=since).annotate(m=TruncMonth('created_at')).values('m').annotate(n=models.Count('id')).order_by('m')
        top = orders.values('profiles__name').exclude(profiles__name__isnull=True).annotate(n=models.Count('id')).order_by('-n')[:5]
        res = Result.objects.filter(specimen__order__referring_doctor=request.user, specimen__order__status=OrderStatus.DELIVERED).exclude(specimen__status='REJECTED').exclude(measured_value='')
        total = res.count()
        abn = res.filter(is_abnormal=True).count()
        return Response({
            'referrals_by_month': [{'month': r['m'].strftime('%Y-%m'), 'orders': r['n']} for r in monthly],
            'top_tests': [{'test': r['profiles__name'], 'orders': r['n']} for r in top],
            'results_total': total, 'abnormal_rate_pct': round(abn / total * 100, 1) if total else 0,
        })


def report_pdf_bytes(order):
    from django.conf import settings
    from apps.clinical.pdf_generator import DiagnosticReportPDFGenerator
    rel = DiagnosticReportPDFGenerator.generate(order)
    with open(f'{settings.MEDIA_ROOT}/{rel}', 'rb') as fh:
        return fh.read()


class DoctorReportsZipView(DoctorView):
    """Page 40: batch download of released reports (max 25)."""

    def get(self, request):
        try:
            ids = [int(x) for x in request.query_params.get('ids', '').split(',') if x]
        except ValueError:
            raise ValidationError({'ids': 'Comma separated order ids.'})
        if not ids or len(ids) > 25:
            raise ValidationError({'ids': 'Select between 1 and 25 reports.'})
        orders = list(self.orders(request).filter(pk__in=ids, status=OrderStatus.DELIVERED))
        if len(orders) != len(set(ids)):
            return Response({'error': 'Some reports are not released or not yours.'}, status=status.HTTP_404_NOT_FOUND)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for o in orders:
                z.writestr(f'{o.order_number}.pdf', report_pdf_bytes(o))
        log_action(request, 'report.zip_download', 'DiagnosticOrder', {'count': len(orders)})
        resp = HttpResponse(buf.getvalue(), content_type='application/zip')
        resp['Content-Disposition'] = 'attachment; filename="reports.zip"'
        return resp


class CommissionStatementView(DoctorView):
    """Page 41: PDF statement for one month (YYYY-MM)."""

    def get(self, request):
        if not REPORTLAB:
            return Response({'error': 'PDF library not installed.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        month = request.query_params.get('month') or timezone.localdate().strftime('%Y-%m')
        try:
            start = datetime.datetime.strptime(month, '%Y-%m').date()
        except ValueError:
            raise ValidationError({'month': 'Use YYYY-MM.'})
        end = (start.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        entries = DoctorCommissionEntry.objects.filter(doctor=request.user, order__status=OrderStatus.DELIVERED, created_at__date__gte=start, created_at__date__lt=end).select_related('order').order_by('created_at')
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4)
        st = getSampleStyleSheet()
        name = request.user.get_full_name() or request.user.username
        data = [['Order', 'Date', 'Billed (PKR)', 'Commission (PKR)', 'Status']]
        total = ZERO
        for e in entries:
            total += e.commission_earned
            data.append([e.order.order_number, e.created_at.strftime('%Y-%m-%d'), f'{e.billed_amount:,.2f}', f'{e.commission_earned:,.2f}', 'Settled' if e.is_settled else 'Pending'])
        data.append(['Total', '', '', f'{total:,.2f}', ''])
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')), ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cbd5e1'))]))
        doc.build([Paragraph('<b>MedLab Referral Commission Statement</b>', st['Title']),
                   Paragraph(f'{name} | PMDC {request.user.council_registration_number or "-"} | {month}', st['Normal']), Spacer(1, 12), table])
        log_action(request, 'commission.statement', 'DoctorCommissionEntry', {'month': month})
        resp = HttpResponse(buf.getvalue(), content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="commission-{month}.pdf"'
        return resp


class PathologistQueueView(APIView):
    """Page 49: orders waiting for a signature, grouped by what blocks or flags them."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = PATH_ROLES
    write_roles = PATH_ROLES

    def get(self, request):
        qs = DiagnosticOrder.objects.filter(status=OrderStatus.VERIFIED).select_related('patient').prefetch_related('profiles', 'specimens__results')
        if not is_super(request.user):
            qs = qs.filter(branch_id=request.user.assigned_branch_id)
        pr = {'STAT': 0, 'URGENT': 1, 'ROUTINE': 2}
        rows = []
        for o in qs:
            results = [r for s in o.specimens.all() if s.status != 'REJECTED' for r in s.results.all()]
            crit = [r for r in results if r.is_critical_high or r.is_critical_low]
            unnotified = [r for r in crit if not r.critical_notifications.exists()]
            cat = 'CRITICAL_HOLD' if unnotified else ('DELTA' if any(r.delta_flag for r in results) else 'ROUTINE')
            rows.append({'order_id': o.id, 'order_number': o.order_number, 'priority': o.priority, 'category': cat, 'patient': o.patient.full_name,
                         'mr_number': o.patient.mr_number, 'age': o.patient.age_years, 'sex': o.patient.gender, 'tests': [p.name for p in o.profiles.all()],
                         'narrative': bool(o.narrative_report), 'narrative_text': o.narrative_report, 'assigned_pathologist': name_of(o.assigned_pathologist), 'mine': o.assigned_pathologist_id == request.user.id,
                         'critical_results': [{'id': r.id, 'analyte': r.analyte.name, 'value': r.measured_value, 'unit': r.unit, 'notified': r.critical_notifications.exists()} for r in crit],
                         'results': [{'id': r.id, 'analyte_id': r.analyte_id, 'analyte': r.analyte.name, 'value': r.measured_value, 'unit': r.unit, 'range': r.reference_range_display,
                                      'abnormal': r.is_abnormal, 'critical': r.is_critical_high or r.is_critical_low, 'delta': r.delta_flag, 'previous': r.delta_previous_value} for r in results],
                         'patient_id': o.patient_id})
        order = {'CRITICAL_HOLD': 0, 'DELTA': 1, 'ROUTINE': 2}
        rows.sort(key=lambda r: (order[r['category']], pr.get(r['priority'], 3)))
        counts = {c: sum(1 for r in rows if r['category'] == c) for c in order}
        return Response({'counts': counts, 'rows': rows})


class CriticalNotificationListView(APIView):
    """Page 52: legal log of critical notifications."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = PATH_ROLES + BENCH
    write_roles = []

    def get(self, request):
        qs = CriticalNotification.objects.select_related('result__analyte', 'result__specimen__order__patient', 'notified_by').order_by('-created_at')
        if not is_super(request.user):
            qs = qs.filter(result__specimen__order__branch_id=request.user.assigned_branch_id)
        return Response([{'id': n.id, 'created_at': n.created_at, 'patient': n.result.specimen.order.patient.full_name, 'order_number': n.result.specimen.order.order_number,
                          'analyte': n.result.analyte.name, 'value': n.result.measured_value, 'recipient': n.recipient_name, 'method': n.method,
                          'read_back_confirmed': n.read_back_confirmed, 'notified_by': n.notified_by.username if n.notified_by else ''} for n in qs[:100]])


class SignatureSerializer(serializers.Serializer):
    digital_signature = serializers.ImageField()

    def validate_digital_signature(self, f):
        if f.size > 1024 * 1024:
            raise serializers.ValidationError('Image must be 1 MB or smaller.')
        return f


class ProfileView(APIView):
    """Page 43 and page 58: own profile fields and signature image. Role and branch cannot be changed here."""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    EDITABLE = ('first_name', 'last_name', 'email', 'phone_number', 'bank_account_title', 'bank_iban')

    @staticmethod
    def _data(u):
        return {'username': u.username, 'role': u.role, 'first_name': u.first_name, 'last_name': u.last_name, 'email': u.email,
                'phone_number': u.phone_number or '', 'council_registration_number': u.council_registration_number or '',
                'bank_account_title': u.bank_account_title, 'bank_iban': u.bank_iban,
                'branch': u.assigned_branch.code if u.assigned_branch else None, 'has_signature': bool(u.digital_signature),
                'mfa_enabled': bool(u.mfa_secret)}

    def get(self, request):
        return Response(self._data(request.user))

    def patch(self, request):
        u = request.user
        for k in self.EDITABLE:
            if k in request.data:
                setattr(u, k, str(request.data[k]).strip().replace(' ', '')[:34] if k == 'bank_iban' else str(request.data[k]).strip()[:150])
        u.save(update_fields=[k for k in self.EDITABLE if k in request.data] or None)
        log_action(request, 'profile.update', u, {'fields': sorted(k for k in request.data if k in self.EDITABLE)})
        return Response(self._data(u))

    def post(self, request):
        ser = SignatureSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        request.user.digital_signature = ser.validated_data['digital_signature']
        request.user.save(update_fields=['digital_signature'])
        log_action(request, 'profile.signature_upload', request.user)
        return Response(self._data(request.user), status=status.HTTP_201_CREATED)
