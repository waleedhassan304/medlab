from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department
from apps.clinical.models import DiagnosticOrder, Patient, Result, Specimen
from apps.clinical.verification import CODE_RE, new_code
from apps.compliance.models import AdverseIncident, AuditLog


class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.b = Branch.objects.create(code='B1', name='Lahore Hub', city='L', address='a', phone='1')
        mk = lambda n, role, **kw: User.objects.create_user(username=n, password='Pass12345', role=role, assigned_branch=self.b, **kw)
        self.path = mk('path', 'PATHOLOGIST', first_name='Shireen', last_name='Akram', council_registration_number='PMDC-1')
        self.sa = mk('sa', 'SUPER_ADMIN')
        self.recep = mk('rc', 'RECEPTIONIST')
        self.phleb = mk('ph', 'PHLEBOTOMIST')
        self.dept = Department.objects.create(name='Hem', code='HEM')
        self.analyte = Analyte.objects.create(department=self.dept, code='HB', name='Hemoglobin', unit='g/dL')
        self.patient = Patient.objects.create(full_name='Muhammad Ali', gender='M', age_years=38, phone_number='1', registered_branch=self.b)

    def api(self, u):
        c = APIClient()
        c.force_authenticate(u)
        return c

    def verified_order(self, number='O1'):
        o = DiagnosticOrder.objects.create(order_number=number, patient=self.patient, branch=self.b, status='VERIFIED')
        sp = Specimen.objects.create(barcode='BC-' + number, order=o, department=self.dept, status='RECEIVED_BENCH')
        r = Result.objects.create(specimen=sp, analyte=self.analyte, measured_value='14.2', numeric_value=Decimal('14.2'), unit='g/dL')
        return o, r

    def signed(self):
        o, r = self.verified_order()
        pw = 'Pass12345'
        self.assertEqual(self.api(self.path).post(f'/api/orders/{o.id}/sign_report/', {'password': pw}, format='json').status_code, 200)
        o.refresh_from_db()
        return o, r


class VerifyTests(Base):
    def test_signing_seals_with_code_and_hash(self):
        o, _ = self.signed()
        self.assertTrue(CODE_RE.match(o.security_code))
        self.assertEqual(len(o.report_hash), 64)

    def test_verify_shows_authenticity_without_values_or_full_name(self):
        o, _ = self.signed()
        r = APIClient().get(f'/api/public/verify/{o.security_code.lower()}/')
        j = r.json()
        self.assertEqual((r.status_code, j['status']), (200, 'VERIFIED'))
        self.assertEqual(j['patient'], 'M. A. 38Y / Male')
        self.assertNotIn('14.2', str(j))
        self.assertNotIn('Muhammad', str(j))
        self.assertIn('Shireen', j['pathologist'])

    def test_tampering_after_signing_is_detected(self):
        o, r = self.signed()
        Result.objects.filter(pk=r.pk).update(measured_value='9.9')
        self.assertEqual(APIClient().get(f'/api/public/verify/{o.security_code}/').json()['status'], 'INTEGRITY_FAILED')

    def test_unknown_malformed_and_unsigned_look_the_same(self):
        o, _ = self.verified_order()
        a = APIClient().get(f'/api/public/verify/{new_code()}/')
        b = APIClient().get('/api/public/verify/garbage/')
        self.assertEqual((a.status_code, b.status_code, a.json()), (404, 404, b.json()))

    def test_certificate_and_fraud_report(self):
        o, _ = self.signed()
        cert = APIClient().get(f'/api/public/verify/{o.security_code}/certificate.pdf')
        self.assertEqual((cert.status_code, cert.content[:4]), (200, b'%PDF'))
        bad = APIClient().post('/api/public/fraud-reports/', {'code': o.security_code, 'description': 'short'}, format='json')
        self.assertEqual(bad.status_code, 400)
        ok = APIClient().post('/api/public/fraud-reports/', {'code': o.security_code, 'contact': '0300', 'description': 'The value was changed on paper'}, format='json')
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(AdverseIncident.objects.filter(title__startswith='Document integrity').count(), 1)

    def test_codes_are_unique_and_unambiguous(self):
        codes = {new_code() for _ in range(50)}
        self.assertEqual(len(codes), 50)
        self.assertFalse(any(c in code[4:] for code in codes for c in 'O0I1'))


class SyncTests(Base):
    def action(self, cid, spec, typ='CONFIRM_COLLECTION', **kw):
        return {'client_id': cid, 'type': typ, 'specimenId': spec.id, 'temperature': '4', **kw}

    def pending(self, n='1'):
        o = DiagnosticOrder.objects.create(order_number='S' + n, patient=self.patient, branch=self.b)
        return Specimen.objects.create(barcode='BC-S' + n, order=o, department=self.dept, status='PENDING_DRAW')

    def sync(self, user, actions):
        return self.api(user).post('/api/v1/sync/batch', {'actions': actions}, format='json')

    def test_applied_idempotent_and_conflict(self):
        sp = self.pending()
        r = self.sync(self.phleb, [self.action('c1', sp)]).json()
        self.assertEqual(r['results'][0]['status'], 'APPLIED')
        sp.refresh_from_db()
        self.assertEqual(sp.status, 'COLLECTED')
        again = self.sync(self.phleb, [self.action('c1', sp)]).json()
        self.assertEqual(again['results'][0]['status'], 'ALREADY_APPLIED')
        conflict = self.sync(self.phleb, [self.action('c2', sp)]).json()
        self.assertEqual(conflict['results'][0]['status'], 'CONFLICT')

    def test_unknown_malformed_and_forbidden(self):
        sp = self.pending()
        res = self.sync(self.recep, [{'client_id': 'x', 'type': 'DROP_TABLE'}, {'type': 'CONFIRM_COLLECTION'}, {'client_id': 'm', 'type': 'UPDATE_RESULT'},
                                      self.action('f1', sp, typ='VERIFY_ORDER', orderId=sp.order_id)]).json()['results']
        self.assertEqual([r['status'] for r in res], ['REJECTED'] * 4)

    def test_applied_actions_are_audited_and_batch_limit(self):
        sp = self.pending()
        self.sync(self.phleb, [self.action('c9', sp)])
        self.assertTrue(AuditLog.objects.filter(action='sync.applied', entity_id='c9').exists())
        self.assertEqual(self.sync(self.phleb, [{}] * 101).status_code, 400)

    def test_requires_login(self):
        self.assertIn(APIClient().post('/api/v1/sync/batch', {'actions': []}, format='json').status_code, (401, 403))


class MaintenanceTests(Base):
    def tearDown(self):
        cache.clear()

    def test_read_only_blocks_writes_but_not_reads_or_switch(self):
        self.assertEqual(self.api(self.recep).post('/api/v1/system/maintenance', {'read_only': True}, format='json').status_code, 403)
        self.assertEqual(self.api(self.sa).post('/api/v1/system/maintenance', {'read_only': True, 'message': 'Upgrade'}, format='json').json()['read_only_mode'], True)
        sp = Specimen.objects.create(barcode='B', order=DiagnosticOrder.objects.create(order_number='M', patient=self.patient, branch=self.b), department=self.dept, status='PENDING_DRAW')
        self.assertEqual(self.api(self.phleb).post(f'/api/specimens/{sp.id}/confirm_collection/', {}, format='json').status_code, 503)
        self.assertEqual(self.api(self.phleb).get('/api/specimens/').status_code, 200)
        self.assertEqual(self.api(self.sa).post('/api/v1/system/maintenance', {'read_only': False}, format='json').json()['read_only_mode'], False)
        self.assertEqual(self.api(self.phleb).post(f'/api/specimens/{sp.id}/confirm_collection/', {}, format='json').status_code, 200)

    def test_public_status_and_sop(self):
        self.assertEqual(APIClient().get('/api/v1/system/maintenance').json()['maintenance_active'], False)
        r = APIClient().get('/api/v1/system/sop.pdf')
        self.assertEqual((r.status_code, r.content[:4]), (200, b'%PDF'))
