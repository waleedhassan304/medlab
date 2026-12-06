from celery import shared_task
from apps.shifts.assignment import reassign_due


@shared_task
def reassign_shift_work():
    """Every 5 minutes: hand open work to the next shift member when a shift is about to end."""
    return reassign_due()
