import datetime

from django.test import TestCase

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department
from apps.shifts.models import ShiftRoster
from apps.shifts.rules import validate_shift

MON = datetime.date(2026, 3, 2)  # a Monday


class ShiftRuleTests(TestCase):
    def setUp(self):
        self.branch = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.dept = Department.objects.create(name='Hem', code='HEM')
        self.staff = User.objects.create_user(username='t1', password='x', role='TECHNICIAN', assigned_branch=self.branch)

    def add(self, offset, shift_type):
        return ShiftRoster.objects.create(staff_member=self.staff, branch=self.branch, department=self.dept,
                                          date=MON + datetime.timedelta(days=offset), shift_type=shift_type)

    def test_clean_shift_allowed(self):
        self.assertEqual(validate_shift(self.staff, MON, 'MORNING'), [])

    def test_overlap_rejected(self):
        self.add(0, 'MORNING')
        self.assertTrue(validate_shift(self.staff, MON, 'MORNING'))

    def test_rest_under_12h_rejected(self):
        self.add(0, 'EVENING')  # ends 23:00
        errs = validate_shift(self.staff, MON + datetime.timedelta(days=1), 'MORNING')  # starts 07:00, 8 h rest
        self.assertTrue(any('rest' in e for e in errs))

    def test_night_then_morning_rejected(self):
        self.add(0, 'NIGHT')  # ends 07:00 next day
        self.assertTrue(validate_shift(self.staff, MON + datetime.timedelta(days=1), 'MORNING'))

    def test_seventh_consecutive_day_rejected(self):
        for i in range(6):
            self.add(i, 'MORNING')
        errs = validate_shift(self.staff, MON + datetime.timedelta(days=6), 'MORNING')
        self.assertTrue(any('consecutive' in e for e in errs))

    def test_weekly_hours_cap(self):
        for i in (0, 1, 2, 3, 4, 5):
            self.add(i, 'MORNING')  # 6 x 8 = 48 h
        self.assertTrue(any('48' in e for e in validate_shift(self.staff, MON + datetime.timedelta(days=6), 'EVENING')))

    def test_custom_type_rejected(self):
        self.assertTrue(validate_shift(self.staff, MON, 'CUSTOM'))
