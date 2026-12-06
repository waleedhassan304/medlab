"""Public report verification (page 60): security code and a hash of the signed result snapshot."""
import hashlib
import json
import re
import secrets

from apps.clinical.models import DiagnosticOrder, Result

ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'  # no O, I, 0 or 1
CODE_RE = re.compile(r'^MED-[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}$')


def normalize(code):
    return str(code or '').strip().upper()


def new_code():
    while True:
        code = 'MED-' + ''.join(secrets.choice(ALPHABET) for _ in range(4)) + '-' + ''.join(secrets.choice(ALPHABET) for _ in range(4))
        if not DiagnosticOrder.objects.filter(security_code=code).exists():
            return code


def snapshot_hash(order):
    rows = Result.objects.filter(specimen__order=order).select_related('analyte', 'verified_by').order_by('analyte__code', 'id')
    payload = {
        'order': order.order_number, 'mr': order.patient.mr_number,
        'results': [[r.analyte.code, r.measured_value, r.unit or '', r.verified_at.isoformat() if r.verified_at else '', r.verified_by.username if r.verified_by else ''] for r in rows],
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def seal_order(order):
    """Call right after results are stamped as verified. Safe to call twice."""
    if not order.security_code:
        order.security_code = new_code()
    order.report_hash = snapshot_hash(order)
    order.save(update_fields=['security_code', 'report_hash'])
    return order
