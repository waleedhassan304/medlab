from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile
from apps.clinical.models import DiagnosticOrder, Patient
from apps.clinical.numbering import create_numbered_order


class NumberingTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b)

    def test_numbers_are_unique_and_follow_the_id(self):
        a, na = create_numbered_order(patient=self.p, branch=self.b)
        b, nb = create_numbered_order(patient=self.p, branch=self.b)
        self.assertNotEqual(a.order_number, b.order_number)
        self.assertEqual((na, nb), (10000 + a.id, 10000 + b.id))
        self.assertTrue(a.order_number.startswith(f'ORD-{timezone.now().year}-'))

    def test_skips_a_number_already_used_by_the_old_scheme(self):
        nxt = DiagnosticOrder.objects.count() + 1
        taken = f'ORD-{timezone.now().year}-{10000 + nxt + 1}'
        DiagnosticOrder.objects.create(order_number=taken, patient=self.p, branch=self.b)
        order, n = create_numbered_order(patient=self.p, branch=self.b)
        self.assertNotEqual(order.order_number, taken)
        self.assertEqual(DiagnosticOrder.objects.filter(order_number=order.order_number).count(), 1)


class ProfilePolicyTests(TestCase):
    def test_discount_ceiling_hidden_from_doctors_and_patients_only(self):
        dept = Department.objects.create(name='Hem', code='HEM')
        Profile.objects.create(code='CBC', name='CBC', department=dept, standard_price=800, max_discount_percentage=12)
        for role, expect in (('REFERRING_DOCTOR', False), ('PATIENT', False), ('RECEPTIONIST', True), ('SUPER_ADMIN', True)):
            u = User.objects.create_user(username=role.lower(), password='x', role=role)
            c = APIClient()
            c.force_authenticate(u)
            row = c.get('/api/profiles/').json()['results'][0]
            self.assertEqual('max_discount_percentage' in row, expect, role)


class MrNumberTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')

    def test_new_patient_after_a_deletion_does_not_collide(self):
        a = Patient.objects.create(full_name='A', gender='M', phone_number='1', registered_branch=self.b)
        b = Patient.objects.create(full_name='B', gender='M', phone_number='2', registered_branch=self.b)
        a.delete()
        c = Patient.objects.create(full_name='C', gender='M', phone_number='3', registered_branch=self.b)
        self.assertEqual(len({b.mr_number, c.mr_number}), 2)
        self.assertTrue(c.mr_number.startswith('MR-'))

    def test_explicit_number_is_kept(self):
        p = Patient.objects.create(full_name='X', gender='M', phone_number='1', mr_number='MR-LEGACY', registered_branch=self.b)
        self.assertEqual(p.mr_number, 'MR-LEGACY')
