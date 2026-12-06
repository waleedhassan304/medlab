"""Page 55: corporate and insurance billing. A claim is an Invoice linked to a CorporateClient.
No insurer gateway: claims move through statuses by hand and are exported as CSV."""
import csv
import datetime
import io
from decimal import Decimal, ROUND_HALF_UP

from django.db import models, transaction
from django.http import HttpResponse
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RoleAccess, is_super
from apps.clinical.models import DiagnosticOrder
from apps.compliance.audit import log_action
from apps.finance.commission import accrue_commission
from apps.finance.models import CorporateClient, Invoice, Payment

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    REPORTLAB = True
except ImportError:  # pragma: no cover
    REPORTLAB = False

MANAGE = ['SUPER_ADMIN', 'FINANCE']
READ = MANAGE + ['LAB_ADMIN']
ZERO = Decimal('0.00')
OPEN_STATUSES = ('DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED')


def money(v):
    return Decimal(v).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def scoped_invoices(request):
    qs = Invoice.objects.filter(corporate_client__isnull=False).select_related('patient', 'order', 'corporate_client')
    return qs if is_super(request.user) else qs.filter(branch_id=request.user.assigned_branch_id)


def period_bounds(period):
    try:
        y, m = (int(x) for x in period.split('-'))
        start = datetime.date(y, m, 1)
    except (ValueError, AttributeError):
        raise ValidationError({'period': 'Use YYYY-MM.'})
    end = (start.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return start, end


class ClientSerializer(serializers.ModelSerializer):
    outstanding = serializers.SerializerMethodField()

    class Meta:
        model = CorporateClient
        fields = ['id', 'name', 'client_type', 'contract_discount_pct', 'credit_limit', 'contact_email', 'is_active', 'outstanding']

    def get_outstanding(self, obj):
        return float(obj.invoices.exclude(claim_status='DRAFT').aggregate(s=models.Sum('dues_amount'))['s'] or ZERO)

    def validate_contract_discount_pct(self, v):
        if not 0 <= v <= 100:
            raise serializers.ValidationError('Between 0 and 100.')
        return v


class ClientViewSet(viewsets.ModelViewSet):
    queryset = CorporateClient.objects.all().order_by('name')
    serializer_class = ClientSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = READ
    write_roles = MANAGE

    def perform_create(self, serializer):
        obj = serializer.save()
        log_action(self.request, 'b2b.client_create', obj)

    def perform_update(self, serializer):
        obj = serializer.save()
        log_action(self.request, 'b2b.client_update', obj, {'fields': sorted(self.request.data.keys())})


class B2BView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = READ
    write_roles = MANAGE


def claim_row(i):
    return {'id': i.id, 'invoice_number': i.invoice_number, 'client': i.corporate_client.name, 'client_id': i.corporate_client_id,
            'employee_ref': i.employee_ref, 'patient': i.patient.full_name, 'order_number': i.order.order_number, 'date': i.created_at.date(),
            'net': float(i.net_amount), 'dues': float(i.dues_amount), 'status': i.claim_status, 'preauth_ref': i.preauth_ref}


class ClaimsView(B2BView):
    def get(self, request):
        qs = scoped_invoices(request).order_by('-created_at')
        q = request.query_params
        if q.get('client'):
            qs = qs.filter(corporate_client_id=q['client'])
        if q.get('status'):
            qs = qs.filter(claim_status=q['status'])
        if q.get('period'):
            start, end = period_bounds(q['period'])
            qs = qs.filter(created_at__date__gte=start, created_at__date__lt=end)
        return Response([claim_row(i) for i in qs[:300]])

    @transaction.atomic
    def post(self, request):
        d = request.data
        client = CorporateClient.objects.filter(pk=d.get('client'), is_active=True).first()
        if not client:
            raise ValidationError({'client': 'Choose an active client.'})
        emp = str(d.get('employee_ref', '')).strip()[:60]
        if not emp:
            raise ValidationError({'employee_ref': 'Employee or member ID is required.'})
        inv = Invoice.objects.select_for_update().filter(order__order_number=str(d.get('order_number', '')).strip())
        inv = inv if is_super(request.user) else inv.filter(branch_id=request.user.assigned_branch_id)
        inv = inv.first()
        if not inv:
            return Response({'error': 'Order not found in your branch.'}, status=status.HTTP_404_NOT_FOUND)
        if inv.corporate_client_id:
            return Response({'error': 'This invoice is already a corporate claim.'}, status=status.HTTP_409_CONFLICT)
        if Invoice.objects.filter(corporate_client=client, employee_ref=emp, patient=inv.patient, created_at__date=inv.created_at.date()).exists():
            return Response({'error': 'A claim for this employee, patient and date already exists.'}, status=status.HTTP_409_CONFLICT)
        if client.credit_limit > 0:
            owed = client.invoices.exclude(claim_status='PAID').aggregate(s=models.Sum('dues_amount'))['s'] or ZERO
            if owed + inv.dues_amount > client.credit_limit:
                return Response({'error': f'Credit limit PKR {client.credit_limit} would be exceeded.'}, status=status.HTTP_409_CONFLICT)
        inv.corporate_client, inv.employee_ref, inv.preauth_ref = client, emp, str(d.get('preauth_ref', '')).strip()[:60]
        inv.claim_status = 'SUBMITTED' if inv.preauth_ref else 'DRAFT'
        inv.save(update_fields=['corporate_client', 'employee_ref', 'preauth_ref', 'claim_status'])
        log_action(request, 'b2b.claim_create', inv, {'client': client.name})
        return Response(claim_row(inv), status=status.HTTP_201_CREATED)


class ClaimActionView(B2BView):
    """submit, approve, reject, resubmit."""
    FLOW = {'submit': ('DRAFT', 'SUBMITTED'), 'approve': ('SUBMITTED', 'APPROVED'), 'reject': ('SUBMITTED', 'REJECTED'), 'resubmit': ('REJECTED', 'SUBMITTED')}

    @transaction.atomic
    def post(self, request, pk, act):
        if act not in self.FLOW:
            return Response({'error': 'Unknown action.'}, status=status.HTTP_404_NOT_FOUND)
        inv = scoped_invoices(request).select_for_update(of=('self',)).filter(pk=pk).first()
        if not inv:
            return Response({'error': 'Claim not found.'}, status=status.HTTP_404_NOT_FOUND)
        frm, to = self.FLOW[act]
        if inv.claim_status != frm:
            return Response({'error': f'A {inv.claim_status} claim cannot be {act}ed.'}, status=status.HTTP_409_CONFLICT)
        if act in ('submit', 'resubmit'):
            if request.data.get('preauth_ref'):
                inv.preauth_ref = str(request.data['preauth_ref']).strip()[:60]
            if act == 'submit' and not inv.preauth_ref:
                raise ValidationError({'preauth_ref': 'Pre-authorization number is required to submit.'})
        if act == 'reject' and len(str(request.data.get('reason', '')).strip()) < 3:
            raise ValidationError({'reason': 'Give a rejection reason.'})
        if act == 'approve' and inv.corporate_client.contract_discount_pct and 'Contract discount' not in (inv.discount_reason or ''):
            cut = money(inv.net_amount * inv.corporate_client.contract_discount_pct / 100)
            inv.discount_amount += cut
            inv.net_amount -= cut
            inv.dues_amount = max(inv.dues_amount - cut, ZERO)
            inv.discount_reason = f'Contract discount {inv.corporate_client.contract_discount_pct}%'
            inv.is_fully_paid = inv.dues_amount <= 0
        inv.claim_status = to
        inv.save()
        log_action(request, f'b2b.claim_{act}', inv, {'reason': str(request.data.get('reason', ''))[:200]})
        return Response(claim_row(inv))


class OverviewView(B2BView):
    def get(self, request):
        qs = scoped_invoices(request)
        rows = qs.values('corporate_client_id', 'corporate_client__name').annotate(
            claims=models.Count('id'), outstanding=models.Sum('dues_amount', filter=~models.Q(claim_status='PAID')))
        by_status = {r['claim_status']: r['n'] for r in qs.values('claim_status').annotate(n=models.Count('id'))}
        return Response({'active_clients': CorporateClient.objects.filter(is_active=True).count(),
                         'outstanding_total': float(qs.exclude(claim_status__in=['PAID', 'DRAFT']).aggregate(s=models.Sum('dues_amount'))['s'] or ZERO),
                         'by_status': by_status,
                         'clients': [{'id': r['corporate_client_id'], 'name': r['corporate_client__name'], 'claims': r['claims'], 'outstanding': float(r['outstanding'] or ZERO)} for r in rows]})


def invoice_summary(request, client_id, period):
    client = CorporateClient.objects.filter(pk=client_id).first()
    if not client:
        raise ValidationError({'client': 'Unknown client.'})
    start, end = period_bounds(period)
    claims = list(scoped_invoices(request).filter(corporate_client=client, claim_status__in=['APPROVED', 'PAID'], created_at__date__gte=start, created_at__date__lt=end).order_by('created_at'))
    gross = sum((i.net_amount + i.discount_amount for i in claims), ZERO)
    discount = sum((i.discount_amount for i in claims), ZERO)
    return client, claims, gross, discount, gross - discount


class InvoiceGenerateView(B2BView):
    def post(self, request):
        client, claims, gross, discount, net = invoice_summary(request, request.data.get('client'), request.data.get('period', ''))
        log_action(request, 'b2b.invoice_generate', client, {'period': request.data.get('period'), 'claims': len(claims)})
        return Response({'client': client.name, 'period': request.data.get('period'), 'employees': len({c.employee_ref for c in claims}), 'claims': len(claims),
                         'gross': float(gross), 'contract_discount': float(discount), 'net': float(net), 'discount_pct': float(client.contract_discount_pct),
                         'lines': [claim_row(c) for c in claims]})

    def get(self, request):
        if not REPORTLAB:
            return Response({'error': 'PDF library not installed.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        client, claims, gross, discount, net = invoice_summary(request, request.query_params.get('client'), request.query_params.get('period', ''))
        st = getSampleStyleSheet()
        data = [['Employee', 'Patient', 'Date', 'Order', 'Amount (PKR)']] + [[c.employee_ref, c.patient.full_name, str(c.created_at.date()), c.order.order_number, f'{c.net_amount + c.discount_amount:,.2f}'] for c in claims]
        data += [['', '', '', 'Gross', f'{gross:,.2f}'], ['', '', '', f'Contract discount {client.contract_discount_pct}%', f'-{discount:,.2f}'], ['', '', '', 'Net payable', f'{net:,.2f}']]
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cbd5e1')), ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9'))]))
        buf = io.BytesIO()
        SimpleDocTemplate(buf, pagesize=A4).build([Paragraph(f'MedLab Corporate Invoice: {client.name}', st['Title']), Paragraph(f"Period {request.query_params.get('period')}", st['Normal']), Spacer(1, 10), table])
        log_action(request, 'b2b.invoice_pdf', client)
        resp = HttpResponse(buf.getvalue(), content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="invoice-{client.id}-{request.query_params.get("period")}.pdf"'
        return resp


class ClaimExportView(B2BView):
    """Generic CSV claim batch. shortcut: X12 837 or insurer specific formats are not produced."""

    def get(self, request):
        qs = scoped_invoices(request).filter(claim_status__in=['SUBMITTED', 'APPROVED']).order_by('created_at')
        if request.query_params.get('client'):
            qs = qs.filter(corporate_client_id=request.query_params['client'])
        if request.query_params.get('period'):
            start, end = period_bounds(request.query_params['period'])
            qs = qs.filter(created_at__date__gte=start, created_at__date__lt=end)
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = 'attachment; filename="claims.csv"'
        w = csv.writer(resp)
        w.writerow(['client', 'employee_ref', 'patient', 'order', 'service_date', 'amount', 'preauth_ref', 'status'])
        for i in qs:
            w.writerow([i.corporate_client.name, i.employee_ref, i.patient.full_name, i.order.order_number, i.created_at.date(), i.net_amount, i.preauth_ref, i.claim_status])
        log_action(request, 'b2b.claim_export', 'Invoice', {'rows': qs.count()})
        return resp


class PaymentView(B2BView):
    """Record a payment received from a client. Applied to approved claims, oldest first."""

    @transaction.atomic
    def post(self, request):
        client = CorporateClient.objects.filter(pk=request.data.get('client')).first()
        if not client:
            raise ValidationError({'client': 'Unknown client.'})
        try:
            amount = money(Decimal(str(request.data.get('amount'))))
        except Exception:
            raise ValidationError({'amount': 'A number is required.'})
        ref = str(request.data.get('reference', '')).strip()[:100]
        if amount <= 0 or not ref:
            raise ValidationError({'error': 'A positive amount and a bank or cheque reference are required.'})
        claims = list(scoped_invoices(request).select_for_update(of=('self',)).filter(corporate_client=client, claim_status='APPROVED', dues_amount__gt=0).order_by('created_at'))
        owed = sum((c.dues_amount for c in claims), ZERO)
        if amount > owed:
            return Response({'error': f'Payment PKR {amount} is more than the approved outstanding PKR {owed}.'}, status=status.HTTP_400_BAD_REQUEST)
        left, applied = amount, []
        for c in claims:
            if left <= 0:
                break
            take = min(left, c.dues_amount)
            Payment.objects.create(invoice=c, amount=take, payment_method='BANK_TRANSFER', transaction_reference=ref)
            c.paid_amount += take
            c.dues_amount -= take
            if c.dues_amount <= 0:
                c.claim_status, c.is_fully_paid = 'PAID', True
            c.save(update_fields=['paid_amount', 'dues_amount', 'claim_status', 'is_fully_paid'])
            if c.is_fully_paid:
                accrue_commission(DiagnosticOrder.objects.get(pk=c.order_id))
            applied.append({'invoice': c.invoice_number, 'amount': float(take)})
            left -= take
        log_action(request, 'b2b.payment', client, {'amount': str(amount), 'reference': ref})
        return Response({'status': 'SUCCESS', 'applied': applied, 'remaining_outstanding': float(owed - amount)})


class RemittanceImportView(B2BView):
    """Bank remittance advice as CSV (invoice_number, amount, reference). Each row pays one approved claim of the client.
    Rows that cannot be applied are reported and skipped, the rest are saved. No bank or insurer gateway is called."""
    parser_classes = [MultiPartParser, FormParser]
    MAX_BYTES, MAX_ROWS = 1024 * 1024, 500

    def post(self, request):
        client = CorporateClient.objects.filter(pk=request.data.get('client')).first()
        f = request.FILES.get('file')
        if not client or not f:
            raise ValidationError({'error': 'Choose a client and a CSV file.'})
        if f.size > self.MAX_BYTES:
            raise ValidationError({'file': 'The file must be 1 MB or smaller.'})
        try:
            rows = list(csv.DictReader(io.StringIO(f.read().decode('utf-8-sig'))))
        except Exception:
            raise ValidationError({'file': 'The file is not readable UTF-8 CSV.'})
        if len(rows) > self.MAX_ROWS or not rows or not {'invoice_number', 'amount', 'reference'} <= set(rows[0].keys()):
            raise ValidationError({'file': 'Use up to 500 rows with the columns invoice_number, amount, reference.'})
        applied, failed = [], []
        for n, row in enumerate(rows, start=2):
            try:
                amount = money(Decimal(str(row['amount']).strip()))
                ref = str(row['reference']).strip()[:100]
                if amount <= 0 or not ref:
                    raise ValueError('amount and reference are required')
                with transaction.atomic():
                    c = scoped_invoices(request).select_for_update(of=('self',)).filter(
                        corporate_client=client, invoice_number=str(row['invoice_number']).strip(), claim_status='APPROVED').first()
                    if not c:
                        raise ValueError('no approved claim with this invoice number for the client')
                    if amount > c.dues_amount:
                        raise ValueError(f'amount is above the PKR {c.dues_amount} outstanding')
                    Payment.objects.create(invoice=c, amount=amount, payment_method='BANK_TRANSFER', transaction_reference=ref)
                    c.paid_amount += amount
                    c.dues_amount -= amount
                    if c.dues_amount <= 0:
                        c.claim_status, c.is_fully_paid = 'PAID', True
                    c.save(update_fields=['paid_amount', 'dues_amount', 'claim_status', 'is_fully_paid'])
                    if c.is_fully_paid:
                        accrue_commission(DiagnosticOrder.objects.get(pk=c.order_id))
                applied.append({'row': n, 'invoice': row['invoice_number'].strip(), 'amount': float(amount)})
            except Exception as e:
                failed.append({'row': n, 'invoice': str(row.get('invoice_number', '')).strip(), 'error': str(e)[:150]})
        log_action(request, 'b2b.remittance_import', client, {'applied': len(applied), 'failed': len(failed)})
        return Response({'applied': applied, 'failed': failed}, status=status.HTTP_200_OK if applied or not failed else status.HTTP_400_BAD_REQUEST)
