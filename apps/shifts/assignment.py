"""Assign each new order to the phlebotomist, technician and pathologist who are on shift, and hand the work to
the next shift member when a shift is about to end. "On shift" means a published roster whose time window
covers now and who has not clocked out."""
import datetime
from django.db.models import Count
from django.utils import timezone
from apps.accounts.models import User
from apps.compliance.audit import log_action
from apps.shifts.models import ShiftRoster

HANDOVER_MINUTES = 30
HOURS = {'MORNING': (7, 15), 'EVENING': (15, 23), 'NIGHT': (23, 31), 'CUSTOM': (0, 24)}
# order field -> roles that can hold it
ROLES = {'assigned_phlebotomist': ['PHLEBOTOMIST'], 'assigned_technician': ['TECHNICIAN', 'TECHNOLOGIST'], 'assigned_pathologist': ['PATHOLOGIST']}


def window(roster):
    start_h, end_h = HOURS.get(roster.shift_type, HOURS['CUSTOM'])
    midnight = timezone.make_aware(datetime.datetime.combine(roster.date, datetime.time.min))
    return midnight + datetime.timedelta(hours=start_h), midnight + datetime.timedelta(hours=end_h)


def on_shift(branch_id, field, now, department_ids=None):
    """Return [(user, minutes_left)] for people on shift now for this field, longest remaining first."""
    today = timezone.localtime(now).date()
    rosters = (ShiftRoster.objects.filter(branch_id=branch_id, is_published=True, staff_member__is_active=True,
                                          staff_member__role__in=ROLES[field], date__in=[today - datetime.timedelta(days=1), today])
               .exclude(attendance__clock_out_time__isnull=False).select_related('staff_member'))
    found = {}
    for r in rosters:
        start, end = window(r)
        if start <= now < end:
            left = int((end - now).total_seconds() // 60)
            if department_ids and field == 'assigned_technician' and r.department_id not in department_ids:
                left_key = (0, left)
            else:
                left_key = (1, left)
            if r.staff_member_id not in found or left > found[r.staff_member_id][2]:
                found[r.staff_member_id] = (r.staff_member, left_key, left)
    return [(u, k, left) for u, k, left in found.values()]


def open_orders(field, branch_id=None):
    from apps.clinical.models import DiagnosticOrder, OrderStatus, SpecimenStatus
    qs = DiagnosticOrder.objects.all()
    if branch_id:
        qs = qs.filter(branch_id=branch_id)
    if field == 'assigned_phlebotomist':
        return qs.filter(specimens__status=SpecimenStatus.PENDING_DRAW).distinct()
    if field == 'assigned_technician':
        return qs.filter(status__in=[OrderStatus.ORDERED, OrderStatus.COLLECTED, OrderStatus.IN_PROCESS])
    return qs.filter(security_code__isnull=True).exclude(status__in=[OrderStatus.DELIVERED, OrderStatus.CANCELLED])


def _load(field, branch_id):
    rows = open_orders(field, branch_id).exclude(**{field: None}).values(field).annotate(n=Count('id', distinct=True))
    return {r[field]: r['n'] for r in rows}


def pick(branch_id, field, now, exclude=None, department_ids=None, need_minutes=HANDOVER_MINUTES):
    """Best person: prefers enough time left, the right department (technicians), then the lightest load."""
    people = [p for p in on_shift(branch_id, field, now, department_ids) if p[0].id != exclude]
    if not people:
        return None
    load = _load(field, branch_id)
    people.sort(key=lambda p: (p[2] < need_minutes, -p[1][0], load.get(p[0].id, 0), -p[2]))
    return people[0][0]


def order_department_ids(order):
    return set(order.specimens.values_list('department_id', flat=True))


def assign_order(order, now=None):
    """Fill every empty assignment on a new order. Returns {field: user or None}."""
    now = now or timezone.now()
    out = {}
    for field in ROLES:
        who = pick(order.branch_id, field, now, department_ids=order_department_ids(order))
        if who:
            setattr(order, field, who)
        out[field] = who
    order.save(update_fields=list(ROLES))
    return out


def reassign_due(now=None):
    """Move open work off people whose shift is ending or over, and fill unassigned work. Returns the number of changes."""
    from apps.clinical.models import DiagnosticOrder
    now = now or timezone.now()
    changed = 0
    for field in ROLES:
        for order in open_orders(field).select_related(field):
            current = getattr(order, field)
            if current:
                mine = [p for p in on_shift(order.branch_id, field, now) if p[0].id == current.id]
                if mine and mine[0][2] >= HANDOVER_MINUTES:
                    continue
            new = pick(order.branch_id, field, now, exclude=current.id if current else None, department_ids=order_department_ids(order))
            if not new or (current and [p for p in on_shift(order.branch_id, field, now) if p[0].id == new.id][0][2] < HANDOVER_MINUTES):
                continue  # nobody better is available yet, try again on the next run
            DiagnosticOrder.objects.filter(pk=order.pk).update(**{field: new})
            log_action(None, 'order.reassigned', order, {'field': field, 'from': current.username if current else None, 'to': new.username})
            changed += 1
    return changed


def name_of(user):
    return (user.get_full_name() or user.username) if user else None
