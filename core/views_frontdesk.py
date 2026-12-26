"""Front desk pages 28, 33, 34, 35, 36. No payment gateway and no SMS or WhatsApp: payments are
recorded by the cashier, deliveries are physical pickups logged in the audit log."""
import datetime
from decimal import Decimal

from django.db import models, transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.shifts.assignment import name_of
from apps.accounts.permissions import RoleAccess
from apps.clinical.models import DiagnosticOrder, OrderStatus, Specimen, SpecimenStatus
from apps.compliance.audit import log_action
from apps.compliance.models import AuditLog
from apps.finance.commission import accrue_commission
from apps.finance.models import Invoice, Payment, PaymentMethod
from core.views_labadmin import resolve_branch

DESK_ROLES = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST']
ZERO = Decimal('0.00')
NON_CASH_NEEDS_REFERENCE = ('CARD', 'JAZZCASH', 'EASYPAISA', 'BANK_TRANSFER')


class DeskView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = DESK_ROLES
    write_roles = DESK_ROLES


def tokens_for(branch, day):
    """Token per order for the day, in order of creation: P-001, P-002 ... (no table, derived)."""
    ids = DiagnosticOrder.objects.filter(branch=branch, created_at__date=day).order_by('created_at', 'id').values_list('id', flat=True)
    return {oid: f'P-{i:03d}' for i, oid in enumerate(ids, start=1)}


class DeskDashboardView(DeskView):
    """Page 28."""

    def get(self, request):
        b = resolve_branch(request)
        today = timezone.localdate()
        pays = Payment.objects.filter(invoice__branch=b, created_at__date=today)
        by_method = {r['payment_method']: float(r['s']) for r in pays.values('payment_method').annotate(s=models.Sum('amount'))}
        ready = DiagnosticOrder.objects.filter(branch=b, status=OrderStatus.DELIVERED)
        picked = set(AuditLog.objects.filter(action='report.pickup').values_list('entity_id', flat=True))
        return Response({
            'branch': b.code,
            'orders_today': DiagnosticOrder.objects.filter(branch=b, created_at__date=today).count(),
            'patients_registered_today': b.patients.filter(created_at__date=today).count(),
            'collected_today': sum(by_method.values()), 'by_method': by_method,
            'open_dues': float(Invoice.objects.filter(branch=b, corporate_client__isnull=True).aggregate(s=models.Sum('dues_amount'))['s'] or ZERO),
            'waiting_for_draw': Specimen.objects.filter(order__branch=b, status=SpecimenStatus.PENDING_DRAW).count(),
            'reports_ready_for_pickup': sum(1 for o in ready.values_list('id', flat=True) if str(o) not in picked),
        })


class CollectionQueueView(DeskView):
    """Page 34: tubes waiting for a blood draw, with derived tokens and wait times."""

    def get(self, request):
        b = resolve_branch(request)
        now = timezone.now()
        today = timezone.localdate()
        tokens = tokens_for(b, today)
        rows = []
        qs = Specimen.objects.filter(order__branch=b, status=SpecimenStatus.PENDING_DRAW, order__home_collection__isnull=True).select_related('order__patient').prefetch_related('order__profiles')
        for s in qs:
            o = s.order
            rows.append({'specimen_id': s.id, 'barcode': s.barcode, 'token': tokens.get(o.id, '-'), 'priority': o.priority,
                         'patient': o.patient.full_name, 'age': o.patient.age_years, 'sex': o.patient.gender,
                         'order_number': o.order_number, 'tests': [p.name for p in o.profiles.all()], 'tube_type': s.tube_type,
                         'assigned_phlebotomist': name_of(o.assigned_phlebotomist), 'mine': o.assigned_phlebotomist_id == request.user.id,
                         'wait_minutes': int((now - o.created_at).total_seconds() // 60)})
        pr = {'STAT': 0, 'URGENT': 1, 'ROUTINE': 2}
        rows.sort(key=lambda r: (pr.get(r['priority'], 3), -r['wait_minutes']))
        done = Specimen.objects.filter(order__branch=b, collected_at__date=today).select_related('order')
        waits = [(s.collected_at - s.order.created_at).total_seconds() / 60 for s in done if s.collected_at]
        return Response({'waiting': rows, 'collected_today': done.count(),
                         'average_wait_minutes': round(sum(waits) / len(waits), 1) if waits else None})


class ReceiptView(DeskView):
    """Page 33: data for the thermal receipt and the collection token."""

    def get(self, request, invoice_id):
        b = resolve_branch(request)
        inv = Invoice.objects.filter(pk=invoice_id, branch=b).select_related('order', 'patient', 'cashier').first()
        if not inv:
            return Response({'error': 'Invoice not found in your branch.'}, status=status.HTTP_404_NOT_FOUND)
        day = timezone.localtime(inv.order.created_at).date()
        return Response({
            'invoice_number': inv.invoice_number, 'order_number': inv.order.order_number,
            'token': tokens_for(b, day).get(inv.order_id, '-'), 'created_at': inv.created_at,
            'branch': {'code': b.code, 'name': b.name, 'phone': b.phone, 'address': b.address},
            'patient': {'name': inv.patient.full_name, 'mr_number': inv.patient.mr_number},
            'items': inv.order.order_items_json or [], 'gross': float(inv.gross_amount), 'discount': float(inv.discount_amount),
            'net': float(inv.net_amount), 'paid': float(inv.paid_amount), 'dues': float(inv.dues_amount),
            'payments': [{'method': p.payment_method, 'amount': float(p.amount), 'at': p.created_at} for p in inv.payments.all()],
            'cashier': inv.cashier.username if inv.cashier else None,
        })


class ReportsReadyView(DeskView):
    """Page 35: released reports waiting for physical pickup. shortcut: pickup state comes from audit log rows,
    add a delivered_at field on the order if pickup reporting is needed."""

    def get(self, request):
        b = resolve_branch(request)
        q = request.query_params.get('q', '').strip()
        qs = DiagnosticOrder.objects.filter(branch=b, status=OrderStatus.DELIVERED).select_related('patient', 'invoice', 'referring_doctor').prefetch_related('profiles').order_by('-created_at')
        if q:
            qs = qs.filter(models.Q(patient__full_name__icontains=q) | models.Q(patient__mr_number__icontains=q) | models.Q(order_number__icontains=q))
        picked = set(AuditLog.objects.filter(action='report.pickup').values_list('entity_id', flat=True))
        rows = []
        for o in qs[:100]:
            dues = o.invoice.dues_amount if hasattr(o, 'invoice') and not o.invoice.corporate_client_id else ZERO
            rows.append({'order_id': o.id, 'order_number': o.order_number, 'patient': o.patient.full_name, 'mr_number': o.patient.mr_number,
                         'doctor': o.referring_doctor.get_full_name() if o.referring_doctor else o.doctor_name_free_text,
                         'tests': [p.name for p in o.profiles.all()], 'ordered_at': o.created_at, 'dues': float(dues),
                         'held_for_payment': dues > 0, 'picked_up': str(o.id) in picked})
        return Response(rows)


class ReportPickupView(DeskView):
    """Page 35: log the physical handover. Blocked while dues are outstanding."""

    def post(self, request, order_id):
        b = resolve_branch(request)
        o = DiagnosticOrder.objects.filter(pk=order_id, branch=b).select_related('invoice', 'patient').first()
        if not o:
            return Response({'error': 'Order not found in your branch.'}, status=status.HTTP_404_NOT_FOUND)
        if o.status != OrderStatus.DELIVERED:
            return Response({'error': 'Report is not released yet.'}, status=status.HTTP_409_CONFLICT)
        if hasattr(o, 'invoice') and not o.invoice.corporate_client_id and o.invoice.dues_amount > 0:
            return Response({'error': f'Report held for payment. Outstanding PKR {o.invoice.dues_amount}.', 'code': 'HELD_FOR_PAYMENT'}, status=status.HTTP_409_CONFLICT)
        d = request.data
        recipient_type = d.get('recipient_type')
        if recipient_type not in ('SELF', 'FAMILY'):
            raise ValidationError({'recipient_type': 'SELF or FAMILY.'})
        if d.get('id_method') not in ('CNIC', 'DOB'):
            raise ValidationError({'id_method': 'CNIC or DOB.'})
        name = str(d.get('recipient_name', '')).strip()
        if recipient_type == 'FAMILY' and not name:
            raise ValidationError({'recipient_name': 'Required for family pickup.'})
        if AuditLog.objects.filter(action='report.pickup', entity_id=str(o.id)).exists() and not d.get('reprint'):
            return Response({'error': 'Already handed over. Send reprint=true to log a reprint.'}, status=status.HTTP_409_CONFLICT)
        log_action(request, 'report.pickup', o, {'recipient_type': recipient_type, 'recipient_name': name[:100], 'id_method': d['id_method'], 'reprint': bool(d.get('reprint'))})
        return Response({'status': 'SUCCESS', 'order_number': o.order_number})


class CollectDuesView(DeskView):
    """Page 36: take one or more payments from a patient and allocate them to open invoices, oldest first."""

    @transaction.atomic
    def post(self, request):
        b = resolve_branch(request)
        payments = request.data.get('payments') or []
        if not isinstance(payments, list) or not payments:
            raise ValidationError({'payments': 'At least one payment line is required.'})
        lines = []
        for p in payments:
            try:
                amt = Decimal(str(p.get('amount')))
            except Exception:
                raise ValidationError({'payments': 'Amounts must be numbers.'})
            method = p.get('method', PaymentMethod.CASH)
            if amt <= 0 or method not in PaymentMethod.values:
                raise ValidationError({'payments': 'Positive amount and a valid method are required.'})
            ref = str(p.get('reference', '')).strip()[:100]
            if method in NON_CASH_NEEDS_REFERENCE and not ref:
                raise ValidationError({'payments': f'{method} needs a transaction reference from the terminal or wallet.'})
            lines.append([method, amt, ref])
        invoices = list(Invoice.objects.select_for_update().filter(branch=b, patient_id=request.data.get('patient_id'), dues_amount__gt=0, corporate_client__isnull=True).order_by('created_at'))
        total_due = sum(i.dues_amount for i in invoices)
        total_paid = sum(l[1] for l in lines)
        if not invoices:
            return Response({'error': 'This patient has no outstanding dues in your branch.'}, status=status.HTTP_404_NOT_FOUND)
        if total_paid > total_due:
            return Response({'error': f'Payment PKR {total_paid} is more than the outstanding PKR {total_due}.'}, status=status.HTTP_400_BAD_REQUEST)
        applied = []
        li = 0
        for inv in invoices:
            while inv.dues_amount > 0 and li < len(lines):
                method, left, ref = lines[li]
                take = min(left, inv.dues_amount)
                Payment.objects.create(invoice=inv, amount=take, payment_method=method, transaction_reference=ref or None)
                inv.paid_amount += take
                inv.dues_amount -= take
                lines[li][1] = left - take
                if lines[li][1] <= 0:
                    li += 1
                applied.append({'invoice': inv.invoice_number, 'method': method, 'amount': float(take)})
            inv.is_fully_paid = inv.dues_amount <= 0
            inv.save(update_fields=['paid_amount', 'dues_amount', 'is_fully_paid'])
            if inv.is_fully_paid:
                accrue_commission(inv.order)
        log_action(request, 'dues.collect', 'Patient', {'patient_id': request.data.get('patient_id'), 'total': str(total_paid), 'invoices': len({a['invoice'] for a in applied})})
        return Response({'status': 'SUCCESS', 'applied': applied, 'remaining_dues': float(total_due - total_paid)})
