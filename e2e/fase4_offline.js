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
  }, null, { timeout: 2000 }).catch(() => ''); // ausente: '' em 2 s (o padrão esperaria 30 s)
}
/** Todo o texto da árvore de semântica (o que um leitor de tela leria). */
async function textoTela(page) {
  return page.evaluate(() => {
    const partes = [];
    document.querySelectorAll('flt-semantics').forEach((el) => {
      partes.push(el.getAttribute('aria-label') || '');
      el.childNodes.forEach((n) => { if (n.nodeType === 3) partes.push(n.textContent); });
    });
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
  // modo "principal": todos os cenários, com o token normal. Modo "token": só o
  // token que expira com uma pendência na fila (cluster com token de 1 minuto).
  const [saida, pastaPrints, modo = 'principal'] = process.argv.slice(2);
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
    const antes = await texto(page, 'conta-msg');
    await tocar(page, botao);
    // Terminou quando o campo foi limpo (deu certo: a tela limpa o campo) ou
    // apareceu uma recusa nova. Num sucesso, esperar só a mensagem não basta: o
    // campo pode ser limpo um quadro depois e apagar o próximo valor digitado.
    const inicio = Date.now();
    while (Date.now() - inicio < 15000) {
      const v = await page.locator(`${sel('conta-valor')} input`).inputValue().catch(() => '');
      const msg = await texto(page, 'conta-msg');
      const recusa = msg !== '' && msg !== antes && !/guardado como pendente| ok\./.test(msg);
      if (v === '' || recusa) break;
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

    if (modo === 'principal') {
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
    checar('lista mostra o aviso "Sem conexão", o saldo confirmado (100,00) e o provisório (125,00) embaixo',
      (await esperarTexto(page, 'banner-offline', /Sem conexão/))
      && (await esperarTexto(page, 'conta-0', /R\$ 100,00.*provisório R\$ 125,00/)), await texto(page, 'conta-0'));
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    let r = await (async () => { await campo(page, 'transf-destino', '3'); await campo(page, 'transf-valor', '1');
      await tocar(page, 'transf-enviar'); await existe(page, 'transf-confirmar'); await tocar(page, 'transf-confirmar');
      return esperarTexto(page, 'transf-msg', /precisa da agência no ar|requer conexão/); })();
    checar('transferência sem conexão não vai para a fila: mostra que precisa da agência no ar', r, await texto(page, 'transf-msg'));

    // ---------------- 10.2 passo 4: reconectar -> sincroniza sozinho
    await page.mouse.move(5, 5);
    const horaAntes = new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Sao_Paulo' });
    await page.screenshot({ path: `${pastaPrints}/app-sincronizacao-1-antes.png` });
    const t0 = Date.now();
    await ctx.setOffline(false);
    const sincronizou = await sumiu(page, 'pendencia-0', 20000);
    const segundos = ((Date.now() - t0) / 1000).toFixed(1).replace('.', ',');
    checar('rede de volta: sincroniza sozinho, sem tocar em nada (pendência some)', sincronizou, `${segundos}s`);
    checar('saldo confirmado agora R$ 125,00', await esperarTexto(page, 'conta-saldo', /125,00/), await texto(page, 'conta-saldo'));
    checar('a tela confirma o envio: "Depósito de R$ 25,00 sincronizado às HH:MM:SS · saldo confirmado R$ 125,00"',
      await esperarTexto(page, 'conta-sincronizada', /Depósito de R\$ 25,00 sincronizado às \d\d:\d\d:\d\d · saldo confirmado R\$ 125,00/),
      await texto(page, 'conta-sincronizada'));
    await page.mouse.move(5, 5);
    const horaDepois = new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Sao_Paulo' });
    await page.screenshot({ path: `${pastaPrints}/app-sincronizacao-2-depois.png` });
    checar('a mensagem velha "sem conexão" da transferência some quando a conexão volta',
      !/Sem conexão/.test(await texto(page, 'transf-msg')), await texto(page, 'transf-msg'));
    // O roteiro aceita "um print (ou dois, antes/depois)" no mesmo arquivo: junta os
    // dois prints reais lado a lado, com legenda (sem mexer no conteúdo deles).
    const b64 = (f) => fs.readFileSync(`${pastaPrints}/${f}`).toString('base64');
    const montagem = await ctx.newPage();
    await montagem.setViewportSize({ width: 860, height: 960 });
    await montagem.setContent(`<body style="margin:0;font:13px sans-serif;background:#eee;display:flex;gap:12px;padding:12px">
      <figure style="margin:0"><figcaption style="padding:6px 0"><b>Antes</b> (${horaAntes}): sem rede, depósito pendente</figcaption>
        <img style="width:412px" src="data:image/png;base64,${b64('app-sincronizacao-1-antes.png')}"></figure>
      <figure style="margin:0"><figcaption style="padding:6px 0"><b>Depois</b> (${horaDepois}): rede de volta, sincronizou sozinho em ${segundos} s</figcaption>
        <img style="width:412px" src="data:image/png;base64,${b64('app-sincronizacao-2-depois.png')}"></figure></body>`);
    await montagem.screenshot({ path: `${pastaPrints}/app-sincronizacao.png`, fullPage: true });
    await montagem.close();
    nota(`Sincronização automática: ${segundos} s entre reconectar e a pendência sumir (a medição vale para o Flutter web no Chromium). `
      + 'app-sincronizacao.png junta os prints reais app-sincronizacao-1-antes.png e -2-depois.png lado a lado.');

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
    checar('o cartão do conflito mostra o vetor conhecido e o atual da conta',
      /Vetor que o app conhecia: \[.*\] · vetor atual da conta: \[/.test(await texto(page, 'conflito-0')), await texto(page, 'conflito-0'));
    checar('nenhuma mensagem velha contradiz o conflito (o aviso "guardado como pendente" sumiu)',
      !/guardado como pendente/.test(await texto(page, 'conta-msg')), await texto(page, 'conta-msg'));
    await page.mouse.move(5, 5);
    await page.screenshot({ path: `${pastaPrints}/app-conflito.png` });
    await tocar(page, 'reaplicar-0');
    checar('Reaplicar pede confirmação mostrando o resultado (saldo real 180,00 -> depois 190,00)',
      (await existe(page, 'reaplicar-confirmar')) && /180,00[\s\S]*190,00/.test(await texto(page, 'reaplicar-dialogo')), await texto(page, 'reaplicar-dialogo'));
    await tocar(page, 'reaplicar-confirmar');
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
    checar('a tela diz o motivo certo: a agência não respondeu (não "sem conexão")',
      (await esperarTexto(page, 'conta-msg', /agência 0 não respondeu/))
      && (await esperarTexto(page, 'conta-sem-conexao', /agência 0 não respondeu/)), await texto(page, 'conta-sem-conexao'));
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
      await esperarTexto(page, 'banner-pendentes', /1 operação pendente/, 10000), await texto(page, 'banner-pendentes'));
    await tocar(page, 'sincronizar-agora');
    checar('"Sincronizar agora" com a agência parada diz o que aconteceu',
      await esperarTexto(page, 'contas-msg', /continua na fila: a agência não respondeu/, 40000), await texto(page, 'contas-msg'));
    await ctrl('/retomar/0');
    checar('e sincroniza sozinha depois de reabrir (193,01)', await sumiu(page, 'banner-pendentes', 30000));
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    checar('saldo 193,01 depois do reload + sync', await esperarTexto(page, 'conta-saldo', /193,01/), await texto(page, 'conta-saldo'));

    }

    if (modo === 'token') {
    // ----------------------- token expira com pendência: fila não se perde
    await ctx.setOffline(true);
    await deposito('3');
    await esperarTexto(page, 'pendencia-0', /pendente/);
    console.log('Esperando o token de 1 minuto expirar com uma pendência na fila...');
    await page.waitForTimeout(65000);
    await ctx.setOffline(false);
    checar('token expirado na sincronização: volta ao login dizendo que a pendência continua guardada (não refazer)',
      (await existe(page, 'login-usuario', 20000))
      && (await esperarTexto(page, 'login-erro', /Sessão expirada.*continua guardada.*Não precisa refazer/)), await texto(page, 'login-erro'));
    await campo(page, 'login-senha', 'senha-ana');
    await tocar(page, 'login-entrar');
    await existe(page, 'contas-nova', 15000);
    checar('depois do login a pendência guardada sincroniza sozinha', await sumiu(page, 'banner-pendentes', 30000));
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    checar('saldo 103,00 (o depósito de 3 feito antes do token expirar entrou uma vez)',
      await esperarTexto(page, 'conta-saldo', /103,00/), await texto(page, 'conta-saldo'));
    }

    // Só os erros de rede que o próprio teste provoca (modo avião, agência parada).
    // O navegador registra no console toda resposta de erro HTTP; 401 e 409 são os
    // que o teste provoca (token expirado, conflito), e net::ERR_ é o modo avião.
    const inesperados = erros.filter((e) => !/^Failed to load resource: (net::ERR_|the server responded with a status of (401|409) )/.test(e));
    checar('nenhum erro de JavaScript/Flutter inesperado', inesperados.length === 0, inesperados.join(' | '));
  } catch (e) {
    await page.screenshot({ path: `${pastaPrints}/falha-fase4.png` }).catch(() => {});
    checar('roteiro executou até o fim', false, e.stack);
  } finally {
    await browser.close();
    fs.writeFileSync(saida, JSON.stringify(resultados, null, 2));
  }
})();
