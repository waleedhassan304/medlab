import datetime
from decimal import Decimal

from django.core import signing
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department, Profile, ReferenceInterval
from apps.clinical.models import DiagnosticOrder, HomeCollectionRequest, Patient, Result, Specimen
from apps.compliance.models import AdverseIncident


def future_slot(days=2, hour=10):
    d = (timezone.localtime() + datetime.timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)
    return d.isoformat()


class PatientBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='B1', city='L', address='a', phone='1')
        cls.dept = Department.objects.create(name='Hem', code='HEM')
        cls.analyte = Analyte.objects.create(department=cls.dept, code='HB', name='Hemoglobin', unit='g/dL')
        ReferenceInterval.objects.create(analyte=cls.analyte, gender='ALL', normal_low=12, normal_high=17)
        cls.profile = Profile.objects.create(code='CBC', name='CBC', department=cls.dept, standard_price=800)
        cls.big = Profile.objects.create(code='BIG', name='Big panel', department=cls.dept, standard_price=3500)
        cls.profile.analytes.add(cls.analyte)
        mk = lambda n, role: User.objects.create_user(username=n, password='Pass12345', role=role, assigned_branch=cls.b1)
        cls.pat_user = User.objects.create_user(username='pat', password='Pass12345', role='PATIENT')
        cls.other_user = User.objects.create_user(username='pat2', password='Pass12345', role='PATIENT')
        cls.patient = Patient.objects.create(full_name='Pat One', gender='M', age_years=40, phone_number='1', registered_branch=cls.b1, user_account=cls.pat_user)
        cls.other = Patient.objects.create(full_name='Pat Two', gender='M', age_years=30, phone_number='2', registered_branch=cls.b1, user_account=cls.other_user)
        cls.admin = mk('ladm', 'LAB_ADMIN')
        cls.rider = mk('rider', 'PHLEBOTOMIST')
        cls.rider2 = mk('rider2', 'PHLEBOTOMIST')
        cls.tech = mk('tech', 'TECHNICIAN')

    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # throttle counters live in the cache

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def book(self, user=None, **kw):
        body = {'profile_ids': [self.profile.id], 'address': '12 Canal Road, Lahore', 'slot': future_slot(), **kw}
        return self.api(user or self.pat_user).post('/api/patient/bookings/', body, format='json')


class RegisterTests(PatientBase):
    def reg(self, **kw):
        body = {'username': 'newbie', 'password': 'StrongPass#2026', 'full_name': 'New Person', 'phone_number': '0300', 'gender': 'F', 'age': 29, **kw}
        return APIClient().post('/api/patient/register/', body, format='json')

    def test_register_creates_patient_user_and_login_works(self):
        r = self.reg()
        self.assertEqual(r.status_code, 201)
        u = User.objects.get(username='newbie')
        self.assertEqual((u.role, Patient.objects.get(user_account=u).full_name), ('PATIENT', 'New Person'))
        self.assertEqual(APIClient().post('/api/auth/login/', {'username': 'newbie', 'password': 'StrongPass#2026'}, format='json').status_code, 200)

    def test_validation(self):
        self.assertEqual(self.reg(username='pat').status_code, 400)
        self.assertEqual(self.reg(password='123').status_code, 400)
        self.assertEqual(self.reg(age=300).status_code, 400)
        self.assertEqual(self.reg(phone_number='').status_code, 400)

    def test_cannot_register_as_other_role(self):
        self.reg(role='SUPER_ADMIN')
        self.assertEqual(User.objects.get(username='newbie').role, 'PATIENT')


class BookingTests(PatientBase):
    def test_booking_creates_order_tube_invoice_and_fee(self):
        r = self.book()
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.json()['fee'], r.json()['total']), (300.0, 1100.0))
        v = HomeCollectionRequest.objects.get()
        self.assertEqual((v.status, v.order.specimens.get().status, v.order.invoice.dues_amount), ('REQUESTED', 'PENDING_DRAW', Decimal('1100')))
        self.assertEqual(Result.objects.filter(specimen__order=v.order).count(), 1)

    def test_fee_waived_over_threshold(self):
        r = self.book(profile_ids=[self.big.id])
        self.assertEqual((r.json()['fee'], r.json()['total']), (0.0, 3500.0))

    def test_slot_rules(self):
        self.assertEqual(self.book(slot=future_slot(hour=3)).status_code, 400)
        self.assertEqual(self.book(slot=(timezone.now() + datetime.timedelta(minutes=30)).isoformat()).status_code, 400)
        self.assertEqual(self.book(slot=future_slot(days=30)).status_code, 400)
        self.assertEqual(self.book(address='short').status_code, 400)
        self.assertEqual(self.book(profile_ids=[]).status_code, 400)

    def test_capacity_limit(self):
        for _ in range(3):
            self.assertEqual(self.book().status_code, 201)
        r = self.book(user=self.other_user)
        self.assertEqual((r.status_code, r.json()['code']), (409, 'SLOT_FULL'))

    def test_cancel_only_before_departure_and_only_own(self):
        vid = self.book().json()['id']
        self.assertEqual(self.api(self.other_user).post(f'/api/patient/bookings/{vid}/cancel/').status_code, 404)
        self.assertEqual(self.api(self.pat_user).post(f'/api/patient/bookings/{vid}/cancel/').status_code, 200)
        v = HomeCollectionRequest.objects.get()
        self.assertEqual((v.status, v.order.status, v.order.invoice.dues_amount), ('CANCELLED', 'CANCELLED', Decimal('0')))
        v.status = 'EN_ROUTE'
        v.save()
        self.assertEqual(self.api(self.pat_user).post(f'/api/patient/bookings/{vid}/cancel/').status_code, 409)

    def test_staff_cannot_use_patient_endpoints(self):
        self.assertEqual(self.api(self.admin).get('/api/patient/bookings/').status_code, 403)


class HomeVisitFlowTests(PatientBase):
    def setUp(self):
        super().setUp()
        self.vid = self.book().json()['id']
        v = HomeCollectionRequest.objects.get(pk=self.vid)
        v.scheduled_slot = timezone.now()
        v.save()

    def act(self, user, name, **body):
        return self.api(user).post(f'/api/phlebotomist/visits/{self.vid}/{name}/', body, format='json')

    def test_assign_rules(self):
        c = self.api(self.admin)
        self.assertEqual(c.post(f'/api/home-visits/{self.vid}/assign/', {'phlebotomist': self.tech.id}, format='json').status_code, 400)
        self.assertEqual(c.post(f'/api/home-visits/{self.vid}/assign/', {'phlebotomist': self.rider.id}, format='json').status_code, 200)
        self.assertEqual(HomeCollectionRequest.objects.get().status, 'ASSIGNED')
        self.assertEqual(self.api(self.rider).get('/api/home-visits/').status_code, 403)

    def assigned(self):
        self.api(self.admin).post(f'/api/home-visits/{self.vid}/assign/', {'phlebotomist': self.rider.id}, format='json')

    def test_full_visit_with_tracking_and_collection(self):
        self.assigned()
        track = lambda: self.api(self.pat_user).get(f'/api/patient/bookings/{self.vid}/track/').json()
        self.assertEqual(self.act(self.rider, 'arrive').status_code, 409)
        self.assertEqual(self.act(self.rider, 'start').status_code, 200)
        self.assertIsNone(track()['latitude'])
        self.assertEqual(self.act(self.rider, 'location', latitude='31.5204', longitude='74.3587').status_code, 200)
        t = track()
        self.assertEqual((t['status'], t['latitude']), ('EN_ROUTE', 31.5204))
        self.assertEqual(self.act(self.rider, 'location', latitude='95', longitude='10').status_code, 400)
        self.assertEqual(self.act(self.rider, 'arrive').status_code, 200)
        barcode = Specimen.objects.get().barcode
        self.assertEqual(self.act(self.rider, 'collect', tubes=[barcode], temperature='4.5').status_code, 400)  # identity missing
        self.assertEqual(self.act(self.rider, 'collect', identity_verified=True, tubes=['WRONG'], temperature='4.5').status_code, 400)
        ok = self.act(self.rider, 'collect', identity_verified=True, tubes=[barcode], temperature='4.5')
        self.assertEqual((ok.status_code, ok.json()['warning']), (200, None))
        sp = Specimen.objects.get()
        self.assertEqual((sp.status, sp.collector, HomeCollectionRequest.objects.get().status), ('COLLECTED', self.rider, 'COLLECTED'))

    def test_cold_chain_excursion_logs_incident(self):
        self.assigned()
        self.act(self.rider, 'start')
        self.act(self.rider, 'arrive')
        r = self.act(self.rider, 'collect', identity_verified=True, tubes=[Specimen.objects.get().barcode], temperature='14')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['warning'])
        self.assertEqual(AdverseIncident.objects.count(), 1)

    def test_other_rider_cannot_touch_visit(self):
        self.assigned()
        self.assertEqual(self.act(self.rider2, 'start').status_code, 404)

    def test_failed_visit_cancels_order(self):
        self.assigned()
        self.act(self.rider, 'start')
        self.assertEqual(self.act(self.rider, 'fail', reason='no').status_code, 400)
        self.assertEqual(self.act(self.rider, 'fail', reason='Patient refused the draw').status_code, 200)
        self.assertEqual(DiagnosticOrder.objects.get().status, 'CANCELLED')
        self.assertEqual(DiagnosticOrder.objects.get().invoice.dues_amount, Decimal('0'))

    def test_today_list(self):
        self.assigned()
        d = self.api(self.rider).get('/api/phlebotomist/today/').json()
        self.assertEqual((d['assigned'], d['pending'], len(d['visits'][0]['tubes'])), (1, 1, 1))


class VaultAndBiomarkerTests(PatientBase):
    def released(self, number, value, patient=None, days_ago=0):
        p = patient or self.patient
        o = DiagnosticOrder.objects.create(order_number=number, patient=p, branch=self.b1, status='DELIVERED')
        sp = Specimen.objects.create(barcode='BC-' + number, order=o, department=self.dept, status='PROCESSED')
        r = Result.objects.create(specimen=sp, analyte=self.analyte, measured_value=str(value), numeric_value=Decimal(str(value)), is_abnormal=value < 12)
        Result.objects.filter(pk=r.pk).update(created_at=timezone.now() - datetime.timedelta(days=days_ago))
        return o

    def test_vault_lists_only_own_released(self):
        a = self.released('A', 14)
        self.released('B', 14, patient=self.other)
        DiagnosticOrder.objects.create(order_number='C', patient=self.patient, branch=self.b1, status='VERIFIED')
        rows = self.api(self.pat_user).get('/api/patient/reports/').json()
        self.assertEqual([r['order_id'] for r in rows], [a.id])

    def test_share_link_works_then_expires_and_rejects_tampering(self):
        o = self.released('A', 14)
        r = self.api(self.pat_user).post(f'/api/patient/reports/{o.id}/share/')
        self.assertEqual(r.status_code, 200)
        token = r.json()['path'].split('/')[-2]
        ok = APIClient().get(r.json()['path'])
        self.assertEqual((ok.status_code, ok.content[:4]), (200, b'%PDF'))
        self.assertEqual(APIClient().get(f'/api/share/{token}x/').status_code, 410)
        import time
        from unittest import mock
        with mock.patch('time.time', return_value=time.time() + 49 * 3600):
            self.assertEqual(APIClient().get(r.json()['path']).status_code, 410)

    def test_cannot_share_someone_elses_report(self):
        o = self.released('B', 14, patient=self.other)
        self.assertEqual(self.api(self.pat_user).post(f'/api/patient/reports/{o.id}/share/').status_code, 404)

    def test_biomarker_trend_labels(self):
        self.released('A', 9, days_ago=30)
        self.released('B', 11, days_ago=0)
        row = self.api(self.pat_user).get('/api/patient/biomarkers/').json()[0]
        self.assertEqual((row['trend'], row['latest'], row['previous']), ('Improving', 11.0, 9.0))

    def test_biomarker_worsening_and_stable(self):
        self.released('A', 13, days_ago=30)
        self.released('B', 9, days_ago=0)
        self.assertEqual(self.api(self.pat_user).get('/api/patient/biomarkers/').json()[0]['trend'], 'Worsening')
        DiagnosticOrder.objects.all().delete()
        self.released('C', 14, days_ago=30)
        self.released('D', 14.1, days_ago=0)
        self.assertEqual(self.api(self.pat_user).get('/api/patient/biomarkers/').json()[0]['trend'], 'Stable')

    def test_dashboard(self):
        self.released('A', 9)
        d = self.api(self.pat_user).get('/api/patient/dashboard/').json()
        self.assertEqual((d['reports_available'], d['flagged_results']), (1, 1))
