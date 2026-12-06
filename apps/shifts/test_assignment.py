import datetime
from django.test import TestCase
from django.utils import timezone
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department
from apps.clinical.models import DiagnosticOrder, Patient
from apps.clinical.numbering import create_numbered_order
from apps.shifts.assignment import assign_order, reassign_due
from apps.shifts.models import ShiftAttendance, ShiftRoster


def at(hour, minute=0, date=None):
    d = date or timezone.localdate()
    return timezone.make_aware(datetime.datetime.combine(d, datetime.time(hour, minute)))


class AssignmentTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.dept = Department.objects.create(name='Chem', code='CHEM')
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b)

    def staff(self, name, role, shift, **kw):
        u = User.objects.create_user(username=name, password='x', role=role, assigned_branch=self.b)
        r = ShiftRoster.objects.create(staff_member=u, branch=self.b, department=self.dept, date=timezone.localdate(), shift_type=shift, **kw)
        return u, r

    def order(self):
        o, _ = create_numbered_order(patient=self.p, branch=self.b)
        return o

    def test_order_goes_to_people_on_shift_only(self):
        morning, _ = self.staff('m', 'TECHNICIAN', 'MORNING')
        self.staff('e', 'TECHNICIAN', 'EVENING')
        ph, _ = self.staff('ph', 'PHLEBOTOMIST', 'MORNING')
        pa, _ = self.staff('pa', 'PATHOLOGIST', 'MORNING')
        o = self.order()
        assign_order(o, now=at(9))
        o.refresh_from_db()
        self.assertEqual((o.assigned_technician, o.assigned_phlebotomist, o.assigned_pathologist), (morning, ph, pa))

    def test_nobody_on_shift_leaves_it_unassigned(self):
        self.staff('e', 'TECHNICIAN', 'EVENING')
        o = self.order()
        assign_order(o, now=at(9))
        o.refresh_from_db()
        self.assertIsNone(o.assigned_technician)

    def test_clocked_out_staff_are_skipped_and_load_is_balanced(self):
        a, ra = self.staff('a', 'TECHNICIAN', 'MORNING')
        b, _ = self.staff('b', 'TECHNICIAN', 'MORNING')
        ShiftAttendance.objects.create(roster=ra, clock_in_time=at(7), clock_out_time=at(8))
        o1, o2 = self.order(), self.order()
        assign_order(o1, now=at(9)); assign_order(o2, now=at(9))
        o1.refresh_from_db(); o2.refresh_from_db()
        self.assertEqual((o1.assigned_technician, o2.assigned_technician), (b, b))

    def test_work_moves_to_the_next_shift_before_the_current_one_ends(self):
        morning, _ = self.staff('m', 'TECHNICIAN', 'MORNING')
        evening, _ = self.staff('e', 'TECHNICIAN', 'EVENING')
        o = self.order()
        DiagnosticOrder.objects.filter(pk=o.pk).update(assigned_technician=morning)
        self.assertEqual(reassign_due(now=at(10)), 0)           # plenty of time left
        self.assertEqual(reassign_due(now=at(14, 45)), 0)       # evening has not started, nobody to hand to
        o.refresh_from_db(); self.assertEqual(o.assigned_technician, morning)
        # morning ends 15:00, evening starts 15:00, so at 15:00 the morning tech is off shift and evening takes it
        self.assertEqual(reassign_due(now=at(15, 1)), 1)
        o.refresh_from_db(); self.assertEqual(o.assigned_technician, evening)

    def test_pathologist_handover_with_overlapping_shifts(self):
        old, _ = self.staff('old', 'PATHOLOGIST', 'MORNING')
        new, _ = self.staff('new', 'PATHOLOGIST', 'CUSTOM')  # all day, so it overlaps and has time left
        o = self.order()
        DiagnosticOrder.objects.filter(pk=o.pk).update(assigned_pathologist=old)
        self.assertEqual(reassign_due(now=at(14, 40)), 1)
        o.refresh_from_db(); self.assertEqual(o.assigned_pathologist, new)


    def test_handover_is_visible_in_the_order_history(self):
        from rest_framework.test import APIClient
        old, _ = self.staff('old', 'PATHOLOGIST', 'MORNING')
        new, _ = self.staff('new', 'PATHOLOGIST', 'CUSTOM')
        admin = User.objects.create_user(username='adm', password='x', role='LAB_ADMIN', assigned_branch=self.b)
        o = self.order()
        DiagnosticOrder.objects.filter(pk=o.pk).update(assigned_pathologist=old)
        reassign_due(now=at(14, 40))
        c = APIClient(); c.force_authenticate(admin)
        row = c.get(f'/api/patients/{self.p.id}/history/').json()['orders'][0]
        self.assertEqual(row['assigned_pathologist_name'] or '', new.get_full_name())
        self.assertEqual([(h['role'], h['from'], h['to']) for h in row['assignment_history']], [('pathologist', 'old', 'new')])
