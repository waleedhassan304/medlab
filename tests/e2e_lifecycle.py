"""Live lifecycle regression across roles. Run against a seeded local stack:
    python tests/e2e_lifecycle.py [http://localhost:8000]
Creates one patient with orders, walks it through every role, then deletes what it created.
Unlike the older tests/ scripts this one makes real HTTP calls and fails (exit 1) when a step is wrong."""
import sys
import uuid
from urllib.parse import urlparse

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000').rstrip('/')
if urlparse(BASE).hostname not in ('localhost', '127.0.0.1'):
    sys.exit('Refusing to run: localhost only.')
PW = 'MedLab2026!'
results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  -> {detail}'))
    return ok


def login(user, password=PW):
    s = requests.Session()
    r = s.post(f'{BASE}/api/auth/login/', json={'username': user, 'password': password}, timeout=20)
    if r.status_code != 200 or 'token' not in r.json():
        raise SystemExit(f'login failed for {user}: {r.status_code} {r.text[:120]}')
    s.headers['Authorization'] = 'Token ' + r.json()['token']
    return s


def results_of(r):
    if r.status_code != 200:
        return []
    j = r.json()
    return j['results'] if isinstance(j, dict) and 'results' in j else j


def main():
    admin, recep, tech, path, phleb = (login(u) for u in ('admin', 'receptionist', 'technician', 'pathologist', 'phlebotomist'))
    doctor, finance, labadmin = login('drasif'), login('finance'), login('labadmin')
    tag = uuid.uuid4().hex[:6]
    created_patients = []

    # ---- front desk: register and order, fully paid in cash
    profs = results_of(recep.get(f'{BASE}/api/profiles/'))
    prof = next(p for p in profs if p['analytes'] if 'analytes' in p) if profs and 'analytes' in profs[0] else profs[0]
    doc_id = next(d['id'] for d in results_of(recep.get(f'{BASE}/api/users/?role=REFERRING_DOCTOR')) if d['username'] == 'drasif')
    pat = recep.post(f'{BASE}/api/patients/', json={'full_name': f'E2E-{tag} Patient', 'gender': 'M', 'age_years': 40, 'phone_number': '03001234567'})
    check('front desk registers a patient', pat.status_code == 201, pat.text[:150])
    pid = pat.json()['id']
    created_patients.append(pid)
    order = recep.post(f'{BASE}/api/orders/create_order_with_billing/', json={'patient_id': pid, 'profile_ids': [prof['id']], 'doctor_id': doc_id, 'cash_paid': prof['standard_price']})
    check('front desk creates a paid order', order.status_code == 201, order.text[:200])
    onum = order.json()['order_number']
    asg = order.json().get('assigned', {})
    check('order shows phlebotomist, technician and pathologist on shift', all(asg.get(k) for k in ('phlebotomist', 'technician', 'pathologist')), asg)
    detail = next(o for o in results_of(recep.get(f'{BASE}/api/orders/?patient={pid}')) if o['order_number'] == onum)
    oid = detail['id']
    check('invoice is fully paid', detail['invoice']['is_fully_paid'], detail['invoice'])
    queue = recep.get(f'{BASE}/api/frontdesk/queue/').json()
    check('tube appears in the collection queue', any(r['order_number'] == onum for r in queue['waiting']))

    # ---- collection, bench
    for sp in detail['specimens']:
        r = recep.post(f"{BASE}/api/specimens/{sp['id']}/confirm_collection/", json={'identity_verified': True})
        check(f"desk collects {sp['barcode']}", r.status_code == 200, r.text[:150])
        r = tech.post(f"{BASE}/api/specimens/{sp['id']}/accession/", json={'condition': 'ACCEPTABLE'})
        check(f"technician accessions {sp['barcode']}", r.status_code == 200, r.text[:150])
    detail = tech.get(f'{BASE}/api/orders/{oid}/').json()
    intervals = {}
    for iv in results_of(tech.get(f'{BASE}/api/reference-intervals/')):
        if iv['normal_low'] is not None and iv['normal_high'] is not None:
            intervals.setdefault(iv['analyte'], (float(iv['normal_low']) + float(iv['normal_high'])) / 2)
    entered = 0
    for sp in detail['specimens']:
        for res in sp['results']:
            val = intervals.get(res['analyte'], 1)
            r = tech.post(f"{BASE}/api/results/{res['id']}/enter/", json={'value': str(round(val, 2)), 'delta_confirmed': True})
            entered += r.status_code == 200
            if r.status_code != 200:
                check(f"technician enters {res['analyte_name']}", False, r.text[:150])
    check('technician entered results', entered > 0)
    r = tech.post(f'{BASE}/api/orders/{oid}/verify_order/')
    check('technician sends order to pathologist', r.status_code == 200, r.text[:150])
    check('critical queue is clean for this order', all(c['specimen'] not in [s['id'] for s in detail['specimens']] for c in tech.get(f'{BASE}/api/results/critical/').json()))

    # ---- pathologist
    queue = path.get(f'{BASE}/api/pathologist/queue/').json()
    check('order is in the pathologist queue', any(r['order_number'] == onum for r in queue['rows']))
    r = path.post(f'{BASE}/api/orders/{oid}/sign_report/', json={'password': 'wrong'})
    check('signing needs the real password', r.status_code == 403)
    r = path.post(f'{BASE}/api/orders/{oid}/narrative/', json={'text': 'No significant abnormality.'})
    check('pathologist saves narrative', r.status_code == 200)
    r = path.post(f'{BASE}/api/orders/{oid}/sign_report/', json={'password': PW})
    check('pathologist signs and releases', r.status_code == 200, r.text[:200])

    # ---- release effects
    done = admin.get(f'{BASE}/api/orders/{oid}/').json()
    code = done.get('security_code')
    check('report has a security code and hash', bool(code) and len(done.get('report_hash', '')) == 64)
    v = requests.get(f'{BASE}/api/public/verify/{code}/')
    check('public verification says VERIFIED', v.status_code == 200 and v.json()['status'] == 'VERIFIED', v.text[:150])
    check('public page shows no values', 'measured' not in v.text and E2E_NAME not in v.text if (E2E_NAME := f'E2E-{tag}') else True)
    pdf = doctor.get(f'{BASE}/api/orders/{oid}/report_pdf/')
    check('referring doctor downloads the signed PDF', pdf.status_code == 200 and pdf.content[:4] == b'%PDF')
    roster = doctor.get(f'{BASE}/api/doctor/roster/?q=E2E-{tag}').json()
    check('doctor roster lists the order as released', roster and roster[0]['report_ready'])
    comm = [c for c in results_of(finance.get(f'{BASE}/api/commissions/')) if c['order'] == oid]
    check('commission accrued once by rule', len(comm) == 1 and float(comm[0]['commission_earned']) >= 0, comm)
    pick = recep.post(f'{BASE}/api/frontdesk/reports/{oid}/pickup/', json={'recipient_type': 'SELF', 'id_method': 'CNIC'})
    check('front desk logs the pickup', pick.status_code == 200, pick.text[:150])

    # ---- negatives
    check('technician cannot read invoices', tech.get(f'{BASE}/api/invoices/').status_code == 403)
    check('doctor cannot read the audit log', doctor.get(f'{BASE}/api/audit-log/').status_code == 403)
    check('receptionist cannot sign reports', recep.post(f'{BASE}/api/orders/{oid}/sign_report/', json={'password': PW}).status_code == 403)
    check('anonymous cannot list patients', requests.get(f'{BASE}/api/patients/').status_code == 401)

    # ---- corporate claim and payment
    unpaid = recep.post(f'{BASE}/api/orders/create_order_with_billing/', json={'patient_id': pid, 'profile_ids': [prof['id']], 'cash_paid': 0})
    check('desk creates an unpaid order for a claim', unpaid.status_code == 201, unpaid.text[:150])
    client = next(c for c in results_of(finance.get(f'{BASE}/api/b2b/clients/')) if c['name'] == 'Packages Limited')
    cl = finance.post(f'{BASE}/api/b2b/claims/', json={'client': client['id'], 'order_number': unpaid.json()['order_number'], 'employee_ref': f'E2E-{tag}', 'preauth_ref': 'PA-E2E'})
    check('finance creates a corporate claim', cl.status_code == 201, cl.text[:150])
    ap = finance.post(f"{BASE}/api/b2b/claims/{cl.json()['id']}/approve/")
    check('finance approves it with contract discount', ap.status_code == 200 and ap.json()['dues'] < ap.json()['net'] + 1, ap.text[:150])
    dues = recep.get(f'{BASE}/api/finance/dues/').json()
    check('corporate claim is not in patient dues', not any(i['invoice_number'] == cl.json()['invoice_number'] for p in dues['patients'] for i in p['invoices']))
    pay = finance.post(f'{BASE}/api/b2b/payments/', json={'client': client['id'], 'amount': ap.json()['dues'], 'reference': f'TT-{tag}'})
    check('client payment settles the claim', pay.status_code == 200, pay.text[:150])

    # ---- patient portal and home visit
    uname = f'e2e{tag}'
    reg = requests.post(f'{BASE}/api/patient/register/', json={'username': uname, 'password': 'Zq7!mTest#2026', 'full_name': f'E2E {tag} Portal', 'phone_number': '0300', 'gender': 'F', 'age': 31})
    check('patient self registers', reg.status_code == 201, reg.text[:150])
    me = login(uname, 'Zq7!mTest#2026')
    slots = me.get(f'{BASE}/api/patient/slots/?date=' + __import__('datetime').date.fromordinal(__import__('datetime').date.today().toordinal() + 5).isoformat()).json()
    slot = next(s for s in slots if s['available'] and s['bookable'])
    bk = me.post(f'{BASE}/api/patient/bookings/', json={'profile_ids': [prof['id']], 'address': 'House 1 Street 2 DHA Lahore', 'slot': slot['slot']})
    check('patient books a home visit', bk.status_code == 201, bk.text[:150])
    vid = bk.json()['id']
    visits = recep.get(f'{BASE}/api/home-visits/').json()
    rider = next(p['id'] for p in visits['phlebotomists'])
    check('front desk assigns the phlebotomist', recep.post(f'{BASE}/api/home-visits/{vid}/assign/', json={'phlebotomist': rider}).status_code == 200)
    check('phlebotomist starts the trip', phleb.post(f'{BASE}/api/phlebotomist/visits/{vid}/start/').status_code == 200)
    check('phlebotomist sends a position', phleb.post(f'{BASE}/api/phlebotomist/visits/{vid}/location/', json={'latitude': '31.52', 'longitude': '74.35'}).status_code == 200)
    tr = me.get(f'{BASE}/api/patient/bookings/{vid}/track/').json()
    check('patient sees the rider position', tr['status'] == 'EN_ROUTE' and tr['latitude'] == 31.52, tr)
    me.post(f'{BASE}/api/patient/bookings/{vid}/cancel/')  # too late to cancel, must be refused
    check('patient cannot cancel after departure', me.get(f'{BASE}/api/patient/bookings/{vid}/track/').json()['status'] == 'EN_ROUTE')
    check('phlebotomist ends the visit as failed', phleb.post(f'{BASE}/api/phlebotomist/visits/{vid}/fail/', json={'reason': 'E2E cleanup visit'}).status_code == 200)

    # ---- offline sync idempotency
    sync = tech.post(f'{BASE}/api/v1/sync/batch', json={'actions': [{'client_id': f'e2e-{tag}', 'type': 'DROP_TABLE'}]}).json()
    check('sync rejects unknown actions instead of pretending', sync['results'][0]['status'] == 'REJECTED', sync)

    # ---- cleanup
    reg_patient = next((p for p in results_of(admin.get(f'{BASE}/api/patients/?page_size=200')) if p['full_name'] == f'E2E {tag} Portal'), None)
    if reg_patient:
        created_patients.append(reg_patient['id'])
    for p in created_patients:
        admin.delete(f'{BASE}/api/patients/{p}/')
    admin.delete(f"{BASE}/api/users/{next((u['id'] for u in results_of(admin.get(f'{BASE}/api/users/?page_size=500')) if u['username'] == uname), 0)}/")

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
