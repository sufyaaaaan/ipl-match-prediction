// Drives the real UI in headless Chrome (register -> sign in -> catalog -> predict -> history)
// and saves screenshots to docs/evidence/. Requires:  npm i --no-save puppeteer-core
// Usage: node tests/e2e/ui-evidence.mjs [http://localhost:4200]
import puppeteer from 'puppeteer-core';

const base = process.argv[2] ?? 'http://localhost:4200';
const out = new URL('../../docs/evidence/', import.meta.url).pathname;
const chrome = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const email = `demo-${Date.now()}@example.com`;

const browser = await puppeteer.launch({ executablePath: chrome, headless: true,
  defaultViewport: { width: 1100, height: 900, deviceScaleFactor: 1.5 } });
const page = await browser.newPage();
const shot = (name) => page.screenshot({ path: `${out}${name}.png`, fullPage: true });
const clickText = async (selector, text) => {
  const handle = await page.evaluateHandle((s, t) =>
    [...document.querySelectorAll(s)].find((e) => e.textContent.trim().startsWith(t)), selector, text);
  await handle.asElement().click();
};

await page.goto(base, { waitUntil: 'networkidle0' });
await shot('ui-1-signin');

await clickText('button', 'Need an account?');
await page.waitForSelector('input[name=name]');
await page.type('input[name=name]', 'Demo User');
await page.type('input[name=email]', email);
await page.type('input[name=password]', 'Password-123');
await clickText('button[type=submit]', 'Register');
await page.waitForFunction(() => document.body.innerText.includes('Account created'));
await page.waitForSelector('input[name=email]');
// the form keeps the registered values, so the sign-in form is already filled in

await clickText('button[type=submit]', 'Sign in');
await page.waitForSelector('app-predictor');

await clickText('.tabs button', 'Catalog');
await page.waitForSelector('app-catalog table tbody tr');
await clickText('app-catalog button', 'Details');
await page.waitForSelector('.detail');
await shot('ui-2-catalog');

await clickText('.detail button', 'Predict this scenario');
await page.waitForSelector('app-predictor');
await clickText('app-predictor button[type=submit]', 'Predict');
await page.waitForSelector('.result');
await shot('ui-3-prediction');

await clickText('.tabs button', 'History');
await page.waitForSelector('app-history tbody tr');
await shot('ui-4-history');

await browser.close();
console.log('screenshots written to docs/evidence/');
