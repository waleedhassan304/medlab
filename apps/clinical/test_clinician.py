import datetime
import io
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department
from apps.clinical.models import DiagnosticOrder, Patient, Result, Specimen
from apps.compliance.models import AuditLog, CriticalNotification, QualityControlRun
from apps.finance.models import DoctorCommissionEntry, Invoice


class ClinBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='B1', city='L', address='a', phone='1')
        mk = lambda n, role, **kw: User.objects.create_user(username=n, password='Pass12345', role=role, assigned_branch=cls.b1, **kw)
        cls.path = mk('path', 'PATHOLOGIST')
        cls.doc = mk('doc', 'REFERRING_DOCTOR')
        cls.doc2 = mk('doc2', 'REFERRING_DOCTOR')
        cls.tech = mk('tech', 'TECHNICIAN')
        cls.dept = Department.objects.create(name='Hem', code='HEM')
        cls.analyte = Analyte.objects.create(department=cls.dept, code='HB', name='Hemoglobin', unit='g/dL', delta_check_threshold=Decimal('1.0'))
        cls.patient = Patient.objects.create(full_name='P', gender='M', age_years=40, phone_number='1', registered_branch=cls.b1)

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def order(self, number='O1', status='VERIFIED', doctor=None, value='14', critical=False):
        o = DiagnosticOrder.objects.create(order_number=number, patient=self.patient, branch=self.b1, status=status, referring_doctor=doctor or self.doc)
        sp = Specimen.objects.create(barcode='BC-' + number, order=o, department=self.dept, status='RECEIVED_BENCH')
        r = Result.objects.create(specimen=sp, analyte=self.analyte, measured_value=value, numeric_value=Decimal(value), is_critical_high=critical)
        return o, r


class SignTests(ClinBase):
    def sign(self, o, **extra):
        return self.api(self.path).post(f'/api/orders/{o.id}/sign_report/', {'password': 'Pass12345', **extra}, format='json')

    def test_wrong_password_and_wrong_state(self):
        o, _ = self.order()
        self.assertEqual(self.api(self.path).post(f'/api/orders/{o.id}/sign_report/', {'password': 'nope'}, format='json').status_code, 403)
        o2, _ = self.order('O2', status='IN_PROCESS')
        self.assertEqual(self.sign(o2).status_code, 409)

    def test_sign_marks_results_verified_and_releases(self):
        o, r = self.order()
        self.assertEqual(self.sign(o).status_code, 200)
        o.refresh_from_db()
        r.refresh_from_db()
        self.assertEqual((o.status, r.verified_by), ('DELIVERED', self.path))
        self.assertTrue(AuditLog.objects.filter(action='order.sign').exists())

    def test_unnotified_critical_blocks_unless_reason(self):
        o, r = self.order(critical=True)
        res = self.sign(o)
        self.assertEqual((res.status_code, res.json()['code']), (409, 'CRITICAL_NOT_NOTIFIED'))
        self.assertEqual(self.sign(o, release_with_pending_reason='short').status_code, 409)
        self.assertEqual(self.sign(o, release_with_pending_reason='Patient unreachable, doctor informed').status_code, 200)

    def test_notified_critical_does_not_block(self):
        o, r = self.order(critical=True)
        CriticalNotification.objects.create(result=r, notified_by=self.tech, method='PHONE', read_back_confirmed=True, recipient_name='Dr')
        self.assertEqual(self.sign(o).status_code, 200)

    def test_qc_lock_blocks(self):
        o, _ = self.order()
        QualityControlRun.objects.create(analyte=self.analyte, target_mean=1, standard_deviation=1, measured_value=9, z_score=8, is_in_control=False)
        self.assertEqual(self.sign(o).json()['code'], 'QC_LOCK')

    def test_doctor_cannot_sign(self):
        o, _ = self.order()
        self.assertEqual(self.api(self.doc).post(f'/api/orders/{o.id}/sign_report/', {'password': 'Pass12345'}, format='json').status_code, 403)


class VerifyTests(ClinBase):
    def test_verify_with_critical_result_does_not_crash(self):
        o, _ = self.order(status='IN_PROCESS', critical=True)
        r = self.api(self.tech).post(f'/api/orders/{o.id}/verify_order/')
        self.assertEqual(r.status_code, 200)
        o.refresh_from_db()
        self.assertEqual(o.status, 'VERIFIED')


class NarrativeAndPdfTests(ClinBase):
    def test_narrative_only_before_signing(self):
        o, _ = self.order()
        c = self.api(self.path)
        self.assertEqual(c.post(f'/api/orders/{o.id}/narrative/', {'text': 'Smear shows microcytosis.'}, format='json').status_code, 200)
        o.refresh_from_db()
        self.assertIn('microcytosis', o.narrative_report)
        o.status = 'DELIVERED'
        o.save()
        self.assertEqual(c.post(f'/api/orders/{o.id}/narrative/', {'text': 'x'}, format='json').status_code, 409)

    def test_doctor_pdf_only_when_released(self):
        o, _ = self.order()
        c = self.api(self.doc)
        self.assertEqual(c.get(f'/api/orders/{o.id}/report_pdf/').status_code, 409)
        o.status = 'DELIVERED'
        o.save()
        r = c.get(f'/api/orders/{o.id}/report_pdf/')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b'%PDF'))

    def test_other_doctor_cannot_open_pdf(self):
        o, _ = self.order(status='DELIVERED')
        self.assertEqual(self.api(self.doc2).get(f'/api/orders/{o.id}/report_pdf/').status_code, 404)


class DoctorPortalTests(ClinBase):
    def test_dashboard_roster_scoped_to_doctor(self):
        self.order('O1', status='DELIVERED', doctor=self.doc)
        self.order('O2', status='DELIVERED', doctor=self.doc2)
        c = self.api(self.doc)
        d = c.get('/api/doctor/dashboard/').json()
        self.assertEqual((d['orders_this_month'], d['reports_ready']), (1, 1))
        self.assertEqual([r['order_number'] for r in c.get('/api/doctor/roster/').json()], ['O1'])
        self.assertEqual(self.api(self.tech).get('/api/doctor/roster/').status_code, 403)

    def test_zip_rejects_foreign_or_unreleased_and_works_for_own(self):
        a, _ = self.order('A', status='DELIVERED', doctor=self.doc)
        b, _ = self.order('B', status='DELIVERED', doctor=self.doc2)
        c, _ = self.order('C', status='VERIFIED', doctor=self.doc)
        cl = self.api(self.doc)
        self.assertEqual(cl.get(f'/api/doctor/reports.zip?ids={a.id},{b.id}').status_code, 404)
        self.assertEqual(cl.get(f'/api/doctor/reports.zip?ids={c.id}').status_code, 404)
        r = cl.get(f'/api/doctor/reports.zip?ids={a.id}')
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'application/zip'))

    def test_commission_statement_pdf(self):
        o, _ = self.order(status='DELIVERED')
        inv = Invoice.objects.create(invoice_number='I1', order=o, patient=self.patient, branch=self.b1)
        DoctorCommissionEntry.objects.create(doctor=self.doc, order=o, invoice=inv, billed_amount=1000, commission_earned=150)
        r = self.api(self.doc).get('/api/doctor/commission-statement/')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b'%PDF'))

    def test_analytics_has_own_data_only(self):
        self.order('O1', doctor=self.doc, status='DELIVERED')
        self.order('O2', doctor=self.doc2, status='DELIVERED')
        self.assertEqual(self.api(self.doc).get('/api/doctor/analytics/').json()['results_total'], 1)


class TrendTests(ClinBase):
    def test_trend_points_and_drift(self):
        for i, v in enumerate(['10', '11', '12.5']):
            _, r = self.order(f'T{i}', status='DELIVERED', value=v)
            Result.objects.filter(pk=r.pk).update(created_at=timezone.now() - datetime.timedelta(days=10 - i * 4))
        out = self.api(self.doc).get(f'/api/results/trend/?patient={self.patient.id}&analyte={self.analyte.id}').json()
        self.assertEqual([p['value'] for p in out['points']], [10.0, 11.0, 12.5])
        self.assertEqual(out['drift'], 'Upward drift')

    def test_trend_needs_params(self):
        self.assertEqual(self.api(self.doc).get('/api/results/trend/').status_code, 400)


class QueueAndCriticalLogTests(ClinBase):
    def test_queue_categories(self):
        self.order('N', value='14')
        self.order('C', value='25', critical=True)
        d = self.api(self.path).get('/api/pathologist/queue/').json()
        self.assertEqual(d['counts'], {'CRITICAL_HOLD': 1, 'DELTA': 0, 'ROUTINE': 1})
        self.assertEqual(d['rows'][0]['order_number'], 'C')
        self.assertEqual(self.api(self.doc).get('/api/pathologist/queue/').status_code, 403)

    def test_critical_log_lists_notifications(self):
        _, r = self.order(critical=True)
        CriticalNotification.objects.create(result=r, notified_by=self.tech, method='PHONE', read_back_confirmed=True, recipient_name='Dr X')
        rows = self.api(self.path).get('/api/critical-notifications/').json()
        self.assertEqual((len(rows), rows[0]['recipient']), (1, 'Dr X'))


class ProfileTests(ClinBase):
    def png(self, size=(10, 10)):
        buf = io.BytesIO()
        Image.new('RGB', size, 'white').save(buf, 'PNG')
        return SimpleUploadedFile('sig.png', buf.getvalue(), content_type='image/png')

    def test_update_profile_cannot_change_role(self):
        c = self.api(self.doc)
        r = c.patch('/api/profile/', {'phone_number': '0300', 'role': 'SUPER_ADMIN'}, format='json')
        self.assertEqual((r.status_code, r.json()['phone_number'], r.json()['role']), (200, '0300', 'REFERRING_DOCTOR'))

    def test_signature_upload_and_rejects_non_image(self):
        c = self.api(self.doc)
        self.assertEqual(c.post('/api/profile/', {'digital_signature': self.png()}, format='multipart').status_code, 201)
        self.assertTrue(c.get('/api/profile/').json()['has_signature'])
        bad = SimpleUploadedFile('x.png', b'not an image', content_type='image/png')
        self.assertEqual(c.post('/api/profile/', {'digital_signature': bad}, format='multipart').status_code, 400)
