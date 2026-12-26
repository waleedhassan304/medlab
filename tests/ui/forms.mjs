// Browser test of forms that change data. A real user types into the form, presses the button and reads the result.
// Creates a few records and deletes them through the API afterwards. Run: npm run forms
import { chromium } from 'playwright-core';
import { execSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const BASE = process.env.UI_BASE || 'http://localhost:3000';
const API = process.env.API_BASE || 'http://localhost:8000';
const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const tag = Math.random().toString(36).slice(2, 8);
const results = [];
const cleanup = [];

const api = async (path, token, opts = {}) => {
  const r = await fetch(`${API}/api${path}`, { ...opts, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Token ${token}` } : {}), ...(opts.headers || {}) } });
  return { status: r.status, json: await r.json().catch(() => null) };
};
const token = async (u, p = 'MedLab2026!') => (await api('/auth/login/', null, { method: 'POST', body: JSON.stringify({ username: u, password: p }) })).json.token;

const browser = await chromium.launch({ executablePath: CHROME, headless: true });

async function session(user, password = 'MedLab2026!') {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.fill('input[type="text"]', user);
  await page.fill('input[type="password"]', password);
  await page.getByRole('button', { name: /Sign In to Workstation/ }).click();
  await page.waitForTimeout(1200);
  return { page, errors };
}
async function scenario(name, fn) {
  try { await fn(); results.push([name, true, '']); } catch (e) { results.push([name, false, String(e.message).split('\n')[0]]); }
}
const notice = (page, re) => page.getByRole('status').filter({ hasText: re }).first().waitFor({ timeout: 6000 });

await scenario('super admin adds a user through the form', async () => {
  const { page } = await session('admin');
  await page.getByRole('button', { name: /Users & Roles/ }).click();
  await page.getByRole('button', { name: /Add User/ }).click();
  await page.getByLabel('Username').fill(`ui_${tag}`);
  await page.getByLabel('First name').fill('Ui');
  await page.getByLabel('Branch').selectOption({ index: 1 });
  await page.getByLabel(/Initial password/).fill('Zq7!mTest#2026');
  await page.getByRole('button', { name: /^Save$/ }).click();
  await notice(page, /Saved/);
  await page.getByRole('cell', { name: `ui_${tag}`, exact: true }).waitFor({ timeout: 5000 });
  cleanup.push(async () => { const t = await token('admin'); const u = (await api('/users/?page_size=500', t)).json.results.find((x) => x.username === `ui_${tag}`); if (u) await api(`/users/${u.id}/`, t, { method: 'DELETE' }); });
  await page.close();
});

await scenario('lab admin adds an inventory lot', async () => {
  const { page } = await session('labadmin');
  await page.getByRole('button', { name: /Inventory/ }).click();
  await page.getByRole('button', { name: /Add item/ }).click();
  const f = page.locator('form').filter({ hasText: 'Reorder level' });
  await f.getByLabel('Name').fill(`UI Reagent ${tag}`);
  await f.getByLabel('SKU').fill(`UI-${tag}`);
  await f.getByLabel('Quantity').fill('5');
  await f.getByRole('button', { name: /^Save$/ }).click();
  await notice(page, /Item added/);
  await page.getByRole('cell', { name: new RegExp(`UI Reagent ${tag}`) }).first().waitFor({ timeout: 5000 });
  cleanup.push(async () => { const t = await token('admin'); const it = (await api('/inventory/?page_size=200', t)).json.results.find((x) => x.sku === `UI-${tag}`); if (it) await api(`/inventory/${it.id}/`, t, { method: 'DELETE' }); });
  await page.close();
});

await scenario('doctor sends an electronic order', async () => {
  const { page } = await session('drasif');
  await page.getByRole('button', { name: /Order Entry/ }).click();
  await page.getByLabel('Patient full name').fill(`UI ${tag} Patient`);
  await page.getByLabel('Mobile phone').fill('03001112222');
  await page.getByLabel('Age (years)').fill('40');
  await page.locator('input[type="checkbox"]').first().check();
  await page.getByRole('button', { name: /Send order to laboratory/ }).click();
  await notice(page, /sent to the laboratory/);
  cleanup.push(async () => { const t = await token('admin'); const p = (await api('/patients/?page_size=500', t)).json.results.find((x) => x.full_name === `UI ${tag} Patient`); if (p) await api(`/patients/${p.id}/`, t, { method: 'DELETE' }); });
  await page.close();
});

await scenario('patient registers from the sign-in screen and signs in', async () => {
  const page = await browser.newPage();
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.getByRole('button', { name: /New patient\? Create an account/ }).click();
  const form = page.getByRole('form', { name: 'Patient registration' });
  await form.getByLabel('Full name').fill(`UI ${tag} Portal`);
  await form.getByLabel('Mobile number').fill('03003334444');
  await form.getByLabel('Choose a username').fill(`uip_${tag}`);
  await form.getByLabel(/Password/).fill('Zq7!mTest#2026');
  await form.getByLabel('Age').fill('33');
  await form.getByRole('button', { name: /Create patient account/ }).click();
  await page.waitForTimeout(800);
  const alertText = await form.getByRole('alert').innerText().catch(() => '');
  if (alertText) throw new Error(`registration rejected: ${alertText}`);
  await page.waitForFunction((u) => [...document.querySelectorAll('input[type="text"]')].some((i) => i.value === u), `uip_${tag}`, { timeout: 6000 });
  await page.fill('input[type="password"]', 'Zq7!mTest#2026');
  await page.getByRole('button', { name: /Sign In to Workstation/ }).click();
  await page.getByText(/Welcome, UI/).first().waitFor({ timeout: 6000 });
  cleanup.push(async () => { const t = await token('admin'); const p = (await api('/patients/?page_size=500', t)).json.results.find((x) => x.full_name === `UI ${tag} Portal`); if (p) await api(`/patients/${p.id}/`, t, { method: 'DELETE' }); const u = (await api('/users/?page_size=500', t)).json.results.find((x) => x.username === `uip_${tag}`); if (u) await api(`/users/${u.id}/`, t, { method: 'DELETE' }); });
  await page.close();
});

await scenario('front desk registers a patient and issues an order', async () => {
  const { page } = await session('receptionist');
  await page.getByRole('button', { name: /Register New Patient/ }).first().click();
  await page.getByPlaceholder('e.g. Asad Ullah Khan').fill(`UI ${tag} Walkin`);
  await page.getByPlaceholder('0300-1234567').fill('03005556666');
  await page.getByPlaceholder('e.g. 42').fill('45');
  await page.getByRole('button', { name: /Save & Proceed to Order Intake/ }).click();
  await page.waitForTimeout(1500);
  cleanup.push(async () => { const t = await token('admin'); const p = (await api('/patients/?page_size=500', t)).json.results.find((x) => x.full_name === `UI ${tag} Walkin`); if (p) await api(`/patients/${p.id}/`, t, { method: 'DELETE' }); });
  await page.getByRole('button', { name: /\+ Routine/ }).click();
  await page.getByRole('button', { name: /Generate Order & Issue Token/ }).click();
  await page.getByText(/Order Successfully Created/).waitFor({ timeout: 8000 });
  await page.close();
});

await scenario('user changes display preferences', async () => {
  const { page } = await session('technician');
  await page.getByRole('button', { name: 'Account menu' }).click();
  await page.getByRole('menuitem', { name: /Account & Security/ }).click();
  await page.getByLabel('Text size').selectOption('large');
  await page.getByRole('button', { name: /Save preferences/ }).click();
  await notice(page, /Preferences saved/);
  await page.getByLabel('Text size').selectOption('normal');
  await page.getByRole('button', { name: /Save preferences/ }).click();
  await page.close();
});

await scenario('wrong password shows a plain error and no hint', async () => {
  const page = await browser.newPage();
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.fill('input[type="text"]', 'admin');
  await page.fill('input[type="password"]', 'definitely-wrong');
  await page.getByRole('button', { name: /Sign In to Workstation/ }).click();
  await page.getByText(/Invalid credentials or locked account/).waitFor({ timeout: 5000 });
  const body = await page.locator('body').innerText();
  if (/Default test password/.test(body)) throw new Error('password hint is shown');
  await page.close();
});

// ---------------------------------------------------------------- helpers for the higher risk forms
const sh = (code) => execSync('docker compose exec -T web python manage.py shell', { input: code, cwd: ROOT, encoding: 'utf8' });
const mid = async (t) => { const m = {}; for (const iv of (await api('/reference-intervals/?page_size=500', t)).json.results) if (iv.normal_low != null && iv.normal_high != null && !(iv.analyte in m)) m[iv.analyte] = ((+iv.normal_low) + (+iv.normal_high)) / 2; return m; };
const post = (path, t, body) => api(path, t, { method: 'POST', body: JSON.stringify(body || {}) });

async function verifiedOrder(label, paid = true) {
  const rc = await token('receptionist'), tc = await token('technician');
  const profs = (await api('/profiles/', rc)).json.results;
  const prof = profs.find((p) => p.analytes && p.analytes.length) || profs[0];
  const pat = (await post('/patients/', rc, { full_name: `UI ${tag} ${label}`, gender: 'M', age_years: 40, phone_number: '03001230000' })).json;
  const ord = (await post('/orders/create_order_with_billing/', rc, { patient_id: pat.id, profile_ids: [prof.id], cash_paid: paid ? prof.standard_price : 0 })).json;
  const detail = (await api(`/orders/?patient=${pat.id}`, rc)).json.results[0];
  cleanup.push(async () => { const t = await token('admin'); await api(`/patients/${pat.id}/`, t, { method: 'DELETE' }); });
  for (const sp of detail.specimens) { await post(`/specimens/${sp.id}/confirm_collection/`, rc, { identity_verified: true }); await post(`/specimens/${sp.id}/accession/`, tc, { condition: 'ACCEPTABLE' }); }
  const iv = await mid(tc);
  const full = (await api(`/orders/${detail.id}/`, tc)).json;
  for (const sp of full.specimens) for (const r of sp.results) await post(`/results/${r.id}/enter/`, tc, { value: String(iv[r.analyte] ?? 1), delta_confirmed: true });
  await post(`/orders/${detail.id}/verify_order/`, tc);
  return { id: detail.id, number: ord.order_number, patient: pat, specimens: full.specimens };
}

await scenario('pathologist signs a report through the signing dialog', async () => {
  const o = await verifiedOrder('Sign');
  const { page } = await session('pathologist');
  await page.getByRole('row').filter({ hasText: `UI ${tag} Sign` }).getByRole('button', { name: 'Review' }).click();
  await page.getByRole('button', { name: /Sign and release/ }).first().click();
  const dlg = page.getByRole('dialog', { name: 'Sign report' });
  await dlg.locator('input[type="password"]').fill('MedLab2026!');
  await dlg.getByRole('button', { name: /Sign and release/ }).click();
  await notice(page, /signed by .* and released/);
  const t = await token('admin');
  const done = (await api(`/orders/${o.id}/`, t)).json;
  if (done.status !== 'DELIVERED' || !done.security_code) throw new Error(`order not released: ${done.status}`);
  await page.close();
});

await scenario('front desk closes the cash drawer with a note count', async () => {
  const bagNo = String(Math.floor(100000 + Math.random() * 899999));
  cleanup.push(async () => sh(`from apps.finance.models import DailyCashClose\nfrom apps.compliance.models import AdverseIncident\nfrom django.utils import timezone\nDailyCashClose.objects.filter(notes__contains='[bag BAG-LHR-HUB-01-${bagNo}]').delete()\nAdverseIncident.objects.filter(incident_number='INC-CASH-LHR-HUB-01-' + timezone.localdate().strftime('%Y%m%d')).delete()\n`));
  const { page } = await session('receptionist');
  await page.getByRole('button', { name: 'Desk Operations' }).click();
  await page.getByRole('button', { name: /Cash Close/ }).click();
  if (await page.getByText(/Drawer closed/).count()) throw new Error('today is already closed, run the cleanup first');
  await page.getByLabel('PKR 100 notes').fill('3');
  await page.getByLabel(/Seal bag number/).fill(`BAG-LHR-HUB-01-${bagNo}`);
  await page.getByRole('button', { name: /Finalize and lock drawer/ }).click();
  await notice(page, /Drawer closed/);
  await page.getByText(/Drawer closed\. Counted/).waitFor({ timeout: 5000 });
  await page.close();
});

await scenario('finance records a corporate client payment', async () => {
  const rc = await token('receptionist'), fin = await token('finance');
  const o = await verifiedOrder('B2B', false);
  const client = (await api('/b2b/clients/', fin)).json.results.find((c) => c.name === 'Packages Limited');
  const claim = (await post('/b2b/claims/', fin, { client: client.id, order_number: o.number, employee_ref: `UI-${tag}`, preauth_ref: 'PA-UI' })).json;
  await post(`/b2b/claims/${claim.id}/approve/`, fin);
  const { page } = await session('finance');
  await page.getByLabel('Payment received (PKR)').fill('100');
  await page.getByLabel('Bank or cheque reference').fill(`UI-TT-${tag}`);
  await page.getByRole('button', { name: 'Record payment' }).click();
  await notice(page, /Payment applied/);
  await page.close();
});

await scenario('technician saves a QC run and sees the Westgard verdict', async () => {
  cleanup.push(async () => sh(`from apps.compliance.models import QualityControlRun\nQualityControlRun.objects.filter(control_lot_number='UI-${tag}').delete()\n`));
  const { page } = await session('technician');
  await page.getByRole('button', { name: /^QC/ }).click();
  const sel = page.getByLabel('Analyte');
  await sel.selectOption({ index: 1 });
  await page.getByLabel('Measured value').fill('125');
  await page.getByLabel(/Target mean/).fill('125');
  await page.getByLabel(/Standard deviation/).fill('4.2');
  await page.getByLabel('Control lot').fill(`UI-${tag}`);
  await page.getByRole('button', { name: /Evaluate and save run/ }).click();
  await notice(page, /^(PASS|WARN|REJECT):/);
  await page.close();
});

await scenario('phlebotomist completes a home visit with tube scan and temperature', async () => {
  const pt = await token('patient'), rc = await token('receptionist');
  const prof = (await api('/profiles/', pt)).json.results[0];
  const d = new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10);
  const slots = (await api(`/patient/slots/?date=${d}`, pt)).json;
  const slot = slots.find((s) => s.available && s.bookable);
  const bk = (await post('/patient/bookings/', pt, { profile_ids: [prof.id], address: 'House 9 Street 4 Gulberg Lahore', slot: slot.slot })).json;
  const hv = (await api('/home-visits/', rc)).json;
  await post(`/home-visits/${bk.id}/assign/`, rc, { phlebotomist: hv.phlebotomists[0].id });
  sh(`from apps.clinical.models import HomeCollectionRequest\nfrom django.utils import timezone\nHomeCollectionRequest.objects.filter(pk=${bk.id}).update(scheduled_slot=timezone.now())\n`);
  cleanup.push(async () => sh(`from apps.clinical.models import HomeCollectionRequest, DiagnosticOrder\nv = HomeCollectionRequest.objects.filter(pk=${bk.id}).first()\no = v.order if v else None\nHomeCollectionRequest.objects.filter(pk=${bk.id}).delete()\nif o: o.delete()\n`));
  const barcode = sh(`from apps.clinical.models import HomeCollectionRequest\nprint('BARCODE=' + HomeCollectionRequest.objects.get(pk=${bk.id}).order.specimens.first().barcode)\n`).match(/BARCODE=(\S+)/)[1];
  const { page } = await session('phlebotomist');
  await page.getByRole('button', { name: /Start trip/ }).click();
  await page.getByRole('button', { name: /I have arrived/ }).click();
  await page.getByLabel(/stated full name/).check();
  await page.getByLabel('Scanned tube barcodes').fill(barcode);
  await page.getByLabel('Bag temperature').fill('5');
  await page.getByRole('button', { name: /Confirm collection/ }).click();
  await notice(page, /Done/);
  const v = (await api(`/phlebotomist/today/`, await token('phlebotomist'))).json.visits.find((x) => x.id === bk.id);
  if (!v || v.status !== 'COLLECTED') throw new Error(`visit status ${v && v.status}`);
  await page.close();
});

for (const c of cleanup.reverse()) { try { await c(); } catch (e) { console.log('cleanup problem:', e.message); } }
await browser.close();
for (const [n, ok, why] of results) console.log(`${ok ? 'PASS' : 'FAIL'} ${n}${ok ? '' : '  -> ' + why}`);
const failed = results.filter((r) => !r[1]).length;
console.log(`\n${results.length - failed} of ${results.length} form scenarios passed`);
process.exit(failed ? 1 : 0);
