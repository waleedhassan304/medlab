from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile
from apps.clinical.models import DiagnosticOrder, OrderStatus, Patient
from apps.finance.models import Expense


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class TestProfitTests(TestCase):
    def setUp(self):
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.lab = User.objects.create_user(username='lab', password='x', role='LAB_ADMIN', assigned_branch=self.b)
        self.rec = User.objects.create_user(username='rec', password='x', role='RECEPTIONIST', assigned_branch=self.b)
        d = Department.objects.create(name='Chem', code='CHEM')
        self.hba = Profile.objects.create(code='HBA1C', name='HbA1c', department=d, standard_price=2000, cost_price=1500, max_discount_percentage=20)
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=self.b)

    def order(self, charged, status=OrderStatus.DELIVERED, n=[0]):
        n[0] += 1
        o = DiagnosticOrder.objects.create(order_number=f'ORD-T-{n[0]}', patient=self.p, branch=self.b, status=status,
                                           order_items_json=[{'profile_id': self.hba.id, 'standard_price': 2000, 'net_price': charged, 'cost_price': 1500}])
        o.profiles.set([self.hba])
        return o

    def test_profit_is_charged_minus_cost_per_test_and_in_total(self):
        self.order(2000); self.order(1800); self.order(2000, status=OrderStatus.CANCELLED)
        Expense.objects.create(branch=self.b, description='x', amount=100, spent_on=timezone.localdate())
        r = client(self.lab).get('/api/reports/test-profit/').json()
        row = r['tests'][0]
        self.assertEqual((row['tests'], row['charged'], row['cost'], row['profit']), (2, 3800.0, 3000.0, 800.0))
        self.assertEqual((r['totals']['profit'], r['totals']['operating_profit'], r['totals']['orders']), (800.0, 700.0, 2))

    def test_snapshot_cost_survives_a_later_cost_change_and_missing_cost_is_flagged(self):
        self.order(2000)
        Profile.objects.filter(pk=self.hba.pk).update(cost_price=0)
        row = client(self.lab).get('/api/reports/test-profit/').json()['tests'][0]
        self.assertEqual((row['cost'], row['cost_missing']), (1500.0, 0))
        o = DiagnosticOrder.objects.create(order_number='ORD-OLD', patient=self.p, branch=self.b, status=OrderStatus.DELIVERED)
        o.profiles.set([self.hba])
        row = client(self.lab).get('/api/reports/test-profit/').json()['tests'][0]
        self.assertEqual(row['cost_missing'], 1)

    def test_completed_filter_drill_down_and_cost_visibility(self):
        self.order(2000); self.order(2000, status=OrderStatus.IN_PROCESS)
        c = client(self.lab)
        self.assertEqual(c.get('/api/reports/test-profit/?completed=1').json()['totals']['tests'], 1)
        d = c.get(f'/api/reports/test-profit/{self.hba.id}/').json()
        self.assertEqual((d['count'], d['orders'][0]['profit']), (2, 500.0))
        self.assertEqual(client(self.rec).get('/api/reports/test-profit/').status_code, 403)
        self.assertNotIn('cost_price', client(self.rec).get('/api/profiles/').json()['results'][0])
        self.assertIn('cost_price', c.get('/api/profiles/').json()['results'][0])
