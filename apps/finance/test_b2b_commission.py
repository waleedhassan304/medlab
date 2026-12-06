from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile
from apps.clinical.models import DiagnosticOrder, Patient
from apps.finance.commission import accrue_commission
from apps.finance.models import CommissionRuleType, CorporateClient, DoctorCommissionEntry, DoctorCommissionRule, Invoice, Payment


class FinBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='B1', city='L', address='a', phone='1')
        cls.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        mk = lambda n, role, br=cls.b1: User.objects.create_user(username=n, password='x', role=role, assigned_branch=br)
        cls.fin = mk('fin', 'FINANCE')
        cls.fin2 = mk('fin2', 'FINANCE', cls.b2)
        cls.recep = mk('rc', 'RECEPTIONIST')
        cls.labadmin = mk('la', 'LAB_ADMIN')
        cls.doc = mk('doc', 'REFERRING_DOCTOR')
        cls.dept = Department.objects.create(name='Hem', code='HEM')
        cls.patient = Patient.objects.create(full_name='Emp One', gender='M', phone_number='1', registered_branch=cls.b1)

    def api(self, u):
        c = APIClient()
        c.force_authenticate(u)
        return c

    def order(self, number='O1', net=1000, paid=1000, status='DELIVERED', doctor=None, branch=None):
        o = DiagnosticOrder.objects.create(order_number=number, patient=self.patient, branch=branch or self.b1, status=status, referring_doctor=doctor)
        inv = Invoice.objects.create(invoice_number='I-' + number, order=o, patient=self.patient, branch=branch or self.b1, gross_amount=net, net_amount=net,
                                     paid_amount=paid, dues_amount=net - paid, is_fully_paid=paid >= net)
        return o, inv


class CommissionTests(FinBase):
    def rule(self, **kw):
        return DoctorCommissionRule.objects.create(doctor=self.doc, **{'rule_type': CommissionRuleType.PERCENTAGE, 'percentage_rate': 10, 'minimum_invoice_threshold': 0, **kw})

    def test_percentage_after_release_and_payment(self):
        self.rule()
        o, _ = self.order(doctor=self.doc)
        self.assertEqual(accrue_commission(o).commission_earned, Decimal('100.00'))

    def test_nothing_before_release_or_while_unpaid(self):
        self.rule()
        o, _ = self.order(status='VERIFIED', doctor=self.doc)
        self.assertIsNone(accrue_commission(o))
        o2, _ = self.order('O2', paid=400, doctor=self.doc)
        self.assertIsNone(accrue_commission(o2))

    def test_flat_fee_threshold_and_no_rule(self):
        self.rule(rule_type=CommissionRuleType.FLAT_FEE, flat_fee_per_profile=250)
        o, _ = self.order(doctor=self.doc)
        for i in range(2):
            o.profiles.add(Profile.objects.create(code=f'P{i}', name=f'P{i}', department=self.dept, standard_price=1))
        self.assertEqual(accrue_commission(o).commission_earned, Decimal('500.00'))
        DoctorCommissionRule.objects.all().delete()
        self.rule(minimum_invoice_threshold=5000)
        o2, _ = self.order('O2', doctor=self.doc)
        self.assertEqual(accrue_commission(o2).commission_earned, Decimal('0.00'))
        o3, _ = self.order('O3')
        self.assertIsNone(accrue_commission(o3))

    def test_idempotent_and_settled_entry_untouched(self):
        self.rule()
        o, _ = self.order(doctor=self.doc)
        e1 = accrue_commission(o)
        accrue_commission(o)
        self.assertEqual(DoctorCommissionEntry.objects.count(), 1)
        e1.is_settled = True
        e1.save()
        DoctorCommissionRule.objects.update(percentage_rate=50)
        self.assertEqual(accrue_commission(o).commission_earned, Decimal('100.00'))

    def test_collecting_last_dues_triggers_accrual(self):
        self.rule()
        o, inv = self.order(paid=400, doctor=self.doc)
        r = self.api(self.recep).post(f'/api/invoices/{inv.id}/collect/', {'amount': '600'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(DoctorCommissionEntry.objects.get().commission_earned, Decimal('100.00'))


class ClaimTests(FinBase):
    def setUp(self):
        self.client_co = CorporateClient.objects.create(name='Packages Ltd', contract_discount_pct=15, credit_limit=100000)

    def claim(self, user=None, order='O1', **kw):
        return self.api(user or self.fin).post('/api/b2b/claims/', {'client': self.client_co.id, 'order_number': order, 'employee_ref': 'EMP-1', 'preauth_ref': 'PA-1', **kw}, format='json')

    def test_create_claim_and_draft_without_preauth(self):
        self.order(paid=0)
        r = self.claim()
        self.assertEqual((r.status_code, r.json()['status']), (201, 'SUBMITTED'))
        self.order('O2', paid=0)
        r2 = self.claim(order='O2', preauth_ref='', employee_ref='EMP-2')
        self.assertEqual(r2.json()['status'], 'DRAFT')

    def test_rules_duplicate_credit_and_roles(self):
        self.order(paid=0)
        self.assertEqual(self.claim(user=self.recep).status_code, 403)
        self.assertEqual(self.claim(user=self.fin2).status_code, 404)  # other branch
        self.assertEqual(self.claim().status_code, 201)
        self.assertEqual(self.claim().status_code, 409)
        self.client_co.credit_limit = 500
        self.client_co.save()
        self.order('O3', paid=0)
        self.assertEqual(self.claim(order='O3', employee_ref='EMP-3').status_code, 409)

    def test_flow_discount_once_and_reject_reason(self):
        _, inv = self.order(paid=0)
        cid = self.claim().json()['id']
        c = self.api(self.fin)
        self.assertEqual(c.post(f'/api/b2b/claims/{cid}/reject/', {}, format='json').status_code, 400)
        self.assertEqual(c.post(f'/api/b2b/claims/{cid}/reject/', {'reason': 'Not covered'}, format='json').status_code, 200)
        self.assertEqual(c.post(f'/api/b2b/claims/{cid}/approve/').status_code, 409)
        self.assertEqual(c.post(f'/api/b2b/claims/{cid}/resubmit/', {'preauth_ref': 'PA-2'}, format='json').status_code, 200)
        c.post(f'/api/b2b/claims/{cid}/approve/')
        inv.refresh_from_db()
        self.assertEqual((inv.claim_status, inv.net_amount, inv.dues_amount, inv.discount_amount), ('APPROVED', Decimal('850.00'), Decimal('850.00'), Decimal('150.00')))

    def test_payment_allocates_oldest_first_and_marks_paid(self):
        o1, i1 = self.order('A', paid=0)
        o2, i2 = self.order('B', paid=0)
        for n, emp in (('A', 'E1'), ('B', 'E2')):
            cid = self.claim(order=n, employee_ref=emp).json()['id']
            self.api(self.fin).post(f'/api/b2b/claims/{cid}/approve/')
        c = self.api(self.fin)
        r = c.post('/api/b2b/payments/', {'client': self.client_co.id, 'amount': '1000', 'reference': 'TT-1'}, format='json')
        self.assertEqual(r.status_code, 200)
        i1.refresh_from_db()
        i2.refresh_from_db()
        self.assertEqual((i1.claim_status, i2.claim_status, i2.dues_amount), ('PAID', 'APPROVED', Decimal('700.00')))
        self.assertEqual(c.post('/api/b2b/payments/', {'client': self.client_co.id, 'amount': '9999', 'reference': 'TT-2'}, format='json').status_code, 400)
        self.assertEqual(c.post('/api/b2b/payments/', {'client': self.client_co.id, 'amount': '10', 'reference': ''}, format='json').status_code, 400)

    def test_corporate_invoice_leaves_patient_dues_and_collect(self):
        o, inv = self.order(paid=0)
        self.claim()
        self.assertEqual(self.api(self.recep).get('/api/finance/dues/').json()['total_receivables'], 0)
        self.assertEqual(self.api(self.recep).post(f'/api/invoices/{inv.id}/collect/', {'amount': '10'}, format='json').status_code, 409)
        o.status = 'DELIVERED'
        o.save()
        r = self.api(self.recep).post(f'/api/frontdesk/reports/{o.id}/pickup/', {'recipient_type': 'SELF', 'id_method': 'CNIC'}, format='json')
        self.assertEqual(r.status_code, 200)  # not held for payment

    def test_invoice_summary_export_and_pdf(self):
        self.order(paid=0)
        cid = self.claim().json()['id']
        self.api(self.fin).post(f'/api/b2b/claims/{cid}/approve/')
        month = Invoice.objects.get().created_at.strftime('%Y-%m')
        s = self.api(self.fin).post('/api/b2b/invoices/generate/', {'client': self.client_co.id, 'period': month}, format='json').json()
        self.assertEqual((s['gross'], s['contract_discount'], s['net']), (1000.0, 150.0, 850.0))
        pdf = self.api(self.fin).get(f'/api/b2b/invoices/generate/?client={self.client_co.id}&period={month}')
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        csv_ = self.api(self.fin).get('/api/b2b/claims/export/').content.decode()
        self.assertIn('EMP-1', csv_)
        self.assertEqual(self.api(self.fin).post('/api/b2b/invoices/generate/', {'client': self.client_co.id, 'period': 'bad'}, format='json').status_code, 400)

    def test_lab_admin_reads_but_cannot_change_clients(self):
        self.assertEqual(self.api(self.labadmin).get('/api/b2b/clients/').status_code, 200)
        self.assertEqual(self.api(self.labadmin).post('/api/b2b/clients/', {'name': 'X'}, format='json').status_code, 403)
        self.assertEqual(self.api(self.fin).post('/api/b2b/clients/', {'name': 'Y', 'contract_discount_pct': 150}, format='json').status_code, 400)
