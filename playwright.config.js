const { defineConfig } = require('@playwright/test');

const baseURL = 'http://127.0.0.1:8765';
module.exports = defineConfig({
  testDir: './e2e',
  workers: 2,
  forbidOnly: true,
  use: { actionTimeout: 5000, baseURL, locale: 'pt-BR', serviceWorkers: 'block' },
  webServer: {
    command: 'python -m e2e.servidor',
    url: baseURL,
    reuseExistingServer: false,
    gracefulShutdown: { signal: 'SIGTERM', timeout: 5000 },
    stdout: 'ignore',
  },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1366, height: 768 } } },
    { name: 'celular', use: { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true } },
  ],
});
