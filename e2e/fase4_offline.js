// Roteiro do navegador para o E2E da Fase 4 (modo offline-first), chamado por
// e2e/fase4_offline_run.py. O "modo avião" é context.setOffline(true): o
// navegador fica sem rede e o connectivity_plus avisa o app (validado na Fase 4).
const { chromium } = require('playwright');
const fs = require('fs');

const APP = 'http://localhost:5600/';
const CONTROLE = 'http://localhost:5999';
const resultados = [];
const checar = (descricao, ok, detalhe = '') => {
  resultados.push({ descricao, ok: !!ok, detalhe: String(detalhe).slice(0, 400) });
  console.log(`[${ok ? 'OK ' : 'FALHOU'}] ${descricao}${detalhe ? ' — ' + detalhe : ''}`);
};
const nota = (texto) => { resultados.push({ descricao: texto, nota: true, ok: true }); console.log('[nota] ' + texto); };
const sel = (id) => `[flt-semantics-identifier="${id}"]`;

async function texto(page, id) {
  return page.locator(sel(id)).first().evaluate((el) => {
    const partes = [el.getAttribute('aria-label') || '', el.textContent || ''];
    el.querySelectorAll('[aria-label]').forEach((f) => partes.push(f.getAttribute('aria-label')));
    return partes.join(' ').replace(/\s+/g, ' ').trim();
  }).catch(() => '');
}
async function campo(page, id, valor) {
  const input = page.locator(`${sel(id)} input`);
  for (let t = 0; t < 3; t++) {
    await input.click();
    await input.press('Control+A');
    await input.fill(valor);
    if ((await input.inputValue()) === valor) { await page.waitForTimeout(300); return; }
    await page.waitForTimeout(200);
  }
  throw new Error(`não consegui preencher ${id}`);
}
async function tocar(page, id) {
  const alvo = page.locator(sel(id)).first();
  try { await alvo.click({ timeout: 5000 }); } catch {
    const c = await alvo.boundingBox();
    if (!c) throw new Error(`elemento ${id} não encontrado`);
    await page.mouse.click(c.x + c.width / 2, c.y + c.height / 2);
  }
}
async function esperarTexto(page, id, padrao, timeout = 10000) {
  const inicio = Date.now();
  while (Date.now() - inicio < timeout) {
    if (padrao.test(await texto(page, id))) return true;
    await page.waitForTimeout(150);
  }
  return false;
}
async function existe(page, id, timeout = 8000) {
  return page.waitForSelector(sel(id), { state: 'attached', timeout }).then(() => true).catch(() => false);
}
async function sumiu(page, id, timeout = 15000) {
  const inicio = Date.now();
  while (Date.now() - inicio < timeout) {
    if ((await page.locator(sel(id)).count()) === 0) return true;
    await page.waitForTimeout(200);
  }
  return false;
}
const ctrl = (caminho) => fetch(`${CONTROLE}${caminho}`);

(async () => {
  const [saida, pastaPrints] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await browser.newContext({ viewport: { width: 412, height: 880 }, timezoneId: 'America/Sao_Paulo' });
  const page = await ctx.newPage();
  const erros = [];
  page.on('pageerror', (e) => erros.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') erros.push(m.text()); });
  // Depois do toque, espera a tela terminar a operação (o campo é limpo quando
  // dá certo); senão o próximo valor digitado poderia ser apagado.
  const deposito = async (valor, botao = 'conta-depositar') => {
    await campo(page, 'conta-valor', valor);
    await tocar(page, botao);
    const inicio = Date.now();
    while (Date.now() - inicio < 15000) {
      const v = await page.locator(`${sel('conta-valor')} input`).inputValue().catch(() => '');
      if (v === '' || /insuficiente|provisório|inválido/.test(await texto(page, 'conta-msg'))) break;
      await page.waitForTimeout(150);
    }
    await page.waitForTimeout(300);
  };
  try {
    await page.goto(APP);
    await existe(page, 'login-usuario', 30000);
    await campo(page, 'login-usuario', 'ana');
    await campo(page, 'login-senha', 'senha-ana');
    await tocar(page, 'login-entrar');
    await existe(page, 'contas-nova', 15000);
    await tocar(page, 'contas-nova');
    await existe(page, 'nova-id');
    await campo(page, 'nova-id', '0');
    await campo(page, 'nova-saldo', '100');
    await tocar(page, 'nova-criar');
    await esperarTexto(page, 'contas-msg', /Conta 0 criada/);
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    checar('conta 0 aberta com conexão (fica no cache local): R$ 100,00', await esperarTexto(page, 'conta-saldo', /100,00/));

    // ---------------- 10.2 passos 2-3: "modo avião" + depósito pendente
    await ctx.setOffline(true);
    await deposito('25');
    const pend = await esperarTexto(page, 'pendencia-0', /pendente de sincronização/);
    checar('modo avião: o depósito de 25 não dá erro e aparece como pendente', pend, await texto(page, 'pendencia-0'));
    checar('UI otimista: saldo provisório R$ 125,00 na hora, com o aviso de pendente',
      await esperarTexto(page, 'conta-provisorio', /125,00/), await texto(page, 'conta-provisorio'));
    checar('o saldo conhecido continua R$ 100,00 até sincronizar', /100,00/.test(await texto(page, 'conta-saldo')));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/app-offline.png` });
    await page.goBack();
    checar('lista mostra o aviso "Sem conexão" e o saldo provisório', (await esperarTexto(page, 'banner-offline', /Sem conexão/))
      && (await esperarTexto(page, 'conta-0', /125,00.*provisório|provisório.*125,00/)), await texto(page, 'conta-0'));
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    let r = await (async () => { await campo(page, 'transf-destino', '3'); await campo(page, 'transf-valor', '1');
      await tocar(page, 'transf-enviar'); await existe(page, 'transf-confirmar'); await tocar(page, 'transf-confirmar');
      return esperarTexto(page, 'transf-msg', /precisa da agência no ar|requer conexão/); })();
    checar('transferência sem conexão não vai para a fila: mostra que precisa da agência no ar', r, await texto(page, 'transf-msg'));

    // ---------------- 10.2 passo 4: reconectar -> sincroniza sozinho
    const t0 = Date.now();
    await ctx.setOffline(false);
    const sincronizou = await sumiu(page, 'pendencia-0', 20000);
    checar('rede de volta: sincroniza sozinho, sem tocar em nada (pendência some)', sincronizou,
      `${((Date.now() - t0) / 1000).toFixed(1)}s`);
    checar('saldo real agora R$ 125,00', await esperarTexto(page, 'conta-saldo', /125,00/), await texto(page, 'conta-saldo'));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/app-sincronizacao.png` });
    nota(`Sincronização automática: ${((Date.now() - t0) / 1000).toFixed(1)}s entre reconectar e a pendência sumir.`);

    // ---------------- duas pendências encadeadas
    await ctx.setOffline(true);
    await deposito('10');
    await esperarTexto(page, 'pendencia-0', /pendente/);
    await deposito('5', 'conta-sacar');
    await esperarTexto(page, 'pendencia-1', /pendente/);
    checar('duas pendências na fila, saldo provisório 125 + 10 - 5 = 130,00',
      await esperarTexto(page, 'conta-provisorio', /130,00/), await texto(page, 'conta-provisorio'));
    await deposito('500', 'conta-sacar');
    checar('saque offline acima do saldo provisório é bloqueado', await esperarTexto(page, 'conta-msg', /provisório/),
      await texto(page, 'conta-msg'));
    await ctx.setOffline(false);
    checar('as duas sincronizam em ordem, sem conflito (o vetor de uma vai para a outra): saldo 130,00',
      (await sumiu(page, 'pendencia-0', 20000)) && (await esperarTexto(page, 'conta-saldo', /130,00/)), await texto(page, 'conta-saldo'));

    // ---------------- 10.2 passo 5: conflito -> Reaplicar
    await ctx.setOffline(true);
    await deposito('10');
    await esperarTexto(page, 'pendencia-0', /pendente/);
    await ctrl('/por-fora/0/50'); // outro caminho mexe na conta (como o frontend web)
    await ctx.setOffline(false);
    const conflito = await esperarTexto(page, 'pendencia-0', /conflito/, 20000);
    checar('conflito (409) visível: a pendência fica "em conflito: não aplicada"', conflito, await texto(page, 'pendencia-0'));
    checar('mostra o estado real da conta: "Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00"',
      await esperarTexto(page, 'conflito-0', /Saldo real agora: R\$ 180,00.*depósito de R\$ 10,00/), await texto(page, 'conflito-0'));
    checar('o saldo da tela passou a ser o real (180,00)', /180,00/.test(await texto(page, 'conta-saldo')));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/app-conflito.png` });
    await tocar(page, 'reaplicar-0');
    checar('Reaplicar: aplica sobre o saldo real -> 190,00', (await sumiu(page, 'pendencia-0', 15000))
      && (await esperarTexto(page, 'conta-saldo', /190,00/)), await texto(page, 'conta-saldo'));

    // ---------------- conflito -> Descartar
    await ctx.setOffline(true);
    await deposito('7');
    await esperarTexto(page, 'pendencia-0', /pendente/);
    await ctrl('/por-fora/0/0.01');
    await ctx.setOffline(false);
    await esperarTexto(page, 'pendencia-0', /conflito/, 20000);
    await tocar(page, 'descartar-0');
    checar('Descartar: remove sem aplicar (saldo 190,01, o 7 não entrou)', (await sumiu(page, 'pendencia-0'))
      && (await esperarTexto(page, 'conta-saldo', /190,01/)), await texto(page, 'conta-saldo'));

    // ------------- agência responsável parada com a rede ligada (retry periódico)
    await ctrl('/suspender/0');
    await deposito('1');
    checar('agência 0 parada (rede ligada): o depósito vai para a fila em vez de falhar',
      await esperarTexto(page, 'pendencia-0', /pendente|sincronizando/, 15000), await texto(page, 'pendencia-0'));
    await ctrl('/retomar/0');
    checar('agência de volta: o retry periódico sincroniza sozinho (191,01)', (await sumiu(page, 'pendencia-0', 25000))
      && (await esperarTexto(page, 'conta-saldo', /191,01/)), await texto(page, 'conta-saldo'));

    // ------------------------- recarregar o app com uma pendência guardada
    await ctrl('/suspender/0');
    await deposito('2');
    await esperarTexto(page, 'pendencia-0', /pendente/, 15000);
    await page.reload();
    await existe(page, 'contas-nova', 30000);
    checar('app reaberto (reload): continua logado e a pendência continua guardada (Hive/IndexedDB)',
      await esperarTexto(page, 'banner-pendentes', /1 operação/, 10000), await texto(page, 'banner-pendentes'));
    await ctrl('/retomar/0');
    checar('e sincroniza sozinha depois de reabrir (193,01)', await sumiu(page, 'banner-pendentes', 30000));
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    checar('saldo 193,01 depois do reload + sync', await esperarTexto(page, 'conta-saldo', /193,01/), await texto(page, 'conta-saldo'));

    // ----------------------- token expira com pendência: fila não se perde
    await ctx.setOffline(true);
    await deposito('3');
    await esperarTexto(page, 'pendencia-0', /pendente/);
    nota('Esperando o token de 1 minuto expirar com uma pendência na fila...');
    await page.waitForTimeout(65000);
    await ctx.setOffline(false);
    checar('token expirado na sincronização: volta ao login com "Sessão expirada"', (await existe(page, 'login-usuario', 20000))
      && (await esperarTexto(page, 'login-erro', /expirada/)), await texto(page, 'login-erro'));
    await campo(page, 'login-senha', 'senha-ana');
    await tocar(page, 'login-entrar');
    await existe(page, 'contas-nova', 15000);
    checar('depois do login a pendência guardada sincroniza sozinha', await sumiu(page, 'banner-pendentes', 30000));
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    checar('saldo 196,01 (o depósito de 3 feito antes do token expirar entrou uma vez)',
      await esperarTexto(page, 'conta-saldo', /196,01/), await texto(page, 'conta-saldo'));

    const inesperados = erros.filter((e) => !/Failed to load resource|ERR_|net::|XMLHttpRequest/.test(e));
    checar('nenhum erro de JavaScript/Flutter inesperado', inesperados.length === 0, inesperados.join(' | '));
  } catch (e) {
    await page.screenshot({ path: `${pastaPrints}/falha-fase4.png` }).catch(() => {});
    checar('roteiro executou até o fim', false, e.stack);
  } finally {
    await browser.close();
    fs.writeFileSync(saida, JSON.stringify(resultados, null, 2));
  }
})();
