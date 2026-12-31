import { AxeBuilder } from '@axe-core/playwright';
import { test, expect } from '@playwright/test';

const routes = ['/', '/about/', '/projects/', '/blog/', '/contact/'];

for (const route of routes) {
  test(`${route} has no serious accessibility violations`, async ({ page }) => {
    await page.goto(route, { waitUntil: 'networkidle' });
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    const seriousViolations = results.violations.filter(
      violation => ['critical', 'serious'].includes(violation.impact),
    );

    expect(
      seriousViolations,
      seriousViolations.map(violation => `${violation.id}: ${violation.help}`).join('\n'),
    ).toEqual([]);
  });
}
