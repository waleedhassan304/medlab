import datetime
import io
import zipfile
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department
from apps.compliance.equipment import calibration_lock
from apps.compliance.models import Equipment, StaffCredential


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class HubTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        self.dept = Department.objects.create(name='Chem', code='CHEM')
        self.admin = User.objects.create_user(username='adm', password='x', role='LAB_ADMIN', assigned_branch=self.b)
        self.tech = User.objects.create_user(username='tech', password='x', role='TECHNICIAN', assigned_branch=self.b)
        self.other = User.objects.create_user(username='oth', password='x', role='LAB_ADMIN', assigned_branch=self.b2)

    def make_eq(self):
        r = client(self.admin).post('/api/equipment/', {'department': self.dept.id, 'name': 'Cobas', 'serial_number': 'S1'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()['id']

    def test_no_equipment_means_no_lock(self):
        self.assertIsNone(calibration_lock(self.b, self.dept))

    def test_lock_until_a_passing_calibration(self):
        eid = self.make_eq()
        self.assertIsNotNone(calibration_lock(self.b, self.dept))
        due = (timezone.localdate() + datetime.timedelta(days=30)).isoformat()
        client(self.tech).post(f'/api/equipment/{eid}/calibrate/', {'passed': False, 'next_due': due}, format='json')
        self.assertIsNotNone(calibration_lock(self.b, self.dept))
        client(self.tech).post(f'/api/equipment/{eid}/calibrate/', {'passed': True, 'next_due': due}, format='json')
        self.assertIsNone(calibration_lock(self.b, self.dept))

    def test_overdue_calibration_locks(self):
        eid = self.make_eq()
        past = (timezone.localdate() - datetime.timedelta(days=1)).isoformat()
        client(self.tech).post(f'/api/equipment/{eid}/calibrate/', {'passed': True, 'next_due': past}, format='json')
        self.assertIsNotNone(calibration_lock(self.b, self.dept))

    def test_technician_cannot_register_equipment_and_other_branch_cannot_see_it(self):
        self.assertEqual(client(self.tech).post('/api/equipment/', {'department': self.dept.id, 'name': 'X', 'serial_number': 'S9'}, format='json').status_code, 403)
        self.make_eq()
        self.assertEqual(len(client(self.other).get('/api/equipment/').json()['results']), 0)

    def test_sop_acknowledgement_is_once_per_user(self):
        sid = client(self.admin).post('/api/sops/', {'title': 'Hand hygiene', 'version': '1', 'body': 'Wash.'}, format='json').json()['id']
        for _ in range(2):
            self.assertEqual(client(self.tech).post(f'/api/sops/{sid}/acknowledge/').status_code, 200)
        row = client(self.tech).get(f'/api/sops/{sid}/').json()
        self.assertTrue(row['acknowledged'])
        self.assertEqual(row['ack_count'], 1)

    def test_credentials_are_branch_scoped_and_expired_ones_fail_readiness(self):
        past = (timezone.localdate() - datetime.timedelta(days=2)).isoformat()
        self.assertEqual(client(self.other).post('/api/credentials/', {'user': self.tech.id, 'title': 'BLS', 'expiry_date': past}, format='json').status_code, 400)
        self.assertEqual(client(self.admin).post('/api/credentials/', {'user': self.tech.id, 'title': 'BLS', 'expiry_date': past}, format='json').status_code, 201)
        checks = client(self.admin).get('/api/reports/phc-readiness/').json()['checks']
        self.assertEqual([c['status'] for c in checks if c['standard'] == 'Staff credentials in date'], ['Non-compliant'])

    def test_audit_bundle_is_a_zip_with_all_parts(self):
        r = client(self.admin).get('/api/reports/phc-readiness/bundle/')
        self.assertEqual(r.status_code, 200)
        names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
        self.assertEqual(sorted(names), ['credentials.json', 'equipment.json', 'incidents.json', 'readiness.json', 'sop_acknowledgements.json', 'staff.json'])
