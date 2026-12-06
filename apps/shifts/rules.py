"""Roster rules for page 9. Hard limits: no overlap, 12 h rest, 48 h per ISO week, 6 consecutive days."""
import datetime

from apps.shifts.models import ShiftRoster

START_HOUR = {'MORNING': 7, 'EVENING': 15, 'NIGHT': 23}
SHIFT_HOURS = 8
MIN_REST_HOURS = 12
MAX_WEEK_HOURS = 48
MAX_CONSECUTIVE_DAYS = 6


def window(date, shift_type):
    start = datetime.datetime.combine(date, datetime.time(START_HOUR[shift_type]))
    return start, start + datetime.timedelta(hours=SHIFT_HOURS)


def validate_shift(staff, date, shift_type, exclude_id=None):
    """Return a list of rule violations (empty list means the shift is allowed)."""
    if shift_type not in START_HOUR:
        return [f"Shift type {shift_type} is not schedulable. Use MORNING, EVENING or NIGHT."]
    others = ShiftRoster.objects.filter(
        staff_member=staff, date__range=(date - datetime.timedelta(days=7), date + datetime.timedelta(days=7)))
    if exclude_id:
        others = others.exclude(pk=exclude_id)
    others = list(others)
    errors = []
    new_start, new_end = window(date, shift_type)
    for o in others:
        if o.shift_type not in START_HOUR:
            continue
        s, e = window(o.date, o.shift_type)
        if new_start < e and s < new_end:
            errors.append(f"Overlaps an existing {o.shift_type} shift on {o.date}.")
        else:
            gap = (new_start - e).total_seconds() / 3600 if new_start >= e else (s - new_end).total_seconds() / 3600
            if gap < MIN_REST_HOURS:
                errors.append(f"Only {gap:.0f} h rest against the {o.shift_type} shift on {o.date} (minimum {MIN_REST_HOURS} h).")
    iso = date.isocalendar()[:2]
    week_shifts = [o for o in others if o.date.isocalendar()[:2] == iso] + [None]
    if len(week_shifts) * SHIFT_HOURS > MAX_WEEK_HOURS:
        errors.append(f"Would exceed {MAX_WEEK_HOURS} working hours in ISO week {iso[1]}.")
    days = {o.date for o in others} | {date}
    run, d = 1, date - datetime.timedelta(days=1)
    while d in days:
        run, d = run + 1, d - datetime.timedelta(days=1)
    d = date + datetime.timedelta(days=1)
    while d in days:
        run, d = run + 1, d + datetime.timedelta(days=1)
    if run > MAX_CONSECUTIVE_DAYS:
        errors.append(f"Would make {run} consecutive working days (maximum {MAX_CONSECUTIVE_DAYS}).")
    return errors
