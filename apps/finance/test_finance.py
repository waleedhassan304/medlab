import datetime
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department
from apps.clinical.models import DiagnosticOrder, Patient
from apps.compliance.models import AdverseIncident, InventoryItem
from apps.finance.models import DailyCashClose, DoctorCommissionEntry, Invoice, Payment
from apps.shifts.models import ShiftRoster


class LabAdminBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='Branch 1', city='L', address='a', phone='1')
        cls.b2 = Branch.objects.create(code='B2', name='Branch 2', city='L', address='a', phone='2')
        mk = lambda name, role, br: User.objects.create_user(username=name, password='x', role=role, assigned_branch=br)
        cls.admin1 = mk('admin1', 'LAB_ADMIN', cls.b1)
        cls.admin2 = mk('admin2', 'LAB_ADMIN', cls.b2)
        cls.recep = mk('recep', 'RECEPTIONIST', cls.b1)
        cls.tech = mk('tech', 'TECHNICIAN', cls.b1)
        cls.doc = mk('doc', 'REFERRING_DOCTOR', cls.b1)
        cls.dept = Department.objects.create(name='Hem', code='HEM')
        cls.patient = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=cls.b1)
        cls.order = DiagnosticOrder.objects.create(order_number='O1', patient=cls.patient, branch=cls.b1, referring_doctor=cls.doc)
        cls.inv = Invoice.objects.create(invoice_number='I1', order=cls.order, patient=cls.patient, branch=cls.b1,
                                         gross_amount=1000, net_amount=1000, paid_amount=400, dues_amount=600)

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c


class DuesTests(LabAdminBase):
    def test_collect_updates_invoice_and_creates_payment(self):
        r = self.api(self.recep).post(f'/api/invoices/{self.inv.id}/collect/', {'amount': '250', 'payment_method': 'CASH'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.inv.refresh_from_db()
        self.assertEqual((self.inv.paid_amount, self.inv.dues_amount, self.inv.is_fully_paid), (Decimal('650'), Decimal('350'), False))
        self.assertEqual(Payment.objects.filter(invoice=self.inv).count(), 1)

    def test_collect_rejects_overpayment_and_zero(self):
        c = self.api(self.recep)
        self.assertEqual(c.post(f'/api/invoices/{self.inv.id}/collect/', {'amount': '601'}, format='json').status_code, 400)
        self.assertEqual(c.post(f'/api/invoices/{self.inv.id}/collect/', {'amount': '0'}, format='json').status_code, 400)

    def test_full_payment_marks_paid(self):
        self.api(self.recep).post(f'/api/invoices/{self.inv.id}/collect/', {'amount': '600'}, format='json')
        self.inv.refresh_from_db()
        self.assertTrue(self.inv.is_fully_paid)

    def test_other_branch_cannot_collect(self):
        r = self.api(self.admin2).post(f'/api/invoices/{self.inv.id}/collect/', {'amount': '10'}, format='json')
        self.assertEqual(r.status_code, 404)

    def test_dues_ledger_aging_and_scope(self):
        r = self.api(self.admin1).get('/api/finance/dues/').json()
        self.assertEqual(r['total_receivables'], 600.0)
        self.assertEqual(r['aging']['0-15'], 600.0)
        self.assertEqual(self.api(self.admin2).get('/api/finance/dues/').json()['total_receivables'], 0)


class ReconciliationTests(LabAdminBase):
    def test_close_with_variance_creates_incident_and_blocks_second_close(self):
        Payment.objects.create(invoice=self.inv, amount=500, payment_method='CASH')
        Payment.objects.create(invoice=self.inv, amount=300, payment_method='CARD')
        c = self.api(self.admin1)
        self.assertEqual(c.get('/api/finance/reconciliation/').json()['expected_cash'], 500.0)
        r = c.post('/api/finance/reconciliation/', {'counted_amount': '380'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Decimal(str(r.json()['variance'])), Decimal('-120'))
        self.assertTrue(AdverseIncident.objects.filter(branch=self.b1, title__startswith='Cash variance').exists())
        self.assertEqual(c.post('/api/finance/reconciliation/', {'counted_amount': '380'}, format='json').status_code, 409)
        self.assertEqual(DailyCashClose.objects.count(), 1)

    def test_small_variance_no_incident(self):
        Payment.objects.create(invoice=self.inv, amount=500, payment_method='CASH')
        self.api(self.admin1).post('/api/finance/reconciliation/', {'counted_amount': '450'}, format='json')
        self.assertFalse(AdverseIncident.objects.exists())

    def test_tech_cannot_reconcile(self):
        self.assertEqual(self.api(self.tech).get('/api/finance/reconciliation/').status_code, 403)


class PayoutTests(LabAdminBase):
    def entries(self, n=2):
        return [DoctorCommissionEntry.objects.create(doctor=self.doc, order=self.order, invoice=self.inv, billed_amount=1000, commission_earned=150) for _ in range(n)]

    def test_batch_settles_all_entries_and_exports(self):
        es = self.entries()
        c = self.api(self.admin1)
        r = c.post('/api/payout-batches/', {'entry_ids': [e.id for e in es]}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Decimal(str(r.json()['total_amount'])), Decimal('300'))
        self.assertEqual(DoctorCommissionEntry.objects.filter(is_settled=True, payout_batch__isnull=False).count(), 2)
        self.assertEqual(c.get(f"/api/payout-batches/{r.json()['id']}/export/").status_code, 200)

    def test_cannot_settle_twice(self):
        es = self.entries(1)
        c = self.api(self.admin1)
        c.post('/api/payout-batches/', {'entry_ids': [es[0].id]}, format='json')
        self.assertEqual(c.post('/api/payout-batches/', {'entry_ids': [es[0].id]}, format='json').status_code, 400)

    def test_other_branch_entries_not_found(self):
        es = self.entries(1)
        self.assertEqual(self.api(self.admin2).post('/api/payout-batches/', {'entry_ids': [es[0].id]}, format='json').status_code, 400)
        self.assertFalse(DoctorCommissionEntry.objects.get(pk=es[0].pk).is_settled)


class InventoryTests(LabAdminBase):
    def item(self, qty=10, reorder=5):
        return InventoryItem.objects.create(branch=self.b1, name='Reagent', sku='R1', lot_number='L1', quantity=qty, reorder_level=reorder)

    def test_create_uses_callers_branch(self):
        r = self.api(self.admin1).post('/api/inventory/', {'name': 'Tube', 'sku': 'T1', 'lot_number': 'A', 'quantity': '5', 'reorder_level': '2'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(InventoryItem.objects.get(sku='T1').branch, self.b1)

    def test_receive_and_consume(self):
        i = self.item()
        c = self.api(self.admin1)
        c.post(f'/api/inventory/{i.id}/receive/', {'quantity': '5'}, format='json')
        c.post(f'/api/inventory/{i.id}/consume/', {'quantity': '12'}, format='json')
        i.refresh_from_db()
        self.assertEqual(i.quantity, Decimal('3'))

    def test_cannot_consume_more_than_stock(self):
        i = self.item(qty=2)
        self.assertEqual(self.api(self.tech).post(f'/api/inventory/{i.id}/consume/', {'quantity': '3'}, format='json').status_code, 400)

    def test_tech_cannot_receive_and_other_branch_hidden(self):
        i = self.item()
        self.assertEqual(self.api(self.tech).post(f'/api/inventory/{i.id}/receive/', {'quantity': '1'}, format='json').status_code, 403)
        self.assertEqual(self.api(self.admin2).get(f'/api/inventory/{i.id}/').status_code, 404)

    def test_purchase_order_lists_low_stock_only(self):
        self.item(qty=2, reorder=5)
        InventoryItem.objects.create(branch=self.b1, name='Plenty', sku='P1', lot_number='x', quantity=50, reorder_level=5)
        body = self.api(self.admin1).get('/api/inventory/purchase-order/').content.decode()
        self.assertIn('R1', body)
        self.assertNotIn('P1', body)


class ShiftApiTests(LabAdminBase):
    def test_overlap_rejected_and_publish_week(self):
        day = datetime.date(2026, 3, 2)
        c = self.api(self.admin1)
        payload = {'staff_member': self.tech.id, 'branch': self.b1.id, 'department': self.dept.id, 'date': str(day), 'shift_type': 'MORNING', 'bench_name': 'H1'}
        self.assertEqual(c.post('/api/shifts/', payload, format='json').status_code, 201)
        self.assertEqual(c.post('/api/shifts/', payload, format='json').status_code, 400)
        self.assertEqual(c.post('/api/shifts/publish_week/', {'start': str(day)}, format='json').json()['published'], 1)
        self.assertTrue(ShiftRoster.objects.get().is_published)

    def test_staff_from_other_branch_rejected(self):
        other = User.objects.create_user(username='o', password='x', role='TECHNICIAN', assigned_branch=self.b2)
        payload = {'staff_member': other.id, 'branch': self.b1.id, 'department': self.dept.id, 'date': '2026-03-02', 'shift_type': 'MORNING', 'bench_name': 'H1'}
        self.assertEqual(self.api(self.admin1).post('/api/shifts/', payload, format='json').status_code, 400)


class IncidentTests(LabAdminBase):
    def test_resolve_requires_rca_and_capa(self):
        inc = AdverseIncident.objects.create(incident_number='INC1', branch=self.b1, title='t', description='d', immediate_action_taken='x')
        c = self.api(self.admin1)
        self.assertEqual(c.post(f'/api/incidents/{inc.id}/resolve/', {}, format='json').status_code, 400)
        r = c.post(f'/api/incidents/{inc.id}/resolve/', {'root_cause_analysis': 'rc', 'capa_plan': 'cp'}, format='json')
        self.assertEqual(r.status_code, 200)
        inc.refresh_from_db()
        self.assertTrue(inc.is_resolved)


class ReadOnlyReportsTests(LabAdminBase):
    def test_report_endpoints_respond_for_admin_and_block_tech(self):
        c, t = self.api(self.admin1), self.api(self.tech)
        for url in ('/api/branch-dashboard/', '/api/reports/technician-activity/', '/api/reports/test-analytics/',
                    '/api/reports/phc-readiness/', '/api/reports/phc-readiness/export/', '/api/commissions/summary/'):
            self.assertEqual(c.get(url).status_code, 200, url)
            self.assertEqual(t.get(url).status_code, 403, url)
