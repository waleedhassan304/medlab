import datetime
import io
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.clinical.models import DiagnosticOrder, OrderStatus, Patient
from apps.clinical.numbering import create_numbered_order
from apps.finance.commission import accrue_commission
from apps.finance.models import AgentCommissionEntry, CommissionAgent, CorporateClient, Expense, Invoice, Payment


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class Base(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        self.admin = User.objects.create_user(username='adm', password='x', role='LAB_ADMIN', assigned_branch=self.b)
        self.other = User.objects.create_user(username='oth', password='x', role='LAB_ADMIN', assigned_branch=self.b2)
        self.rec = User.objects.create_user(username='rec', password='x', role='RECEPTIONIST', assigned_branch=self.b)
        self.sup = User.objects.create_user(username='sup', password='x', role='SUPER_ADMIN')
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b)

    def invoice(self, net='1000', paid='1000', **order_kw):
        o, n = create_numbered_order(patient=self.p, branch=self.b, **order_kw)
        net, paid = Decimal(net), Decimal(paid)
        inv = Invoice.objects.create(invoice_number=f'INV-{n}', order=o, patient=self.p, branch=self.b, gross_amount=net, net_amount=net,
                                     paid_amount=paid, dues_amount=net - paid, is_fully_paid=net == paid)
        if paid:
            Payment.objects.create(invoice=inv, amount=paid, payment_method='CASH')
        return o, inv


class ExpenseTests(Base):
    def test_expense_is_branch_scoped_and_shows_in_pnl(self):
        today = timezone.localdate().isoformat()
        r = client(self.admin).post('/api/expenses/', {'category': 'RENT', 'description': 'May rent', 'amount': '5000', 'spent_on': today}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(client(self.other).get('/api/expenses/').json()['count'], 0)
        self.assertEqual(client(self.admin).post('/api/expenses/', {'category': 'RENT', 'description': 'x', 'amount': '0', 'spent_on': today}, format='json').status_code, 400)
        self.assertEqual(client(self.rec).get('/api/expenses/').status_code, 403)
        row = next(b for b in client(self.sup).get('/api/reports/consolidated-pnl/').json()['branches'] if b['branch_code'] == 'B1')
        self.assertEqual((row['expenses'], row['net_profit']), (5000.0, -5000.0))


class RefundTests(Base):
    def test_refund_is_a_negative_payment_and_keeps_dues(self):
        o, inv = self.invoice(net='1000', paid='600')
        r = client(self.admin).post(f'/api/invoices/{inv.id}/refund/', {'amount': '200', 'reason': 'test cancelled'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        inv.refresh_from_db()
        self.assertEqual((inv.paid_amount, inv.net_amount, inv.dues_amount), (Decimal('400'), Decimal('800'), Decimal('400')))
        self.assertEqual(inv.payments.filter(amount=Decimal('-200')).count(), 1)

    def test_refund_limits(self):
        o, inv = self.invoice(net='1000', paid='300')
        c = client(self.admin)
        self.assertEqual(c.post(f'/api/invoices/{inv.id}/refund/', {'amount': '400', 'reason': 'too much'}, format='json').status_code, 400)
        self.assertEqual(c.post(f'/api/invoices/{inv.id}/refund/', {'amount': '100', 'reason': 'no'}, format='json').status_code, 400)
        self.assertEqual(client(self.rec).post(f'/api/invoices/{inv.id}/refund/', {'amount': '100', 'reason': 'front desk'}, format='json').status_code, 403)
        self.assertEqual(client(self.other).post(f'/api/invoices/{inv.id}/refund/', {'amount': '100', 'reason': 'other branch'}, format='json').status_code, 400)


class AgentTests(Base):
    def test_agent_commission_accrues_once_when_released_and_paid(self):
        agent = CommissionAgent.objects.create(name='Ali', percentage_rate=Decimal('10'))
        o, inv = self.invoice(net='1000', paid='1000', agent=agent)
        accrue_commission(o)
        self.assertEqual(AgentCommissionEntry.objects.count(), 0)  # not released yet
        DiagnosticOrder.objects.filter(pk=o.pk).update(status=OrderStatus.DELIVERED)
        o.refresh_from_db()
        accrue_commission(o); accrue_commission(o)
        e = AgentCommissionEntry.objects.get()
        self.assertEqual(e.commission_earned, Decimal('100.00'))
        r = client(self.admin).post(f'/api/agents/{agent.id}/settle/', {'reference': 'PAY-1'}, format='json')
        self.assertEqual(r.json()['total'], 100.0)
        e.refresh_from_db(); self.assertTrue(e.is_settled)

    def test_unpaid_order_earns_nothing_and_rate_is_validated(self):
        agent = CommissionAgent.objects.create(name='Ali', percentage_rate=Decimal('10'))
        o, inv = self.invoice(net='1000', paid='500', agent=agent)
        DiagnosticOrder.objects.filter(pk=o.pk).update(status=OrderStatus.DELIVERED); o.refresh_from_db()
        accrue_commission(o)
        self.assertEqual(AgentCommissionEntry.objects.count(), 0)
        self.assertEqual(client(self.admin).post('/api/agents/', {'name': 'X', 'percentage_rate': '150'}, format='json').status_code, 400)


class RemittanceTests(Base):
    def setUp(self):
        super().setUp()
        self.corp = CorporateClient.objects.create(name='Acme')

    def post(self, text, user=None):
        f = SimpleUploadedFile('r.csv', text.encode(), content_type='text/csv')
        return client(user or self.sup).post('/api/b2b/payments/import/', {'client': self.corp.id, 'file': f}, format='multipart')

    def claim(self, net='1000', status='APPROVED'):
        o, inv = self.invoice(net=net, paid='0')
        Invoice.objects.filter(pk=inv.pk).update(corporate_client=self.corp, claim_status=status)
        return inv

    def test_rows_are_applied_and_bad_rows_reported(self):
        a, b = self.claim(), self.claim(status='DRAFT')
        r = self.post(f'invoice_number,amount,reference\n{a.invoice_number},1000,BANK-1\n{b.invoice_number},500,BANK-2\nINV-NOPE,10,BANK-3\n')
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual([x['invoice'] for x in body['applied']], [a.invoice_number])
        self.assertEqual(len(body['failed']), 2)
        a.refresh_from_db(); self.assertEqual((a.claim_status, a.dues_amount), ('PAID', Decimal('0')))

    def test_overpayment_row_is_rejected_and_header_is_checked(self):
        a = self.claim()
        r = self.post(f'invoice_number,amount,reference\n{a.invoice_number},5000,BANK-1\n')
        self.assertEqual(r.status_code, 400)
        a.refresh_from_db(); self.assertEqual(a.paid_amount, Decimal('0'))
        self.assertEqual(self.post('foo,bar\n1,2\n').status_code, 400)
