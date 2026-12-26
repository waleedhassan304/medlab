from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department, Profile
from apps.clinical.models import DiagnosticOrder, OrderStatus, Patient, Result, Specimen


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class RoleFlowTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.doc = User.objects.create_user(username='doc', password='x', role='REFERRING_DOCTOR', assigned_branch=self.b)
        self.pu = User.objects.create_user(username='pat', password='x', role='PATIENT')
        self.me = Patient.objects.create(full_name='Me', gender='M', phone_number='1', registered_branch=self.b, user_account=self.pu)
        self.other = Patient.objects.create(full_name='Other', gender='F', phone_number='2', cnic='35202', registered_branch=self.b)
        d = Department.objects.create(name='Chem', code='CHEM')
        self.prof = Profile.objects.create(code='G', name='G', department=d, standard_price=500)
        self.o = DiagnosticOrder.objects.create(order_number='O1', patient=self.me, branch=self.b, referring_doctor=self.doc, status=OrderStatus.VERIFIED)
        sp = Specimen.objects.create(barcode='BC1', order=self.o, department=d)
        Result.objects.create(specimen=sp, analyte=Analyte.objects.create(code='A', name='A', department=d), measured_value='9', is_critical_high=True)

    def test_patient_cannot_find_other_patients(self):
        c = client(self.pu)
        self.assertEqual(c.get('/api/patients/search/', {'q': self.other.mr_number}).json(), [])
        self.assertEqual(c.get('/api/patients/search/', {'q': '35202'}).json(), [])

    def test_unreleased_results_hidden_from_patient_and_doctor(self):
        for u in (self.pu, self.doc):
            c = client(u)
            self.assertEqual(c.get('/api/results/').json()['count'], 0)
            row = c.get(f'/api/orders/{self.o.id}/').json()['specimens'][0]['results'][0]
            self.assertEqual((row['measured_value'], row['is_critical_high']), ('', False))
        DiagnosticOrder.objects.update(status=OrderStatus.DELIVERED)
        self.assertEqual(client(self.pu).get('/api/results/').json()['count'], 1)

    def test_doctor_cannot_edit_orders_or_take_money(self):
        c = client(self.doc)
        self.assertEqual(c.patch(f'/api/orders/{self.o.id}/', {'status': 'DELIVERED'}, format='json').status_code, 403)
        body = {'patient_name': 'Other', 'phone': '2', 'gender': 'F', 'profile_ids': [self.prof.id], 'cash_paid': 500, 'patient_id': self.me.id}
        self.assertEqual(c.post('/api/orders/create_order_with_billing/', body, format='json').status_code, 400)  # no age
        r = c.post('/api/orders/create_order_with_billing/', {**body, 'age': 30}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['dues_amount'], 500.0)
        self.assertEqual(DiagnosticOrder.objects.get(order_number=r.json()['order_number']).patient_id, self.other.id)
        self.me.refresh_from_db()
        self.assertEqual(self.me.full_name, 'Me')

    def test_self_registered_account_is_not_offered_as_a_duplicate(self):
        rec = User.objects.create_user(username='rec', password='x', role='RECEPTIONIST', assigned_branch=self.b)
        r = client(rec).post('/api/patients/', {'full_name': 'Me', 'gender': 'M', 'phone_number': '1'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
