from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department
from apps.clinical.derived import apply_derived
from apps.clinical.models import DiagnosticOrder, Patient, Result, Specimen
from apps.clinical.numbering import create_numbered_order


def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class DerivedTests(TestCase):
    def setUp(self):
        b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=b, date_of_birth='1980-01-01')
        self.order, _ = create_numbered_order(patient=self.p, branch=b)
        d = Department.objects.create(name='Chem', code='CHEM')
        self.spec = Specimen.objects.create(order=self.order, barcode='BC1', department=d)
        self.an = {c: Analyte.objects.create(code=c, name=c, department=d, unit='mg/dL') for c in ('A-CHOL', 'A-HDL', 'A-TRIG', 'A-LDL')}

    def row(self, code, val=None):
        return Result.objects.create(specimen=self.spec, analyte=self.an[code], measured_value=val or '',
                                     numeric_value=Decimal(val) if val else None)

    def test_ldl_is_calculated_from_inputs(self):
        self.row('A-CHOL', '200'); self.row('A-HDL', '50'); self.row('A-TRIG', '100'); ldl = self.row('A-LDL')
        apply_derived(self.order)
        ldl.refresh_from_db()
        self.assertEqual(Decimal(ldl.measured_value), Decimal('130'))

    def test_ldl_skipped_when_triglycerides_too_high(self):
        self.row('A-CHOL', '200'); self.row('A-HDL', '50'); self.row('A-TRIG', '450'); ldl = self.row('A-LDL')
        apply_derived(self.order)
        ldl.refresh_from_db()
        self.assertEqual(ldl.measured_value, '')


class DuplicateAndSearchTests(TestCase):
    def setUp(self):
        self.b1 = Branch.objects.create(code='B1', name='B1', city='L', address='a', phone='1')
        self.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        self.u = User.objects.create_user(username='fd', password='x', role='RECEPTIONIST', assigned_branch=self.b1)
        self.other = Patient.objects.create(full_name='Ali Khan', gender='M', phone_number='0300', cnic='111', registered_branch=self.b2)

    def test_duplicate_cnic_returns_409_then_confirm_creates(self):
        body = {'full_name': 'Someone', 'gender': 'M', 'phone_number': '999', 'cnic': '111'}
        r = client(self.u).post('/api/patients/', body, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()['code'], 'DUPLICATE')
        r = client(self.u).post('/api/patients/', {**body, 'confirm_duplicate': True}, format='json')
        self.assertEqual(r.status_code, 201)

    def test_exact_cnic_search_finds_other_branch(self):
        r = client(self.u).get('/api/patients/search/', {'q': '111'})
        self.assertIn(self.other.id, [x['id'] for x in (r.json() if isinstance(r.json(), list) else r.json()['results'])])


class DocumentTests(TestCase):
    def setUp(self):
        cache.clear()
        b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        self.pu = User.objects.create_user(username='pat', password='x', role='PATIENT')
        self.p = Patient.objects.create(full_name='P', gender='M', phone_number='1', registered_branch=b, user_account=self.pu)
        self.fd = User.objects.create_user(username='fd', password='x', role='RECEPTIONIST', assigned_branch=b)
        self.fd2 = User.objects.create_user(username='fd2', password='x', role='RECEPTIONIST', assigned_branch=b2)

    def up(self, c, data, name='a.pdf', **extra):
        return c.post('/api/patient-documents/', {'file': SimpleUploadedFile(name, data), 'kind': 'ID_CARD', **extra}, format='multipart')

    def test_upload_checks_magic_bytes_and_size(self):
        c = client(self.pu)
        self.assertEqual(self.up(c, b'%PDF-1.4 hello').status_code, 201)
        self.assertEqual(self.up(c, b'MZ not a pdf', name='x.pdf').status_code, 400)
        self.assertEqual(self.up(c, b'%PDF' + b'0' * (3 * 1024 * 1024)).status_code, 400)

    def test_file_is_served_only_to_owner_and_own_branch(self):
        doc_id = self.up(client(self.pu), b'%PDF-1.4 hello').json()['id']
        self.assertEqual(client(self.pu).get(f'/api/patient-documents/{doc_id}/file/').status_code, 200)
        self.assertEqual(client(self.fd).get(f'/api/patient-documents/{doc_id}/file/').status_code, 200)
        self.assertEqual(client(self.fd2).get(f'/api/patient-documents/{doc_id}/file/').status_code, 404)

    def test_patient_invoices_endpoint(self):
        r = client(self.pu).get('/api/patient/invoices/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['invoices'], [])
