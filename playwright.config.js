import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './qa',
  timeout: 30_000,
  use: {
    baseURL: 'http://127.0.0.1:8765',
    headless: true,
    reducedMotion: 'reduce',
  },
  webServer: {
    command: 'python manage.py runserver 127.0.0.1:8765 --noreload',
    url: 'http://127.0.0.1:8765/',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
    env: {
      DEBUG: 'True',
      DJANGO_SECRET_KEY: 'playwright-only-secret-key',
      CONTENT_DB_ENABLED: 'False',
    },
  },
});
