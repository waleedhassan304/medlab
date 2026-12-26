from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department, Profile
from apps.clinical.models import DiagnosticOrder, OrderStatus, Patient, Result, Specimen, SpecimenStatus


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class FlowTests(TestCase):
    def setUp(self):
        b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        mk = lambda n, r: User.objects.create_user(username=n, password='x', role=r, assigned_branch=b)
        self.tech, self.path, self.rec = mk('t', 'TECHNICIAN'), mk('pa', 'PATHOLOGIST'), mk('r', 'RECEPTIONIST')
        d = Department.objects.create(name='Chem', code='CHEM')
        self.prof = Profile.objects.create(code='GLU', name='Glucose', department=d, standard_price=450)
        self.an = Analyte.objects.create(code='G', name='Glucose', department=d, profile=self.prof)
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=b)

    def order(self, cash=450):
        return client(self.rec).post('/api/orders/create_order_with_billing/', {'patient_id': self.p.id, 'profile_ids': [self.prof.id], 'cash_paid': cash}, format='json')

    def test_overpayment_is_rejected_and_nothing_is_saved(self):
        self.assertEqual(self.order(cash=2000).status_code, 400)
        self.assertEqual(DiagnosticOrder.objects.count(), 0)

    def test_redraw_can_be_entered_verified_and_returned(self):
        self.assertEqual(self.order().status_code, 201)
        o = DiagnosticOrder.objects.get()
        sp = o.specimens.get()
        t = client(self.tech)
        verify = lambda: t.post(f'/api/orders/{o.id}/verify_order/')
        self.assertEqual(verify().status_code, 409)  # not at the bench
        Specimen.objects.filter(pk=sp.pk).update(status=SpecimenStatus.COLLECTED)
        t.post(f'/api/specimens/{sp.id}/accession/', {}, format='json')
        t.post(f'/api/specimens/{sp.id}/reject/', {'reason_code': 'HEMOLYZED'}, format='json')
        redraw = o.specimens.get(barcode__endswith='-R1')
        Specimen.objects.filter(pk=redraw.pk).update(status=SpecimenStatus.COLLECTED)
        t.post(f'/api/specimens/{redraw.id}/accession/', {}, format='json')
        row = Result.objects.get(specimen=redraw)
        self.assertEqual(verify().status_code, 409)  # nothing entered
        self.assertEqual(t.post(f'/api/results/{row.id}/enter/', {'value': '90'}, format='json').status_code, 200)
        self.assertEqual(verify().status_code, 200)  # the rejected tube's blank row does not block
        self.assertEqual(t.get('/api/bench/worklist/').json()['count'], 0)
        pa = client(self.path)
        self.assertEqual(t.post(f'/api/orders/{o.id}/return_to_bench/', {'reason': 'repeat please'}, format='json').status_code, 403)
        self.assertEqual(pa.post(f'/api/orders/{o.id}/return_to_bench/', {'reason': 'repeat please'}, format='json').status_code, 200)
        self.assertEqual(t.get('/api/bench/worklist/').json()['rows'][0]['returned_reason'], 'repeat please')

    def test_a_delivered_report_cannot_be_reopened(self):
        self.order()
        DiagnosticOrder.objects.update(status=OrderStatus.DELIVERED)
        o = DiagnosticOrder.objects.get()
        self.assertEqual(client(self.tech).post(f'/api/orders/{o.id}/verify_order/').status_code, 409)
