// E2E do frontend web (Sprint 1/2) no navegador real (Chromium via Playwright).
//
// Pré-requisito: as 3 agências rodando (localhost:4000-4002) e o frontend servido
// em http://localhost:5500 (python -m http.server 5500, de dentro de frontend/).
// O e2e/frontend_web_run.py cuida disso e grava o relatório.
//
// O roteiro testado é o da Parte G do Sprint 1:
// - login (inválido e válido);
// - criar conta;
// - saldo, depósito e saque;
// - erro de saldo insuficiente;
// - transferência local e entre agências;
// - extrato;
// - painel das agências;
// - sessão encerrada por token inválido.
//
// Também confere o preflight CORS que o navegador faz antes de chamar a API.
//
// Uso: node e2e/frontend_web.js <saida.json> [pasta-de-prints]
const { chromium } = require('playwright');
const fs = require('fs');

const BASE = 'http://localhost:5500/';
const resultados = [];
function checar(descricao, ok, detalhe = '') {
  resultados.push({ descricao, ok: !!ok, detalhe: String(detalhe).slice(0, 300) });
  console.log(`[${ok ? 'OK ' : 'FALHOU'}] ${descricao}${detalhe ? ' — ' + detalhe : ''}`);
}

async function texto(page, id) {
  return (await page.locator(`#${id}`).textContent()) || '';
}

async function enviar(page, formId) {
  await page.locator(`#${formId} button[type=submit]`).click();
}

async function esperarTexto(page, id, padrao, timeout = 8000) {
  try {
    await page.waitForFunction(
      ([el, p]) => new RegExp(p).test(document.getElementById(el)?.textContent || ''),
      [id, padrao.source], { timeout });
    return true;
  } catch { return false; }
}

(async () => {
  const [saida, pastaPrints] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errosConsole = [];
  page.on('pageerror', (e) => errosConsole.push(e.message));
  try {
    // --- CORS (preflight que o navegador manda antes do POST com JSON + Authorization)
    const pre = await fetch('http://localhost:4000/contas', {
      method: 'OPTIONS',
      headers: { Origin: 'http://localhost:5500', 'Access-Control-Request-Method': 'POST',
                 'Access-Control-Request-Headers': 'authorization,content-type,idempotency-key' },
    });
    checar('preflight CORS da API aceita a origem do frontend',
      pre.status === 200 && pre.headers.get('access-control-allow-origin') === '*', `HTTP ${pre.status}`);

    await page.goto(BASE);
    await page.evaluate(() => localStorage.clear());
    await page.reload();

    // --- login
    await page.fill('#login-usuario', 'ana');
    await page.fill('#login-senha', 'errada');
    await enviar(page, 'form-login');
    checar('login com senha errada mostra o erro na tela',
      await esperarTexto(page, 'msg-login', /inválidos/), await texto(page, 'msg-login'));
    await page.fill('#login-senha', 'senha-ana');
    await enviar(page, 'form-login');
    await page.waitForSelector('#tela-app:not([hidden])');
    checar('login válido abre o app e mostra o usuário', (await texto(page, 'info-usuario')).includes('ana'));

    // --- criar conta e operações na agência 0
    await page.fill('#criar-id', '6');
    await page.fill('#criar-saldo', '100');
    await enviar(page, 'form-criar');
    checar('criar conta 6 (agência 0) pelo frontend', await esperarTexto(page, 'msg-operacoes', /Conta 6 criada/),
      await texto(page, 'msg-operacoes'));
    await page.fill('#criar-id', '9');
    await page.fill('#criar-saldo', '0');
    await enviar(page, 'form-criar');
    await esperarTexto(page, 'msg-operacoes', /Conta 9 criada/);

    await page.fill('#saldo-id', '6');
    await enviar(page, 'form-saldo');
    checar('consultar saldo da conta 6 = R$ 100,00', await esperarTexto(page, 'resultado-saldo', /100,00/),
      await texto(page, 'resultado-saldo'));

    await page.fill('#deposito-id', '6');
    await page.fill('#deposito-valor', '25.50');
    await enviar(page, 'form-deposito');
    checar('depósito de 25,50 -> saldo 125,50', await esperarTexto(page, 'msg-operacoes', /125,50/),
      await texto(page, 'msg-operacoes'));

    await page.fill('#saque-id', '6');
    await page.fill('#saque-valor', '10');
    await enviar(page, 'form-saque');
    checar('saque de 10 -> saldo 115,50', await esperarTexto(page, 'msg-operacoes', /115,50/),
      await texto(page, 'msg-operacoes'));

    await page.fill('#saque-valor', '2000000000');
    await enviar(page, 'form-saque');
    checar('saque de valor inválido (422) mostra mensagem legível, não "[object Object]"',
      await esperarTexto(page, 'msg-operacoes', /Dados inválidos/), await texto(page, 'msg-operacoes'));

    await page.fill('#saque-valor', '5000');
    await enviar(page, 'form-saque');
    checar('saque acima do saldo mostra "Saldo insuficiente." na tela',
      await esperarTexto(page, 'msg-operacoes', /Saldo insuficiente/), await texto(page, 'msg-operacoes'));

    await page.fill('#saldo-id', '7');
    await enviar(page, 'form-saldo');
    checar('conta de outra agência pela porta de entrada 0 -> "não encontrada" visível',
      await esperarTexto(page, 'msg-operacoes', /não encontrada/i), await texto(page, 'msg-operacoes'));

    // --- transferências
    await page.click('button.aba[data-painel="painel-transferencia"]');
    await page.fill('#transf-origem', '6');
    await page.fill('#transf-destino', '9');
    await page.fill('#transf-valor', '15');
    await enviar(page, 'form-transferencia');
    checar('transferência local 6->9 conclui pelo 2PC e mostra o txId',
      await esperarTexto(page, 'msg-transferencia', /2PC.*txId/), await texto(page, 'msg-transferencia'));
    await page.fill('#transf-destino', '1');
    await page.fill('#transf-valor', '5');
    await enviar(page, 'form-transferencia');
    checar('transferência entre agências 6->1 conclui pelo 2PC (Sprint 4)',
      await esperarTexto(page, 'msg-transferencia', /2PC/), await texto(page, 'msg-transferencia'));
    await page.fill('#transf-valor', '99999');
    await enviar(page, 'form-transferencia');
    checar('transferência acima do saldo: 422 ABORT mostra o motivo',
      await esperarTexto(page, 'msg-transferencia', /não realizada: Saldo insuficiente/), await texto(page, 'msg-transferencia'));
    if (pastaPrints) await page.screenshot({ path: `${pastaPrints}/frontend-transferencia.png` });

    // --- extrato com vetor
    await page.click('button.aba[data-painel="painel-extrato"]');
    await page.fill('#extrato-id', '6');
    await enviar(page, 'form-extrato');
    await page.waitForSelector('#tabela-extrato:not([hidden])', { timeout: 5000 }).catch(() => {});
    const linhas = await page.locator('#tabela-extrato tbody tr').count();
    checar('extrato da conta 6 lista os eventos com vetor', linhas >= 5, `${linhas} linhas`);

    // --- painel das agências
    await page.click('button.aba[data-painel="painel-agencias"]');
    const ok = await page.waitForFunction(
      () => (document.getElementById('cartoes-agencias')?.textContent || '').match(/Vetor/g)?.length === 3,
      null, { timeout: 8000 }).then(() => true).catch(() => false);
    checar('painel das agências mostra as 3 agências com vetor', ok, await texto(page, 'cartoes-agencias'));

    // --- token inválido encerra a sessão com mensagem visível
    await page.evaluate(() => localStorage.setItem('iceibank_token', 'token-invalido'));
    await page.reload();
    await page.fill('#saldo-id', '6');
    await enviar(page, 'form-saldo');
    checar('token inválido -> volta ao login com "Sessão expirada ou inválida"',
      await esperarTexto(page, 'msg-login', /Sessão expirada/), await texto(page, 'msg-login'));

    checar('nenhum erro de JavaScript na página', errosConsole.length === 0, errosConsole.join(' | '));
  } catch (e) {
    checar('roteiro do frontend executou até o fim', false, e.stack);
  } finally {
    await browser.close();
    fs.writeFileSync(saida, JSON.stringify(resultados, null, 2));
  }
})();
