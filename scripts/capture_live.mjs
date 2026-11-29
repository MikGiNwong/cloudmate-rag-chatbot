// Two real chat requests: retrieval/model usage may incur charges. No API interception.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';

const root = fileURLToPath(new URL('../', import.meta.url));
const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const { chromium } = require('@playwright/test');

async function main() {
  const target = process.argv[2];
  if (!target || !process.argv.includes('--live')) {
    console.log('Dry run: node scripts/capture_live.mjs <https Amplify URL> --live; makes two real chat requests.');
    return;
  }
  const url = new URL(target);
  assert(url.protocol === 'https:' && url.hostname.endsWith('.amplifyapp.com') && !url.username && !url.password && !url.search && !url.hash);
  const directory = path.join(root, 'docs/evidence/screenshots/live');
  await fs.mkdir(directory, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, locale: 'ko-KR', timezoneId: 'Asia/Seoul' });
  const page = await context.newPage();
  const pageErrors = [];
  const consoleErrors = [];
  const requests = [];
  const cases = [];
  const captures = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()); });
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === '/chat') requests.push(request.url());
  });
  async function screenshot(name) {
    await page.screenshot({ path: path.join(directory, name), fullPage: true });
    captures.push(`docs/evidence/screenshots/live/${name}`);
  }
  async function ask(id, question, expectedStatus) {
    await page.getByLabel('AWS에 대해 질문하기').fill(question);
    const promise = page.waitForResponse(response => response.request().method() === 'POST' && new URL(response.url()).pathname === '/chat', { timeout: 40000 });
    await page.getByRole('button', { name: '질문 보내기' }).click();
    const response = await promise;
    assert.equal(response.status(), 200);
    assert(new URL(response.url()).hostname.endsWith('.execute-api.ap-northeast-2.amazonaws.com'));
    const data = await response.json();
    assert.equal(data.status, expectedStatus);
    await page.locator('.answer-card').last().waitFor({ state: 'visible' });
    if (expectedStatus === 'answered') assert(data.sources.length > 0);
    else assert.deepEqual(data.sources, []);
    cases.push({ id, question, http_status: response.status(), api_url: response.url(), response: data });
    return data;
  }
  try {
    const navigation = await page.goto(url.href, { waitUntil: 'networkidle', timeout: 60000 });
    assert.equal(navigation.status(), 200);
    await page.locator('h1').waitFor({ state: 'visible' });
    await screenshot('01-welcome-desktop.png');
    await ask('iam-role', 'IAM 역할은 무엇이고 왜 필요한가요?', 'answered');
    await screenshot('02-answer-desktop.png');
    await page.setViewportSize({ width: 390, height: 844 });
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await screenshot('03-answer-mobile.png');
    await page.setViewportSize({ width: 1440, height: 1000 });
    const link = page.locator('.source-card').first();
    const href = await link.getAttribute('href');
    const popupPromise = page.waitForEvent('popup');
    await link.click();
    const popup = await popupPromise;
    await popup.waitForLoadState('domcontentloaded');
    const sourceCheck = { requested_url: href, opened_url: popup.url(), title: await popup.title() };
    assert.equal(sourceCheck.opened_url, href);
    assert(/AWS|Amazon/.test(sourceCheck.title));
    await popup.screenshot({ path: path.join(directory, '04-official-source.png'), fullPage: false });
    captures.push('docs/evidence/screenshots/live/04-official-source.png');
    await popup.close();
    await new Promise(resolve => setTimeout(resolve, 12000));
    await page.getByRole('button', { name: '새 질문 시작' }).click();
    await ask('out-of-scope', '오늘 서울 날씨와 저녁 식당을 추천해 주세요.', 'insufficient_evidence');
    await screenshot('05-insufficient-desktop.png');
    assert.deepEqual(pageErrors, []);
    assert.deepEqual(consoleErrors, []);
    assert.equal(requests.length, 2);
    const evidence = { checked_at_utc: new Date().toISOString(), website_url: url.href, passed: true,
      main_http_status: navigation.status(), api_interception: false, chat_request_count: requests.length,
      cases, source_check: sourceCheck, javascript_errors: pageErrors, console_errors: consoleErrors,
      mobile_horizontal_overflow: false, captures };
    await fs.writeFile(path.join(root, 'docs/evidence/mvp_live_browser.json'), JSON.stringify(evidence, null, 2) + '\n');
    console.log(JSON.stringify({ passed: true, website_url: url.href, chat_request_count: requests.length, captures }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error.message.replaceAll(root, '<project>')); process.exitCode = 1; });
