// Browser responses here are explicit test fixtures, not real AWS evidence.
import { test, expect } from '@playwright/test';
import path from 'node:path';

const source = { id: 1, doc_id: 'iam-basics', title: 'IAM의 역할과 정책', url: 'https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html', source_type: 'curated_aws_summary' };
const fixture = { status: 'answered', answer: 'IAM 역할은 필요한 권한을 부여합니다. [1]', sources: [source] };
const screenshots = path.resolve('../docs/evidence/screenshots/local-ui');

test('처음 화면과 질문 예시, 입력 제한', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: '클라우드의 궁금증, 근거와 함께 풀어보세요.' })).toBeVisible();
  await expect(page.getByRole('button', { name: '질문 보내기' })).toBeDisabled();
  await page.getByRole('button', { name: /역할과 권한부터 이해하기/ }).click();
  await expect(page.getByLabel('AWS에 대해 질문하기')).toHaveValue('IAM 역할은 무엇이고 왜 필요한가요?');
  await expect(page.getByLabel('AWS에 대해 질문하기')).toHaveAttribute('maxlength', '1000');
  await page.screenshot({ path: path.join(screenshots, 'welcome-desktop.png'), fullPage: true });
});

test('답변과 공식 출처, 대기 중 중복 요청 방지', async ({ page }) => {
  let calls = 0;
  await page.route('**/api/chat', async route => {
    calls++;
    expect(route.request().postDataJSON()).toEqual({ question: 'IAM 역할이란?' });
    await new Promise(resolve => setTimeout(resolve, 250));
    await route.fulfill({ json: fixture });
  });
  await page.goto('/');
  await page.getByLabel('AWS에 대해 질문하기').fill('IAM 역할이란?');
  await page.getByRole('button', { name: '질문 보내기' }).click();
  await expect(page.getByRole('status')).toBeVisible();
  await expect(page.getByRole('button', { name: '질문 보내기' })).toBeDisabled();
  await expect(page.getByText('IAM 역할은 필요한 권한을 부여합니다.', { exact: false })).toBeVisible();
  await expect(page.getByRole('link', { name: /IAM의 역할과 정책/ })).toHaveAttribute('href', source.url);
  await expect(page.getByRole('link', { name: '출처 1 보기' })).toBeVisible();
  expect(calls).toBe(1);
  await page.screenshot({ path: path.join(screenshots, 'answer-fixture-desktop.png'), fullPage: true });
});

test('근거 부족은 답변 안내로 표시하고 출처를 만들지 않음', async ({ page }) => {
  await page.route('**/api/chat', route => route.fulfill({ json: { status: 'insufficient_evidence', answer: '등록된 문서에서 충분한 근거를 찾지 못했습니다.', sources: [] } }));
  await page.goto('/');
  await page.getByLabel('AWS에 대해 질문하기').fill('오늘 날씨는?');
  await page.getByLabel('AWS에 대해 질문하기').press('Enter');
  await expect(page.getByText('근거 부족 안내')).toBeVisible();
  await expect(page.getByRole('region', { name: '답변 출처' })).toHaveCount(0);
});

for (const status of [429, 502, 503, 504]) {
  test(`HTTP ${status} 오류 안내와 재입력`, async ({ page }) => {
    await page.route('**/api/chat', route => route.fulfill({ status, json: { message: 'private-upstream-detail' } }));
    await page.goto('/');
    await page.getByLabel('AWS에 대해 질문하기').fill('IAM 역할');
    await page.getByRole('button', { name: '질문 보내기' }).click();
    await expect(page.getByRole('alert')).toBeVisible();
    await expect(page.getByRole('alert')).not.toContainText('private-upstream-detail');
    await page.getByRole('button', { name: '질문 다시 입력' }).click();
    await expect(page.getByLabel('AWS에 대해 질문하기')).toHaveValue('IAM 역할');
  });
}

test('HTML 삽입과 잘못된 출처 차단', async ({ page }) => {
  await page.route('**/api/chat', route => route.fulfill({ json: { ...fixture, answer: '<img src=x onerror=alert(1)> [1]' } }));
  await page.goto('/');
  await page.getByLabel('AWS에 대해 질문하기').fill('IAM');
  await page.getByRole('button', { name: '질문 보내기' }).click();
  await expect(page.getByText('<img src=x onerror=alert(1)>')).toBeVisible();
  await expect(page.locator('.answer-card img')).toHaveCount(0);
  await page.route('**/api/chat', route => route.fulfill({ json: { ...fixture, sources: [{ ...source, url: 'javascript:alert(1)' }] } }));
  await page.getByLabel('AWS에 대해 질문하기').fill('S3');
  await page.getByRole('button', { name: '질문 보내기' }).click();
  await expect(page.getByRole('alert')).toContainText('출처');
});

test('모바일 화면에서 가로 넘침 없이 질문과 출처 확인', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route('**/api/chat', route => route.fulfill({ json: fixture }));
  await page.goto('/');
  await page.screenshot({ path: path.join(screenshots, 'welcome-mobile.png'), fullPage: true });
  await page.getByLabel('AWS에 대해 질문하기').fill('IAM 역할');
  await page.getByRole('button', { name: '질문 보내기' }).click();
  await expect(page.getByRole('link', { name: /IAM의 역할과 정책/ })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: path.join(screenshots, 'answer-fixture-mobile.png'), fullPage: true });
});
