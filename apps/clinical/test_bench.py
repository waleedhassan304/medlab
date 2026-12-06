import datetime
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.branches.models import Branch
from apps.catalog.models import Analyte, Department, ReferenceInterval
from apps.clinical.models import DiagnosticOrder, Patient, Result, Specimen
from apps.compliance.models import CriticalNotification, QualityControlRun
from apps.shifts.models import ShiftRoster


class BenchBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.b1 = Branch.objects.create(code='B1', name='B1', city='L', address='a', phone='1')
        cls.b2 = Branch.objects.create(code='B2', name='B2', city='L', address='a', phone='2')
        cls.tech = User.objects.create_user(username='tech', password='x', role='TECHNICIAN', assigned_branch=cls.b1)
        cls.other_tech = User.objects.create_user(username='tech2', password='x', role='TECHNICIAN', assigned_branch=cls.b2)
        cls.recep = User.objects.create_user(username='rc', password='x', role='RECEPTIONIST', assigned_branch=cls.b1)
        cls.doc = User.objects.create_user(username='doc', password='x', role='REFERRING_DOCTOR', assigned_branch=cls.b1)
        cls.dept = Department.objects.create(name='Hem', code='HEM')
        cls.analyte = Analyte.objects.create(department=cls.dept, code='HB', name='Hemoglobin', unit='g/dL',
                                             delta_check_threshold=Decimal('2.5'), delta_timeframe_hours=72)
        ReferenceInterval.objects.create(analyte=cls.analyte, gender='ALL', normal_low=12, normal_high=17, critical_low=7, critical_high=20)
        cls.patient = Patient.objects.create(full_name='P', gender='M', age_years=40, phone_number='1', registered_branch=cls.b1)
        cls.order = DiagnosticOrder.objects.create(order_number='O1', patient=cls.patient, branch=cls.b1, referring_doctor=cls.doc)

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def specimen(self, status='COLLECTED', barcode='BC-1', collected_ago_h=1):
        return Specimen.objects.create(barcode=barcode, order=self.order, department=self.dept, status=status,
                                       collected_at=timezone.now() - datetime.timedelta(hours=collected_ago_h))


class AccessionAndRejectTests(BenchBase):
    def test_accession_moves_to_bench(self):
        sp = self.specimen()
        r = self.api(self.tech).post(f'/api/specimens/{sp.id}/accession/', {'condition': 'ACCEPTABLE'}, format='json')
        self.assertEqual(r.status_code, 200)
        sp.refresh_from_db()
        self.assertEqual((sp.status, sp.technician_receiver), ('RECEIVED_BENCH', self.tech))

    def test_accession_wrong_state_conflict_and_bad_condition(self):
        sp = self.specimen(status='RECEIVED_BENCH')
        self.assertEqual(self.api(self.tech).post(f'/api/specimens/{sp.id}/accession/', {}, format='json').status_code, 409)
        sp2 = self.specimen(barcode='BC-2')
        self.assertEqual(self.api(self.tech).post(f'/api/specimens/{sp2.id}/accession/', {'condition': 'HEMOLYZED'}, format='json').status_code, 400)

    def test_stale_specimen_needs_override(self):
        sp = self.specimen(collected_ago_h=30)
        r = self.api(self.tech).post(f'/api/specimens/{sp.id}/accession/', {}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (409, 'SPECIMEN_EXPIRED_STABILITY'))

    def test_reject_creates_redraw(self):
        sp = self.specimen()
        r = self.api(self.tech).post(f'/api/specimens/{sp.id}/reject/', {'reason_code': 'CLOTTED'}, format='json')
        self.assertEqual(r.status_code, 200)
        sp.refresh_from_db()
        self.assertEqual(sp.status, 'REJECTED')
        redraw = Specimen.objects.get(barcode=r.json()['redraw_barcode'])
        self.assertEqual((redraw.status, redraw.order_id), ('PENDING_DRAW', self.order.id))

    def test_reject_needs_valid_code_and_state(self):
        sp = self.specimen()
        c = self.api(self.tech)
        self.assertEqual(c.post(f'/api/specimens/{sp.id}/reject/', {'reason_code': 'NOPE'}, format='json').status_code, 400)
        c.post(f'/api/specimens/{sp.id}/reject/', {'reason_code': 'CLOTTED'}, format='json')
        self.assertEqual(c.post(f'/api/specimens/{sp.id}/reject/', {'reason_code': 'CLOTTED'}, format='json').status_code, 409)

    def test_other_branch_cannot_accession(self):
        sp = self.specimen()
        self.assertEqual(self.api(self.other_tech).post(f'/api/specimens/{sp.id}/accession/', {}, format='json').status_code, 404)

    def test_receptionist_cannot_accession(self):
        sp = self.specimen()
        self.assertEqual(self.api(self.recep).post(f'/api/specimens/{sp.id}/accession/', {}, format='json').status_code, 403)


class ResultEntryTests(BenchBase):
    def result(self, barcode='BC-R'):
        sp = self.specimen(status='RECEIVED_BENCH', barcode=barcode)
        return Result.objects.create(specimen=sp, analyte=self.analyte, measured_value='')

    def test_normal_value_flags(self):
        r = self.result()
        out = self.api(self.tech).post(f'/api/results/{r.id}/enter/', {'value': '14.5'}, format='json').json()
        self.assertEqual((out['is_abnormal'], out['is_critical_high'], out['reference_range_display']), (False, False, '12 - 17'))

    def test_abnormal_and_critical_flags(self):
        r = self.result()
        out = self.api(self.tech).post(f'/api/results/{r.id}/enter/', {'value': '21'}, format='json').json()
        self.assertTrue(out['is_abnormal'] and out['is_critical_high'])

    def test_delta_failure_blocks_until_confirmed(self):
        old = self.result('BC-OLD')
        self.api(self.tech).post(f'/api/results/{old.id}/enter/', {'value': '14.5'}, format='json')
        new = self.result('BC-NEW')
        c = self.api(self.tech)
        r = c.post(f'/api/results/{new.id}/enter/', {'value': '10.0'}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (409, 'DELTA_FAILED'))
        r = c.post(f'/api/results/{new.id}/enter/', {'value': '10.0', 'delta_confirmed': True}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['delta_flag'])

    def test_needs_accessioned_specimen_and_value(self):
        sp = self.specimen(status='COLLECTED', barcode='BC-X')
        r = Result.objects.create(specimen=sp, analyte=self.analyte, measured_value='')
        c = self.api(self.tech)
        self.assertEqual(c.post(f'/api/results/{r.id}/enter/', {'value': '1'}, format='json').status_code, 409)
        r2 = self.result('BC-Y')
        self.assertEqual(c.post(f'/api/results/{r2.id}/enter/', {'value': ' '}, format='json').status_code, 400)

    def test_verified_result_cannot_be_overwritten(self):
        r = self.result()
        r.verified_at = timezone.now()
        r.save()
        self.assertEqual(self.api(self.tech).post(f'/api/results/{r.id}/enter/', {'value': '14'}, format='json').status_code, 409)

    def test_critical_notification_flow(self):
        r = self.result()
        c = self.api(self.tech)
        c.post(f'/api/results/{r.id}/enter/', {'value': '5'}, format='json')
        self.assertEqual(len(c.get('/api/results/critical/').json()), 1)
        self.assertEqual(c.post(f'/api/results/{r.id}/notify_critical/', {'method': 'PHONE'}, format='json').status_code, 400)
        ok = c.post(f'/api/results/{r.id}/notify_critical/', {'method': 'PHONE', 'read_back_confirmed': True}, format='json')
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(CriticalNotification.objects.get().notified_user, self.doc)
        self.assertEqual(len(c.get('/api/results/critical/').json()), 0)

    def test_non_critical_cannot_be_notified(self):
        r = self.result()
        self.api(self.tech).post(f'/api/results/{r.id}/enter/', {'value': '14'}, format='json')
        self.assertEqual(self.api(self.tech).post(f'/api/results/{r.id}/notify_critical/', {'recipient_name': 'x'}, format='json').status_code, 400)


class QcTests(BenchBase):
    def record(self, value, **extra):
        return self.api(self.tech).post('/api/qc-runs/record/', {'analyte': self.analyte.id, 'measured_value': value,
                                                                 'target_mean': 125, 'standard_deviation': 4.2, **extra}, format='json')

    def test_in_control_run_stored(self):
        r = self.record('129.8')
        self.assertEqual((r.status_code, r.json()['verdict'], r.json()['z_score']), (201, 'PASS', '1.14'))

    def test_reject_locks_until_corrective_action(self):
        r = self.record('140')  # z = +3.57
        self.assertEqual(r.json()['verdict'], 'REJECT')
        self.assertEqual(self.record('125').status_code, 409)
        c = self.api(self.tech)
        self.assertEqual(c.post(f"/api/qc-runs/{r.json()['id']}/corrective_action/", {'corrective_action': 'x'}, format='json').status_code, 400)
        c.post(f"/api/qc-runs/{r.json()['id']}/corrective_action/", {'corrective_action': 'Recalibrated, new reagent lot'}, format='json')
        self.assertEqual(self.record('125').status_code, 201)

    def test_first_run_needs_target(self):
        r = self.api(self.tech).post('/api/qc-runs/record/', {'analyte': self.analyte.id, 'measured_value': 5}, format='json')
        self.assertEqual(r.status_code, 400)


class ShiftClockTests(BenchBase):
    def setUp(self):
        self.today = timezone.localdate()
        ShiftRoster.objects.create(staff_member=self.tech, branch=self.b1, department=self.dept, date=self.today, shift_type='MORNING', is_published=True)

    def at(self, hh, mm):
        return mock.patch('core.views_bench.now_local', return_value=datetime.datetime.combine(self.today, datetime.time(hh, mm)))

    def test_clock_in_window(self):
        c = self.api(self.tech)
        with self.at(6, 0):
            self.assertEqual(c.post('/api/bench/clock-in/').status_code, 400)
        with self.at(8, 30):
            self.assertEqual(c.post('/api/bench/clock-in/').status_code, 400)
        with self.at(7, 10):
            r = c.post('/api/bench/clock-in/')
            self.assertEqual((r.status_code, r.json()['is_late']), (200, True))
            self.assertEqual(c.post('/api/bench/clock-in/').status_code, 409)

    def test_clock_out_needs_handover_notes_and_blocks_open_criticals(self):
        c = self.api(self.tech)
        with self.at(7, 0):
            c.post('/api/bench/clock-in/')
        with self.at(15, 5):
            self.assertEqual(c.post('/api/bench/clock-out/', {}, format='json').status_code, 400)
            sp = self.specimen(status='RECEIVED_BENCH', barcode='BC-C')
            Result.objects.create(specimen=sp, analyte=self.analyte, measured_value='5', is_critical_low=True)
            self.assertEqual(c.post('/api/bench/clock-out/', {'handover_notes': 'ok'}, format='json').status_code, 409)
            r = c.post('/api/bench/clock-out/', {'handover_notes': 'ok', 'handover_critical_accepted': True}, format='json')
            self.assertEqual(r.status_code, 200)

    def test_clock_in_without_roster(self):
        self.assertEqual(self.api(self.other_tech).post('/api/bench/clock-in/').status_code, 400)


class WorklistTests(BenchBase):
    def test_worklist_is_branch_scoped_and_stat_first(self):
        s = self.specimen(status='RECEIVED_BENCH')
        self.order.priority = 'STAT'
        self.order.save()
        rows = self.api(self.tech).get('/api/bench/worklist/').json()['rows']
        self.assertEqual([r['barcode'] for r in rows], [s.barcode])
        self.assertEqual(self.api(self.other_tech).get('/api/bench/worklist/').json()['count'], 0)
        self.assertEqual(self.api(self.recep).get('/api/bench/worklist/').status_code, 403)

    def test_dashboard(self):
        self.specimen()
        self.assertEqual(self.api(self.tech).get('/api/bench/dashboard/').json()['awaiting_accession'], 1)
