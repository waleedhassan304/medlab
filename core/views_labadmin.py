"""Lab Admin pages 8 to 18: branch dashboard, technician activity, reconciliation, dues, payouts,
analytics, PHC readiness and inventory. Branch scoped through resolve_branch()."""
import csv
import datetime
import json
from decimal import Decimal

from django.db import models, transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import RoleAccess, BranchScopedMixin, is_super, BENCH
from apps.branches.models import Branch
from apps.catalog.models import Profile
from apps.clinical.models import DiagnosticOrder, Result, Specimen, SpecimenStatus, OrderStatus
from apps.compliance.audit import log_action
from apps.compliance.models import AdverseIncident, Equipment, InventoryItem, QualityControlRun, SopDocument, StaffCredential
from apps.finance.models import DailyCashClose, DoctorCommissionEntry, Invoice, Payment, PayoutBatch
from apps.shifts.models import ShiftAttendance, ShiftRoster
from core.serializers import DailyCashCloseSerializer, InventoryItemSerializer, PayoutBatchSerializer

ADMINS = ['SUPER_ADMIN', 'LAB_ADMIN']
MONEY_ROLES = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE']
CASH_VARIANCE_INCIDENT = Decimal('100')
ZERO = Decimal('0.00')


def resolve_branch(request):
    """Branch the request works on. Super Admin may pass ?branch=<id>. Others use their own branch."""
    user = request.user
    if is_super(user):
        bid = request.query_params.get('branch') or request.data.get('branch') if hasattr(request, 'data') else None
        if bid:
            try:
                return Branch.objects.get(pk=bid)
            except (Branch.DoesNotExist, ValueError):
                raise ValidationError({'error': 'Unknown branch.'})
        return user.assigned_branch or Branch.objects.order_by('id').first()
    if not user.assigned_branch_id:
        raise PermissionDenied('Your account has no branch.')
    return user.assigned_branch


def parse_date(value, default=None):
    if not value:
        return default
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise ValidationError({'error': f'Invalid date: {value}'})


class LabAdminView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ADMINS
    write_roles = ADMINS


class BranchDashboardView(LabAdminView):
    """Page 8."""

    def get(self, request):
        b = resolve_branch(request)
        today = timezone.localdate()
        orders = DiagnosticOrder.objects.filter(branch=b)
        inv = Invoice.objects.filter(branch=b)
        crit = Result.objects.filter(specimen__order__branch=b).filter(
            models.Q(is_critical_high=True) | models.Q(is_critical_low=True)).count()
        return Response({
            'branch': {'id': b.id, 'code': b.code, 'name': b.name},
            'orders_today': orders.filter(created_at__date=today).count(),
            'pending_orders': orders.exclude(status__in=[OrderStatus.VERIFIED, OrderStatus.DELIVERED, OrderStatus.CANCELLED]).count(),
            'verified_orders': orders.filter(status=OrderStatus.VERIFIED).count(),
            'critical_results': crit,
            'rejected_specimens': Specimen.objects.filter(order__branch=b, status=SpecimenStatus.REJECTED).count(),
            'collected_today': float(Payment.objects.filter(invoice__branch=b, created_at__date=today).aggregate(s=models.Sum('amount'))['s'] or ZERO),
            'open_dues': float(inv.filter(corporate_client__isnull=True).aggregate(s=models.Sum('dues_amount'))['s'] or ZERO),
            'staff_on_shift_today': ShiftRoster.objects.filter(branch=b, date=today, is_published=True).count(),
            'open_incidents': AdverseIncident.objects.filter(branch=b, is_resolved=False).count(),
            'low_stock_items': InventoryItem.objects.filter(branch=b, quantity__lte=models.F('reorder_level')).count(),
        })


class TechnicianActivityView(LabAdminView):
    """Page 10. Activity per staff member for a date range."""

    def get(self, request):
        b = resolve_branch(request)
        today = timezone.localdate()
        d_from = parse_date(request.query_params.get('from'), today - datetime.timedelta(days=7))
        d_to = parse_date(request.query_params.get('to'), today)
        rows = []
        staff = User.objects.filter(assigned_branch=b, role__in=['TECHNICIAN', 'TECHNOLOGIST']).order_by('first_name', 'username')
        if request.query_params.get('user'):
            staff = staff.filter(pk=request.query_params['user'])
        for u in staff:
            shifts = ShiftRoster.objects.filter(staff_member=u, date__range=(d_from, d_to))
            att = ShiftAttendance.objects.filter(roster__in=shifts)
            rows.append({
                'user_id': u.id, 'name': u.get_full_name() or u.username, 'role': u.role,
                'shifts': shifts.count(),
                'late_shifts': att.filter(is_late=True).count(),
                'overtime_hours': float(att.aggregate(s=models.Sum('overtime_hours'))['s'] or ZERO),
                'results_entered': Result.objects.filter(technician=u, created_at__date__range=(d_from, d_to)).count(),
                'specimens_received': Specimen.objects.filter(technician_receiver=u, received_at_bench__date__range=(d_from, d_to)).count(),
                'qc_runs': QualityControlRun.objects.filter(technician=u, created_at__date__range=(d_from, d_to)).count(),
                'patients_attended': Result.objects.filter(technician=u, created_at__date__range=(d_from, d_to)).values('specimen__order__patient').distinct().count(),
                'revenue_processed': float(DiagnosticOrder.objects.filter(pk__in=Result.objects.filter(technician=u, created_at__date__range=(d_from, d_to)).values('specimen__order')).aggregate(s=models.Sum('net_payable'))['s'] or ZERO),
                'handover_notes': list(att.exclude(handover_notes__isnull=True).exclude(handover_notes='').values_list('handover_notes', flat=True)[:3]),
            })
        rejected = Specimen.objects.filter(order__branch=b, status=SpecimenStatus.REJECTED,
                                           order__created_at__date__range=(d_from, d_to)).count()
        return Response({'from': d_from, 'to': d_to, 'staff': rows, 'rejected_specimens': rejected})


class ReconciliationView(APIView):
    """Pages 11 and 37. Expected cash is the day's CASH payments for the branch."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = MONEY_ROLES + ['RECEPTIONIST']
    write_roles = MONEY_ROLES + ['RECEPTIONIST']

    NOTES = (10, 20, 50, 100, 500, 1000, 5000)

    @classmethod
    def _count(cls, denominations):
        """Page 37: counts per note value plus a 'coins' lump. The total is always computed here."""
        if not isinstance(denominations, dict):
            raise ValidationError({'denominations': 'An object of note value to count is required.'})
        total = ZERO
        for key, n in denominations.items():
            try:
                n = Decimal(str(n))
            except Exception:
                raise ValidationError({'denominations': f'Invalid count for {key}.'})
            if n < 0:
                raise ValidationError({'denominations': 'Counts cannot be negative.'})
            if key == 'coins':
                total += n
            elif str(key).isdigit() and int(key) in cls.NOTES and n == n.to_integral_value():
                total += int(key) * n
            else:
                raise ValidationError({'denominations': f'{key} is not a valid PKR note value.'})
        return total

    @staticmethod
    def _expected(branch, day):
        return Payment.objects.filter(invoice__branch=branch, payment_method='CASH', created_at__date=day) \
            .aggregate(s=models.Sum('amount'))['s'] or ZERO

    def get(self, request):
        b = resolve_branch(request)
        day = parse_date(request.query_params.get('date'), timezone.localdate())
        by_method = {r['payment_method']: float(r['s']) for r in Payment.objects.filter(
            invoice__branch=b, created_at__date=day).values('payment_method').annotate(s=models.Sum('amount'))}
        close = DailyCashClose.objects.filter(branch=b, business_date=day).first()
        return Response({
            'branch': b.code, 'date': day, 'expected_cash': float(self._expected(b, day)), 'by_method': by_method,
            'total_collected': float(sum(by_method.values())),
            'close': DailyCashCloseSerializer(close).data if close else None,
        })

    @transaction.atomic
    def post(self, request):
        b = resolve_branch(request)
        day = parse_date(request.data.get('date'), timezone.localdate())
        if day > timezone.localdate():
            raise ValidationError({'error': 'Cannot close a future day.'})
        notes = str(request.data.get('notes', ''))
        denominations = request.data.get('denominations')
        if denominations is not None:
            counted = self._count(denominations)
            bag = str(request.data.get('bag_number', '')).strip()
            prefix = f'BAG-{b.code}-'
            if not (bag.startswith(prefix) and bag[len(prefix):].isdigit()):
                raise ValidationError({'bag_number': f'Format is {prefix}<number>.'})
            if DailyCashClose.objects.filter(notes__contains=f'[bag {bag}]').exists():
                raise ValidationError({'bag_number': 'This seal bag number was already used.'})
            notes = f'{notes[:250]} [bag {bag}]'
        else:
            try:
                counted = Decimal(str(request.data.get('counted_amount')))
            except Exception:
                raise ValidationError({'counted_amount': 'A number is required.'})
        if counted < 0:
            raise ValidationError({'counted_amount': 'Cannot be negative.'})
        if DailyCashClose.objects.filter(branch=b, business_date=day).exists():
            return Response({'error': 'This day is already closed.'}, status=status.HTTP_409_CONFLICT)
        expected = self._expected(b, day)
        variance = counted - expected
        close = DailyCashClose.objects.create(
            branch=b, business_date=day, expected_amount=expected, counted_amount=counted, variance=variance,
            notes=notes[:300], closed_by=request.user)
        incident = None
        if abs(variance) > CASH_VARIANCE_INCIDENT:
            incident = AdverseIncident.objects.create(
                incident_number=f"INC-CASH-{b.code}-{day:%Y%m%d}", branch=b, severity='MINOR',
                title=f"Cash variance PKR {variance} on {day}",
                description=f"Counted {counted} against expected {expected}.",
                immediate_action_taken="Day closed with variance. Review required.", reported_by=request.user)
        log_action(request, 'cash.close', close, {'date': str(day), 'variance': str(variance), 'incident': bool(incident)})
        return Response({**DailyCashCloseSerializer(close).data, 'incident_number': incident.incident_number if incident else None},
                        status=status.HTTP_201_CREATED)


class DuesLedgerView(APIView):
    """Page 12. Open invoices with aging, grouped by patient."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = MONEY_ROLES + ['RECEPTIONIST']
    write_roles = []

    BUCKETS = (('0-15', 0, 15), ('16-30', 16, 30), ('31-60', 31, 60), ('60+', 61, 10 ** 6))

    def get(self, request):
        b = resolve_branch(request)
        today = timezone.localdate()
        invs = Invoice.objects.filter(branch=b, dues_amount__gt=0, corporate_client__isnull=True).select_related('patient').order_by('created_at')
        buckets = {name: ZERO for name, _, _ in self.BUCKETS}
        patients = {}
        for i in invs:
            age = (today - timezone.localtime(i.created_at).date()).days
            for name, lo, hi in self.BUCKETS:
                if lo <= age <= hi:
                    buckets[name] += i.dues_amount
            p = patients.setdefault(i.patient_id, {'patient_id': i.patient_id, 'name': i.patient.full_name, 'mr_number': i.patient.mr_number,
                                                   'phone': i.patient.phone_number, 'total_dues': ZERO, 'oldest_days': 0, 'invoices': []})
            p['total_dues'] += i.dues_amount
            p['oldest_days'] = max(p['oldest_days'], age)
            p['invoices'].append({'id': i.id, 'invoice_number': i.invoice_number, 'net_amount': float(i.net_amount),
                                  'paid_amount': float(i.paid_amount), 'dues_amount': float(i.dues_amount), 'age_days': age})
        rows = sorted(patients.values(), key=lambda r: -r['total_dues'])
        for r in rows:
            r['total_dues'] = float(r['total_dues'])
        return Response({'total_receivables': float(sum(buckets.values())), 'accounts': len(rows),
                         'aging': {k: float(v) for k, v in buckets.items()}, 'patients': rows})


class PayoutBatchViewSet(viewsets.ReadOnlyModelViewSet):
    """Page 14. Create a batch from unsettled commission entries."""
    queryset = PayoutBatch.objects.all().order_by('-created_at')
    serializer_class = PayoutBatchSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = MONEY_ROLES
    write_roles = MONEY_ROLES

    def get_queryset(self):
        qs = super().get_queryset()
        if is_super(self.request.user):
            return qs
        return qs.filter(entries__invoice__branch=self.request.user.assigned_branch_id).distinct()

    @transaction.atomic
    def create(self, request):
        ids = request.data.get('entry_ids') or []
        if not isinstance(ids, list) or not ids:
            raise ValidationError({'entry_ids': 'Select at least one entry.'})
        entries = DoctorCommissionEntry.objects.select_for_update().filter(pk__in=ids)
        if not is_super(request.user):
            entries = entries.filter(invoice__branch=request.user.assigned_branch_id)
        entries = list(entries)
        if len(entries) != len(set(ids)):
            raise ValidationError({'error': 'Some entries were not found.'})
        if any(e.is_settled for e in entries):
            raise ValidationError({'error': 'One or more entries are already settled.'})
        now = timezone.now()
        batch = PayoutBatch.objects.create(
            reference=f"BATCH-{now:%Y%m%d%H%M%S}-{request.user.id}", created_by=request.user,
            total_amount=sum(e.commission_earned for e in entries), entry_count=len(entries))
        for e in entries:
            e.is_settled = True
            e.settlement_reference = batch.reference
            e.payout_batch = batch
            e.save(update_fields=['is_settled', 'settlement_reference', 'payout_batch'])
        log_action(request, 'payout.batch', batch, {'entries': len(entries), 'total': str(batch.total_amount)})
        return Response(PayoutBatchSerializer(batch).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        batch = self.get_object()
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = f'attachment; filename="{batch.reference}.csv"'
        w = csv.writer(resp)
        w.writerow(['doctor', 'pmdc', 'bank_account_title', 'iban', 'order', 'billed', 'commission', 'reference'])
        for e in batch.entries.select_related('doctor', 'order'):
            w.writerow([e.doctor.get_full_name() or e.doctor.username, e.doctor.council_registration_number or '',
                        e.doctor.bank_account_title, e.doctor.bank_iban, e.order.order_number, e.billed_amount, e.commission_earned, batch.reference])
        return resp


class TestAnalyticsView(LabAdminView):
    """Page 15. Volume, revenue and average discount per profile."""

    def get(self, request):
        b = resolve_branch(request)
        today = timezone.localdate()
        d_from = parse_date(request.query_params.get('from'), today.replace(day=1))
        d_to = parse_date(request.query_params.get('to'), today)
        stats = {}
        orders = DiagnosticOrder.objects.filter(branch=b, created_at__date__range=(d_from, d_to)).prefetch_related('profiles')
        for o in orders:
            items = {str(i.get('profile_id') or i.get('id')): i for i in (o.order_items_json or []) if isinstance(i, dict)}
            for p in o.profiles.all():
                item = items.get(str(p.id), {})
                gross = Decimal(str(item.get('standard_price', item.get('price', p.standard_price)) or p.standard_price))
                net = Decimal(str(item.get('net_price', item.get('net_fee', gross)) or gross))
                s = stats.setdefault(p.id, {'profile_id': p.id, 'code': p.code, 'name': p.name, 'volume': 0, 'gross': ZERO, 'net': ZERO})
                s['volume'] += 1
                s['gross'] += gross
                s['net'] += net
        rows = []
        for s in stats.values():
            disc = (s['gross'] - s['net']) / s['gross'] * 100 if s['gross'] else ZERO
            rows.append({**s, 'gross': float(s['gross']), 'net': float(s['net']), 'avg_discount_pct': round(float(disc), 1)})
        rows.sort(key=lambda r: -r['net'])
        return Response({'from': d_from, 'to': d_to, 'total_orders': orders.count(), 'profiles': rows,
                         'top': rows[:5], 'bottom': rows[-5:][::-1] if len(rows) > 5 else []})


def order_lines(o):
    """Money lines of one order, one per test. `charged` is scaled to what the invoice really bills, so bill-level
    discounts, refunds and corporate discounts reduce profit. Cost is the snapshot taken when the order was made."""
    items = {str(i.get('profile_id') or i.get('id')): i for i in (o.order_items_json or []) if isinstance(i, dict)}
    lines = []
    for p in o.profiles.all():
        item = items.get(str(p.id), {})
        gross = Decimal(str(item.get('standard_price', p.standard_price) or p.standard_price))
        charged = Decimal(str(item.get('net_price', gross) if item.get('net_price') is not None else gross))
        snap = item.get('cost_price')
        cost = Decimal(str(snap)) if snap is not None else p.cost_price
        lines.append({'order': o, 'profile': p, 'gross': gross, 'charged': charged, 'cost': cost, 'cost_known': snap is not None or p.cost_price > 0})
    invoice = getattr(o, 'invoice', None)
    total = sum((ln['charged'] for ln in lines), ZERO)
    if invoice and total > 0 and invoice.net_amount != total:
        for ln in lines:
            ln['charged'] = (ln['charged'] * invoice.net_amount / total).quantize(Decimal('0.01'))
    return lines


def date_range(request):
    today = timezone.localdate()
    d_from = parse_date(request.query_params.get('from'), today.replace(day=1))
    d_to = parse_date(request.query_params.get('to'), today)
    if not 0 <= (d_to - d_from).days <= 366:
        raise ValidationError({'error': 'Choose a range of at most one year, with the start before the end.'})
    return d_from, d_to


def profit_lines(request):
    """Money lines of every non-cancelled order of the branch in the date range."""
    from apps.finance.models import AgentCommissionEntry
    b = resolve_branch(request)
    d_from, d_to = date_range(request)
    orders = DiagnosticOrder.objects.filter(branch=b, created_at__date__range=(d_from, d_to)).exclude(status=OrderStatus.CANCELLED)
    if request.query_params.get('completed') in ('1', 'true'):
        orders = orders.filter(status=OrderStatus.DELIVERED)
    orders = orders.select_related('patient', 'invoice').prefetch_related('profiles')
    lines = [ln for o in orders for ln in order_lines(o)]
    return b, d_from, d_to, orders, lines, AgentCommissionEntry


def csv_safe(value):
    """Stop spreadsheet programs from running a cell as a formula."""
    text = str(value)
    return "'" + text if text[:1] in ('=', '+', '-', '@') else text


def period_figures(branch, d_from, d_to):
    from apps.finance.models import AgentCommissionEntry, Expense
    orders = (DiagnosticOrder.objects.filter(branch=branch, created_at__date__range=(d_from, d_to)).exclude(status=OrderStatus.CANCELLED)
              .select_related('invoice').prefetch_related('profiles'))
    days = {d_from + datetime.timedelta(n): {'billed': ZERO, 'collected': ZERO, 'expenses': ZERO} for n in range((d_to - d_from).days + 1)}
    billed = cost = ZERO
    tests = {d: {} for d in days}  # day -> test code -> number done
    names = {}
    for o in orders:
        day = timezone.localtime(o.created_at).date()
        for ln in order_lines(o):
            billed += ln['charged']
            cost += ln['cost']
            days[day]['billed'] += ln['charged']
            code = ln['profile'].code
            names[code] = ln['profile'].name
            tests[day][code] = tests[day].get(code, 0) + 1
    payments = list(Payment.objects.filter(invoice__branch=branch, created_at__date__range=(d_from, d_to))
                    .select_related('invoice__patient').order_by('-created_at'))
    methods, refunds = {}, ZERO
    for p in payments:
        days[timezone.localtime(p.created_at).date()]['collected'] += p.amount
        methods[p.payment_method] = methods.get(p.payment_method, ZERO) + p.amount
        refunds += -p.amount if p.amount < 0 else ZERO
    expenses = ZERO
    for e in Expense.objects.filter(branch=branch, spent_on__range=(d_from, d_to)):
        days[e.spent_on]['expenses'] += e.amount
        expenses += e.amount
    commissions = (DoctorCommissionEntry.objects.filter(invoice__branch=branch, created_at__date__range=(d_from, d_to)).aggregate(s=models.Sum('commission_earned'))['s'] or ZERO) \
        + (AgentCommissionEntry.objects.filter(order__branch=branch, created_at__date__range=(d_from, d_to)).aggregate(s=models.Sum('commission_earned'))['s'] or ZERO)
    totals = {'billed': billed, 'collected': sum((p.amount for p in payments), ZERO), 'refunds': refunds, 'test_cost': cost,
              'commissions': commissions, 'expenses': expenses, 'net_profit': billed - cost - commissions - expenses}
    return {k: float(v) for k, v in totals.items()}, days, methods, payments, (tests, names)


class FinanceReportView(APIView):
    """Trends and daybook: totals with the previous period, daily figures, money by method and every payment."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = MONEY_ROLES
    write_roles = []

    def get(self, request):
        b = resolve_branch(request)
        d_from, d_to = date_range(request)
        totals, days, methods, payments, (tests, names) = period_figures(b, d_from, d_to)
        rows = [{'at': timezone.localtime(p.created_at).strftime('%Y-%m-%d %H:%M'), 'invoice_number': p.invoice.invoice_number,
                 'patient': p.invoice.patient.full_name, 'method': p.payment_method, 'amount': float(p.amount),
                 'reference': p.transaction_reference or ''} for p in payments]
        if request.query_params.get('export') == 'csv':
            resp = HttpResponse(content_type='text/csv')
            resp['Content-Disposition'] = f'attachment; filename="daybook-{b.code}-{d_from}-{d_to}.csv"'
            w = csv.writer(resp)
            w.writerow(['date_time', 'invoice', 'patient', 'method', 'amount', 'reference'])
            for r in rows:
                w.writerow([r['at'], r['invoice_number'], csv_safe(r['patient']), r['method'], r['amount'], csv_safe(r['reference'])])
            log_action(request, 'finance.daybook_export', b, {'from': str(d_from), 'to': str(d_to)})
            return resp
        span = d_to - d_from + datetime.timedelta(days=1)
        previous = period_figures(b, d_from - span, d_to - span)[0]
        return Response({'from': d_from, 'to': d_to, 'totals': totals, 'previous': previous,
                         'daily': [{'date': d, **{k: float(v) for k, v in day.items()}} for d, day in sorted(days.items())],
                         'methods': {k: float(v) for k, v in methods.items()},
                         'test_daily': [{'date': d, 'counts': c} for d, c in sorted(tests.items())], 'test_names': names,
                         'transactions': rows[:200], 'transaction_count': len(rows)})  # shortcut: newest 200 on screen, the CSV has all


class TestProfitView(LabAdminView):
    """Overview: tests done, what they cost, what was charged and the profit, per test and in total."""
    read_roles = MONEY_ROLES

    def get(self, request):
        from apps.finance.models import Expense
        b, d_from, d_to, orders, lines, _agent = profit_lines(request)
        rows = {}
        for ln in lines:
            p = ln['profile']
            r = rows.setdefault(p.id, {'profile_id': p.id, 'code': p.code, 'name': p.name, 'tests': 0, 'gross': ZERO, 'charged': ZERO, 'cost': ZERO, 'cost_missing': 0})
            r['tests'] += 1
            r['gross'] += ln['gross']
            r['charged'] += ln['charged']
            r['cost'] += ln['cost']
            r['cost_missing'] += 0 if ln['cost_known'] else 1
        out = []
        for r in rows.values():
            profit = r['charged'] - r['cost']
            out.append({**{k: (float(v) if isinstance(v, Decimal) else v) for k, v in r.items()}, 'discount': float(r['gross'] - r['charged']), 'profit': float(profit),
                        'margin_pct': round(float(profit / r['charged'] * 100), 1) if r['charged'] else 0.0})
        out.sort(key=lambda r: -r['profit'])
        tot = {k: sum(r[k] for r in out) for k in ('tests', 'gross', 'charged', 'cost', 'discount', 'profit', 'cost_missing')}
        commissions = (DoctorCommissionEntry.objects.filter(invoice__branch=b, created_at__date__range=(d_from, d_to)).aggregate(s=models.Sum('commission_earned'))['s'] or ZERO) \
            + (_agent.objects.filter(order__branch=b, created_at__date__range=(d_from, d_to)).aggregate(s=models.Sum('commission_earned'))['s'] or ZERO)
        expenses = Expense.objects.filter(branch=b, spent_on__range=(d_from, d_to)).aggregate(s=models.Sum('amount'))['s'] or ZERO
        tot.update({'commissions': float(commissions), 'expenses': float(expenses), 'operating_profit': round(tot['profit'] - float(commissions) - float(expenses), 2),
                    'margin_pct': round(tot['profit'] / tot['charged'] * 100, 1) if tot['charged'] else 0.0, 'orders': orders.count()})
        return Response({'from': d_from, 'to': d_to, 'completed_only': request.query_params.get('completed') in ('1', 'true'), 'totals': tot, 'tests': out})


class TestProfitOrdersView(LabAdminView):
    """Every order that contains one test, with its cost, charge and profit."""
    read_roles = MONEY_ROLES

    def get(self, request, profile_id):
        b, d_from, d_to, orders, lines, _agent = profit_lines(request)
        rows = []
        for ln in lines:
            if ln['profile'].id != profile_id:
                continue
            o = ln['order']
            rows.append({'order_number': o.order_number, 'date': o.created_at.date(), 'patient': o.patient.full_name, 'mr_number': o.patient.mr_number, 'status': o.status,
                         'gross': float(ln['gross']), 'discount': float(ln['gross'] - ln['charged']), 'charged': float(ln['charged']), 'cost': float(ln['cost']),
                         'profit': float(ln['charged'] - ln['cost']), 'cost_known': ln['cost_known']})
        rows.sort(key=lambda r: r['date'], reverse=True)
        return Response({'from': d_from, 'to': d_to, 'count': len(rows), 'orders': rows})


class PhcReadinessView(LabAdminView):
    """Page 16. Readiness from facts we hold. Evidence documents are out of scope (see handoff)."""

    def _checks(self, b):
        today = timezone.localdate()

        def by_expiry(expiry):
            if not expiry:
                return 'Non-compliant', 'No expiry recorded'
            days = (expiry - today).days
            if days < 0:
                return 'Non-compliant', f'Expired {-days} days ago'
            if days <= 30:
                return 'At risk', f'Expires in {days} days'
            return 'Compliant', f'Valid for {days} days'

        checks = []
        st, note = by_expiry(b.phc_license_expiry)
        checks.append({'standard': 'Facility PHC licence', 'status': st, 'detail': f'{b.phc_license_number or "no number"}: {note}'})
        staff = User.objects.filter(assigned_branch=b, role__in=['PATHOLOGIST', 'TECHNOLOGIST', 'TECHNICIAN', 'PHLEBOTOMIST'], is_active=True)
        missing = staff.filter(models.Q(council_registration_number__isnull=True) | models.Q(council_registration_number=''))
        checks.append({'standard': 'Staff professional registration on file', 'status': 'Compliant' if not missing.exists() else 'Non-compliant',
                       'detail': f'{missing.count()} of {staff.count()} staff have no registration number'})
        month_ago = timezone.now() - datetime.timedelta(days=30)
        qc = QualityControlRun.objects.filter(created_at__gte=month_ago)
        total = qc.count()
        in_ctrl = qc.filter(is_in_control=True).count()
        rate = (in_ctrl / total * 100) if total else 0
        checks.append({'standard': 'Internal QC in control (30 days)', 'status': 'Compliant' if total and rate >= 95 else ('At risk' if total and rate >= 85 else 'Non-compliant'),
                       'detail': f'{in_ctrl} of {total} runs in control ({rate:.1f}%)'})
        open_inc = AdverseIncident.objects.filter(branch=b, is_resolved=False)
        old = open_inc.filter(created_at__lt=timezone.now() - datetime.timedelta(days=30)).count()
        checks.append({'standard': 'Incidents and CAPA closed on time', 'status': 'Non-compliant' if old else ('At risk' if open_inc.exists() else 'Compliant'),
                       'detail': f'{open_inc.count()} open, {old} older than 30 days'})
        exp_stock = InventoryItem.objects.filter(branch=b, expiry_date__lt=today, quantity__gt=0).count()
        checks.append({'standard': 'No expired reagents in use', 'status': 'Compliant' if not exp_stock else 'Non-compliant',
                       'detail': f'{exp_stock} expired lots with stock'})
        for eq in Equipment.objects.filter(branch=b, is_active=True):
            c = eq.calibrations.order_by('-performed_at', '-id').first()
            ok = c and c.passed and c.next_due >= today
            checks.append({'standard': f'Calibration: {eq.name}', 'status': 'Compliant' if ok else 'Non-compliant',
                           'detail': f'Next due {c.next_due}' if ok else ('Calibration failed' if c and not c.passed else 'Never calibrated or overdue')})
        people = User.objects.filter(assigned_branch=b, is_active=True).exclude(role__in=['PATIENT', 'REFERRING_DOCTOR'])
        sops = list(SopDocument.objects.filter(branch=b))
        if sops:
            pending = sum(1 for s in sops for u in people if not s.acknowledgements.filter(user=u).exists())
            checks.append({'standard': 'SOP read receipts', 'status': 'Compliant' if not pending else 'At risk', 'detail': f'{pending} acknowledgements pending'})
        lapsed = StaffCredential.objects.filter(user__in=people, expiry_date__lt=today).count()
        checks.append({'standard': 'Staff credentials in date', 'status': 'Compliant' if not lapsed else 'Non-compliant', 'detail': f'{lapsed} expired credentials'})
        return checks

    def get(self, request):
        b = resolve_branch(request)
        checks = self._checks(b)
        ok = sum(1 for c in checks if c['status'] == 'Compliant')
        return Response({'branch': b.code, 'readiness_pct': round(ok / len(checks) * 100, 1), 'cleared': ok, 'total': len(checks), 'checks': checks})


class PhcExportView(PhcReadinessView):
    def get(self, request):
        b = resolve_branch(request)
        payload = {'generated_at': timezone.now().isoformat(), 'branch': {'code': b.code, 'name': b.name, 'phc_license_number': b.phc_license_number},
                   'checks': self._checks(b)}
        resp = HttpResponse(json.dumps(payload, indent=2), content_type='application/json')
        resp['Content-Disposition'] = f'attachment; filename="phc-audit-{b.code}.json"'
        log_action(request, 'phc.export', b)
        return resp


class InventoryViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    """Page 17."""
    queryset = InventoryItem.objects.all().order_by('name', 'expiry_date')
    serializer_class = InventoryItemSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ADMINS + BENCH
    write_roles = ADMINS
    action_roles = {'consume': ADMINS + BENCH, 'receive': ADMINS, 'purchase_order': ADMINS}
    branch_field = 'branch'

    def perform_create(self, serializer):
        branch = resolve_branch(self.request)
        item = serializer.save(branch=branch)
        log_action(self.request, 'inventory.create', item, {'sku': item.sku})

    @staticmethod
    def _qty(request):
        try:
            q = Decimal(str(request.data.get('quantity')))
        except Exception:
            raise ValidationError({'quantity': 'A number is required.'})
        if q <= 0:
            raise ValidationError({'quantity': 'Must be greater than zero.'})
        return q

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def receive(self, request, pk=None):
        item = InventoryItem.objects.select_for_update().get(pk=self.get_object().pk)
        item.quantity += self._qty(request)
        item.save(update_fields=['quantity'])
        log_action(request, 'inventory.receive', item, {'quantity': str(request.data.get('quantity'))})
        return Response(InventoryItemSerializer(item).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def consume(self, request, pk=None):
        item = InventoryItem.objects.select_for_update().get(pk=self.get_object().pk)
        q = self._qty(request)
        if q > item.quantity:
            raise ValidationError({'quantity': f'Only {item.quantity} {item.unit} on hand.'})
        item.quantity -= q
        item.save(update_fields=['quantity'])
        log_action(request, 'inventory.consume', item, {'quantity': str(q)})
        return Response(InventoryItemSerializer(item).data)

    @action(detail=False, methods=['get'], url_path='purchase-order')
    def purchase_order(self, request):
        qs = self.get_queryset().filter(quantity__lte=models.F('reorder_level'))
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = 'attachment; filename="purchase-order.csv"'
        w = csv.writer(resp)
        w.writerow(['sku', 'item', 'unit', 'on_hand', 'reorder_level', 'suggested_order_qty'])
        for i in qs:
            # shortcut: target stock = 2 x reorder level, upgrade to lead-time based reorder once consumption is tracked
            w.writerow([i.sku, i.name, i.unit, i.quantity, i.reorder_level, max(i.reorder_level * 2 - i.quantity, 0)])
        log_action(request, 'inventory.purchase_order', 'InventoryItem', {'lines': qs.count()})
        return resp
