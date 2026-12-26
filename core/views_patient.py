"""Patient pages 44 to 48 and the home collection flow (pages 45, 46, 53, 54).
No SMS, WhatsApp or payment gateway: bookings are paid at the door, tracking is by polling."""
import datetime
import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import models, transaction
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.clinical.custody import record_event
from apps.accounts.permissions import RoleAccess, is_super
from apps.branches.models import Branch
from apps.catalog.models import Department, Profile, ReferenceInterval
from apps.clinical.models import DiagnosticOrder, HomeCollectionRequest, OrderStatus, Patient, Result, Specimen, SpecimenStatus
from apps.compliance.audit import log_action
from apps.compliance.models import AdverseIncident
from apps.finance.models import Invoice
from core.views_labadmin import resolve_branch
from core.views_clinician import report_pdf_bytes

User = get_user_model()
HOME_FEE = Decimal('300.00')
FEE_WAIVED_ABOVE = Decimal('3000.00')
SLOT_CAPACITY = 3  # shortcut: one capacity for every hour and branch, upgrade to rider based capacity
FIRST_HOUR, LAST_HOUR = 7, 18
SHARE_HOURS = 48
ACTIVE = ('REQUESTED', 'ASSIGNED', 'EN_ROUTE', 'ARRIVED')


class RegisterThrottle(AnonRateThrottle):
    scope = 'register'
    rate = '10/hour'


def void_order(order):
    """A cancelled home booking must not stay as a receivable."""
    order.status = OrderStatus.CANCELLED
    order.save(update_fields=['status'])
    Invoice.objects.filter(order=order).update(dues_amount=0, discount_reason='Cancelled before collection')


class ShareThrottle(AnonRateThrottle):
    scope = 'share'
    rate = '60/hour'


class PatientView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['PATIENT']
    write_roles = ['PATIENT']

    @staticmethod
    def me(request):
        p = Patient.objects.filter(user_account=request.user).first()
        if not p:
            raise ValidationError({'error': 'Your account is not linked to a patient record. Ask the front desk.'})
        return p


class PatientRegisterView(APIView):
    """Page 45: self registration. shortcut: no phone or email verification and no matching to an existing
    record (matching without verification would expose someone else's results). Front desk can merge records."""
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegisterThrottle]

    def post(self, request):
        d = request.data
        username, password = str(d.get('username', '')).strip(), str(d.get('password', ''))
        name, phone = str(d.get('full_name', '')).strip(), str(d.get('phone_number', '')).strip()
        if not (username and name and phone):
            raise ValidationError({'error': 'username, full_name and phone_number are required.'})
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError({'username': 'This username is taken.'})
        try:
            validate_password(password)
        except DjangoValidationError as e:
            raise ValidationError({'password': list(e.messages)})
        gender = d.get('gender', 'M')
        if gender not in ('M', 'F', 'O'):
            raise ValidationError({'gender': 'M, F or O.'})
        try:
            age = int(d.get('age', 0))
        except (TypeError, ValueError):
            raise ValidationError({'age': 'A number is required.'})
        if not 0 <= age <= 120:
            raise ValidationError({'age': 'Between 0 and 120.'})
        branch = Branch.objects.filter(is_active=True).order_by('id').first()
        with transaction.atomic():
            user = User.objects.create_user(username=username, password=password, role='PATIENT', first_name=name.split(' ')[0][:150],
                                            last_name=' '.join(name.split(' ')[1:])[:150], email=str(d.get('email', ''))[:254], phone_number=phone[:20])
            Patient.objects.create(full_name=name[:200], gender=gender, age_years=age, phone_number=phone[:30], email=str(d.get('email', ''))[:254] or None,
                                   registered_branch=branch, user_account=user)
        log_action(request, 'patient.self_register', user, actor=user)
        return Response({'status': 'SUCCESS', 'username': user.username}, status=status.HTTP_201_CREATED)


class PatientDashboardView(PatientView):
    """Page 44."""

    def get(self, request):
        p = self.me(request)
        released = DiagnosticOrder.objects.filter(patient=p, status=OrderStatus.DELIVERED)
        flagged = Result.objects.filter(specimen__order__in=released).exclude(specimen__status=SpecimenStatus.REJECTED).filter(models.Q(is_abnormal=True) | models.Q(is_critical_high=True) | models.Q(is_critical_low=True)).count()
        nxt = HomeCollectionRequest.objects.filter(patient=p, status__in=ACTIVE, scheduled_slot__gte=timezone.now() - datetime.timedelta(hours=2)).order_by('scheduled_slot').first()
        return Response({'name': p.full_name, 'mr_number': p.mr_number, 'reports_available': released.count(), 'flagged_results': flagged,
                         'orders_in_progress': DiagnosticOrder.objects.filter(patient=p).exclude(status__in=[OrderStatus.DELIVERED, OrderStatus.CANCELLED]).count(),
                         'next_home_visit': {'id': nxt.id, 'slot': nxt.scheduled_slot, 'status': nxt.status} if nxt else None})


def aware(dt):
    return timezone.make_aware(dt) if timezone.is_naive(dt) else dt


class SlotsView(PatientView):
    """Page 45: free capacity per hour for a date."""

    def get(self, request):
        p = self.me(request)
        try:
            day = datetime.date.fromisoformat(request.query_params.get('date', ''))
        except ValueError:
            raise ValidationError({'date': 'Use YYYY-MM-DD.'})
        branch = p.registered_branch
        rows = []
        for h in range(FIRST_HOUR, LAST_HOUR + 1):
            start = aware(datetime.datetime.combine(day, datetime.time(h)))
            booked = HomeCollectionRequest.objects.filter(branch=branch, scheduled_slot__gte=start, scheduled_slot__lt=start + datetime.timedelta(hours=1)).exclude(status='CANCELLED').count()
            rows.append({'hour': h, 'slot': start, 'available': max(SLOT_CAPACITY - booked, 0), 'bookable': timezone.now() + datetime.timedelta(hours=2) < start <= timezone.now() + datetime.timedelta(days=14)})
        return Response(rows)


def visit_row(v):
    return {'id': v.id, 'slot': v.scheduled_slot, 'status': v.status, 'address': v.address, 'order_number': v.order.order_number if v.order else None,
            'total': float(v.order.net_payable) if v.order else None, 'phlebotomist': v.phlebotomist.first_name or v.phlebotomist.username if v.phlebotomist else None}


class BookingsView(PatientView):
    """Page 45: list own bookings and create a new one."""

    def get(self, request):
        p = self.me(request)
        return Response([visit_row(v) for v in HomeCollectionRequest.objects.filter(patient=p).select_related('order', 'phlebotomist').order_by('-scheduled_slot')[:50]])

    @transaction.atomic
    def post(self, request):
        p = self.me(request)
        d = request.data
        ids = d.get('profile_ids') or []
        if not isinstance(ids, list) or not ids:
            raise ValidationError({'profile_ids': 'Choose at least one test.'})
        profiles = list(Profile.objects.filter(id__in=ids, is_active=True).select_related('department').prefetch_related('analytes'))
        if len(profiles) != len(set(ids)):
            raise ValidationError({'profile_ids': 'Unknown or inactive test selected.'})
        address = str(d.get('address', '')).strip()
        if len(address) < 10:
            raise ValidationError({'address': 'Enter the full pick-up address.'})
        slot = parse_datetime(str(d.get('slot', '')))
        if not slot:
            raise ValidationError({'slot': 'ISO date and time required.'})
        slot = aware(slot)
        local = timezone.localtime(slot)
        now = timezone.now()
        if local.minute or local.second or local.microsecond or not FIRST_HOUR <= local.hour <= LAST_HOUR or slot < now + datetime.timedelta(hours=2) or slot > now + datetime.timedelta(days=14):
            raise ValidationError({'slot': f'Pick a whole hour between {FIRST_HOUR}:00 and {LAST_HOUR}:00, from 2 hours to 14 days ahead.'})
        branch = p.registered_branch or Branch.objects.order_by('id').first()
        Branch.objects.select_for_update().filter(pk=branch.pk).first()  # one booking at a time per branch, so the count holds
        taken = HomeCollectionRequest.objects.filter(branch=branch, scheduled_slot__gte=slot, scheduled_slot__lt=slot + datetime.timedelta(hours=1)).exclude(status='CANCELLED').count()
        if taken >= SLOT_CAPACITY:
            return Response({'error': 'That slot is full. Choose another time.', 'code': 'SLOT_FULL'}, status=status.HTTP_409_CONFLICT)
        tests_total = sum((pr.standard_price for pr in profiles), Decimal('0.00'))
        fee = Decimal('0.00') if tests_total > FEE_WAIVED_ABOVE else HOME_FEE
        total = tests_total + fee
        order = DiagnosticOrder.objects.create(order_number=f'ORD-HOME-{uuid.uuid4().hex[:10].upper()}', patient=p, branch=branch, status=OrderStatus.ORDERED,
                                               total_amount=total, net_payable=total,
                                               order_items_json=[{'profile_id': pr.id, 'name': pr.name, 'price': float(pr.standard_price), 'net_price': float(pr.standard_price)} for pr in profiles]
                                               + ([{'service': 'home_visit_fee', 'name': 'Home visit fee', 'price': float(fee), 'net_price': float(fee)}] if fee else []))
        order.profiles.set(profiles)
        for i, pr in enumerate(profiles, start=1):
            sp = Specimen.objects.create(barcode=f'BC-H{order.id}-{i:02d}', order=order, tube_type=pr.specimen_type or 'EDTA Whole Blood',
                                         department=pr.department or Department.objects.first(), status=SpecimenStatus.PENDING_DRAW)
            for a in pr.analytes.all():
                Result.objects.get_or_create(specimen=sp, analyte=a, defaults={'measured_value': '', 'unit': a.unit or '', 'reference_range_display': 'Pending Analysis'})
        Invoice.objects.create(invoice_number=f'INV-HOME-{order.id}', order=order, patient=p, branch=branch, gross_amount=total, net_amount=total, paid_amount=0, dues_amount=total)
        visit = HomeCollectionRequest.objects.create(patient=p, branch=branch, order=order, address=address[:500], scheduled_slot=slot)
        log_action(request, 'home_collection.book', visit, {'order': order.order_number, 'fee': str(fee)})
        return Response({**visit_row(visit), 'fee': float(fee), 'tests_total': float(tests_total)}, status=status.HTTP_201_CREATED)


class BookingCancelView(PatientView):
    def post(self, request, pk):
        v = HomeCollectionRequest.objects.filter(pk=pk, patient=self.me(request)).first()
        if not v:
            return Response({'error': 'Booking not found.'}, status=status.HTTP_404_NOT_FOUND)
        if v.status not in ('REQUESTED', 'ASSIGNED'):
            return Response({'error': f'A {v.status} visit cannot be cancelled.'}, status=status.HTTP_409_CONFLICT)
        with transaction.atomic():
            v.status = 'CANCELLED'
            v.save(update_fields=['status'])
            if v.order:
                void_order(v.order)
        log_action(request, 'home_collection.cancel', v)
        return Response({'status': 'SUCCESS'})


class BookingTrackView(PatientView):
    """Page 46: status and last reported rider position. shortcut: no ETA, no routing service, client polls."""

    def get(self, request, pk):
        v = HomeCollectionRequest.objects.filter(pk=pk, patient=self.me(request)).select_related('phlebotomist').first()
        if not v:
            return Response({'error': 'Booking not found.'}, status=status.HTTP_404_NOT_FOUND)
        live = v.status in ('EN_ROUTE', 'ARRIVED')
        return Response({'id': v.id, 'status': v.status, 'slot': v.scheduled_slot, 'phlebotomist': (v.phlebotomist.first_name or 'Your phlebotomist') if v.phlebotomist else None,
                         'latitude': float(v.latitude) if live and v.latitude is not None else None, 'longitude': float(v.longitude) if live and v.longitude is not None else None,
                         'location_updated_at': v.location_updated_at if live else None})


class ReportsVaultView(PatientView):
    """Page 47: released reports only."""

    def get(self, request):
        p = self.me(request)
        qs = DiagnosticOrder.objects.filter(patient=p, status=OrderStatus.DELIVERED).prefetch_related('profiles', 'specimens__results').order_by('-created_at')
        return Response([{'order_id': o.id, 'order_number': o.order_number, 'date': o.created_at, 'tests': [x.name for x in o.profiles.all()],
                          'flagged': sum(1 for s in o.specimens.all() if s.status != 'REJECTED' for r in s.results.all() if r.is_abnormal or r.is_critical_high or r.is_critical_low)} for o in qs])


class ShareLinkView(PatientView):
    """Page 47: 48 hour link a doctor can open without logging in. Signed token, nothing stored."""

    def post(self, request, order_id):
        o = DiagnosticOrder.objects.filter(pk=order_id, patient=self.me(request), status=OrderStatus.DELIVERED).first()
        if not o:
            return Response({'error': 'Released report not found.'}, status=status.HTTP_404_NOT_FOUND)
        token = signing.dumps({'order': o.id}, salt='report-share')
        log_action(request, 'report.share_link', o)
        return Response({'path': f'/api/share/{token}/', 'expires_in_hours': SHARE_HOURS})


class SharedReportView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ShareThrottle]

    def get(self, request, token):
        try:
            data = signing.loads(token, salt='report-share', max_age=SHARE_HOURS * 3600)
        except signing.BadSignature:
            return Response({'error': 'This link is invalid or has expired.'}, status=status.HTTP_410_GONE)
        o = DiagnosticOrder.objects.filter(pk=data['order'], status=OrderStatus.DELIVERED).first()
        if not o:
            return Response({'error': 'Report not available.'}, status=status.HTTP_404_NOT_FOUND)
        log_action(request, 'report.share_open', o)
        resp = HttpResponse(report_pdf_bytes(o), content_type='application/pdf')
        resp['Content-Disposition'] = f'inline; filename="{o.order_number}.pdf"'
        return resp


class BiomarkersView(PatientView):
    """Page 48: latest versus previous value per analyte from released results."""
    TOLERANCE = Decimal('0.02')  # shortcut: 2% for every analyte, upgrade to per analyte analytical variation

    def get(self, request):
        p = self.me(request)
        rows = Result.objects.filter(specimen__order__patient=p, specimen__order__status=OrderStatus.DELIVERED, numeric_value__isnull=False).exclude(specimen__status=SpecimenStatus.REJECTED).select_related('analyte').order_by('created_at')
        series = {}
        for r in rows:
            series.setdefault(r.analyte, []).append(r)
        out = []
        for a, rs in series.items():
            cur, prev = rs[-1], rs[-2] if len(rs) > 1 else None
            iv = ReferenceInterval.objects.filter(analyte=a, age_min_years__lte=p.age_years, age_max_years__gte=p.age_years).filter(models.Q(gender=p.gender) | models.Q(gender='ALL')).first()
            lo, hi = (iv.normal_low, iv.normal_high) if iv else (None, None)
            trend = 'First result'
            if prev is not None:
                diff = cur.numeric_value - prev.numeric_value
                def dist(v):
                    return max((lo - v) if lo is not None and v < lo else 0, (v - hi) if hi is not None and v > hi else 0)
                if abs(diff) <= abs(prev.numeric_value) * self.TOLERANCE:
                    trend = 'Stable'
                elif dist(cur.numeric_value) < dist(prev.numeric_value):
                    trend = 'Improving'
                elif dist(cur.numeric_value) > dist(prev.numeric_value):
                    trend = 'Worsening'
                else:
                    trend = 'Changed within range'
            out.append({'analyte_id': a.id, 'analyte': a.name, 'unit': a.unit, 'latest': float(cur.numeric_value), 'previous': float(prev.numeric_value) if prev else None,
                        'range': f'{lo} - {hi}' if lo is not None and hi is not None else None, 'abnormal': cur.is_abnormal, 'trend': trend,
                        'points': [{'date': r.created_at, 'value': float(r.numeric_value)} for r in rs]})
        out.sort(key=lambda r: r['analyte'])
        return Response(out)


# ------------------------------------------------------------------ staff and phlebotomist
class HomeVisitStaffView(APIView):
    """Pages 34 and 53: dispatch board for the desk."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['SUPER_ADMIN', 'LAB_ADMIN', 'RECEPTIONIST']
    write_roles = read_roles

    def get(self, request):
        b = resolve_branch(request)
        qs = HomeCollectionRequest.objects.filter(branch=b).exclude(status='CANCELLED').select_related('patient', 'phlebotomist', 'order').order_by('scheduled_slot')
        day = request.query_params.get('date')
        if day:
            qs = qs.filter(scheduled_slot__date=day)
        else:
            qs = qs.filter(scheduled_slot__gte=timezone.now() - datetime.timedelta(days=1))
        return Response({'visits': [{**visit_row(v), 'patient': v.patient.full_name, 'phone': v.patient.phone_number, 'phlebotomist_id': v.phlebotomist_id} for v in qs[:200]],
                         'phlebotomists': [{'id': u.id, 'name': u.get_full_name() or u.username} for u in User.objects.filter(role='PHLEBOTOMIST', assigned_branch=b, is_active=True)]})

    def post(self, request, pk):
        b = resolve_branch(request)
        v = HomeCollectionRequest.objects.filter(pk=pk, branch=b).first()
        if not v:
            return Response({'error': 'Visit not found.'}, status=status.HTTP_404_NOT_FOUND)
        rider = User.objects.filter(pk=request.data.get('phlebotomist'), role='PHLEBOTOMIST', assigned_branch=b, is_active=True).first()
        if not rider:
            raise ValidationError({'phlebotomist': 'Choose an active phlebotomist from this branch.'})
        if v.status not in ('REQUESTED', 'ASSIGNED'):
            return Response({'error': f'A {v.status} visit cannot be reassigned.'}, status=status.HTTP_409_CONFLICT)
        v.phlebotomist, v.status = rider, 'ASSIGNED'
        v.save(update_fields=['phlebotomist', 'status'])
        log_action(request, 'home_collection.assign', v, {'phlebotomist': rider.username})
        return Response({'status': 'SUCCESS'})


class PhlebotomistView(APIView):
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ['PHLEBOTOMIST']
    write_roles = ['PHLEBOTOMIST']

    def mine(self, request, pk):
        return HomeCollectionRequest.objects.filter(pk=pk, phlebotomist=request.user).select_related('order', 'patient').first()


class PhlebotomistTodayView(PhlebotomistView):
    """Page 53."""

    def get(self, request):
        today = timezone.localdate()
        qs = HomeCollectionRequest.objects.filter(phlebotomist=request.user, scheduled_slot__date=today).exclude(status='CANCELLED').select_related('order', 'patient').order_by('scheduled_slot')
        rows = [{**visit_row(v), 'patient': v.patient.full_name, 'phone': v.patient.phone_number, 'age': v.patient.age_years, 'sex': v.patient.gender,
                 'tubes': [s.barcode for s in v.order.specimens.filter(status=SpecimenStatus.PENDING_DRAW)] if v.order else []} for v in qs]
        return Response({'assigned': len(rows), 'completed': sum(1 for r in rows if r['status'] == 'COLLECTED'), 'pending': sum(1 for r in rows if r['status'] != 'COLLECTED'), 'visits': rows})


class VisitActionView(PhlebotomistView):
    """Pages 53 and 54: start, arrive, location, collect, fail."""

    def post(self, request, pk, act):
        v = self.mine(request, pk)
        if not v:
            return Response({'error': 'Visit not found.'}, status=status.HTTP_404_NOT_FOUND)
        d = request.data
        if act == 'start' and v.status == 'ASSIGNED':
            v.status = 'EN_ROUTE'
        elif act == 'arrive' and v.status == 'EN_ROUTE':
            v.status = 'ARRIVED'
        elif act == 'location' and v.status in ('EN_ROUTE', 'ARRIVED'):
            try:
                lat, lng = Decimal(str(d.get('latitude'))), Decimal(str(d.get('longitude')))
            except Exception:
                raise ValidationError({'error': 'latitude and longitude are required.'})
            if not (Decimal(-90) <= lat <= 90 and Decimal(-180) <= lng <= 180):
                raise ValidationError({'error': 'Coordinates out of range.'})
            v.latitude, v.longitude, v.location_updated_at = lat.quantize(Decimal('0.000001')), lng.quantize(Decimal('0.000001')), timezone.now()
            v.save(update_fields=['latitude', 'longitude', 'location_updated_at'])
            return Response({'status': 'SUCCESS'})
        elif act == 'collect' and v.status == 'ARRIVED':
            return self.collect(request, v)
        elif act == 'fail' and v.status in ('ASSIGNED', 'EN_ROUTE', 'ARRIVED'):
            reason = str(d.get('reason', '')).strip()
            if len(reason) < 5:
                raise ValidationError({'reason': 'Give the reason (5+ characters).'})
            with transaction.atomic():
                v.status = 'CANCELLED'
                v.save(update_fields=['status'])
                if v.order:
                    void_order(v.order)
            log_action(request, 'home_collection.fail', v, {'reason': reason[:200]})
            return Response({'status': 'SUCCESS'})
        else:
            return Response({'error': f'Cannot {act} a visit that is {v.status}.'}, status=status.HTTP_409_CONFLICT)
        v.save(update_fields=['status'])
        log_action(request, f'home_collection.{act}', v)
        return Response({'status': 'SUCCESS', 'visit_status': v.status})

    @transaction.atomic
    def collect(self, request, v):
        d = request.data
        if not d.get('identity_verified'):
            raise ValidationError({'error': 'Confirm the patient stated their full name and date of birth.'})
        tubes = v.order.specimens.select_for_update().filter(status=SpecimenStatus.PENDING_DRAW)
        expected = {s.barcode for s in tubes}
        scanned = set(d.get('tubes') or [])
        if not expected:
            return Response({'error': 'No tubes waiting on this order.'}, status=status.HTTP_409_CONFLICT)
        if scanned != expected:
            raise ValidationError({'tubes': f'Scan every tube. Missing: {sorted(expected - scanned)}. Unknown: {sorted(scanned - expected)}.'})
        try:
            temp = Decimal(str(d.get('temperature')))
        except Exception:
            raise ValidationError({'temperature': 'Transport bag temperature in Celsius is required.'})
        now = timezone.now()
        drawn = list(tubes)
        tubes.update(status=SpecimenStatus.COLLECTED, collected_at=now, collector=request.user)
        for s in drawn:
            record_event(s, 'COLLECTED', request.user, note=f'Home visit {v.id}, bag {temp} C')
        v.order.status = OrderStatus.COLLECTED
        v.order.save(update_fields=['status'])
        v.status = 'COLLECTED'
        v.save(update_fields=['status'])
        warning = None
        if not Decimal(2) <= temp <= Decimal(8):
            warning = f'Bag at {temp} C is outside 2 to 8 C. An incident was logged.'
            AdverseIncident.objects.get_or_create(incident_number=f'INC-COLD-{v.id}', defaults=dict(
                branch=v.branch, severity='MINOR', title=f'Cold chain excursion on home visit {v.id}', description=warning,
                immediate_action_taken='Rider informed. Lab to decide on specimen acceptance.', reported_by=request.user))
        log_action(request, 'home_collection.collect', v, {'tubes': sorted(expected), 'temperature': str(temp)})
        return Response({'status': 'SUCCESS', 'warning': warning})
