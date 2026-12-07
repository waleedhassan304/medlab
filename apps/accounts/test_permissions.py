from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.clinical.models import Patient, DiagnosticOrder
from apps.compliance.models import AuditLog

ROLES = ['SUPER_ADMIN', 'LAB_ADMIN', 'FINANCE', 'RECEPTIONIST', 'TECHNICIAN', 'TECHNOLOGIST',
         'PATHOLOGIST', 'PHLEBOTOMIST', 'REFERRING_DOCTOR', 'PATIENT']

# Expected GET status per role per endpoint (200 allowed, 403 blocked).
EXPECTED = {
    'users': {'SUPER_ADMIN': 200, 'LAB_ADMIN': 200, 'FINANCE': 200, 'RECEPTIONIST': 200, 'TECHNICIAN': 200,
              'TECHNOLOGIST': 200, 'PATHOLOGIST': 200, 'PHLEBOTOMIST': 200, 'REFERRING_DOCTOR': 403, 'PATIENT': 403},
    'invoices': {'SUPER_ADMIN': 200, 'LAB_ADMIN': 200, 'FINANCE': 200, 'RECEPTIONIST': 200, 'TECHNICIAN': 403,
                 'TECHNOLOGIST': 403, 'PATHOLOGIST': 403, 'PHLEBOTOMIST': 403, 'REFERRING_DOCTOR': 403, 'PATIENT': 200},
    'commissions': {'SUPER_ADMIN': 200, 'LAB_ADMIN': 200, 'FINANCE': 200, 'RECEPTIONIST': 403, 'TECHNICIAN': 403,
                    'TECHNOLOGIST': 403, 'PATHOLOGIST': 403, 'PHLEBOTOMIST': 403, 'REFERRING_DOCTOR': 200, 'PATIENT': 403},
    'audit-log': {'SUPER_ADMIN': 200, 'LAB_ADMIN': 403, 'FINANCE': 403, 'RECEPTIONIST': 403, 'TECHNICIAN': 403,
                  'TECHNOLOGIST': 403, 'PATHOLOGIST': 403, 'PHLEBOTOMIST': 403, 'REFERRING_DOCTOR': 403, 'PATIENT': 403},
    'shifts': {'SUPER_ADMIN': 200, 'LAB_ADMIN': 200, 'FINANCE': 403, 'RECEPTIONIST': 403, 'TECHNICIAN': 200,
               'TECHNOLOGIST': 200, 'PATHOLOGIST': 403, 'PHLEBOTOMIST': 403, 'REFERRING_DOCTOR': 403, 'PATIENT': 403},
}


class PermissionBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='Branch 1', city='Lahore', address='a', phone='1')
        cls.b2 = Branch.objects.create(code='B2', name='Branch 2', city='Lahore', address='a', phone='2')
        cls.users = {}
        for role in ROLES:
            cls.users[role] = User.objects.create_user(username=role.lower(), password='MedLab2026!', role=role,
                                                       assigned_branch=cls.b1)

    def client_for(self, role):
        c = APIClient()
        c.force_authenticate(self.users[role])
        return c


class RoleMatrixTests(PermissionBase):
    def test_anonymous_blocked(self):
        for ep in ('patients', 'orders', 'users', 'invoices', 'audit-log'):
            self.assertIn(APIClient().get(f'/api/{ep}/').status_code, (401, 403), ep)

    def test_role_matrix(self):
        for ep, roles in EXPECTED.items():
            for role, code in roles.items():
                got = self.client_for(role).get(f'/api/{ep}/').status_code
                self.assertEqual(got, code, f'{role} GET {ep}')

    def test_non_admin_cannot_write_users(self):
        r = self.client_for('RECEPTIONIST').post('/api/users/', {'username': 'x', 'role': 'TECHNICIAN'}, format='json')
        self.assertEqual(r.status_code, 403)


class ScopeTests(PermissionBase):
    def test_branch_scope_hides_other_branch_patient(self):
        mine = Patient.objects.create(full_name='Mine', gender='M', phone_number='1', registered_branch=self.b1)
        other = Patient.objects.create(full_name='Other', gender='M', phone_number='2', registered_branch=self.b2)
        c = self.client_for('RECEPTIONIST')
        ids = [p['id'] for p in c.get('/api/patients/').json()['results']]
        self.assertIn(mine.id, ids)
        self.assertNotIn(other.id, ids)
        self.assertEqual(c.get(f'/api/patients/{other.id}/').status_code, 404)

    def test_doctor_sees_only_own_orders(self):
        p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b1)
        other_doc = User.objects.create_user(username='doc2', password='x', role='REFERRING_DOCTOR', assigned_branch=self.b1)
        DiagnosticOrder.objects.create(order_number='O1', patient=p, branch=self.b1, referring_doctor=self.users['REFERRING_DOCTOR'])
        DiagnosticOrder.objects.create(order_number='O2', patient=p, branch=self.b1, referring_doctor=other_doc)
        nums = [o['order_number'] for o in self.client_for('REFERRING_DOCTOR').get('/api/orders/').json()['results']]
        self.assertEqual(nums, ['O1'])


class SuperAdminTests(PermissionBase):
    def test_last_super_admin_cannot_be_demoted_or_deactivated(self):
        c = self.client_for('SUPER_ADMIN')
        uid = self.users['SUPER_ADMIN'].id
        self.assertEqual(c.patch(f'/api/users/{uid}/', {'role': 'LAB_ADMIN'}, format='json').status_code, 400)
        self.assertEqual(c.post(f'/api/users/{uid}/deactivate/').status_code, 400)
        self.assertEqual(c.delete(f'/api/users/{uid}/').status_code, 400)

    def test_create_user_audited_without_password(self):
        r = self.client_for('SUPER_ADMIN').post('/api/users/', {
            'username': 'newtech', 'role': 'TECHNICIAN', 'password': 'LongEnough1!', 'assigned_branch': self.b1.id}, format='json')
        self.assertEqual(r.status_code, 201)
        entry = AuditLog.objects.get(action='user.create')
        self.assertNotIn('LongEnough1!', str(entry.detail))
        self.assertTrue(User.objects.get(username='newtech').check_password('LongEnough1!'))

    def test_audit_log_is_immutable(self):
        e = AuditLog.objects.create(action='x')
        with self.assertRaises(PermissionError):
            e.action = 'y'
            e.save()
        with self.assertRaises(PermissionError):
            e.delete()

    def test_login_returns_real_token(self):
        r = APIClient().post('/api/auth/login/', {'username': 'super_admin', 'password': 'MedLab2026!'}, format='json')
        self.assertEqual(r.status_code, 200)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + r.json()['token'])
        me = c.get('/api/auth/me/')
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()['role'], 'SUPER_ADMIN')
        self.assertTrue(AuditLog.objects.filter(action='auth.login').exists())

    def test_pnl_roles(self):
        self.assertEqual(self.client_for('SUPER_ADMIN').get('/api/reports/consolidated-pnl/').status_code, 200)
        self.assertEqual(self.client_for('RECEPTIONIST').get('/api/reports/consolidated-pnl/').status_code, 403)


    def test_super_admin_dashboard_follows_the_branch_picker(self):
        from apps.clinical.models import Patient
        b1 = Branch.objects.create(code='K1', name='K1', city='L', address='a', phone='1')
        b2 = Branch.objects.create(code='K2', name='K2', city='L', address='a', phone='2')
        Patient.objects.create(full_name='A', gender='M', phone_number='1', registered_branch=b1)
        Patient.objects.create(full_name='B', gender='M', phone_number='2', registered_branch=b2)
        Patient.objects.create(full_name='C', gender='M', phone_number='3', registered_branch=b2)
        sup = User.objects.create_user(username='kpi_sup', password='x', role='SUPER_ADMIN')
        c = APIClient(); c.force_authenticate(sup)
        total = c.get('/api/dashboard/stats/').json()['total_patients']
        self.assertEqual(c.get(f'/api/dashboard/stats/?branch={b2.id}').json()['total_patients'], 2)
        self.assertEqual(c.get(f'/api/dashboard/stats/?branch={b1.id}').json()['total_patients'], 1)
        self.assertGreaterEqual(total, 3)
