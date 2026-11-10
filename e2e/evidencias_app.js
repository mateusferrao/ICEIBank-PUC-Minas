// Prints oficiais do app (evidencias/sprint3/app-*.png e funcionalidade-adicional.png):
// Chromium com janela (headed) no X, à esquerda, e um terminal com Get-Date e o
// /bully/lider das 3 agências ao vivo, à direita. O print é a tela inteira do X
// (import -window root): uma captura só, sem montagem. Chamado por gravar_evidencias.py.
const { chromium } = require('playwright');
const { execSync } = require('child_process');
const { sel, texto, campo, tocar, esperarTexto, existe, entrar } = require('./app_util');

const [pasta, legenda] = process.argv.slice(2);
const CONTROLE = 'http://localhost:5999';
const ctrl = (c) => fetch(`${CONTROLE}${c}`);
const fs = require('fs');
const passo = (t) => { fs.appendFileSync(legenda, `${new Date().toLocaleTimeString('pt-BR', { timeZone: 'America/Sao_Paulo' })}  ${t}\n`); console.log(t); };
const print = async (page, nome) => {
  await page.mouse.move(400, 5);
  await page.waitForTimeout(1500); // o terminal da direita atualiza a cada 1 s
  execSync(`import -window root ${pasta}/${nome}.png`);
  console.log(`[print] ${nome}.png`);
  await page.waitForTimeout(5000); // segura a tela no vídeo para dar tempo de ler
};

(async () => {
  const browser = await chromium.launch({
    headless: false,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--window-position=0,0', '--window-size=440,1075'],
  });
  const ctx = await browser.newContext({ viewport: { width: 424, height: 960 }, timezoneId: 'America/Sao_Paulo' });
  const page = await ctx.newPage();
  try {
    await page.goto('http://localhost:5600/');
    passo('App: login da ana; aba Liderança mostra a líder atual (8.2)');
    await entrar(page, 'ana', 'senha-ana');
    await tocar(page, 'aba-lideranca');
    await esperarTexto(page, 'lider-atual', /Agência 2/, 15000);
    await esperarTexto(page, 'lider-fonte', /consulta automática nº [2-9]/, 15000);
    await print(page, 'app-lider-atual');

    passo('App: cria a conta 0 e liga o "modo avião" (rede do navegador desligada)');
    await tocar(page, 'aba-contas');
    await tocar(page, 'contas-nova');
    await existe(page, 'nova-id');
    await campo(page, 'nova-id', '0');
    await campo(page, 'nova-saldo', '100');
    await tocar(page, 'nova-criar');
    await esperarTexto(page, 'contas-msg', /Conta 0 criada/);
    await tocar(page, 'conta-0');
    await existe(page, 'conta-saldo');
    await ctx.setOffline(true);
    passo('App: depósito de R$ 25,00 sem conexão -> fica pendente, saldo provisório (10.2)');
    await campo(page, 'conta-valor', '25');
    await tocar(page, 'conta-depositar');
    await esperarTexto(page, 'pendencia-0', /pendente de sincronização/);
    await print(page, 'app-offline');

    passo('App: rede de volta; sem tocar em nada, a pendência é sincronizada sozinha (10.2)');
    await ctx.setOffline(false);
    await esperarTexto(page, 'conta-sincronizada', /sincronizado às/, 20000);
    await print(page, 'app-sincronizacao');

    passo('App: aba Liderança; a líder 2 é derrubada e o painel troca sozinho (8.2)');
    await page.goBack();
    await tocar(page, 'aba-lideranca');
    await ctrl('/derrubar/2');
    await esperarTexto(page, 'lider-atual', /Agência 1/, 20000);
    await esperarTexto(page, 'lider-troca', /para a Agência 1/, 5000);
    await print(page, 'app-failover');

    passo('Agência 2 religada: ela retoma a liderança');
    await ctrl('/subir/2');
    await esperarTexto(page, 'lider-atual', /Agência 2/, 25000);

    passo('Funcionalidade adicional: o operador pede a renúncia da líder pelo app');
    await tocar(page, 'sair');
    await entrar(page, 'operador', 'senha-operador');
    await tocar(page, 'aba-lideranca');
    await esperarTexto(page, 'lider-renunciar', /Agência 2/, 15000);
    await tocar(page, 'lider-renunciar');
    await existe(page, 'renunciar-confirmar');
    await tocar(page, 'renunciar-confirmar');
    await esperarTexto(page, 'lider-atual', /Agência 1/, 15000);
    await esperarTexto(page, 'lider-visao-2', /renunciou/, 5000);
    await print(page, 'funcionalidade-adicional');
    passo('Fim do prazo: a Agência 2 volta a ser candidata e retoma');
    await esperarTexto(page, 'lider-atual', /Agência 2/, 30000);
    await page.waitForTimeout(3000);
  } catch (e) {
    console.error(e.stack);
    execSync(`import -window root ${pasta}/../falha-evidencias.png`);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
