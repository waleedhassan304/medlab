"""Calibration lockout. A department with registered equipment can only take results while one unit is calibrated."""
from django.utils import timezone
from apps.compliance.models import Equipment


def calibration_lock(branch, department):
    """Return a message when result entry must be blocked, else None. No equipment registered means no lock."""
    units = list(Equipment.objects.filter(branch=branch, department=department, is_active=True))
    if not units:
        return None
    today = timezone.localdate()
    for e in units:
        c = e.calibrations.order_by('-performed_at', '-id').first()
        if c and c.passed and c.next_due >= today:
            return None
    return f'No calibrated instrument for {department.name}. Calibrate one before entering results.'
