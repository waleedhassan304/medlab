import datetime
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department
from apps.clinical.models import DiagnosticOrder, OrderStatus, Patient, Specimen, SpecimenStatus
from apps.clinical.numbering import create_numbered_order


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class CustodyTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        self.tech = User.objects.create_user(username='tech', password='x', role='TECHNICIAN', assigned_branch=self.b)
        self.phleb = User.objects.create_user(username='ph', password='x', role='PHLEBOTOMIST', assigned_branch=self.b)
        self.other = User.objects.create_user(username='oth', password='x', role='TECHNICIAN', assigned_branch=self.b2)
        d = Department.objects.create(name='Chem', code='CHEM')
        p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b)
        self.order, _ = create_numbered_order(patient=p, branch=self.b)
        self.sp = Specimen.objects.create(barcode='BC1', order=self.order, department=d, status=SpecimenStatus.PENDING_DRAW)

    def go(self, user, action, data=None):
        return client(user).post(f'/api/specimens/{self.sp.id}/{action}/', data or {}, format='json')

    def received(self):
        self.assertEqual(self.go(self.phleb, 'confirm_collection').status_code, 200)
        self.assertEqual(self.go(self.tech, 'accession').status_code, 200)

    def test_custody_chain_records_collect_and_receive(self):
        self.received()
        events = client(self.tech).get(f'/api/specimens/{self.sp.id}/custody/').json()['events']
        self.assertEqual([e['event'] for e in events], ['COLLECTED', 'RECEIVED'])
        self.assertEqual(events[0]['by'], 'ph')

    def test_aliquots_are_children_and_stay_out_of_auto_verify_checks(self):
        self.received()
        r = self.go(self.tech, 'aliquot', {'count': 3})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['aliquots'], ['BC1-A1', 'BC1-A2', 'BC1-A3'])
        self.assertEqual(self.go(self.tech, 'aliquot', {'count': 11}).status_code, 400)
        self.assertEqual(Specimen.objects.get(barcode='BC1-A2').parent_id, self.sp.id)
        self.assertEqual(self.go(self.tech, 'aliquot', {'count': 1}).json()['aliquots'], ['BC1-A4'])
        child = Specimen.objects.get(barcode='BC1-A1')
        self.assertEqual(client(self.tech).post(f'/api/specimens/{child.id}/aliquot/', {'count': 1}, format='json').status_code, 409)

    def test_parent_storage_needs_a_verified_order_and_disposal_respects_retention(self):
        self.received()
        self.assertEqual(self.go(self.tech, 'store', {'location': 'Fridge 2 shelf 1', 'retention_days': 7}).status_code, 409)
        DiagnosticOrder.objects.filter(pk=self.order.pk).update(status=OrderStatus.VERIFIED)
        self.assertEqual(self.go(self.tech, 'store', {'retention_days': 7}).status_code, 400)  # no location
        self.assertEqual(self.go(self.tech, 'store', {'location': 'Fridge 2 shelf 1', 'retention_days': 7}).status_code, 200)
        early = self.go(self.tech, 'dispose')
        self.assertEqual((early.status_code, early.json()['code']), (409, 'RETENTION_NOT_REACHED'))
        self.assertEqual(self.go(self.tech, 'dispose', {'reason': 'Patient requested disposal'}).status_code, 200)
        self.assertEqual(self.go(self.tech, 'dispose', {'reason': 'again again'}).status_code, 409)
        self.assertEqual([e['event'] for e in client(self.tech).get(f'/api/specimens/{self.sp.id}/custody/').json()['events']][-2:], ['STORED', 'DISPOSED'])

    def test_due_tubes_listed_and_disposed_without_reason(self):
        self.received()
        DiagnosticOrder.objects.filter(pk=self.order.pk).update(status=OrderStatus.VERIFIED)
        self.go(self.tech, 'store', {'location': 'Freezer', 'retention_days': 1})
        Specimen.objects.filter(pk=self.sp.pk).update(retain_until=timezone.localdate() - datetime.timedelta(days=1))
        s = client(self.tech).get('/api/specimens/storage/').json()
        self.assertEqual((s['count'], s['due']), (1, 1))
        self.assertEqual(self.go(self.tech, 'dispose').status_code, 200)
        self.assertEqual(client(self.tech).get('/api/specimens/storage/').json()['count'], 0)

    def test_other_branch_and_phlebotomist_are_refused(self):
        self.received()
        self.assertEqual(self.go(self.phleb, 'aliquot', {'count': 1}).status_code, 403)
        self.assertEqual(self.go(self.other, 'aliquot', {'count': 1}).status_code, 404)
