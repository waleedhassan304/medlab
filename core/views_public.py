"""Page 60: public, unauthenticated report verification. Values are never shown, only authenticity.
shortcut: no verification log table and no CAPTCHA, protected by rate limits. Add both before wide public use."""
import io
import uuid

from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from django.http import HttpResponse

from apps.branches.models import Branch
from apps.clinical.models import DiagnosticOrder, OrderStatus
from apps.clinical.verification import CODE_RE, normalize, snapshot_hash
from apps.compliance.models import AdverseIncident

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    REPORTLAB = True
except ImportError:  # pragma: no cover
    REPORTLAB = False


class VerifyThrottle(AnonRateThrottle):
    scope = 'verify'
    rate = '30/minute'


class FraudThrottle(AnonRateThrottle):
    scope = 'fraud'
    rate = '5/hour'


NOT_FOUND = {'status': 'NOT_FOUND', 'message': 'No report matches this code.'}


def initials(name):
    return ' '.join(p[0].upper() + '.' for p in name.split() if p)


def lookup(code):
    code = normalize(code)
    if not CODE_RE.match(code):
        return None
    return DiagnosticOrder.objects.filter(security_code=code, status=OrderStatus.DELIVERED).select_related('patient', 'branch').first()


def describe(order):
    from apps.clinical.models import Result
    signer = Result.objects.filter(specimen__order=order, verified_by__isnull=False).select_related('verified_by').first()
    intact = bool(order.report_hash) and snapshot_hash(order) == order.report_hash
    p = order.patient
    return {
        'status': 'VERIFIED' if intact else 'INTEGRITY_FAILED',
        'message': 'Official record. The report matches the laboratory database.' if intact else 'This record does not match what the laboratory signed. Do not rely on it.',
        'facility': f'MedLab Diagnostics, {order.branch.name}', 'patient': f'{initials(p.full_name)} {p.age_years}Y / {p.get_gender_display()}',
        'collected_on': order.created_at.date(), 'verified_on': signer.verified_at if signer else None,
        'pathologist': (signer.verified_by.get_full_name() or signer.verified_by.username) + (f' ({signer.verified_by.council_registration_number})' if signer and signer.verified_by.council_registration_number else '') if signer else None,
        'tests': order.profiles.count(), 'hash': order.report_hash,
    }


class VerifyView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [VerifyThrottle]

    def get(self, request, code):
        order = lookup(code)
        if not order:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)
        return Response(describe(order))


class CertificateView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [VerifyThrottle]

    def get(self, request, code):
        order = lookup(code)
        if not order:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)
        if not REPORTLAB:
            return Response({'error': 'PDF library not installed.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        d = describe(order)
        st = getSampleStyleSheet()
        buf = io.BytesIO()
        SimpleDocTemplate(buf, pagesize=A4).build([
            Paragraph('MedLab Report Verification Certificate', st['Title']), Spacer(1, 12),
            Paragraph(f"Report code: {order.security_code}", st['Normal']), Paragraph(f"Result: {d['status']}", st['Normal']),
            Paragraph(f"Facility: {d['facility']}", st['Normal']), Paragraph(f"Patient: {d['patient']}", st['Normal']),
            Paragraph(f"Verified by: {d['pathologist'] or '-'}", st['Normal']), Paragraph(f"SHA-256: {d['hash']}", st['Normal']),
            Paragraph(f"Checked at: {timezone.now():%Y-%m-%d %H:%M} UTC. Event {uuid.uuid4().hex[:12].upper()}", st['Normal'])])
        resp = HttpResponse(buf.getvalue(), content_type='application/pdf')
        resp['Content-Disposition'] = f'inline; filename="{order.security_code}.pdf"'
        return resp


class FraudReportView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [FraudThrottle]

    def post(self, request):
        desc = str(request.data.get('description', '')).strip()[:1000]
        contact = str(request.data.get('contact', '')).strip()[:120]
        if len(desc) < 10 or not contact:
            return Response({'error': 'Describe what you saw (10+ characters) and leave a contact.'}, status=status.HTTP_400_BAD_REQUEST)
        order = lookup(request.data.get('code', ''))
        branch = order.branch if order else Branch.objects.order_by('id').first()
        AdverseIncident.objects.create(
            incident_number=f'INC-FRAUD-{uuid.uuid4().hex[:8].upper()}', branch=branch, severity='MODERATE', title='Document integrity: suspected altered report',
            description=f"Code {normalize(request.data.get('code', ''))[:20]}. Reporter contact {contact}. {desc}",
            immediate_action_taken='Logged from the public verification page. Compliance to review.')
        return Response({'status': 'SUCCESS', 'message': 'Thank you. The compliance team will review this.'}, status=status.HTTP_201_CREATED)
