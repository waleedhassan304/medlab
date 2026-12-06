from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department
from apps.clinical.models import DiagnosticOrder, Patient, Specimen
from apps.compliance.models import AuditLog
from apps.finance.models import DailyCashClose, Invoice, Payment


class DeskBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='B1', city='L', address='a', phone='1')
        cls.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        cls.recep = User.objects.create_user(username='rc', password='x', role='RECEPTIONIST', assigned_branch=cls.b1)
        cls.recep2 = User.objects.create_user(username='rc2', password='x', role='RECEPTIONIST', assigned_branch=cls.b2)
        cls.tech = User.objects.create_user(username='tech', password='x', role='TECHNICIAN', assigned_branch=cls.b1)
        cls.dept = Department.objects.create(name='Hem', code='HEM')
        cls.patient = Patient.objects.create(full_name='Pat', gender='M', age_years=30, phone_number='1', registered_branch=cls.b1)

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def order(self, number='O1', status='ORDERED', dues=0, net=1000):
        o = DiagnosticOrder.objects.create(order_number=number, patient=self.patient, branch=self.b1, status=status)
        Invoice.objects.create(invoice_number='I-' + number, order=o, patient=self.patient, branch=self.b1, gross_amount=net, net_amount=net,
                               paid_amount=net - dues, dues_amount=dues, is_fully_paid=dues == 0)
        return o


class QueueAndCollectionTests(DeskBase):
    def test_queue_has_tokens_and_collection_requires_identity(self):
        o = self.order()
        sp = Specimen.objects.create(barcode='BC-1', order=o, department=self.dept, status='PENDING_DRAW')
        c = self.api(self.recep)
        q = c.get('/api/frontdesk/queue/').json()
        self.assertEqual((q['waiting'][0]['token'], q['waiting'][0]['barcode']), ('P-001', 'BC-1'))
        self.assertEqual(c.post(f'/api/specimens/{sp.id}/confirm_collection/', {}, format='json').status_code, 400)
        r = c.post(f'/api/specimens/{sp.id}/confirm_collection/', {'identity_verified': True}, format='json')
        self.assertEqual(r.status_code, 200)
        sp.refresh_from_db()
        self.assertEqual((sp.status, sp.collector), ('COLLECTED', self.recep))
        self.assertEqual(c.post(f'/api/specimens/{sp.id}/confirm_collection/', {'identity_verified': True}, format='json').status_code, 409)

    def test_other_branch_queue_empty(self):
        o = self.order()
        Specimen.objects.create(barcode='BC-1', order=o, department=self.dept, status='PENDING_DRAW')
        self.assertEqual(self.api(self.recep2).get('/api/frontdesk/queue/').json()['waiting'], [])

    def test_technician_blocked(self):
        self.assertEqual(self.api(self.tech).get('/api/frontdesk/queue/').status_code, 403)


class ReceiptTests(DeskBase):
    def test_receipt_and_branch_scope(self):
        o = self.order()
        inv = o.invoice
        Payment.objects.create(invoice=inv, amount=1000, payment_method='CASH')
        r = self.api(self.recep).get(f'/api/frontdesk/receipt/{inv.id}/').json()
        self.assertEqual((r['invoice_number'], r['token'], r['payments'][0]['method']), ('I-O1', 'P-001', 'CASH'))
        self.assertEqual(self.api(self.recep2).get(f'/api/frontdesk/receipt/{inv.id}/').status_code, 404)


class PickupTests(DeskBase):
    def test_hold_for_payment_blocks_pickup(self):
        o = self.order(status='DELIVERED', dues=300)
        r = self.api(self.recep).post(f'/api/frontdesk/reports/{o.id}/pickup/', {'recipient_type': 'SELF', 'id_method': 'CNIC'}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (409, 'HELD_FOR_PAYMENT'))

    def test_pickup_validates_and_logs_once(self):
        o = self.order(status='DELIVERED')
        c = self.api(self.recep)
        url = f'/api/frontdesk/reports/{o.id}/pickup/'
        self.assertEqual(c.post(url, {'recipient_type': 'FAMILY', 'id_method': 'CNIC'}, format='json').status_code, 400)
        self.assertEqual(c.post(url, {'recipient_type': 'SELF', 'id_method': 'CNIC'}, format='json').status_code, 200)
        self.assertEqual(c.post(url, {'recipient_type': 'SELF', 'id_method': 'CNIC'}, format='json').status_code, 409)
        self.assertEqual(AuditLog.objects.filter(action='report.pickup').count(), 1)
        rows = c.get('/api/frontdesk/reports/').json()
        self.assertTrue(rows[0]['picked_up'])

    def test_unreleased_report_refused(self):
        o = self.order(status='VERIFIED')
        self.assertEqual(self.api(self.recep).post(f'/api/frontdesk/reports/{o.id}/pickup/', {'recipient_type': 'SELF', 'id_method': 'DOB'}, format='json').status_code, 409)


class CollectDuesTests(DeskBase):
    def pay(self, lines, patient=None):
        return self.api(self.recep).post('/api/frontdesk/collect-dues/', {'patient_id': (patient or self.patient).id, 'payments': lines}, format='json')

    def test_split_payment_allocates_oldest_first(self):
        a = self.order('A', dues=500)
        b = self.order('B', dues=400)
        r = self.pay([{'method': 'CASH', 'amount': 600}, {'method': 'CARD', 'amount': 200, 'reference': 'TXN1'}])
        self.assertEqual(r.status_code, 200)
        a.invoice.refresh_from_db()
        b.invoice.refresh_from_db()
        self.assertEqual((a.invoice.dues_amount, a.invoice.is_fully_paid), (Decimal('0'), True))
        self.assertEqual(b.invoice.dues_amount, Decimal('100'))
        self.assertEqual(Payment.objects.count(), 3)
        self.assertEqual(r.json()['remaining_dues'], 100.0)

    def test_overpayment_and_missing_reference_rejected(self):
        self.order('A', dues=500)
        self.assertEqual(self.pay([{'method': 'CASH', 'amount': 501}]).status_code, 400)
        self.assertEqual(self.pay([{'method': 'CARD', 'amount': 100}]).status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_other_branch_cannot_collect(self):
        self.order('A', dues=500)
        r = self.api(self.recep2).post('/api/frontdesk/collect-dues/', {'patient_id': self.patient.id, 'payments': [{'method': 'CASH', 'amount': 10}]}, format='json')
        self.assertEqual(r.status_code, 404)


class CashCloseDenominationTests(DeskBase):
    def test_denominations_counted_server_side_and_bag_unique(self):
        o = self.order()
        Payment.objects.create(invoice=o.invoice, amount=1700, payment_method='CASH')
        c = self.api(self.recep)
        body = {'denominations': {'1000': 1, '500': 1, '100': 2}, 'bag_number': 'BAG-B1-8821'}
        r = c.post('/api/finance/reconciliation/', body, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Decimal(str(r.json()['counted_amount'])), Decimal('1700'))
        self.assertEqual(Decimal(str(r.json()['variance'])), Decimal('0'))
        self.assertEqual(DailyCashClose.objects.count(), 1)

    def test_invalid_note_and_bag_rejected(self):
        c = self.api(self.recep)
        self.assertEqual(c.post('/api/finance/reconciliation/', {'denominations': {'200': 1}, 'bag_number': 'BAG-B1-1'}, format='json').status_code, 400)
        self.assertEqual(c.post('/api/finance/reconciliation/', {'denominations': {'100': 1}, 'bag_number': 'WRONG'}, format='json').status_code, 400)
        self.assertEqual(c.post('/api/finance/reconciliation/', {'denominations': {'100': -1}, 'bag_number': 'BAG-B1-2'}, format='json').status_code, 400)


class DashboardTests(DeskBase):
    def test_dashboard(self):
        self.order(dues=100)
        d = self.api(self.recep).get('/api/frontdesk/dashboard/').json()
        self.assertEqual((d['orders_today'], d['open_dues']), (1, 100.0))
