"""Finance operations: expenses, refunds, commission agents. No payment gateway: refunds are recorded, not sent."""
from decimal import Decimal, ROUND_HALF_UP
from django.db import models, transaction
from django.utils import timezone
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import BranchScopedMixin, RoleAccess, is_super
from apps.clinical.models import OrderStatus
from apps.compliance.audit import log_action
from apps.finance.models import AgentCommissionEntry, CommissionAgent, Expense, Invoice, Payment
from core.views_labadmin import MONEY_ROLES, parse_date, resolve_branch

ZERO = Decimal('0.00')


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ['id', 'branch', 'category', 'description', 'amount', 'spent_on', 'created_at']
        read_only_fields = ['branch']

    def validate_amount(self, v):
        if v <= 0:
            raise serializers.ValidationError('The amount must be above zero.')
        return v


class ExpenseViewSet(BranchScopedMixin, viewsets.ModelViewSet):
    queryset = Expense.objects.order_by('-spent_on', '-id')
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = MONEY_ROLES
    write_roles = MONEY_ROLES
    branch_field = 'branch'

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get('from'):
            qs = qs.filter(spent_on__gte=parse_date(p['from']))
        if p.get('to'):
            qs = qs.filter(spent_on__lte=parse_date(p['to']))
        return qs

    def perform_create(self, serializer):
        item = serializer.save(branch=resolve_branch(self.request), recorded_by=self.request.user)
        log_action(self.request, 'expense.create', item, {'amount': str(item.amount), 'category': item.category})

    def perform_destroy(self, instance):
        log_action(self.request, 'expense.delete', instance, {'amount': str(instance.amount), 'category': instance.category, 'spent_on': str(instance.spent_on)})
        instance.delete()

    @action(detail=False, methods=['get'])
    def summary(self, request):
        rows = self.get_queryset().values('category').annotate(total=models.Sum('amount')).order_by('category')
        return Response({'total': float(sum((r['total'] for r in rows), ZERO)), 'by_category': [{'category': r['category'], 'total': float(r['total'])} for r in rows]})


class RefundView(APIView):
    """Give money back on an invoice. Recorded as a negative payment, so cash close and reconciliation see it.
    The bill is reduced by the same amount (cancelled test or price correction), so dues do not change."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = []
    write_roles = MONEY_ROLES

    @transaction.atomic
    def post(self, request, pk):
        inv = Invoice.objects.select_for_update(of=('self',)).filter(pk=pk).first()
        if not inv or (not is_super(request.user) and inv.branch_id != request.user.assigned_branch_id):
            raise ValidationError({'error': 'Invoice not found.'})
        try:
            amount = Decimal(str(request.data.get('amount'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except Exception:
            raise ValidationError({'amount': 'A number is required.'})
        reason = str(request.data.get('reason', '')).strip()
        method = request.data.get('payment_method', 'CASH')
        if amount <= 0 or len(reason) < 5:
            raise ValidationError({'error': 'An amount above zero and a reason of 5+ characters are required.'})
        if amount > inv.paid_amount:
            raise ValidationError({'amount': f'The invoice only holds PKR {inv.paid_amount} of payments.'})
        if method not in ('CASH', 'CARD', 'BANK_TRANSFER'):
            raise ValidationError({'payment_method': 'Unknown method.'})
        Payment.objects.create(invoice=inv, amount=-amount, payment_method=method, transaction_reference=f'REFUND: {reason}'[:100])
        inv.paid_amount -= amount
        inv.net_amount -= amount
        inv.gross_amount = max(inv.gross_amount - amount, ZERO)
        inv.is_fully_paid = inv.dues_amount <= 0
        inv.save(update_fields=['paid_amount', 'net_amount', 'gross_amount', 'is_fully_paid'])
        order = inv.order
        order.net_payable = inv.net_amount
        if request.data.get('cancel_order') and order.status in (OrderStatus.ORDERED, OrderStatus.COLLECTED):
            order.status = OrderStatus.CANCELLED
        order.save(update_fields=['net_payable', 'status'])
        log_action(request, 'invoice.refund', inv, {'amount': str(amount), 'reason': reason[:200], 'order_cancelled': order.status == OrderStatus.CANCELLED})
        return Response({'status': 'SUCCESS', 'invoice': inv.invoice_number, 'refunded': float(amount), 'paid_amount': float(inv.paid_amount), 'net_amount': float(inv.net_amount)}, status=status.HTTP_201_CREATED)


class AgentSerializer(serializers.ModelSerializer):
    earned = serializers.SerializerMethodField()
    unsettled = serializers.SerializerMethodField()

    class Meta:
        model = CommissionAgent
        fields = ['id', 'name', 'phone', 'percentage_rate', 'is_active', 'earned', 'unsettled']

    def validate_percentage_rate(self, v):
        if v <= 0 or v > 100:
            raise serializers.ValidationError('Use a rate above 0 and up to 100.')
        return v

    def get_earned(self, a):
        return float(a.entries.aggregate(s=models.Sum('commission_earned'))['s'] or ZERO)

    def get_unsettled(self, a):
        return float(a.entries.filter(is_settled=False).aggregate(s=models.Sum('commission_earned'))['s'] or ZERO)


class AgentViewSet(viewsets.ModelViewSet):
    queryset = CommissionAgent.objects.order_by('name')
    serializer_class = AgentSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = MONEY_ROLES + ['RECEPTIONIST']
    write_roles = MONEY_ROLES
    action_roles = {'entries': MONEY_ROLES, 'settle': MONEY_ROLES}

    def perform_destroy(self, instance):
        if instance.entries.exists():
            raise ValidationError({'error': 'This agent has commission history. Mark the agent inactive instead.'})
        log_action(self.request, 'agent.delete', instance)
        instance.delete()

    @action(detail=True, methods=['get'])
    def entries(self, request, pk=None):
        rows = self.get_object().entries.select_related('order').order_by('-created_at')
        return Response([{'id': e.id, 'order_number': e.order.order_number, 'billed': float(e.billed_amount), 'commission': float(e.commission_earned),
                          'is_settled': e.is_settled, 'reference': e.settlement_reference} for e in rows])

    @action(detail=True, methods=['post'])
    def settle(self, request, pk=None):
        """Mark every unsettled entry of this agent as paid under one reference."""
        ref = str(request.data.get('reference', '')).strip()[:100]
        if not ref:
            raise ValidationError({'reference': 'A payment reference is required.'})
        agent = self.get_object()
        rows = agent.entries.filter(is_settled=False)
        total = rows.aggregate(s=models.Sum('commission_earned'))['s'] or ZERO
        count = rows.update(is_settled=True, settlement_reference=ref)
        log_action(request, 'agent.settle', agent, {'entries': count, 'total': str(total), 'reference': ref})
        return Response({'settled': count, 'total': float(total)})
