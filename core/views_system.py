"""Page 59: offline sync, maintenance mode and the downtime SOP."""
import io

from django.core.cache import cache
from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from apps.accounts.permissions import ALL_STAFF, RoleAccess
from apps.compliance.audit import log_action
from apps.compliance.models import AuditLog

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    REPORTLAB = True
except ImportError:  # pragma: no cover
    REPORTLAB = False

MAINTENANCE_KEY = 'system:maintenance'
MAX_BATCH = 100


def replay(action):
    """Map one queued offline action to the API call it stands for. Replaying through the real endpoints keeps
    every permission, scope and validation rule. shortcut: in-process test client, move to a service layer if sync volume grows."""
    t = action.get('type')
    if t == 'VERIFY_ORDER':
        return f"/api/orders/{int(action['orderId'])}/verify_order/", {}
    if t == 'CONFIRM_COLLECTION':
        return f"/api/specimens/{int(action['specimenId'])}/confirm_collection/", {'temperature': action.get('temperature', '')}
    if t == 'UPDATE_RESULT':
        return f"/api/results/{int(action['resultId'])}/enter/", {'value': action.get('measuredValue', '')}
    if t == 'SETTLE_COMMISSION':
        return f"/api/commissions/{int(action['commissionId'])}/settle_payout/", {}
    if t == 'CREATE_ORDER':
        return '/api/orders/create_order_with_billing/', action.get('payload') or {}
    return None, None


class SyncBatchView(APIView):
    """Applies queued offline actions in order. Each is idempotent by its client id.
    Statuses: APPLIED, ALREADY_APPLIED, CONFLICT (state changed meanwhile, needs a person), REJECTED (invalid or not allowed)."""
    permission_classes = [permissions.IsAuthenticated, RoleAccess]
    read_roles = ALL_STAFF + ['REFERRING_DOCTOR']
    write_roles = ALL_STAFF + ['REFERRING_DOCTOR']

    def post(self, request):
        actions = request.data.get('actions', [])
        if not isinstance(actions, list) or len(actions) > MAX_BATCH:
            return Response({'error': f'Send a list of at most {MAX_BATCH} actions.'}, status=status.HTTP_400_BAD_REQUEST)
        client = APIClient()
        client.force_authenticate(user=request.user)
        results = []
        for act in actions:
            cid = str(act.get('client_id', ''))[:60]
            if not cid:
                results.append({'client_id': cid, 'status': 'REJECTED', 'message': 'client_id is required.'})
                continue
            if AuditLog.objects.filter(action='sync.applied', entity_id=cid, actor=request.user).exists():
                results.append({'client_id': cid, 'action': act.get('type'), 'status': 'ALREADY_APPLIED', 'message': 'Applied earlier.'})
                continue
            try:
                path, body = replay(act)
            except (KeyError, TypeError, ValueError):
                path, body = None, None
            if not path:
                results.append({'client_id': cid, 'action': act.get('type'), 'status': 'REJECTED', 'message': 'Unknown or malformed action.'})
                continue
            resp = client.post(path, body, format='json', HTTP_HOST=request.get_host())
            data = getattr(resp, 'data', None) or {}
            if 200 <= resp.status_code < 300:
                log_action(request, 'sync.applied', 'SyncAction', {'type': act.get('type')}, entity_id=cid)
                results.append({'client_id': cid, 'action': act.get('type'), 'status': 'APPLIED', 'message': 'Synchronized.'})
            else:
                label = 'CONFLICT' if resp.status_code == 409 else 'REJECTED'
                results.append({'client_id': cid, 'action': act.get('type'), 'status': label, 'http_status': resp.status_code,
                                'message': str(data.get('error') or data.get('detail') or data)[:300]})
        counts = {}
        for r in results:
            counts[r['status']] = counts.get(r['status'], 0) + 1
        return Response({'total_received': len(actions), 'applied_count': counts.get('APPLIED', 0) + counts.get('ALREADY_APPLIED', 0),
                         'counts': counts, 'results': results})


class MaintenanceView(APIView):
    """GET is public so the offline banner works. POST (Super Admin) switches read-only mode on or off."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        state = cache.get(MAINTENANCE_KEY) or {}
        return Response({'maintenance_active': bool(state.get('read_only')), 'read_only_mode': bool(state.get('read_only')),
                         'message': state.get('message', ''), 'emergency_downtime_sop': 'SOP-ADM-18 (Physical Paper Downtime Protocol)',
                         'hotline': '+92 42 111-MEDLAB (633-522)'})

    def post(self, request):
        user = request.user
        if not user.is_authenticated or user.role != 'SUPER_ADMIN':
            return Response({'error': 'Only a Super Administrator can change maintenance mode.'}, status=status.HTTP_403_FORBIDDEN)
        read_only = bool(request.data.get('read_only'))
        if read_only:
            cache.set(MAINTENANCE_KEY, {'read_only': True, 'message': str(request.data.get('message', ''))[:200]}, None)
        else:
            cache.delete(MAINTENANCE_KEY)
        log_action(request, 'system.maintenance', 'System', {'read_only': read_only})
        return self.get(request)


SOP_STEPS = [
    'Switch to paper requisition forms and record the patient name, age, tests ordered and the time.',
    'Label every tube by hand with name, age and time of collection. Keep the tubes in the cold chain.',
    'Record results on the paper bench sheet. Critical values must still be phoned and read back.',
    'Do not release reports. Tell patients to expect a delay and note their phone number.',
    'When the system returns, enter the paper records in the order they were taken, then use Sync in the offline console.',
    'Record the downtime start, end and what was done in the incident log.',
]


class SopPdfView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        if not REPORTLAB:
            return Response({'error': 'PDF library not installed.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        buf = io.BytesIO()
        st = getSampleStyleSheet()
        story = [Paragraph('SOP-ADM-18: Paper Downtime Protocol', st['Title']), Spacer(1, 12)]
        story += [Paragraph(f'{i}. {t}', st['Normal']) for i, t in enumerate(SOP_STEPS, start=1)]
        SimpleDocTemplate(buf, pagesize=A4).build(story)
        resp = HttpResponse(buf.getvalue(), content_type='application/pdf')
        resp['Content-Disposition'] = 'inline; filename="SOP-ADM-18.pdf"'
        return resp
