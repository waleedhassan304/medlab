"""Referral commission accrual. One place, one rule: the order is released and the invoice is fully paid."""
from decimal import Decimal, ROUND_HALF_UP

from apps.finance.models import CommissionRuleType, DoctorCommissionEntry, DoctorCommissionRule, Invoice


def commission_for(rule, invoice, profile_count):
    net = invoice.net_amount
    if net < rule.minimum_invoice_threshold:
        return Decimal('0.00')
    if rule.rule_type == CommissionRuleType.PERCENTAGE:
        amount = net * rule.percentage_rate / Decimal('100')
    elif rule.rule_type == CommissionRuleType.FLAT_FEE:
        amount = rule.flat_fee_per_profile * Decimal(max(profile_count, 1))
    else:  # shortcut: TIERED rules are not calculated yet, upgrade when tiers have a data model
        return Decimal('0.00')
    return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def accrue_agent_commission(order):
    """Marketing agent: percentage of the net bill, once, when the report is released and the invoice is paid."""
    from apps.finance.models import AgentCommissionEntry
    if not order.agent_id or order.status != 'DELIVERED':
        return None
    invoice = Invoice.objects.filter(order=order).first()
    if not invoice or invoice.dues_amount > 0:
        return None
    entry = AgentCommissionEntry.objects.filter(order=order).first()
    if entry and entry.is_settled:
        return entry
    amount = (invoice.net_amount * order.agent.percentage_rate / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if entry:
        entry.billed_amount, entry.commission_earned = invoice.net_amount, amount
        entry.save(update_fields=['billed_amount', 'commission_earned'])
        return entry
    return AgentCommissionEntry.objects.create(agent=order.agent, order=order, billed_amount=invoice.net_amount, commission_earned=amount)


def accrue_commission(order):
    accrue_agent_commission(order)
    return accrue_doctor_commission(order)


def accrue_doctor_commission(order):
    """Create or refresh the doctor's commission entry for a released, fully paid order.
    Returns the entry, or None when nothing is due yet. Settled entries are never changed."""
    if not order.referring_doctor_id or order.status != 'DELIVERED':
        return None
    invoice = Invoice.objects.filter(order=order).first()
    if not invoice or invoice.dues_amount > 0:
        return None
    rule = DoctorCommissionRule.objects.filter(doctor_id=order.referring_doctor_id, is_active=True).order_by('-id').first()
    if not rule:
        return None
    entry = DoctorCommissionEntry.objects.filter(doctor_id=order.referring_doctor_id, order=order).first()
    if entry and entry.is_settled:
        return entry
    amount = commission_for(rule, invoice, order.profiles.count())
    if entry:
        entry.invoice, entry.billed_amount, entry.commission_earned = invoice, invoice.net_amount, amount
        entry.save(update_fields=['invoice', 'billed_amount', 'commission_earned'])
        return entry
    return DoctorCommissionEntry.objects.create(doctor_id=order.referring_doctor_id, order=order, invoice=invoice,
                                                billed_amount=invoice.net_amount, commission_earned=amount, is_settled=False)
