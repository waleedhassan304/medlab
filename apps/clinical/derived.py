"""Derived analytes (page 23) and auto-verification (idea.md 3.3 and 3.4)."""
import datetime
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.clinical import result_rules
from apps.clinical.calculators import ClinicalCalculator as C
from apps.clinical.models import OrderStatus, Result, SpecimenStatus

# derived code -> (input codes, function(values by code, patient) -> Decimal)
DERIVED = {
    'A-LDL': (['A-CHOL', 'A-HDL', 'A-TRIG'], lambda v, p: C.calculate_ldl(v['A-CHOL'], v['A-HDL'], v['A-TRIG'])),
    'A-EGFR': (['A-CREAT'], lambda v, p: C.calculate_egfr(v['A-CREAT'], p.age_years, p.gender)),
    'A-ANC': (['A-WBC', 'A-NEUT'], lambda v, p: C.calculate_anc(v['A-WBC'], v['A-NEUT'])),
}


def apply_derived(order):
    """Fill derived rows whose inputs are all entered. Returns the rows that were updated."""
    rows = list(Result.objects.filter(specimen__order=order).exclude(specimen__status=SpecimenStatus.REJECTED).select_related('analyte', 'specimen'))
    values = {r.analyte.code: r.numeric_value for r in rows if r.numeric_value is not None and r.analyte.code not in DERIVED}
    updated = []
    for r in rows:
        spec = DERIVED.get(r.analyte.code)
        if not spec or r.verified_at:
            continue
        inputs, fn = spec
        if not all(code in values for code in inputs):
            continue
        try:
            value = fn(values, order.patient)
        except (ValueError, ArithmeticError):
            continue  # for example triglycerides over 400, a direct measurement is needed
        r.measured_value = str(value)
        r.numeric_value = Decimal(str(value))
        r.unit = r.unit or r.analyte.unit
        for k, v in result_rules.classify(r, r.numeric_value).items():
            setattr(r, k, v)
        r.save()
        updated.append(r)
    return updated


def open_qc_lock(analyte_ids):
    from apps.compliance.models import QualityControlRun
    since = timezone.now() - datetime.timedelta(hours=24)
    return QualityControlRun.objects.filter(analyte_id__in=analyte_ids, is_in_control=False, created_at__gte=since).filter(
        Q(corrective_action__isnull=True) | Q(corrective_action='')).exists()


def maybe_auto_verify(order):
    """Move a fully entered, unflagged order of auto-verify profiles to VERIFIED so it reaches the pathologist queue
    without a technician click. Returns True when it did."""
    if order.status not in (OrderStatus.COLLECTED, OrderStatus.IN_PROCESS):
        return False
    profiles = list(order.profiles.all())
    if not profiles or not all(p.is_auto_verify for p in profiles):
        return False
    rows = list(Result.objects.filter(specimen__order=order).exclude(specimen__status=SpecimenStatus.REJECTED))
    if not rows or any(not (r.measured_value or '').strip() for r in rows):
        return False
    if any(r.is_abnormal or r.is_critical_high or r.is_critical_low or r.delta_flag for r in rows):
        return False
    if any(s.status != SpecimenStatus.RECEIVED_BENCH for s in order.specimens.filter(parent__isnull=True).exclude(status=SpecimenStatus.REJECTED)):
        return False
    if open_qc_lock([r.analyte_id for r in rows]):
        return False
    order.status = OrderStatus.VERIFIED
    order.save(update_fields=['status'])
    return True
