// Roteiro do navegador para o E2E da Fase 3 (chamado por e2e/fase3_app_run.py).
// Dirige o app Flutter (build web) pelos identificadores de semântica.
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

async function campo(page, id, valor) {
  const input = page.locator(`${sel(id)} input`);
  for (let tentativa = 0; tentativa < 3; tentativa++) {
    await input.click();
    await input.press('Control+A');
    await input.fill(valor);
    if ((await input.inputValue()) === valor) {
      await page.waitForTimeout(300); // o Flutter processa o evento de input antes do próximo toque
      return;
    }
    await page.waitForTimeout(200);
  }
  throw new Error(`não consegui preencher ${id} com ${valor}`);
}
// O polling reconstrói a árvore de semântica a cada 3 s; se o elemento não
// "estabiliza" para o clique normal, clica direto na posição dele.
async function tocar(page, id) {
  const alvo = page.locator(sel(id)).first();
  try {
    await alvo.click({ timeout: 5000 });
  } catch {
    const caixa = await alvo.boundingBox();
    if (!caixa) throw new Error(`elemento ${id} não encontrado`);
    await page.mouse.click(caixa.x + caixa.width / 2, caixa.y + caixa.height / 2);
  }
}
// No Flutter web, o texto de botões e chips vai para aria-label, e o de Text para
// o conteúdo do elemento: junta os dois (do nó e dos filhos).
async function texto(page, id) {
  return page.locator(sel(id)).first().evaluate((el) => {
    const partes = [el.getAttribute('aria-label') || '', el.textContent || ''];
    el.querySelectorAll('[aria-label]').forEach((f) => partes.push(f.getAttribute('aria-label')));
    return partes.join(' ').replace(/\s+/g, ' ').trim();
  }).catch(() => '');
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
async function voltar(page) { await page.goBack().catch(() => {}); await page.waitForTimeout(400); }
async function abrirConta(page, n) { await tocar(page, `conta-${n}`); await existe(page, 'conta-saldo'); }

(async () => {
  const [saida, pastaPrints] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 412, height: 880 } });
  const erros = [];
  page.on('pageerror', (e) => erros.push(e.message));
  try {
    await page.goto(APP);
    await existe(page, 'login-usuario', 30000);

    // ------------------------------------------------------------ login
    await campo(page, 'login-usuario', 'ana');
    await campo(page, 'login-senha', 'errada');
    await tocar(page, 'login-entrar');
    checar('login com senha errada mostra o erro na tela', await esperarTexto(page, 'login-erro', /inválidos/),
      await texto(page, 'login-erro'));
    await campo(page, 'login-senha', 'senha-ana');
    await tocar(page, 'login-entrar');
    checar('login válido abre a tela principal (JWT guardado)', await existe(page, 'contas-nova', 15000));

    // ------------------------------------------------ painel da líder (8.2)
    checar('topo mostra a líder atual sem a pessoa tocar em nada', await esperarTexto(page, 'chip-lider', /Ag 2/),
      await texto(page, 'chip-lider'));
    await tocar(page, 'aba-lideranca');
    const okLider = await esperarTexto(page, 'lider-atual', /Agência 2/);
    const visoes = [await texto(page, 'lider-visao-0'), await texto(page, 'lider-visao-1'), await texto(page, 'lider-visao-2')];
    checar('painel: líder atual = Agência 2 e as 3 agências dizem 2', okLider && visoes.every((v) => /líder é a 2/.test(v)),
      visoes.join(' | '));
    checar('painel mostra a fonte e o horário da informação', /Fonte: Agência \d às/.test(await texto(page, 'lider-fonte')),
      await texto(page, 'lider-fonte'));
    await page.screenshot({ path: `${pastaPrints}/app-lider-atual.png` });

    // ------------------------------------------------------ contas
    await tocar(page, 'aba-contas');
    const criar = async (id, saldo) => {
      await tocar(page, 'contas-nova');
      await existe(page, 'nova-id');
      await campo(page, 'nova-id', String(id));
      await campo(page, 'nova-saldo', String(saldo));
      await tocar(page, 'nova-criar');
      await page.waitForTimeout(600);
      return texto(page, 'contas-msg');
    };
    let m = await criar(0, 100);
    checar('criar conta 0 (agência 0, saldo 100)', /Conta 0 criada na agência 0/.test(m), m);
    m = await criar(3, 0);
    checar('criar conta 3 (também agência 0)', /Conta 3 criada/.test(m), m);
    m = await criar(0, 5);
    checar('criar conta que já existe mostra "Conta já existe."', /já existe/.test(m), m);
    checar('lista mostra as contas 0 e 3', (await existe(page, 'conta-0')) && (await existe(page, 'conta-3')));

    // ------------------------------------------- saldo, depósito e saque
    await abrirConta(page, 0);
    checar('consulta de saldo: conta 0 = R$ 100,00', await esperarTexto(page, 'conta-saldo', /100,00/), await texto(page, 'conta-saldo'));
    checar('a tela da conta mostra o vetor da conta', /vetor da conta \[\d+, \d+, \d+\]/.test(await texto(page, 'conta-vetor')),
      await texto(page, 'conta-vetor'));
    await campo(page, 'conta-valor', '25');
    await tocar(page, 'conta-depositar');
    checar('depósito de 25 -> saldo 125,00', await esperarTexto(page, 'conta-saldo', /125,00/), await texto(page, 'conta-msg'));
    await campo(page, 'conta-valor', '1000');
    await tocar(page, 'conta-sacar');
    checar('saque acima do saldo mostra "Saldo insuficiente." na tela', await esperarTexto(page, 'conta-msg', /Saldo insuficiente/),
      await texto(page, 'conta-msg'));
    await campo(page, 'conta-valor', '0');
    await tocar(page, 'conta-sacar');
    checar('valor inválido é recusado na tela antes de chamar a agência', await esperarTexto(page, 'conta-msg', /maior que zero/),
      await texto(page, 'conta-msg'));

    // ---------------------------------------------------- transferências
    await campo(page, 'transf-destino', '3');
    await campo(page, 'transf-valor', '20');
    await tocar(page, 'transf-enviar');
    checar('transferência local 0 -> 3 mostra "mesma agência"', await esperarTexto(page, 'conta-msg', /mesma agência/),
      await texto(page, 'conta-msg'));
    checar('saldo da origem atualiza sozinho: 105,00', await esperarTexto(page, 'conta-saldo', /105,00/), await texto(page, 'conta-saldo'));
    await campo(page, 'transf-destino', '1');
    await campo(page, 'transf-valor', '5');
    await tocar(page, 'transf-enviar');
    checar('transferência entre agências 0 -> 1 mostra entrega assíncrona pelo RabbitMQ',
      await esperarTexto(page, 'conta-msg', /RabbitMQ/), await texto(page, 'conta-msg'));
    await campo(page, 'transf-destino', '99');
    await campo(page, 'transf-valor', '1');
    await tocar(page, 'transf-enviar');
    checar('transferência para conta inexistente mostra "Conta de destino não encontrada."',
      await esperarTexto(page, 'conta-msg', /destino não encontrada/), await texto(page, 'conta-msg'));
    await voltar(page);
    await tocar(page, 'contas-atualizar');
    await page.waitForTimeout(800);
    checar('lista atualizada: conta 0 = 100,00 e conta 3 = 20,00',
      /100,00/.test(await texto(page, 'conta-0')) && /20,00/.test(await texto(page, 'conta-3')),
      `${await texto(page, 'conta-0')} | ${await texto(page, 'conta-3')}`);

    // ------------------------- failover com o app aberto (8.2 passo 4)
    await tocar(page, 'aba-lideranca');
    await esperarTexto(page, 'lider-atual', /Agência 2/);
    const t0 = Date.now();
    await fetch(`${CONTROLE}/derrubar/2`);
    const viuAviso = await esperarTexto(page, 'lider-status', /não responde|Nenhuma|discordam|Eleição/, 6000);
    const trocou = await esperarTexto(page, 'lider-atual', /Agência 1/, 15000);
    const segundos = ((Date.now() - t0) / 1000).toFixed(1);
    checar('derrubar a líder 2 com o app aberto: o painel troca sozinho para a Agência 1', trocou,
      `em ${segundos}s, sem tocar na tela`);
    nota(viuAviso ? 'Durante a troca o painel chegou a mostrar o aviso de transição (líder não responde / eleição).'
                  : 'O polling de 3 s pulou direto da líder 2 para a 1, sem pegar o instante de transição.');
    checar('painel mostra a agência 2 sem resposta', /sem resposta/.test(await texto(page, 'lider-visao-2')),
      await texto(page, 'lider-visao-2'));
    await page.screenshot({ path: `${pastaPrints}/app-failover.png` });
    nota(`Failover visto pelo app: ${segundos}s entre derrubar a líder e o painel mostrar a Agência 1 (polling de 3 s).`);
    await fetch(`${CONTROLE}/subir/2`);
    checar('religando a 2, o painel volta sozinho para a Agência 2', await esperarTexto(page, 'lider-atual', /Agência 2/, 20000));

    // ---------------------------------- lista parcial com uma agência fora
    // Agência 1 inacessível SEM perder o estado: processo suspenso (SIGSTOP). Se
    // fosse derrubada, as contas dela (em memória) sumiriam.
    await fetch(`${CONTROLE}/suspender/1`);
    await tocar(page, 'aba-contas');
    await tocar(page, 'contas-atualizar');
    checar('agência 1 fora do ar: a lista avisa que está parcial', await esperarTexto(page, 'aviso-parcial', /agência\(s\) 1/),
      await texto(page, 'aviso-parcial'));
    await fetch(`${CONTROLE}/retomar/1`);

    // -------------------------------------------- token expirado (401)
    nota('Esperando o token de 1 minuto expirar (TOKEN_USUARIO_MINUTOS=1 só neste teste)...');
    await page.waitForTimeout(65000);
    await abrirConta(page, 0);
    await campo(page, 'conta-valor', '1');
    await tocar(page, 'conta-depositar');
    const voltouLogin = await existe(page, 'login-usuario', 10000);
    checar('token expirado: o app volta ao login com "Sessão expirada"', voltouLogin &&
      await esperarTexto(page, 'login-erro', /expirada/), await texto(page, 'login-erro'));
    checar('nenhum erro de JavaScript na página', erros.length === 0, erros.join(' | '));
  } catch (e) {
    await page.screenshot({ path: `${pastaPrints}/falha-fase3.png` }).catch(() => {});
    const ids = await page.$$eval('[flt-semantics-identifier]', (els) => els.map((e) => e.getAttribute('flt-semantics-identifier'))).catch(() => []);
    console.log('identificadores presentes:', ids.join(','));
    checar('roteiro do app executou até o fim', false, e.stack);
  } finally {
    await browser.close();
    fs.writeFileSync(saida, JSON.stringify(resultados, null, 2));
  }
})();
