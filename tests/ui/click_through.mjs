// Browser smoke test: signs in as each role in real Chrome and clicks every navigation style button.
// It skips buttons that change data (create, save, sign, settle ...). It reports page errors, console errors,
// failed API calls (5xx and unexpected 4xx) and blank screens. Run: npm run smoke (stack must be up on :3000).
import { chromium } from 'playwright-core';
import fs from 'node:fs';

const BASE = process.env.UI_BASE || 'http://localhost:3000';
const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const USERS = ['admin', 'labadmin', 'pathologist', 'technician', 'receptionist', 'phlebotomist', 'finance', 'drasif', 'patient'];
const ACTION = /(delete|remove|cancel|deactivate|discard|sign|finali[sz]e|close|settle|reject|approve|publish|collect|send|create|save|record|generate|confirm|start|clock|lock|submit|resubmit|accession|accept|enter|apply|add|new|book|assign|log |download|export|print|upload|turn|set up|change|reset|verify|search|find|refresh|sync|switch|notify|resolve|arrive|receive|use|edit|reactivate|activate|mark|call|register|open|preview|view|share|track|hand)/i;
const shots = 'shots';
fs.mkdirSync(shots, { recursive: true });

const browser = await chromium.launch({ executablePath: CHROME, headless: true });
const report = [];
let failures = 0;

for (const user of USERS) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const problems = [];
  const clicked = [];
  page.on('pageerror', (e) => problems.push(`pageerror: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon|ERR_FAILED|status of 40[134]/.test(m.text())) problems.push(`console: ${m.text().slice(0, 160)}`); });
  page.on('response', (r) => {
    const u = r.url();
    if (u.includes('/api/') && (r.status() >= 500 || r.status() === 403)) problems.push(`HTTP ${r.status()} ${r.request().method()} ${u.replace(BASE, '')}`);
  });

  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.fill('input[type="text"]', user);
  await page.fill('input[type="password"]', 'MedLab2026!');
  await page.getByRole('button', { name: /Sign In to Workstation/ }).click();
  await page.waitForTimeout(1500);
  const loggedIn = !(await page.getByRole('button', { name: /Sign In to Workstation/ }).count());
  if (!loggedIn) problems.push('could not sign in');

  const label = async (b) => ((await b.innerText().catch(() => '')) || (await b.getAttribute('aria-label')) || '').trim().replace(/\s+/g, ' ');
  const check = async (what) => {
    const text = (await page.locator('body').innerText().catch(() => '')).trim();
    if (text.length < 40) problems.push(`blank screen after "${what}"`);
    if (/permission to perform|Unable to reach the server|Forbidden/i.test(text)) problems.push(`error banner after "${what}"`);
  };
  const openMenu = async () => { await page.getByRole('button', { name: 'Account menu' }).click(); await page.waitForTimeout(150); };
  const menuLabels = [];
  if (loggedIn) {
    await openMenu();
    for (const b of await page.getByRole('menuitem').all()) {
      const t = await label(b);
      if (t && !/sign out/i.test(t)) menuLabels.push(t);
    }
    await page.keyboard.press('Escape');
  }
  const sideLabels = async () => {
    const out = [];
    for (const b of await page.locator('aside nav button:visible').all()) {
      const t = await label(b);
      if (t && !out.includes(t)) out.push(t);
    }
    return out;
  };
  const rounds = async (nav) => {
    const seen = new Set();
    for (let round = 0; round < 25; round++) {
      let target = null;
      let name = '';
      for (const b of await page.locator('button:visible:not(aside button):not(nav button):not(header button)').all()) {
        const t = await label(b);
        if (!t || seen.has(t) || t.length > 80) continue;
        const isTab = await b.evaluate((el) => /border-b-2/.test(el.className)).catch(() => false);
        if ((await b.isDisabled().catch(() => true)) || (ACTION.test(t) && !/^Page \d+/.test(t) && !isTab)) { seen.add(t); continue; }
        target = b; name = t; break;
      }
      if (!target) break;
      seen.add(name);
      try { await target.click({ timeout: 3000 }); } catch (e) { problems.push(`could not click "${name}" in ${nav}`); continue; }
      await page.waitForTimeout(450);
      clicked.push(`${nav} > ${name}`);
      await check(`${nav} > ${name}`);
    }
  };
  for (const dest of loggedIn ? [null, ...menuLabels] : []) {
    if (dest) {
      try { await openMenu(); await page.getByRole('menuitem').filter({ hasText: dest }).first().click({ timeout: 3000 }); } catch (e) { problems.push(`could not open "${dest}" from the account menu: ${String(e.message).split("\n")[0].slice(0,120)}`); continue; }
      await page.waitForTimeout(600);
      clicked.push(dest);
      await check(dest);
    }
    const done = new Set();
    let sub;
    while ((sub = (await sideLabels()).find((x) => !done.has(x)))) {
      done.add(sub);
      const nav = `${dest || 'home'} / ${sub}`;
      try { await page.locator('aside nav button:visible').filter({ hasText: sub }).first().click({ timeout: 3000 }); } catch (e) { problems.push(`could not open "${nav}"`); continue; }
      await page.waitForTimeout(600);
      clicked.push(nav);
      await check(nav);
      await rounds(nav);
    }
    if (!done.size) await rounds(dest || 'home');
  }  await page.screenshot({ path: `${shots}/${user}.png` });
  if (process.env.UI_VERBOSE) console.log(user, JSON.stringify(clicked));
  report.push({ user, clicked: clicked.length, problems: [...new Set(problems)] });
  failures += problems.length;
  await page.close();
}
await browser.close();

for (const r of report) {
  console.log(`${r.problems.length ? 'FAIL' : 'PASS'} ${r.user}: clicked ${r.clicked} buttons${r.problems.length ? '\n   ' + r.problems.join('\n   ') : ''}`);
}
console.log(failures ? `\n${failures} problem(s)` : '\nNo page errors, 5xx responses or blank screens.');
process.exit(failures ? 1 : 0);
