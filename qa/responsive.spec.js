import { test, expect } from '@playwright/test';

const viewports = [
  { name: 'phone', width: 390, height: 844 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'laptop', width: 1366, height: 768 },
  { name: 'large desktop', width: 1920, height: 1080 },
];

const routes = ['/', '/projects/', '/blog/', '/contact/'];

for (const viewport of viewports) {
  test.describe(`${viewport.name} layout`, () => {
    test.use({ viewport: { width: viewport.width, height: viewport.height } });

    for (const route of routes) {
      test(`${route} has no horizontal overflow`, async ({ page }) => {
        await page.goto(route, { waitUntil: 'networkidle' });
        await expect(page.locator('body')).toBeVisible();

        const hasOverflow = await page.evaluate(() => (
          document.documentElement.scrollWidth > window.innerWidth + 1
        ));
        expect(hasOverflow, `${route} overflows at ${viewport.width}px`).toBeFalsy();
      });
    }
  });
}
