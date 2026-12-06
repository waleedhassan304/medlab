"""Flagging for entered results (page 23): reference interval, critical limits and delta check."""
import datetime
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from apps.catalog.models import ReferenceInterval
from apps.clinical.models import Result


def parse_number(text):
    try:
        return Decimal(str(text).strip())
    except (InvalidOperation, ValueError):
        return None


def _fmt(d):
    return f'{d.normalize():f}'


def pick_interval(analyte, gender, age_years):
    qs = ReferenceInterval.objects.filter(analyte=analyte, age_min_years__lte=age_years, age_max_years__gte=age_years)
    # a gender specific interval wins over the generic ALL one
    return qs.filter(gender=gender).first() or qs.filter(gender='ALL').first()


def delta_against_previous(result, value):
    """Compare with the patient's latest earlier result for the analyte inside the analyte's time window."""
    analyte = result.analyte
    if analyte.delta_check_threshold is None:
        return None
    patient = result.specimen.order.patient
    since = timezone.now() - datetime.timedelta(hours=analyte.delta_timeframe_hours)
    prev = (Result.objects.filter(analyte=analyte, specimen__order__patient=patient, numeric_value__isnull=False,
                                  created_at__gte=since).exclude(pk=result.pk).order_by('-created_at').first())
    if prev is None:
        return None
    diff = abs(value - prev.numeric_value)
    return {'previous': str(prev.numeric_value), 'difference': str(diff), 'threshold': str(analyte.delta_check_threshold),
            'failed': diff > analyte.delta_check_threshold}


def classify(result, value):
    """Return the field values to store for a numeric entry. value is a Decimal."""
    patient = result.specimen.order.patient
    iv = pick_interval(result.analyte, patient.gender, patient.age_years)
    out = {'is_abnormal': False, 'is_critical_high': False, 'is_critical_low': False, 'reference_range_display': None}
    if iv:
        if iv.normal_low is not None and iv.normal_high is not None:
            out['reference_range_display'] = f'{_fmt(iv.normal_low)} - {_fmt(iv.normal_high)}'
        elif iv.text_range:
            out['reference_range_display'] = iv.text_range
        out['is_abnormal'] = bool((iv.normal_low is not None and value < iv.normal_low) or (iv.normal_high is not None and value > iv.normal_high))
        out['is_critical_low'] = iv.critical_low is not None and value < iv.critical_low
        out['is_critical_high'] = iv.critical_high is not None and value > iv.critical_high
    return out
