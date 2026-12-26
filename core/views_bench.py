"""Technician pages 19, 20, 22 and 26: shift clock in and out, active shift dashboard, worklist."""
import datetime

from django.db import models
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.shifts.assignment import name_of
from apps.accounts.permissions import RoleAccess, BENCH, is_super
from apps.clinical.models import Result, Specimen, SpecimenStatus
from apps.compliance.audit import log_action
from apps.compliance.models import AuditLog, CriticalNotification, QualityControlRun
from apps.shifts.models import ShiftAttendance, ShiftRoster
from apps.shifts.rules import SHIFT_HOURS, window

BENCH_ROLES = ['SUPER_ADMIN', 'LAB_ADMIN', *BENCH]
CLOCK_IN_EARLY_MIN = 30
CLOCK_IN_LATE_MIN = 60
LATE_GRACE_MIN = 5
STAT_TARGET_MIN = 60


class BenchView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = BENCH_ROLES
    write_roles = BENCH_ROLES

    @staticmethod
    def branch_id(request):
        if not request.user.assigned_branch_id and not is_super(request.user):
            raise PermissionDenied('Your account has no branch.')
        return request.user.assigned_branch_id

    def scoped_specimens(self, request):
        qs = Specimen.objects.all()
        bid = self.branch_id(request)
        return qs.filter(order__branch_id=bid) if bid else qs


def now_local():
    return timezone.localtime(timezone.now()).replace(tzinfo=None)


def current_roster(user, grace_after=datetime.timedelta(0)):
    """Published roster entry that is active now or about to start, searched over yesterday and today."""
    today = timezone.localdate()
    now = now_local()
    best = None
    for r in ShiftRoster.objects.filter(staff_member=user, is_published=True,
                                        date__in=[today - datetime.timedelta(days=1), today]).select_related('department'):
        if r.shift_type not in ('MORNING', 'EVENING', 'NIGHT'):
            continue
        start, end = window(r.date, r.shift_type)
        if start - datetime.timedelta(minutes=CLOCK_IN_EARLY_MIN) <= now <= end + grace_after:
            best = r
            break
    return best


class MyShiftView(BenchView):
    """Page 19: today's rostered shift and attendance state."""

    def get(self, request):
        r = current_roster(request.user)
        if not r:
            return Response({'roster': None, 'message': 'No published shift for you right now.'})
        att = ShiftAttendance.objects.filter(roster=r).first()
        start, end = window(r.date, r.shift_type)
        return Response({
            'roster': {'id': r.id, 'date': r.date, 'shift_type': r.shift_type, 'bench_name': r.bench_name,
                       'department': r.department.name, 'start': start, 'end': end},
            'clock_in_time': att.clock_in_time if att else None,
            'clock_out_time': att.clock_out_time if att else None,
            'is_late': att.is_late if att else False,
        })


class ClockInView(BenchView):
    def post(self, request):
        r = current_roster(request.user)
        if not r:
            return Response({'error': 'You have no published shift to clock in to.'}, status=status.HTTP_400_BAD_REQUEST)
        start, _ = window(r.date, r.shift_type)
        now = now_local()
        if now < start - datetime.timedelta(minutes=CLOCK_IN_EARLY_MIN):
            return Response({'error': f'Clock-in opens {CLOCK_IN_EARLY_MIN} minutes before the shift.'}, status=status.HTTP_400_BAD_REQUEST)
        if now > start + datetime.timedelta(minutes=CLOCK_IN_LATE_MIN):
            return Response({'error': 'Clock-in window has closed. Ask the Lab Administrator to approve a late clock-in.'}, status=status.HTTP_400_BAD_REQUEST)
        att, created = ShiftAttendance.objects.get_or_create(roster=r)
        if att.clock_in_time:
            return Response({'error': 'Already clocked in.'}, status=status.HTTP_409_CONFLICT)
        att.clock_in_time = timezone.now()
        att.is_late = now > start + datetime.timedelta(minutes=LATE_GRACE_MIN)
        att.save()
        log_action(request, 'shift.clock_in', r, {'late': att.is_late})
        return Response({'status': 'SUCCESS', 'is_late': att.is_late, 'clock_in_time': att.clock_in_time})


class ClockOutView(BenchView):
    """Page 26: needs handover notes, no open QC reject, and no unnotified critical result unless handed over."""

    def post(self, request):
        r = current_roster(request.user, grace_after=datetime.timedelta(hours=4))
        att = ShiftAttendance.objects.filter(roster=r).first() if r else None
        if not att or not att.clock_in_time:
            return Response({'error': 'You are not clocked in.'}, status=status.HTTP_400_BAD_REQUEST)
        if att.clock_out_time:
            return Response({'error': 'Already clocked out.'}, status=status.HTTP_409_CONFLICT)
        notes = str(request.data.get('handover_notes', '')).strip()
        if not notes:
            return Response({'error': 'Handover notes are required to clock out.'}, status=status.HTTP_400_BAD_REQUEST)
        open_qc = open_qc_rejects()
        if open_qc:
            return Response({'error': f'{open_qc} QC reject(s) have no corrective action. Record it before clocking out.'}, status=status.HTTP_409_CONFLICT)
        crit = unnotified_criticals(self.branch_id(request)).count()
        if crit and not request.data.get('handover_critical_accepted'):
            return Response({'error': f'{crit} critical result(s) not yet notified. Notify them or hand over explicitly.', 'critical_open': crit}, status=status.HTTP_409_CONFLICT)
        now = timezone.now()
        _, end = window(r.date, r.shift_type)
        over = (now_local() - end).total_seconds() / 3600
        att.clock_out_time = now
        att.handover_notes = notes[:2000]
        att.overtime_hours = round(max(over, 0), 2)
        att.save()
        log_action(request, 'shift.clock_out', r, {'overtime_hours': float(att.overtime_hours)})
        return Response({'status': 'SUCCESS', 'overtime_hours': float(att.overtime_hours)})


def open_qc_rejects():
    since = timezone.now() - datetime.timedelta(hours=24)
    return QualityControlRun.objects.filter(is_in_control=False, created_at__gte=since).filter(
        models.Q(corrective_action__isnull=True) | models.Q(corrective_action='')).count()


def unnotified_criticals(branch_id):
    qs = Result.objects.filter(models.Q(is_critical_high=True) | models.Q(is_critical_low=True), critical_notifications__isnull=True).exclude(specimen__status=SpecimenStatus.REJECTED)
    return qs.filter(specimen__order__branch_id=branch_id) if branch_id else qs


def target_minutes(order):
    mins = [p.turnaround_minutes for p in order.profiles.all()] or [120]
    t = min(mins)
    return min(t, STAT_TARGET_MIN) if order.priority == 'STAT' else t


class WorklistView(BenchView):
    """Page 22."""

    def get(self, request):
        now = timezone.now()
        qs = self.scoped_specimens(request).filter(status=SpecimenStatus.RECEIVED_BENCH, order__status__in=['ORDERED', 'COLLECTED', 'IN_PROCESS']).select_related(
            'order__patient', 'department').prefetch_related('order__profiles', 'results')
        qs = list(qs)
        returned = {}  # order id -> latest pathologist reason
        for log in AuditLog.objects.filter(action='order.return', entity_id__in=[str(s.order_id) for s in qs]).order_by('created_at'):
            returned[log.entity_id] = log.detail.get('reason')
        rows = []
        for s in qs:
            o = s.order
            started = s.collected_at or o.created_at
            elapsed = int((now - started).total_seconds() // 60)
            target = target_minutes(o)
            results = list(s.results.all())
            pending = [x for x in results if not (x.measured_value or '').strip()]
            rows.append({
                'specimen_id': s.id, 'barcode': s.barcode, 'priority': o.priority, 'mr_number': o.patient.mr_number,
                'returned_reason': returned.get(str(o.id)), 'patient': o.patient.full_name, 'age': o.patient.age_years, 'sex': o.patient.gender,
                'profiles': [p.name for p in o.profiles.all()], 'department': s.department.name,
                'assigned_technician': name_of(o.assigned_technician), 'mine': o.assigned_technician_id == request.user.id,
                'order_id': o.id, 'order_number': o.order_number, 'target_minutes': target, 'elapsed_minutes': elapsed,
                'overdue': elapsed > target, 'result_count': len(results), 'pending_results': len(pending),
                'state': 'Results pending' if pending or not results else 'Ready for verification',
            })
        order = {'STAT': 0, 'URGENT': 1, 'ROUTINE': 2}
        rows.sort(key=lambda r: (order.get(r['priority'], 3), -r['elapsed_minutes']))
        return Response({'count': len(rows), 'rows': rows})


class BenchDashboardView(BenchView):
    """Page 20."""

    def get(self, request):
        sp = self.scoped_specimens(request)
        now = timezone.now()
        stat_rows = []
        for s in sp.filter(order__priority='STAT').exclude(status__in=[SpecimenStatus.REJECTED, SpecimenStatus.PROCESSED]).select_related('order__patient').prefetch_related('order__profiles')[:10]:
            started = s.collected_at or s.order.created_at
            left = target_minutes(s.order) - int((now - started).total_seconds() // 60)
            stat_rows.append({'barcode': s.barcode, 'patient': s.order.patient.full_name, 'minutes_remaining': left, 'status': s.status})
        stat_rows.sort(key=lambda r: r['minutes_remaining'])
        roster = current_roster(request.user)
        today_qc = QualityControlRun.objects.filter(created_at__date=timezone.localdate())
        return Response({
            'shift': {'shift_type': roster.shift_type, 'bench_name': roster.bench_name} if roster else None,
            'awaiting_accession': sp.filter(status=SpecimenStatus.COLLECTED).count(),
            'on_bench': sp.filter(status=SpecimenStatus.RECEIVED_BENCH).count(),
            'rejected_today': sp.filter(status=SpecimenStatus.REJECTED, order__created_at__date=timezone.localdate()).count(),
            'stat_queue': stat_rows,
            'unnotified_criticals': unnotified_criticals(self.branch_id(request)).count(),
            'qc_runs_today': today_qc.count(), 'qc_rejects_open': open_qc_rejects(),
        })
