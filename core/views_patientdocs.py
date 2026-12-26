"""Patient billing view and uploaded documents (idea.md 8.2.5). Files are served only through an authenticated view."""
from django.http import FileResponse
from rest_framework import permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RoleAccess, is_super
from apps.clinical.models import Patient, PatientDocument
from apps.compliance.audit import log_action
from apps.finance.models import Invoice
from core.views_patient import PatientView

MAX_BYTES = 3 * 1024 * 1024
MAGIC = {b'%PDF': 'pdf', b'\x89PNG': 'png', b'\xff\xd8\xff': 'jpg'}
STAFF = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST']


def sniff(f):
    head = f.read(8)
    f.seek(0)
    for sig, kind in MAGIC.items():
        if head.startswith(sig):
            return kind
    return None


class PatientInvoicesView(PatientView):
    """Billing page: own invoices with their payments."""

    def get(self, request):
        p = self.me(request)
        rows = []
        for i in Invoice.objects.filter(patient=p).exclude(order__status='CANCELLED').select_related('order').prefetch_related('payments').order_by('-created_at')[:100]:
            rows.append({'invoice_number': i.invoice_number, 'order_number': i.order.order_number, 'date': i.created_at.date(), 'gross': float(i.gross_amount),
                         'discount': float(i.discount_amount), 'net': float(i.net_amount), 'paid': float(i.paid_amount), 'dues': float(i.dues_amount),
                         'corporate_claim': bool(i.corporate_client_id),
                         'payments': [{'method': x.payment_method, 'amount': float(x.amount), 'at': x.created_at} for x in i.payments.all()]})
        return Response({'total_billed': round(sum(r['net'] for r in rows), 2), 'total_paid': round(sum(r['paid'] for r in rows), 2),
                         'total_dues': round(sum(r['dues'] for r in rows if not r['corporate_claim']), 2), 'invoices': rows})


class DocumentsView(APIView):
    """GET lists, POST uploads. Patients act on their own record, front desk on a patient given as ?patient=."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = STAFF + ['PATIENT']
    write_roles = STAFF + ['PATIENT']
    parser_classes = [MultiPartParser, FormParser]

    def target(self, request):
        user = request.user
        if user.role == 'PATIENT':
            p = Patient.objects.filter(user_account=user).first()
        else:
            p = Patient.objects.filter(pk=request.query_params.get('patient') or request.data.get('patient')).first()
            if p and not is_super(user) and p.registered_branch_id != user.assigned_branch_id:
                p = None
        if not p:
            raise ValidationError({'error': 'Patient not found.'})
        return p

    def get(self, request):
        p = self.target(request)
        return Response([{'id': d.id, 'kind': d.kind, 'name': d.original_name, 'uploaded_at': d.uploaded_at} for d in p.documents.order_by('-uploaded_at')])

    def post(self, request):
        p = self.target(request)
        f = request.FILES.get('file')
        kind = request.data.get('kind', 'ID_CARD')
        if not f or kind not in dict(PatientDocument.KINDS):
            raise ValidationError({'error': 'Choose a file and a document type.'})
        if f.size > MAX_BYTES:
            raise ValidationError({'file': 'The file must be 3 MB or smaller.'})
        ext = sniff(f)
        if not ext:
            raise ValidationError({'file': 'Only PDF, PNG and JPEG files are accepted.'})
        d = PatientDocument.objects.create(patient=p, kind=kind, file=f, original_name=f.name[:200], uploaded_by=request.user)
        log_action(request, 'patient.document_upload', d, {'kind': kind})
        return Response({'id': d.id, 'kind': d.kind, 'name': d.original_name}, status=status.HTTP_201_CREATED)


class DocumentFileView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = STAFF + ['PATIENT']
    write_roles = []

    def get(self, request, pk):
        d = PatientDocument.objects.select_related('patient').filter(pk=pk).first()
        user = request.user
        allowed = d and ((user.role == 'PATIENT' and d.patient.user_account_id == user.id) or
                         (user.role != 'PATIENT' and (is_super(user) or d.patient.registered_branch_id == user.assigned_branch_id)))
        if not allowed:
            return Response({'error': 'Document not found.'}, status=status.HTTP_404_NOT_FOUND)
        log_action(request, 'patient.document_view', d)
        return FileResponse(d.file.open('rb'), as_attachment=True, filename=d.original_name)
