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
  for (const caminho of ['/', '/privacidade/', '/transparencia/', '/entrar/', '/cadastro/', '/denuncias/anonima/', '/denuncias/consultar/']) {
    test(`${tema} ${caminho}`, async ({ page }) => {
      expect((await page.goto(caminho)).status()).toBe(200);
      const botao = page.getByRole('button', { name: 'Tema ' + tema });
      await botao.click();
      await page.reload();
      await expect(botao).toHaveAttribute('aria-pressed', 'true');
      await expect(page.locator('html')).toHaveAttribute('data-theme', tema);
      await expect(page.locator('h1')).toBeVisible();
      await page.keyboard.press('Tab');
      await expect(page.getByRole('link', { name: 'Ir para o conteúdo' })).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(page.getByRole('main')).toBeFocused();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(page.viewportSize().width);
      await verificar(page);
    });
  }
}

test('denúncia sem foto, recibo e consulta pública', async ({ page }) => {
  await page.goto('/denuncias/anonima/');
  await page.getByLabel('Descrição da ocorrência').fill('Lixeira quebrada na praça');
  await page.getByLabel('Endereço da ocorrência').fill('Rua de Teste');
  await page.getByLabel('Bairro').selectOption({ label: 'Centro · Goianinha' });
  await page.getByLabel('Categoria').selectOption({ label: 'Limpeza' });
  await page.getByRole('button', { name: 'Enviar denúncia' }).click();
  const codigo = page.locator('main code');
  await expect(codigo).toHaveText(/^[0-9a-f-]{36}$/);
  const protocolo = await codigo.innerText();
  const qr = page.getByRole("img", { name: "QR Code com o número do protocolo" });
  await expect(qr).toHaveAttribute("src", /^data:image\/png;base64,/);
  expect(await qr.evaluate(el => el.naturalWidth)).toBeGreaterThan(0);
  await page.evaluate(() => {
    window.impressoes = 0;
    window.print = () => { window.impressoes += 1; };
  });
  await page.getByRole('button', { name: 'Tema claro' }).click();
  await page.getByRole('button', { name: 'Imprimir ou salvar em PDF' }).click();
  expect(await page.evaluate(() => window.impressoes)).toBe(1);
  await page.emulateMedia({ media: 'print' });
  await expect(page.locator('.topo')).toBeHidden();
  await expect(page.locator('[data-imprimir]')).toBeHidden();
  await expect(codigo).toBeVisible();
  await expect(qr).toBeVisible();
  await page.emulateMedia({ media: 'screen' });
  await verificar(page);
  await page.getByRole('link', { name: 'Acompanhar pelo protocolo' }).click();
  await page.getByLabel('Protocolo').fill(protocolo);
  await page.getByRole('button', { name: 'Consultar andamento' }).click();
  await expect(page.locator('main')).toContainText('Recebida');
  await expect(page.locator('main')).not.toContainText('Rua de Teste');
  await expect(page.locator('.dados-consulta')).toContainText('Limpeza');
  await expect(page.locator('.dados-consulta time')).toHaveCount(2);
  await expect(page.locator('main')).not.toContainText('Lixeira quebrada na praça');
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
  await expect(page.getByRole("button", { name: "Reenviar código" })).toBeDisabled();
  await verificar(page);
  const pasta = process.env.CIDADAON_TEST_MAIL;
  const mensagem = fs.readdirSync(pasta).map(nome => fs.readFileSync(pasta + '/' + nome, 'utf8'))
    .find(texto => texto.includes(`To: pessoa-${info.project.name}@example.test`));
  const codigo = mensagem.split(/\r?\n\r?\n/)[1].match(/: (\d{8})/)[1];
  await page.getByLabel('Código de confirmação').fill(codigo);
  await page.getByRole('button', { name: 'Confirmar cadastro' }).click();
  await page.goto('/');
  await expect(page.getByRole('link', { name: /Registrar denúncia com minha conta/ })).toBeVisible();
  await verificar(page);
  const tela = page.viewportSize();
  await page.setViewportSize({ width: 320, height: 820 });
  await page.locator('.topo__usuario').evaluate(el => { el.textContent = 'A'.repeat(120); });
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 320);
  await page.setViewportSize(tela);
  await page.getByRole('link', { name: 'Minhas denúncias', exact: true }).first().click();
  await expect(page.getByRole('heading', { name: 'Minhas denúncias' })).toBeVisible();
  await page.getByRole("button", { name: "Ativar avisos" }).click();
  await page.getByRole("button", { name: "Desativar avisos" }).click();
  await expect(page.getByRole("button", { name: "Ativar avisos" })).toBeVisible();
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

test('mapa opcional, GPS e envio de ponto confirmado', async ({ page, context }) => {
  await context.grantPermissions(['geolocation']);
  await context.setGeolocation({ latitude: -6.26617, longitude: -35.20969, accuracy: 9 });
  let imagens = 0;
  await page.route('https://tile.openstreetmap.org/**', route => {
    imagens++;
    return route.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"/>' });
  });
  await page.goto('/denuncias/anonima/');
  await page.getByLabel('Bairro').selectOption({ label: 'Centro · Goianinha' });
  expect(imagens).toBe(0);
  await page.getByRole('button', { name: 'Abrir mapa' }).click();
  await page.getByRole('button', { name: 'Usar minha localização' }).click();
  await expect(page.locator('[data-aviso]')).toContainText('Precisão');
  await expect(page.locator('#id_latitude')).toHaveValue('');
  await page.getByRole('button', { name: 'Confirmar ponto' }).click();
  await expect(page.locator('[data-aviso]')).toContainText('confirmado em Goianinha');
  await verificar(page);
  expect(imagens).toBeGreaterThan(0);
  await page.getByRole('button', { name: 'Remover ponto' }).click();
  await expect(page.locator('#id_latitude')).toHaveValue('');
  await page.locator('#mapa').focus();
  await page.keyboard.press('ArrowRight');
  await page.getByRole('button', { name: 'Confirmar ponto' }).click();
  await page.getByLabel('Descrição da ocorrência').fill('Lixeira na calçada');
  await page.getByLabel('Endereço da ocorrência').fill('Rua de Teste');
  await page.getByLabel('Categoria').selectOption({ label: 'Limpeza' });
  await page.getByRole('button', { name: 'Enviar denúncia' }).click();
  await expect(page.getByRole('heading', { name: 'Denúncia recebida' })).toBeVisible();
});

test('CEP, ponto fora da cobertura e falha do mapa', async ({ page, context }) => {
  await context.grantPermissions(['geolocation']);
  await context.setGeolocation({ latitude: -23.54, longitude: -46.63 });
  await page.route('https://brasilapi.com.br/api/cep/v2/59090000', route => route.fulfill({
    json: { state: 'RN', city: 'Natal', street: 'Av. Exemplo', neighborhood: 'Ponta Negra',
      location: { coordinates: { latitude: '-5.875', longitude: '-35.18' } } },
  }));
  await page.goto('/denuncias/anonima/');
  await page.getByRole('button', { name: 'Abrir mapa' }).click();
  await expect(page.locator('[data-falha]')).toBeVisible();
  await page.getByRole('button', { name: 'Usar minha localização' }).click();
  await expect(page.locator('[data-aviso]')).toContainText('fora da área');
  await page.getByLabel('CEP da ocorrência').fill('59090-000');
  await page.getByRole('button', { name: 'Buscar CEP' }).click();
  await expect(page.getByLabel('Endereço da ocorrência')).toHaveValue('Av. Exemplo');
  await expect(page.locator('#id_latitude')).toHaveValue('');
  await page.getByRole('button', { name: 'Confirmar ponto' }).click();
  await expect(page.locator('[data-aviso]')).toContainText('confirmado em Natal');
  await page.getByLabel('Bairro').selectOption({ label: 'Centro · Canguaretama' });
  await expect(page.locator('#id_longitude')).toHaveValue('');
});

test('equipe abre o mapa filtrado e navega até o registro', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  await page.goto('/admin/core/denuncia/?bairro__municipio__exact=Canguaretama');
  await page.getByRole('button', { name: 'Abrir mapa' }).click();
  await page.locator('.geo-ponto').first().click();
  await page.locator('.geo-links a').first().click();
  await expect(page.getByRole('heading', { name: /Denúncia #/ })).toBeVisible();
  await page.getByRole('button', { name: 'Abrir mapa' }).click();
  await expect(page.locator('.geo-ponto')).toBeVisible();
});

test('inteligência territorial filtra, exibe calor e exporta', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  await page.goto('/admin/core/denuncia/territorio/');
  await expect(page.locator('.distribuicao-status')).toContainText('do total', { timeout: 1000 });
  await verificar(page);
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', page.viewportSize().width);
  await page.emulateMedia({ colorScheme: 'dark' });
  await verificar(page);
  await page.locator('#id_municipio').selectOption('Canguaretama');
  await page.getByText('Aplicar filtros').click();
  await expect(page.locator('[aria-label="Indicadores municipais"] tbody tr')).toHaveCount(1);
  await page.locator('#abrir-calor').click();
  await expect(page.locator('#territorio-mapa canvas')).toBeVisible();
  await expect.poll(() => page.locator("#territorio-mapa canvas").evaluate(c =>
    c.getContext("2d").getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(true);
  await expect(page.locator('#aviso-mapa')).toContainText('incompleta');
  for (const formato of ['csv', 'pdf']) {
    const download = page.waitForEvent('download');
    await page.getByText('Baixar ' + formato.toUpperCase()).click();
    expect((await download).suggestedFilename()).toMatch(new RegExp('\\.' + formato + '$'));
  }
});

test('encaminha e transfere a denúncia mantendo o histórico', async ({ context, page, baseURL }, info) => {
  const ler = nome => fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/' + nome, 'utf8');
  await context.addCookies([{ name: 'sessionid', value: ler('equipe'), url: baseURL }]);
  // A ficha abre no contexto do relato antes de qualquer ação.
  await page.goto('/admin/core/denuncia/' + ler(info.project.name) + '/change/');
  const secoes = page.getByRole("navigation", { name: 'Seções da denúncia' });
  await expect(secoes).toBeVisible({ timeout: 1000 });
  await secoes.getByText('Histórico').click();
  await expect(page.locator('#historico-atendimento')).toBeInViewport();
  const painel = page.locator('.encaminhamento');
  for (const secretaria of ['Obras', 'Serviços urbanos']) {
    await painel.getByLabel('Secretaria de destino').selectOption({ label: secretaria + ' · Natal' });
    await painel.getByLabel('Motivo interno').fill('Justificativa de teste');
    await painel.getByRole('button', { name: 'Confirmar encaminhamento' }).click();
    await expect(painel.locator('section > strong')).toHaveText(secretaria + ' · Natal');
    if (secretaria === 'Obras') {
      await painel.getByLabel('Servidor responsável').selectOption({ label: 'mapa-teste' });
      await painel.getByRole('button', { name: 'Salvar responsável' }).click();
      await expect(painel).toContainText('Servidor responsável · mapa-teste');
    }
  }
  await expect(painel).toContainText('Servidor responsável · Sem responsável');
  await expect(painel.getByLabel('Histórico de encaminhamentos').locator('li')).toHaveCount(2);
  await expect(painel.getByLabel('Histórico de atribuições').locator('li')).toHaveCount(2);
  await expect(painel).toContainText('Mais de 24 h');
  const { violations } = await new AxeBuilder({ page }).include('.encaminhamento').analyze();
  expect(violations.map(v => v.id)).toEqual([]);
  await page.goto('/admin/core/denuncia/territorio/?municipio=Natal');
  await expect(page.locator('#prazos')).toContainText('Serviços urbanos · Natal');
  await expect(page.locator('#prazos')).toContainText('Sem base');
  await verificar(page);
});

test('protocolo permite avaliar e reabrir sem mostrar dados pessoais', async ({ page }, info) => {
  const protocolo = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/resolvida-' + info.project.name, 'utf8');
  async function consultar() {
    await page.goto('/denuncias/consultar/');
    await page.getByLabel('Protocolo').fill(protocolo);
    await page.getByRole('button', { name: 'Consultar andamento' }).click();
    await expect(page.locator('main')).not.toContainText('Privado');
  }
  await consultar();
  await verificar(page);
  await page.getByLabel('Sua avaliação').selectOption('4');
  await page.getByText('Enviar avaliação').click();
  await expect(page.locator('main')).toContainText('Avaliação registrada');
  await consultar();
  await page.getByText('O problema continua?').click();
  await verificar(page);
  await page.getByLabel('Motivo da reabertura').selectOption('persiste');
  await page.getByText('Reabrir denúncia').click();
  await expect(page.locator('main')).toContainText('Denúncia reaberta');
  await consultar();
  await expect(page.locator('main')).toContainText('Em análise');
});

test('transferência revoga a consulta da secretaria com sessão aberta', async (
  { browser, context, page, baseURL }, info
) => {
  const ler = nome => fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/' + nome, 'utf8');
  const caso = ler('transferencia-' + info.project.name);
  const caminho = '/admin/core/denuncia/' + caso + '/change/';
  const marcador = 'Transferência de teste ' + info.project.name;
  await context.addCookies([{ name: 'sessionid', value: ler('obras'), url: baseURL }]);
  await page.goto(caminho);
  await expect(page.locator('body')).toContainText(marcador);

  const gestao = await browser.newContext({ baseURL, serviceWorkers: 'block' });
  try {
    await gestao.route('**/*', route => new URL(route.request().url()).origin === baseURL
      ? route.continue() : route.abort());
    await gestao.addCookies([{ name: 'sessionid', value: ler('equipe'), url: baseURL }]);
    const central = await gestao.newPage();
    await central.goto(caminho);
    const painel = central.locator('.encaminhamento');
    await painel.getByLabel('Secretaria de destino').selectOption({ label: 'Serviços urbanos · Natal' });
    await painel.getByLabel('Motivo interno').fill('Encaminhamento de teste');
    await painel.getByRole('button', { name: 'Confirmar encaminhamento' }).click();
    await expect(painel.locator('section > strong')).toHaveText('Serviços urbanos · Natal');
    await expect(central.locator('body')).toContainText(marcador);
  } finally {
    await gestao.close();
  }

  await page.reload();
  await expect(page.locator('body')).not.toContainText(marcador);
  await page.goto('/admin/core/denuncia/');
  await expect(page).toHaveURL(baseURL + '/admin/core/denuncia/');
  await expect(page.locator('#changelist a[href="' + caminho + '"]')).toHaveCount(0);
  await page.goto(caminho);
  await expect(page.locator('body')).not.toContainText(marcador);
});

test('início apresenta cobertura e mantém os dois caminhos em telas estreitas', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Registro e consulta de denúncias' })).toBeVisible({ timeout: 1200 });
  const principal = page.getByRole('main');
  for (const cidade of ['Natal', 'Goianinha', 'Canguaretama']) {
    await expect(principal).toContainText(cidade, { timeout: 2000 });
  }
  await principal.locator('summary').click();
  await expect(principal.getByText(/Evite incluir nomes/)).toBeVisible();
  await expect(page.locator('link[href*="fonts.googleapis"]')).toHaveCount(0);
  for (const width of [320, 768, 1366]) {
    await page.setViewportSize({ width, height: 820 });
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', width);
  }
  await principal.getByRole('link', { name: /Registrar denúncia anônima/ }).click();
  await expect(page).toHaveURL(/\/denuncias\/anonima\/$/);
  await page.goBack();
  await principal.getByRole('link', { name: /Acompanhar pelo protocolo/ }).click();
  await expect(page).toHaveURL(/\/denuncias\/consultar\/$/);
});

test('senha visível sob demanda e orientação de registro em tela estreita', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 });
  for (const caminho of ['/entrar/', '/cadastro/', '/denuncias/anonima/', '/denuncias/consultar/']) {
    await page.goto(caminho);
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 320);
    if (caminho === '/entrar/' || caminho === '/cadastro/') {
      const senha = page.locator('#id_password, #id_password1');
      const mostrar = page.getByRole('button', { name: 'Mostrar senha', exact: true });
      await senha.fill('exemplo');
      await mostrar.click();
      await expect(senha).toHaveAttribute('type', 'text');
      await page.getByRole('button', { name: 'Ocultar senha', exact: true }).click();
      await expect(senha).toHaveAttribute('type', 'password');
      await expect(senha).toHaveValue('exemplo');
    }
    if (caminho === '/denuncias/anonima/') {
      await expect(page.getByRole('group', { name: /Onde aconteceu/ })).toBeVisible();
    }
  }
});

test('foto opcional pode ser retirada antes de enviar', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 820 });
  await page.goto('/denuncias/anonima/');
  const arquivo = page.getByLabel('Foto da ocorrência');
  const nome = 'imagem'.repeat(25) + '.png';
  await arquivo.setInputFiles({ name: nome, mimeType: 'image/png', buffer: Buffer.from('teste') });
  await expect(page.locator('[data-arquivo]')).toHaveText(nome);
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 320);
  await page.getByRole('button', { name: 'Remover foto' }).click();
  await expect(arquivo).toHaveValue('');
  await expect(arquivo).toBeFocused();
  await expect(page.locator('[data-arquivo]')).toHaveText('Nenhuma foto selecionada');
});

test('atalhos da equipe e recorte municipal preservam a categoria', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  await page.goto('/admin/');
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', page.viewportSize().width);
  const prazos = page.getByRole('navigation', { name: 'Prazos da equipe' });
  await prazos.getByRole('link', { name: /Prazo vencido/ }).click();
  await expect(page).toHaveURL(/sla=vencido/);
  await page.goBack();
  await page.getByRole('link', { name: 'Abrir fila de denúncias' }).click();
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', page.viewportSize().width);
  await page.getByRole('link', { name: 'Inteligência territorial' }).click();
  await page.locator('#id_categoria').selectOption({ label: 'Limpeza' });
  await page.locator('#id_inicio').fill('2020-01-01');
  await page.getByText('Aplicar filtros').click();
  await page.getByRole('link', { name: 'Filtrar por Natal' }).click();
  await expect(page.locator('#id_municipio')).toHaveValue('Natal');
  await expect(page.locator('#id_categoria option:checked')).toHaveText('Limpeza');
  await expect(page.locator('#id_inicio')).toHaveValue('2020-01-01');
  await page.getByRole('link', { name: 'Todos os municípios' }).click();
  await expect(page.locator('#id_municipio')).toHaveValue('');
  await expect(page.locator('#id_categoria option:checked')).toHaveText('Limpeza');
});

test('cadastros da equipe respeitam a largura e o espaço entre título e formulário', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  if (page.viewportSize().width < 700) await page.setViewportSize({ width: 320, height: 800 });
  for (const path of ['/categorias/', '/bairros/', '/usuarios/', '/categorias/cadastro/']) {
    expect((await page.goto(path)).status()).toBe(200);
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', page.viewportSize().width);
    if (path === '/categorias/cadastro/') {
      const texto = await page.locator('.edicao-rn .cabecalho__texto p').boundingBox();
      const form = await page.locator('.edicao-rn form').boundingBox();
      expect(form.y - texto.y - texto.height).toBeLessThan(48);
    }
    await verificar(page);
  }
});

test('fila permite alcançar a última coluna sem deslocar a página', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  await page.goto('/admin/core/denuncia/');
  const caixa = page.locator('#changelist .results');
  await expect(caixa).toHaveAttribute('tabindex', '0', { timeout: 1500 });
  await expect(page.locator('.field-destino_prazo').first()).toHaveCSS('overflow-wrap', 'normal');
  await page.getByRole('button', { name: 'Últimas colunas' }).click();
  await expect.poll(() => caixa.evaluate(e => e.scrollWidth - e.clientWidth - e.scrollLeft)).toBeLessThan(2);
  await page.getByRole('button', { name: 'Primeiras colunas' }).click();
  await expect.poll(() => caixa.evaluate(e => e.scrollLeft)).toBe(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(page.viewportSize().width);
});

test('transparência mantém margens equilibradas', async ({ page }) => {
  await page.goto('/transparencia/');
  const bloco = await page.locator('main .estreito').boundingBox();
  expect(Math.abs(2 * bloco.x + bloco.width - page.viewportSize().width)).toBeLessThanOrEqual(1);
});

test('entrada preserva o atalho para conteúdo antes dos campos', async ({ page }) => {
  await page.goto('/entrar/');
  await expect(page.locator('#id_username')).not.toHaveAttribute('autofocus', '', { timeout: 800 });
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Ir para o conteúdo' })).toBeFocused({ timeout: 1000 });
  await page.keyboard.press('Enter');
  await expect(page.getByRole('main')).toBeFocused();
});

test('retorno inválido oferece nova consulta sem carregar o protocolo', async ({ page }) => {
  await page.goto('/denuncias/consultar/');
  const resposta = page.waitForResponse(r => r.url().endsWith('/denuncias/retorno/'));
  await page.locator('main input[name="csrfmiddlewaretoken"]').first().evaluate(token => {
    const form = document.createElement('form');
    form.method = 'post';
    form.action = '/denuncias/retorno/';
    form.append(token.cloneNode());
    document.body.append(form);
    form.submit();
  });
  expect((await resposta).status()).toBe(400);
  const voltar = page.getByRole('link', { name: 'Consultar pelo protocolo' });
  await expect(voltar).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(page.viewportSize().width);
  await verificar(page);
  await voltar.click();
  await expect(page).toHaveURL(/\/denuncias\/consultar\/$/);
});

test('cidadão e equipe acompanham o mesmo atendimento com foto e resposta pública', async (
  { page, browser, baseURL }, info
) => {
  const descricao = 'Coleta pendente ' + info.project.name;
  const endereco = 'Rua reservada';
  await page.goto('/denuncias/anonima/');
  await page.getByLabel('Descrição da ocorrência').fill(descricao);
  await page.getByLabel('Endereço da ocorrência').fill(endereco);
  await page.getByLabel('Bairro').selectOption({ label: 'Tirol · Natal' });
  await page.getByLabel('Categoria').selectOption({ label: 'Limpeza' });
  const foto = await page.locator('h1').screenshot();
  await page.getByLabel('Foto da ocorrência').setInputFiles({
    name: 'privada.png', mimeType: 'image/png', buffer: foto,
  });
  await page.getByRole('button', { name: 'Enviar denúncia' }).click();
  const protocolo = await page.locator('main code').innerText();
  const agente = await browser.newContext({ baseURL, viewport: page.viewportSize() });
  try {
    await agente.route('**/*', route => new URL(route.request().url()).origin === baseURL
      ? route.continue() : route.abort());
    const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/atendente', 'utf8');
    await agente.addCookies([{ name: 'sessionid', value, url: baseURL }]);
    const painel = await agente.newPage();
    await painel.goto('/admin/core/denuncia/?q=' + encodeURIComponent(descricao));
    const linha = painel.locator('#result_list tbody tr').filter({ hasText: descricao });
    await linha.locator('th a').first().click();
    await expect(painel.locator('main')).toContainText(endereco);
    await expect(painel.locator('a[href*="/foto/"]')).toHaveCount(0);
    const formulario = painel.locator('.transicao');
    await formulario.getByLabel('Novo status').selectOption('Resolvida');
    await formulario.getByLabel('Justificativa interna').fill('Nota restrita da equipe');
    await formulario.getByLabel('Resposta ao cidadão').fill('Coleta concluída.');
    await formulario.getByRole('button', { name: 'Registrar mudança' }).click();
    await expect(painel.locator('.linha-tempo').filter({ hasText: 'Histórico de atendimento' })).toContainText('Nota restrita da equipe');
  } finally {
    await agente.close();
  }
  await page.getByRole('link', { name: 'Acompanhar pelo protocolo' }).click();
  await page.getByLabel('Protocolo').fill(protocolo);
  await page.getByRole('button', { name: 'Consultar andamento' }).click();
  await expect(page.locator('.resultado')).toContainText('Resolvida');
  await expect(page.locator('.resposta-equipe')).toContainText('Coleta concluída.');
  expect(page.url()).not.toContain(protocolo);
  for (const privado of [descricao, endereco, 'Nota restrita da equipe', 'foto-da-ocorrencia.png']) {
    await expect(page.locator('main')).not.toContainText(privado);
  }
  await expect(page.locator('main a[href*="/foto/"]')).toHaveCount(0);
});

for (const tema of ['claro', 'escuro']) {
  test('consulta por teclado com foco contrastante e erro associado em tema ' + tema, async ({ page }) => {
    await page.goto('/denuncias/consultar/');
    await page.getByRole('button', { name: 'Tema ' + tema }).click();
    const protocolo = page.getByRole('textbox', { name: 'Protocolo' });
    await protocolo.focus();
    await page.keyboard.press('Tab');
    await expect(page.getByRole('button', { name: 'Consultar andamento' })).toBeFocused();
    await page.keyboard.press('Shift+Tab');
    await expect(protocolo).toBeFocused();
    const contraste = await protocolo.evaluate(campo => {
      const luminancia = cor => {
        const [r, g, b] = cor.match(/\d+/g).slice(0, 3).map(n => {
          const v = Number(n) / 255;
          return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
      };
      const estilo = getComputedStyle(campo);
      if (estilo.outlineStyle === 'none' || parseFloat(estilo.outlineWidth) < 2) return 0;
      let fundo = campo.parentElement;
      while (fundo.parentElement && getComputedStyle(fundo).backgroundColor === 'rgba(0, 0, 0, 0)') {
        fundo = fundo.parentElement;
      }
      const a = luminancia(estilo.outlineColor);
      const b = luminancia(getComputedStyle(fundo).backgroundColor);
      return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    });
    expect(contraste).toBeGreaterThanOrEqual(3);
    await page.keyboard.type('codigo-invalido');
    await page.keyboard.press('Enter');
    await expect(protocolo).toHaveAttribute('aria-invalid', 'true');
    await expect(protocolo).toHaveAccessibleDescription(/Informe um protocolo válido/);
    await verificar(page);
  });
}

test('identidade da equipe também cobre os módulos de cadastro', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  for (const path of ['/admin/core/categoria/', '/admin/core/bairro/']) {
    expect((await page.goto(path)).status()).toBe(200);
    await expect(page.locator('#header')).toHaveCSS('background-color', 'rgb(7, 63, 64)', { timeout: 1000 });
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', page.viewportSize().width);
  }
});

test('menu da equipe respeita permissões e acompanha a página', async ({ context, page, baseURL }) => {
  const value = fs.readFileSync(process.env.CIDADAON_TEST_MAIL + '/equipe', 'utf8');
  await context.addCookies([{ name: 'sessionid', value, url: baseURL }]);
  for (const path of ['/admin/', '/admin/core/categoria/', '/admin/core/denuncia/territorio/', '/bairros/']) {
    await page.goto(path);
    const menu = page.getByRole('navigation', { name: 'Menu da equipe' });
    await expect(menu).toBeVisible({ timeout: 1500 });
    if (page.viewportSize().width < 1100) await menu.locator('summary').click();
    await expect(menu.locator('[aria-current="page"]')).toHaveAttribute('href', path);
    if (path === '/bairros/' && page.viewportSize().width >= 1100) {
      const lateral = await menu.boundingBox();
      const conteudo = await page.locator('#conteudo').boundingBox();
      expect(conteudo.x).toBeGreaterThanOrEqual(lateral.x + lateral.width);
      expect(conteudo.y).toBe(lateral.y);
    }
    await expect(menu.locator('[href="/admin/auth/user/"]')).toHaveCount(0);
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', page.viewportSize().width);
  }
});
