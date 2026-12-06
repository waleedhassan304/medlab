// Browser test of forms that change data. A real user types into the form, presses the button and reads the result.
// Creates a few records and deletes them through the API afterwards. Run: npm run forms
import { chromium } from 'playwright-core';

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
  await page.getByRole('button', { name: /Page 3: Users/ }).click();
  await page.getByRole('button', { name: /Add User/ }).click();
  await page.getByLabel('Username').fill(`ui_${tag}`);
  await page.getByLabel('First name').fill('Ui');
  await page.getByLabel(/Initial password/).fill('Zq7!mTest#2026');
  await page.getByRole('button', { name: /^Save$/ }).click();
  await notice(page, /Saved/);
  await page.getByRole('cell', { name: `ui_${tag}`, exact: true }).waitFor({ timeout: 5000 });
  cleanup.push(async () => { const t = await token('admin'); const u = (await api('/users/?page_size=500', t)).json.results.find((x) => x.username === `ui_${tag}`); if (u) await api(`/users/${u.id}/`, t, { method: 'DELETE' }); });
  await page.close();
});

await scenario('lab admin adds an inventory lot', async () => {
  const { page } = await session('labadmin');
  await page.getByRole('button', { name: /Page 17: Inventory/ }).click();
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
  await page.getByRole('button', { name: /Page 39: Order Entry/ }).click();
  await page.getByLabel('Patient full name').fill(`UI ${tag} Patient`);
  await page.getByLabel('Mobile phone').fill('03001112222');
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
  await page.getByRole('button', { name: /Account & Security/ }).first().click();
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

for (const c of cleanup) { try { await c(); } catch (e) { console.log('cleanup problem:', e.message); } }
await browser.close();
for (const [n, ok, why] of results) console.log(`${ok ? 'PASS' : 'FAIL'} ${n}${ok ? '' : '  -> ' + why}`);
const failed = results.filter((r) => !r[1]).length;
console.log(`\n${results.length - failed} of ${results.length} form scenarios passed`);
process.exit(failed ? 1 : 0);
