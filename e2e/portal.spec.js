const fs = require('node:fs');
const { test, expect } = require('@playwright/test');
const { AxeBuilder } = require('@axe-core/playwright');

test.beforeEach(async ({ context, baseURL }) => {
  await context.route('**/*', route => new URL(route.request().url()).origin === baseURL
    ? route.continue() : route.abort());
});

async function verificar(page) {
  const { violations, passes } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
  expect(passes.length).toBeGreaterThan(0);
  const problemas = violations.flatMap(v => v.nodes.map(n => [v.id, ...n.target]));
  expect.soft(problemas, page.url()).toEqual([]);
}

for (const tema of ['claro', 'escuro']) {
  for (const caminho of ['/', '/entrar/', '/cadastro/', '/denuncias/anonima/', '/denuncias/consultar/']) {
    test(`${tema} ${caminho}`, async ({ page }) => {
      expect((await page.goto(caminho)).status()).toBe(200);
      const botao = page.getByRole('button', { name: 'Tema ' + tema });
      await botao.click();
      await page.reload();
      await expect(botao).toHaveAttribute('aria-pressed', 'true');
      await expect(page.locator('html')).toHaveAttribute('data-theme', tema);
      await expect(page.locator('h1')).toBeVisible();
      await verificar(page);
    });
  }
}

test('denúncia sem foto, recibo e consulta pública', async ({ page }) => {
  await page.goto('/denuncias/anonima/');
  await page.getByLabel('Descrição da ocorrência').fill('Lixeira quebrada na praça');
  await page.getByLabel('Endereço da ocorrência').fill('Rua de Teste');
  await page.getByLabel('Bairro').selectOption({ label: 'Centro' });
  await page.getByLabel('Categoria').selectOption({ label: 'Limpeza' });
  await page.getByRole('button', { name: 'Enviar denúncia' }).click();
  const codigo = page.locator('main code');
  await expect(codigo).toHaveText(/^[0-9a-f-]{36}$/);
  const protocolo = await codigo.innerText();
  await verificar(page);
  await page.getByRole('link', { name: 'Acompanhar pelo protocolo' }).click();
  await page.getByLabel('Protocolo').fill(protocolo);
  await page.getByRole('button', { name: 'Consultar andamento' }).click();
  await expect(page.locator('main')).toContainText('Recebida');
  await expect(page.locator('main')).not.toContainText('Rua de Teste');
  await verificar(page);
});

test('atalho de teclado leva o foco ao conteúdo', async ({ page }) => {
  await page.goto('/');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Ir para o conteúdo' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('main')).toBeFocused();
});

test('cadastro, área privada, troca de senha e saída', async ({ page }, info) => {
  await page.goto('/cadastro/');
  await page.getByLabel('Nome completo').fill('Pessoa de Teste');
  await page.getByLabel('E-mail').fill(`pessoa-${info.project.name}@example.test`);
  const senha = require('node:crypto').randomUUID();
  await page.locator('#id_password1').fill(senha);
  await page.locator('#id_password2').fill(senha);
  await page.getByRole('button', { name: 'Criar conta' }).click();
  await expect(page.getByRole('heading', { name: 'Confirme seu e-mail' })).toBeVisible();
  await verificar(page);
  const pasta = process.env.CIDADAON_TEST_MAIL;
  const mensagem = fs.readdirSync(pasta).map(nome => fs.readFileSync(pasta + '/' + nome, 'utf8'))
    .find(texto => texto.includes(`To: pessoa-${info.project.name}@example.test`));
  const codigo = mensagem.split(/\r?\n\r?\n/)[1].match(/: (\d{8})/)[1];
  await page.getByLabel('Código de confirmação').fill(codigo);
  await page.getByRole('button', { name: 'Confirmar cadastro' }).click();
  await page.getByRole('link', { name: 'Minhas denúncias', exact: true }).first().click();
  await expect(page.getByRole('heading', { name: 'Minhas denúncias' })).toBeVisible();
  await verificar(page);
  await page.getByRole('link', { name: 'Alterar senha' }).click();
  await verificar(page);
  const nova = require('node:crypto').randomUUID();
  await page.locator('#id_old_password').fill(senha);
  await page.locator('#id_new_password1').fill(nova);
  await page.locator('#id_new_password2').fill(nova);
  await page.getByRole('button', { name: 'Salvar nova senha' }).click();
  await expect(page.getByRole('heading', { name: 'Senha alterada' })).toBeVisible();
  await verificar(page);
  await page.getByRole('button', { name: 'Sair' }).click();
  await page.goto('/minhas-denuncias/');
  await expect(page).toHaveURL(/\/entrar\/\?next=/);
});

test('recuperação pelo login e link inválido', async ({ page }) => {
  await page.goto('/entrar/');
  await page.getByRole('link', { name: 'Esqueci minha senha' }).click();
  await verificar(page);
  await page.locator('#id_email').fill('exemplo@example.test');
  await page.getByRole('button', { name: 'Enviar link' }).click();
  await expect(page.getByRole('heading', { name: 'Confira seu e-mail' })).toBeVisible();
  await verificar(page);
  await page.goto('/senha/redefinir/invalido/expirado/');
  await expect(page.getByRole('heading', { name: 'Link inválido ou expirado' })).toBeVisible();
  await verificar(page);
  await page.getByRole('link', { name: 'Solicitar novo link' }).click();
  await expect(page).toHaveURL(/\/senha\/recuperar\/$/);
});
