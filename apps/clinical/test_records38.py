from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department
from apps.clinical.models import DiagnosticOrder, OrderStatus, Patient, Result, Specimen


class HistoryRedactionTests(TestCase):
    def test_front_desk_sees_values_only_after_release(self):
        b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        rec = User.objects.create_user(username='r', password='x', role='RECEPTIONIST', assigned_branch=b)
        p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=b)
        d = Department.objects.create(name='Chem', code='CHEM')
        o = DiagnosticOrder.objects.create(order_number='O1', patient=p, branch=b, status=OrderStatus.IN_PROCESS)
        sp = Specimen.objects.create(barcode='BC1', order=o, department=d)
        Result.objects.create(specimen=sp, analyte=Analyte.objects.create(code='G', name='G', department=d), measured_value='500', is_critical_high=True)
        c = APIClient()
        c.force_authenticate(rec)
        row = lambda: c.get(f'/api/patients/{p.id}/history/').json()['orders'][0]['specimens'][0]['results'][0]
        self.assertEqual((row()['measured_value'], row()['is_critical_high']), ('', False))
        DiagnosticOrder.objects.update(status=OrderStatus.DELIVERED)
        self.assertEqual((row()['measured_value'], row()['is_critical_high']), ('500', True))
