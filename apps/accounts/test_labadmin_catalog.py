from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile
from apps.clinical.models import Patient


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class LabAdminUserTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        self.lab = User.objects.create_user(username='lab', password='x', role='LAB_ADMIN', assigned_branch=self.b)
        self.sup = User.objects.create_user(username='sup', password='x', role='SUPER_ADMIN')
        self.far = User.objects.create_user(username='far', password='x', role='TECHNICIAN', assigned_branch=self.b2)

    def make(self, role, branch=None, **extra):
        return client(self.lab).post('/api/users/', {'username': f'u_{role.lower()}', 'password': 'Passw0rd!x', 'role': role, 'assigned_branch': branch, **extra}, format='json')

    def test_creates_every_role_except_super_admin_in_own_branch(self):
        for role in ('LAB_ADMIN', 'PATHOLOGIST', 'TECHNICIAN', 'TECHNOLOGIST', 'RECEPTIONIST', 'PHLEBOTOMIST', 'FINANCE', 'REFERRING_DOCTOR'):
            r = self.make(role, self.b2.id)  # asks for another branch, must be ignored
            self.assertEqual(r.status_code, 201, (role, r.content))
            self.assertEqual(User.objects.get(username=f'u_{role.lower()}').assigned_branch_id, self.b.id)
        r = self.make('SUPER_ADMIN')
        self.assertEqual(r.status_code, 403)
        self.assertFalse(User.objects.filter(username='u_super_admin').exists())

    def test_cannot_promote_touch_or_see_others(self):
        tech = User.objects.create_user(username='t', password='x', role='TECHNICIAN', assigned_branch=self.b)
        c = client(self.lab)
        self.assertEqual(c.patch(f'/api/users/{tech.id}/', {'role': 'SUPER_ADMIN'}, format='json').status_code, 403)
        self.assertEqual(c.patch(f'/api/users/{self.sup.id}/', {'first_name': 'x'}, format='json').status_code, 404)
        self.assertEqual(c.post(f'/api/users/{self.far.id}/set_password/', {'password': 'Passw0rd!x'}, format='json').status_code, 404)
        self.assertEqual(c.post(f'/api/users/{self.lab.id}/deactivate/').status_code, 400)
        self.assertEqual(c.post(f'/api/users/{tech.id}/deactivate/').status_code, 200)
        self.assertEqual(client(User.objects.create_user(username='rec', password='x', role='RECEPTIONIST', assigned_branch=self.b)).post('/api/users/', {'username': 'x', 'password': 'Passw0rd!x', 'role': 'FINANCE'}, format='json').status_code, 403)


class LabAdminTestCatalogTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.lab = User.objects.create_user(username='lab', password='x', role='LAB_ADMIN', assigned_branch=self.b)
        self.rec = User.objects.create_user(username='rec', password='x', role='RECEPTIONIST', assigned_branch=self.b)
        self.dept = Department.objects.create(name='Chem', code='CHEM')
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b)

    def new_test(self, **kw):
        body = {'code': 'P-NEW', 'name': 'New test', 'department': self.dept.id, 'standard_price': '1000', 'max_discount_percentage': '10', **kw}
        return client(self.lab).post('/api/profiles/', body, format='json')

    def test_lab_admin_adds_a_test_and_must_define_the_discount_ceiling(self):
        self.assertEqual(self.new_test().status_code, 201)
        body = {'code': 'P-X', 'name': 'X', 'department': self.dept.id, 'standard_price': '10'}
        self.assertEqual(client(self.lab).post('/api/profiles/', body, format='json').status_code, 400)
        self.assertEqual(self.new_test(code='P-Y', max_discount_percentage='150').status_code, 400)
        self.assertEqual(self.new_test(code='P-Z', standard_price='-5').status_code, 400)
        self.assertEqual(client(self.rec).post('/api/profiles/', {**body, 'max_discount_percentage': '5'}, format='json').status_code, 403)
        pid = Profile.objects.get(code='P-NEW').id
        self.assertEqual(client(self.lab).patch(f'/api/profiles/{pid}/', {'standard_price': '1200'}, format='json').status_code, 200)

    def order(self, profile, **extra):
        return client(self.rec).post('/api/orders/create_order_with_billing/', {'patient_id': self.p.id, 'profile_ids': [profile.id], **extra}, format='json')

    def test_discount_cannot_exceed_the_test_ceiling(self):
        self.new_test(max_discount_percentage='10')
        prof = Profile.objects.get(code='P-NEW')
        item = lambda pct, amt=None: {'test_items': [{'id': prof.id, 'discount_percent': pct, **({'discount_amount': amt} if amt is not None else {})}]}
        self.assertEqual(self.order(prof, **item(10)).status_code, 201)
        self.assertEqual(self.order(prof, **item(11)).status_code, 400)
        self.assertEqual(self.order(prof, **item(5, 500)).status_code, 400)        # amount above 10% of 1000
        self.assertEqual(self.order(prof, discount_amount=150).status_code, 400)   # bill-level discount above the ceiling
        self.assertEqual(self.order(prof, discount_amount=100).status_code, 201)

    def test_zero_ceiling_means_no_discount_and_client_price_is_ignored(self):
        self.new_test(code='P-ZERO', max_discount_percentage='0')
        prof = Profile.objects.get(code='P-ZERO')
        self.assertEqual(self.order(prof, test_items=[{'id': prof.id, 'discount_percent': 5}]).status_code, 400)
        r = self.order(prof, test_items=[{'id': prof.id, 'price': 1, 'discount_percent': 0}])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Decimal(str(r.json()['gross_amount'])), Decimal('1000'))
