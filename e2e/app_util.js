// Funções comuns dos roteiros Playwright do app (Flutter web com semântica ligada).
// Os roteiros das Fases 3 e 4 têm cópias destas funções; a Fase 5 usa este arquivo.
const sel = (id) => `[flt-semantics-identifier="${id}"]`;

async function texto(page, id) {
  return page.locator(sel(id)).first().evaluate((el) => {
    const partes = [el.getAttribute('aria-label') || '', el.textContent || ''];
    el.querySelectorAll('[aria-label]').forEach((f) => partes.push(f.getAttribute('aria-label')));
    return partes.join(' ').replace(/\s+/g, ' ').trim();
  }, null, { timeout: 2000 }).catch(() => '');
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
async function entrar(page, usuario, senha) {
  await existe(page, 'login-usuario', 30000);
  await campo(page, 'login-usuario', usuario);
  await campo(page, 'login-senha', senha);
  await tocar(page, 'login-entrar');
  return existe(page, 'contas-nova', 15000);
}
module.exports = { sel, texto, campo, tocar, esperarTexto, existe, entrar };
