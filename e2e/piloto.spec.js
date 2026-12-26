const { test, expect } = require('@playwright/test');
const path = require('node:path');

test('piloto isolado com exemplos, atendimento e reinício', async ({ page }) => {
  const base = 'https://piloto.invalid/cidadaon-demo/';
  const arquivos = ['index.html', 'app.js', 'demo.js', 'style.css'];
  const inesperados = [];
  page.on('pageerror', error => inesperados.push(error.message));
  await page.route('**/*', route => {
    const req = route.request();
    const nome = arquivos.find(file => req.url() === base + file);
    if (nome && req.method() === 'GET') {
      return route.fulfill({ path: path.join(__dirname, '../piloto', nome) });
    }
    inesperados.push(req.url());
    return route.abort();
  });
  await page.addInitScript(() => sessionStorage.setItem('cidadaon-demo-1', '[]'));
  await page.goto(base + 'index.html');
  const clicar = texto => page.getByText(texto, { exact: true }).first().click();
  await clicar('Registrar denúncia anônima');
  await expect(page.locator('#nova')).toBeVisible();
  await expect(page.locator('input, textarea, [contenteditable]')).toHaveCount(0);
  await page.getByLabel('Município').selectOption('Natal');
  await page.getByLabel('Categoria').selectOption('Pavimentação');
  await clicar('Enviar denúncia de teste');
  await expect(page.locator('code')).toHaveText('RN-004');
  await clicar('Simular atendimento');
  const caso = page.locator('[data-case="RN-004"]');
  await expect(caso).toContainText('Pavimentação em Natal');
  await caso.getByText('Iniciar análise').click();
  await caso.getByText('Marcar como resolvida').click();
  await clicar('Voltar ao início');
  await clicar('Transparência por município');
  await expect(page.locator('article').filter({hasText:'Natal'})).toContainText('2 de 2');
  await clicar('Voltar ao início');
  await clicar('Acompanhar pelo protocolo');
  await page.getByRole('combobox', { name: 'Protocolo' }).selectOption('RN-004');
  await clicar('Consultar andamento');
  await clicar('Avaliar');
  await expect(caso).toContainText('5/5');
  page.once('dialog', dialog => dialog.accept());
  await clicar('Reiniciar');
  await clicar('Área da equipe');
  await expect(page.locator('[data-case]')).toHaveCount(3);
  await expect(page.locator('meta[http-equiv="Content-Security-Policy"]')).toHaveAttribute('content', /connect-src 'none'/);
  expect(inesperados).toEqual([]);
});

test('histórico legível em tela estreita nos dois temas', async ({ page }) => {
  await page.setViewportSize({width: 320, height: 740});
  await page.goto(require('node:url').pathToFileURL(path.resolve(__dirname, '../piloto/index.html')).href + '#caso/RN-003');
  for (const tema of ['claro', 'escuro']) {
    await page.getByRole('button', { name: 'Tema ' + tema }).click();
    expect(await page.locator('#reset').evaluate(el => el.offsetHeight)).toBeGreaterThanOrEqual(44);
    await expect(page.locator('ol [aria-current="step"]')).toHaveText('Resolvida');
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  }
  await page.getByText('Reabrir denúncia').click();
  await expect(page.locator('ol [aria-current="step"]')).toHaveText('Reaberta · Em análise');
});
