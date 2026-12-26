from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile
from apps.clinical.models import DiagnosticOrder, Patient
from apps.finance.models import Invoice, Payment


class FinanceReportTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        other = Branch.objects.create(code='B2', name='C', city='L', address='a', phone='2')
        self.c = APIClient()
        self.c.force_authenticate(User.objects.create_user(username='fin', password='x', role='FINANCE', assigned_branch=self.b))
        d = Department.objects.create(name='Chem', code='CHEM')
        prof = Profile.objects.create(code='A', name='A', department=d, standard_price=1000, cost_price=400)
        for n, branch in (('O1', self.b), ('O2', other)):
            p = Patient.objects.create(full_name='=HYPERLINK("x")', gender='M', phone_number='1', registered_branch=branch)
            o = DiagnosticOrder.objects.create(order_number=n, patient=p, branch=branch,
                                               order_items_json=[{'profile_id': prof.id, 'standard_price': 1000, 'net_price': 1000, 'cost_price': 400}])
            o.profiles.set([prof])
            # a 200 discount on the whole bill
            inv = Invoice.objects.create(invoice_number=f'I-{n}', order=o, patient=p, branch=branch, gross_amount=1000, net_amount=800, paid_amount=800, dues_amount=0)
            Payment.objects.create(invoice=inv, amount=800, payment_method='CASH')

    def test_bill_discount_reduces_profit_and_other_branches_are_excluded(self):
        r = self.c.get('/api/reports/finance/').json()
        self.assertEqual((r['totals']['billed'], r['totals']['collected'], r['totals']['net_profit']), (800.0, 800.0, 400.0))
        self.assertEqual(r['transaction_count'], 1)
        self.assertEqual(r['previous']['billed'], 0)
        self.assertEqual(sum(d['counts'].get('A', 0) for d in r['test_daily']), 1)
        self.assertEqual(r['test_names'], {'A': 'A'})
        self.assertEqual(self.c.get('/api/reports/test-profit/').json()['totals']['profit'], 400.0)

    def test_csv_is_formula_safe_and_range_is_validated(self):
        body = self.c.get('/api/reports/finance/?export=csv').content.decode()
        self.assertIn("'=HYPERLINK", body)
        today = timezone.localdate()
        self.assertEqual(self.c.get(f'/api/reports/finance/?from={today}&to=2000-01-01').status_code, 400)
        self.assertEqual(self.c.get('/api/reports/finance/?from=nope').status_code, 400)
