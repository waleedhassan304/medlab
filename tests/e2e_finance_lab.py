"""Live end-to-end check of the money and lab flows across roles. Run against the seeded local stack:
    python tests/e2e_finance_lab.py [http://localhost:8000]
Covers dues and collection, refunds, expenses, cash reconciliation, doctor commission and payout batches,
marketing agents, the finance report, and the lab path including reject and redraw, critical values,
return to bench and signing. Deletes the patients and the agent it created. Exit 1 on any failed check."""
import random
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
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  -> {str(detail)[:220]}'))
    return ok


def login(user):
    s = requests.Session()
    r = s.post(f'{BASE}/api/auth/login/', json={'username': user, 'password': PW}, timeout=20)
    if r.status_code != 200:
        raise SystemExit(f'login failed for {user}: {r.status_code} {r.text[:120]}')
    s.headers['Authorization'] = 'Token ' + r.json()['token']
    return s


def rows(r):
    if r.status_code != 200:
        return []
    j = r.json()
    return j['results'] if isinstance(j, dict) and 'results' in j else j


def main():
    admin, labadmin, recep, tech, path, finance, doctor = (login(u) for u in ('admin', 'labadmin', 'receptionist', 'technician', 'pathologist', 'finance', 'drasif'))
    tag = uuid.uuid4().hex[:6]
    made_patients, agent_id = [], None
    profs = [p for p in rows(recep.get(f'{BASE}/api/profiles/?page_size=100')) if p.get('analytes') and p.get('is_active', True)]
    prof = min(profs, key=lambda p: float(p['standard_price']))
    price = float(prof['standard_price'])
    doc_id = next(d['id'] for d in rows(recep.get(f'{BASE}/api/users/?role=REFERRING_DOCTOR')) if d['username'] == 'drasif')
    mid = {}
    for iv in rows(tech.get(f'{BASE}/api/reference-intervals/?page_size=500')):
        if iv['normal_low'] is not None and iv['normal_high'] is not None:
            mid.setdefault(iv['analyte'], (float(iv['normal_low']) + float(iv['normal_high'])) / 2)

    def new_patient(n):
        r = recep.post(f'{BASE}/api/patients/', json={'full_name': f'E2EFIN {tag} {n}', 'gender': 'F', 'age_years': 35, 'phone_number': f'0399{random.randint(1000000, 9999999)}'})
        check(f'front desk registers patient {n}', r.status_code == 201, r.text)
        made_patients.append(r.json()['id'])
        return r.json()['id']

    def new_order(pid, cash, **extra):
        return recep.post(f'{BASE}/api/orders/create_order_with_billing/', json={'patient_id': pid, 'profile_ids': [prof['id']], 'cash_paid': cash, **extra})

    def order(onum):
        return next(o for o in rows(admin.get(f'{BASE}/api/orders/?page_size=50')) if o['order_number'] == onum)

    def lab_to_signed(o, label):
        """Collect, accession, enter normal values, notify any critical, verify, sign."""
        oid = o['id']
        for sp in o['specimens']:
            if sp['status'] == 'PENDING_DRAW':
                check(f'{label}: desk collects {sp["barcode"]}', recep.post(f'{BASE}/api/specimens/{sp["id"]}/confirm_collection/', json={'identity_verified': True}).status_code == 200)
            if sp['status'] in ('PENDING_DRAW', 'COLLECTED'):
                check(f'{label}: technician accessions {sp["barcode"]}', tech.post(f'{BASE}/api/specimens/{sp["id"]}/accession/', json={'condition': 'ACCEPTABLE'}).status_code == 200)
        o = tech.get(f'{BASE}/api/orders/{oid}/').json()
        bad = 0
        for sp in o['specimens']:
            if sp['status'] == 'REJECTED':
                continue
            for res in sp['results']:
                if not res['measured_value']:
                    r = tech.post(f'{BASE}/api/results/{res["id"]}/enter/', json={'value': str(round(mid.get(res['analyte'], 1), 2)), 'delta_confirmed': True})
                    bad += r.status_code != 200
        check(f'{label}: technician enters every result', bad == 0)
        spec_ids = {sp['id'] for sp in o['specimens']}
        for c in tech.get(f'{BASE}/api/results/critical/').json():
            if c['specimen'] in spec_ids:
                check(f'{label}: critical value notified with read-back', tech.post(f'{BASE}/api/results/{c["id"]}/notify_critical/', json={'method': 'PHONE', 'recipient_name': 'Dr E2E', 'read_back_confirmed': True}).status_code in (200, 201))
        r = tech.post(f'{BASE}/api/orders/{oid}/verify_order/')
        check(f'{label}: technician sends to pathologist', r.status_code == 200, r.text)
        r = path.post(f'{BASE}/api/orders/{oid}/sign_report/', json={'password': PW})
        check(f'{label}: pathologist signs and releases', r.status_code == 200, r.text)
        return oid

    # ---------------- dues and collection
    p1 = new_patient(1)
    check('payment above the bill is refused', new_order(p1, price + 500).status_code == 400)
    half = round(price / 2)
    r = new_order(p1, half, doctor_id=doc_id)
    check('front desk takes a part payment', r.status_code == 201 and abs(r.json()['dues_amount'] - (price - half)) < 0.01, r.text)
    o1 = order(r.json()['order_number'])
    inv1 = o1['invoice']
    dues = rows(recep.get(f'{BASE}/api/finance/dues/')) if False else recep.get(f'{BASE}/api/finance/dues/').json()
    listed = any(i['id'] == inv1['id'] for p in dues['patients'] for i in p['invoices'])
    check('dues ledger shows the open invoice (front desk)', listed)
    check('finance sees the same dues ledger', any(i['id'] == inv1['id'] for p in finance.get(f'{BASE}/api/finance/dues/').json()['patients'] for i in p['invoices']))
    check('technician cannot read the dues ledger', tech.get(f'{BASE}/api/finance/dues/').status_code == 403)
    check('collecting more than the dues is refused', recep.post(f'{BASE}/api/invoices/{inv1["id"]}/collect/', json={'amount': price}).status_code == 400)
    r = recep.post(f'{BASE}/api/invoices/{inv1["id"]}/collect/', json={'amount': price - half, 'payment_method': 'CASH'})
    check('front desk collects the dues in full', r.status_code == 200 and r.json()['dues_amount'] == 0, r.text)
    check('invoices cannot be edited directly', recep.patch(f'{BASE}/api/invoices/{inv1["id"]}/', json={'dues_amount': 0}).status_code == 403)
    check('payments cannot be posted directly', finance.post(f'{BASE}/api/payments/', json={'invoice': inv1['id'], 'amount': 1}).status_code == 403)

    # ---------------- lab path with a pathologist return
    oid1 = o1['id']
    for sp in o1['specimens']:
        recep.post(f'{BASE}/api/specimens/{sp["id"]}/confirm_collection/', json={'identity_verified': True})
        tech.post(f'{BASE}/api/specimens/{sp["id"]}/accession/', json={'condition': 'ACCEPTABLE'})
    check('send to pathologist is refused while results are empty', tech.post(f'{BASE}/api/orders/{oid1}/verify_order/').status_code == 409)
    o1 = tech.get(f'{BASE}/api/orders/{oid1}/').json()
    for sp in o1['specimens']:
        for res in sp['results']:
            tech.post(f'{BASE}/api/results/{res["id"]}/enter/', json={'value': str(round(mid.get(res['analyte'], 1), 2)), 'delta_confirmed': True})
    for c in tech.get(f'{BASE}/api/results/critical/').json():
        if c['specimen'] in {sp['id'] for sp in o1['specimens']}:
            tech.post(f'{BASE}/api/results/{c["id"]}/notify_critical/', json={'method': 'PHONE', 'recipient_name': 'Dr E2E', 'read_back_confirmed': True})
    check('technician sends order 1 to the pathologist', tech.post(f'{BASE}/api/orders/{oid1}/verify_order/').status_code == 200)
    check('technician cannot return an order', tech.post(f'{BASE}/api/orders/{oid1}/return_to_bench/', json={'reason': 'repeat it'}).status_code == 403)
    check('pathologist returns it to the bench', path.post(f'{BASE}/api/orders/{oid1}/return_to_bench/', json={'reason': 'E2E repeat please'}).status_code == 200)
    wl = tech.get(f'{BASE}/api/bench/worklist/').json()['rows']
    check('worklist shows the pathologist reason', any(w['order_id'] == oid1 and w['returned_reason'] == 'E2E repeat please' for w in wl))
    check('technician sends it again', tech.post(f'{BASE}/api/orders/{oid1}/verify_order/').status_code == 200)
    check('signing needs the real password', path.post(f'{BASE}/api/orders/{oid1}/sign_report/', json={'password': 'nope'}).status_code == 403)
    check('pathologist signs order 1', path.post(f'{BASE}/api/orders/{oid1}/sign_report/', json={'password': PW}).status_code == 200)
    check('a signed order cannot be sent back to the bench queue', tech.post(f'{BASE}/api/orders/{oid1}/verify_order/').status_code == 409)

    # ---------------- doctor commission and payout batch
    rule = [x for x in rows(finance.get(f'{BASE}/api/commission-rules/?page_size=200')) if x['doctor'] == doc_id and x['is_active']]
    entry = next((e for e in rows(finance.get(f'{BASE}/api/commissions/?page_size=500')) if e['order'] == oid1), None)
    if rule:
        check('doctor commission accrues once released and paid', entry is not None and float(entry['commission_earned']) >= 0, entry)
        check('doctor sees the released commission', any(e['order'] == oid1 for e in rows(doctor.get(f'{BASE}/api/commissions/?page_size=500'))))
        check('commission amounts cannot be edited', finance.patch(f'{BASE}/api/commissions/{entry["id"]}/', json={'commission_earned': 99999}).status_code == 403)
        b = labadmin.post(f'{BASE}/api/payout-batches/', json={'entry_ids': [entry['id']]})
        check('lab admin pays it in a payout batch', b.status_code == 201, b.text)
        check('the same entry cannot be paid twice', labadmin.post(f'{BASE}/api/payout-batches/', json={'entry_ids': [entry['id']]}).status_code == 400)
        check('single settle refuses a paid entry', finance.post(f'{BASE}/api/commissions/{entry["id"]}/settle_payout/').status_code == 409)
        csv_text = labadmin.get(f'{BASE}/api/payout-batches/{b.json()["id"]}/export/').text
        check('payout CSV carries bank details columns', csv_text.startswith('doctor,pmdc,bank_account_title,iban'), csv_text[:80])
        check('doctor sees it as paid', any(e['order'] == oid1 and e['is_settled'] for e in rows(doctor.get(f'{BASE}/api/commissions/?page_size=500'))))
    else:
        check('doctor drasif has an active commission rule (seed)', False, 'no rule')

    # ---------------- marketing agent
    a = labadmin.post(f'{BASE}/api/agents/', json={'name': f'E2E Agent {tag}', 'percentage_rate': '10'})
    check('lab admin adds a commission agent', a.status_code == 201, a.text)
    agent_id = a.json().get('id')
    check('front desk cannot add agents', recep.post(f'{BASE}/api/agents/', json={'name': 'x', 'percentage_rate': '5'}).status_code == 403)
    p2 = new_patient(2)
    r = new_order(p2, price, agent_id=agent_id)
    check('front desk takes an order brought by the agent', r.status_code == 201, r.text)
    o2 = order(r.json()['order_number'])
    check('agent earns nothing before release', labadmin.get(f'{BASE}/api/agents/{agent_id}/entries/').json() == [])
    lab_to_signed(o2, 'order 2')
    ent = labadmin.get(f'{BASE}/api/agents/{agent_id}/entries/').json()
    check('agent commission is 10 percent of the bill', len(ent) == 1 and abs(ent[0]['commission'] - round(price * 0.10, 2)) < 0.01, ent)
    check('agent with history cannot be deleted', labadmin.delete(f'{BASE}/api/agents/{agent_id}/').status_code == 400)
    s = labadmin.post(f'{BASE}/api/agents/{agent_id}/settle/', json={'reference': f'E2E-PAY-{tag}'})
    check('agent is settled under one reference', s.status_code == 200 and s.json()['settled'] == 1, s.text)
    check('settling again pays nothing', labadmin.post(f'{BASE}/api/agents/{agent_id}/settle/', json={'reference': 'again'}).json()['settled'] == 0)

    # ---------------- refund
    inv2 = order(o2['order_number'])['invoice']
    check('front desk cannot refund', recep.post(f'{BASE}/api/invoices/{inv2["id"]}/refund/', json={'amount': 50, 'reason': 'front desk try'}).status_code == 403)
    check('refund above what was paid is refused', labadmin.post(f'{BASE}/api/invoices/{inv2["id"]}/refund/', json={'amount': price + 1, 'reason': 'too much money'}).status_code == 400)
    r = finance.post(f'{BASE}/api/invoices/{inv2["id"]}/refund/', json={'amount': 50, 'reason': 'E2E price correction'})
    check('finance refunds part of a paid bill', r.status_code == 201 and abs(r.json()['paid_amount'] - (price - 50)) < 0.01, r.text)

    # ---------------- expenses
    today = recep.get(f'{BASE}/api/finance/reconciliation/').json()['date']
    e = finance.post(f'{BASE}/api/expenses/', json={'category': 'UTILITIES', 'description': f'E2E electricity {tag}', 'amount': '1234', 'spent_on': today})
    check('finance records an expense', e.status_code == 201, e.text)
    check('front desk cannot see expenses', recep.get(f'{BASE}/api/expenses/').status_code == 403)
    check('expense summary includes it', labadmin.get(f'{BASE}/api/expenses/summary/').json()['total'] >= 1234)
    rep = finance.get(f'{BASE}/api/reports/finance/?from={today}&to={today}').json()
    check('finance report counts the refund and the expense', rep['totals']['refunds'] >= 50 and rep['totals']['expenses'] >= 1234, rep['totals'])
    check('finance report lists the negative refund payment', any(t['amount'] == -50 and t['invoice_number'] == inv2['invoice_number'] for t in rep['transactions']))
    check('finance report counts tests done today', sum(sum(d['counts'].values()) for d in rep['test_daily']) >= 2)
    check('lab admin deletes the wrong expense', labadmin.delete(f'{BASE}/api/expenses/{e.json()["id"]}/').status_code == 204)
    check('the deletion is in the audit log', any(x['action'] == 'expense.delete' for x in rows(admin.get(f'{BASE}/api/audit-log/?page_size=20'))))

    # ---------------- cash reconciliation
    rec = recep.get(f'{BASE}/api/finance/reconciliation/').json()
    check('reconciliation expected cash equals the day\'s cash', abs(rec['expected_cash'] - rec['by_method'].get('CASH', 0)) < 0.01, rec)
    past = f'2001-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}'
    bag = f"BAG-{rec['branch']}-{random.randint(100000, 999999)}"
    c = recep.post(f'{BASE}/api/finance/reconciliation/', json={'date': past, 'denominations': {'coins': 0}, 'bag_number': bag, 'notes': 'E2E'})
    check('front desk closes a day with a note count', c.status_code == 201 and float(c.json()['variance']) == 0, c.text)
    check('the same day cannot be closed twice', recep.post(f'{BASE}/api/finance/reconciliation/', json={'date': past, 'counted_amount': 0}).status_code == 409)
    check('a future day cannot be closed', recep.post(f'{BASE}/api/finance/reconciliation/', json={'date': '2999-01-01', 'counted_amount': 0}).status_code == 400)

    # ---------------- reject and redraw
    p3 = new_patient(3)
    o3 = order(new_order(p3, price).json()['order_number'])
    sp = o3['specimens'][0]
    recep.post(f'{BASE}/api/specimens/{sp["id"]}/confirm_collection/', json={'identity_verified': True})
    tech.post(f'{BASE}/api/specimens/{sp["id"]}/accession/', json={'condition': 'ACCEPTABLE'})
    r = tech.post(f'{BASE}/api/specimens/{sp["id"]}/reject/', json={'reason_code': 'HEMOLYZED', 'notes': 'E2E'})
    check('technician rejects a hemolyzed tube with a redraw', r.status_code == 200 and r.json()['redraw_barcode'], r.text)
    queue = recep.get(f'{BASE}/api/frontdesk/queue/').json()['waiting']
    check('the redraw is waiting at the collection room', any(w['barcode'] == r.json()['redraw_barcode'] for w in queue))
    lab_to_signed(tech.get(f'{BASE}/api/orders/{o3["id"]}/').json(), 'redraw order')
    custody = tech.get(f'{BASE}/api/specimens/{sp["id"]}/custody/').json()
    check('chain of custody records collect, receive and reject', [x['event'] for x in custody['events']][:3] == ['COLLECTED', 'RECEIVED', 'REJECTED'], custody['events'])

    # ---------------- reports
    tp = labadmin.get(f'{BASE}/api/reports/test-profit/').json()
    check('test profit report includes these tests', tp['totals']['tests'] >= 3)
    pnl = admin.get(f'{BASE}/api/reports/consolidated-pnl/').json()
    check('consolidated P&L has net profit per branch', all('net_profit' in b and 'test_cost' in b for b in pnl['branches']))
    check('technician cannot open finance reports', tech.get(f'{BASE}/api/reports/finance/').status_code == 403)

    # ---------------- cleanup
    for pid in made_patients:
        admin.delete(f'{BASE}/api/patients/{pid}/')
    if agent_id:
        check('agent can be removed once its orders are gone', labadmin.delete(f'{BASE}/api/agents/{agent_id}/').status_code == 204)
    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
