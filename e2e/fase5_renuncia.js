// Roteiro do navegador para o E2E da Fase 5 (renúncia da líder pelo app), chamado
// por e2e/fase5_renuncia.py com as 3 agências no ar e a 2 como líder.
const { chromium } = require('playwright');
const fs = require('fs');
const { sel, texto, tocar, esperarTexto, existe, entrar } = require('./app_util');

const APP = 'http://localhost:5600/';
const resultados = [];
const checar = (descricao, ok, detalhe = '') => {
  resultados.push({ descricao, ok: !!ok, detalhe: String(detalhe).slice(0, 400) });
  console.log(`[${ok ? 'OK ' : 'FALHOU'}] ${descricao}${detalhe ? ' — ' + detalhe : ''}`);
};
const nota = (t) => { resultados.push({ descricao: t, nota: true, ok: true }); console.log('[nota] ' + t); };

(async () => {
  const [saida, pastaPrints, epocaInicial] = process.argv.slice(2);
  const e0 = Number(epocaInicial);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await browser.newContext({ viewport: { width: 412, height: 1000 }, timezoneId: 'America/Sao_Paulo' });
  const page = await ctx.newPage();
  const erros = [];
  page.on('pageerror', (e) => erros.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') erros.push(m.text()); });
  try {
    await page.goto(APP);
    // ---- cliente comum não vê o botão (D26)
    await entrar(page, 'ana', 'senha-ana');
    await tocar(page, 'aba-lideranca');
    await esperarTexto(page, 'lider-atual', /Agência 2/, 15000);
    checar('a ana (cliente) não vê o botão de renúncia', (await page.locator(sel('lider-renunciar')).count()) === 0);
    await tocar(page, 'sair');

    // ---- operador pede a renúncia pelo app
    await entrar(page, 'operador', 'senha-operador');
    await tocar(page, 'aba-lideranca');
    checar('operador: o painel mostra a Agência 2 e o botão "Pedir renúncia da Agência 2"',
      (await esperarTexto(page, 'lider-atual', /Agência 2/, 15000)) && (await esperarTexto(page, 'lider-renunciar', /Agência 2/)),
      await texto(page, 'lider-renunciar'));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/funcionalidade-adicional-1-antes.png` });
    const horaAntes = new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Sao_Paulo' });
    await tocar(page, 'lider-renunciar');
    await existe(page, 'renunciar-confirmar');
    checar('o diálogo diz o prazo real da renúncia (15 s) e que o banco não para',
      /recusa ser eleita por 15 s[\s\S]*não param/.test(await page.evaluate(() => {
        const t = []; document.querySelectorAll('flt-semantics').forEach((e) => t.push(e.getAttribute('aria-label') || '', e.textContent || ''));
        return t.join(' ');
      })));
    const t0 = Date.now();
    await tocar(page, 'renunciar-confirmar');
    checar('a agência 2 aceita: mensagem de renúncia na tela', await esperarTexto(page, 'lider-renuncia-msg', /renunciou à liderança/, 10000),
      await texto(page, 'lider-renuncia-msg'));
    const assumiu = await esperarTexto(page, 'lider-atual', /Agência 1/, 15000);
    const tAssumiu = ((Date.now() - t0) / 1000).toFixed(1).replace('.', ',');
    checar(`o painel troca sozinho para a Agência 1 (em ${tAssumiu} s)`, assumiu, await texto(page, 'lider-atual'));
    checar(`época de liderança sobe para ${e0 + 1}`, await esperarTexto(page, 'lider-epoca', new RegExp(`Época de liderança ${e0 + 1}\\b`)),
      await texto(page, 'lider-epoca'));
    checar('a visão da Agência 2 diz que ela renunciou e por quanto tempo recusa',
      await esperarTexto(page, 'lider-visao-2', /renunciou: recusa a liderança por mais \d+ s/), await texto(page, 'lider-visao-2'));
    checar('o status explica: a Agência 2 renunciou e volta a ser candidata',
      await esperarTexto(page, 'lider-status', /Agência 2 em renúncia por mais \d+ s/), await texto(page, 'lider-status'));
    checar('a troca aparece: "da Agência 2 para a Agência 1"', await esperarTexto(page, 'lider-troca', /da Agência 2 para a Agência 1/), await texto(page, 'lider-troca'));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/funcionalidade-adicional-2-durante.png` });
    const horaDurante = new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Sao_Paulo' });

    // ---- fim do prazo: a 2 retoma sozinha
    const retomou = await esperarTexto(page, 'lider-atual', /Agência 2/, 30000);
    const tRetomou = ((Date.now() - t0) / 1000).toFixed(1).replace('.', ',');
    checar(`no fim do prazo a Agência 2 retoma sozinha (${tRetomou} s depois do pedido)`, retomou, await texto(page, 'lider-atual'));
    checar(`época ${e0 + 2}, igual nas 3 agências`,
      (await esperarTexto(page, 'lider-epoca', new RegExp(`Época de liderança ${e0 + 2}\\b`)))
      && (await esperarTexto(page, 'lider-visao-0', new RegExp(`a 2 \\(época ${e0 + 2}\\)`)))
      && (await esperarTexto(page, 'lider-visao-1', new RegExp(`a 2 \\(época ${e0 + 2}\\)`)))
      && (await esperarTexto(page, 'lider-visao-2', new RegExp(`a 2 \\(época ${e0 + 2}\\)`))),
      `${await texto(page, 'lider-visao-0')} | ${await texto(page, 'lider-visao-1')} | ${await texto(page, 'lider-visao-2')}`);
    checar('o aviso de sucesso sai da tela quando a Agência 2 retoma (não fica dizendo "em 15 s")',
      (await page.locator(sel('lider-renuncia-msg')).count()) === 0);
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/funcionalidade-adicional-3-depois.png` });
    const horaDepois = new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Sao_Paulo' });
    // Os 3 prints reais lado a lado, com legenda (sem mexer no conteúdo deles).
    const b64 = (f) => fs.readFileSync(`${pastaPrints}/${f}`).toString('base64');
    const m = await ctx.newPage();
    await m.setViewportSize({ width: 1290, height: 1060 });
    const fig = (f, t) => `<figure style="margin:0"><figcaption style="padding:6px 0">${t}</figcaption>`
      + `<img style="width:412px" src="data:image/png;base64,${b64(f)}"></figure>`;
    await m.setContent(`<body style="margin:0;font:13px sans-serif;background:#eee;display:flex;gap:12px;padding:12px">${
      fig('funcionalidade-adicional-1-antes.png', `<b>Antes</b> (${horaAntes}): Agência 2 líder, operador logado`)}${
      fig('funcionalidade-adicional-2-durante.png', `<b>Durante</b> (${horaDurante}): a 2 renunciou, a 1 assumiu em ${tAssumiu} s`)}${
      fig('funcionalidade-adicional-3-depois.png', `<b>Depois</b> (${horaDepois}): fim do prazo, a 2 retomou (${tRetomou} s)`)}</body>`);
    await m.screenshot({ path: `${pastaPrints}/funcionalidade-adicional.png`, fullPage: true });
    await m.close();
    nota(`App: a Agência 1 apareceu ${tAssumiu} s depois de confirmar a renúncia; a 2 voltou ${tRetomou} s depois. `
      + 'funcionalidade-adicional.png junta os 3 prints reais (-1-antes, -2-durante, -3-depois).');

    // ---- pedir de novo logo em seguida: cooldown (429)
    await tocar(page, 'lider-renunciar');
    await existe(page, 'renunciar-confirmar');
    await tocar(page, 'renunciar-confirmar');
    checar('pedir de novo logo depois: o app mostra a recusa do cooldown (429)',
      await esperarTexto(page, 'lider-renuncia-msg', /renunciou há pouco\. Tente de novo em \d+ s/, 10000), await texto(page, 'lider-renuncia-msg'));
    checar('o 429 não mexe na liderança', /Agência 2/.test(await texto(page, 'lider-atual')));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/funcionalidade-adicional-cooldown.png` });

    const inesperados = erros.filter((e) => !/^Failed to load resource: the server responded with a status of 429 /.test(e));
    checar('nenhum erro de JavaScript/Flutter inesperado', inesperados.length === 0, inesperados.join(' | '));
  } catch (e) {
    await page.screenshot({ path: `${pastaPrints}/falha-fase5.png` }).catch(() => {});
    checar('roteiro executou até o fim', false, e.stack);
  } finally {
    await browser.close();
    fs.writeFileSync(saida, JSON.stringify(resultados, null, 2));
  }
})();
