// Api (parte do "Controller" no MVC): fala com a API REST da agência.
// Centraliza o fetch, injeta automaticamente o cabeçalho Authorization com o
// token guardado no Model e gera o Idempotency-Key nas transferências.
const Api = {
  async _requisicao(caminho, { metodo = "GET", corpo = null, idempotencyKey = null } = {}) {
    const cabecalhos = { "Content-Type": "application/json" };
    if (Model.token) cabecalhos["Authorization"] = `Bearer ${Model.token}`;
    if (idempotencyKey) cabecalhos["Idempotency-Key"] = idempotencyKey;

    let resposta;
    try {
      resposta = await fetch(Model.baseUrl() + caminho, {
        method: metodo,
        headers: cabecalhos,
        body: corpo ? JSON.stringify(corpo) : undefined,
      });
    } catch (e) {
      // Falha de rede (agência fora do ar, CORS, etc.)
      const erro = new Error("Não foi possível contatar a agência. Ela está no ar?");
      erro.status = 0;
      throw erro;
    }

    let dados = null;
    try {
      dados = await resposta.json();
    } catch (e) {
      /* resposta sem corpo JSON */
    }

    if (!resposta.ok) {
      // `detail` é texto na maioria dos erros, mas no 422 (validação) é uma lista;
      // aí a API manda também um resumo em `mensagem` (Sprint 3).
      const texto = dados && (typeof dados.detail === "string" ? dados.detail : dados.mensagem);
      const erro = new Error(texto || `Erro ${resposta.status}`);
      erro.status = resposta.status;
      erro.dados = dados;
      throw erro;
    }
    return dados;
  },

  login(usuario, senha) {
    return this._requisicao("/auth/login", { metodo: "POST", corpo: { usuario, senha } });
  },
  criarConta(id, saldoInicial) {
    return this._requisicao("/contas", { metodo: "POST", corpo: { id, saldoInicial } });
  },
  saldo(id) {
    return this._requisicao(`/contas/${id}`);
  },
  extrato(id) {
    return this._requisicao(`/contas/${id}/extrato`);
  },
  // Health de uma agência específica (rota pública), para o Painel das Agências.
  async healthDe(agenciaId) {
    const url = `http://localhost:${Model.portaBase + agenciaId}/health`;
    const resposta = await fetch(url);
    if (!resposta.ok) throw new Error(`Agência ${agenciaId} indisponível`);
    return resposta.json();
  },
  depositar(id, valor) {
    return this._requisicao(`/contas/${id}/depositar`, { metodo: "POST", corpo: { valor } });
  },
  sacar(id, valor) {
    return this._requisicao(`/contas/${id}/sacar`, { metodo: "POST", corpo: { valor } });
  },
  // Sprint 4: chave da última transferência cujo resultado ficou incerto
  // (503 RESULTADO_INCERTO ou 409 EM_ANDAMENTO), por operação.
  _chaveIncerta: {},
  async transferir(idOrigem, idDestino, valor) {
    // Uma chave única por operação: se a requisição for reenviada, o backend
    // não aplica a transferência duas vezes (idempotência). Se o resultado ficou
    // incerto, a próxima tentativa da MESMA operação reusa a chave e recebe o
    // resultado real, em vez de virar uma segunda transferência.
    const operacao = `${idOrigem}:${idDestino}:${valor}`;
    const chave = this._chaveIncerta[operacao] || crypto.randomUUID();
    try {
      const resposta = await this._requisicao("/transferencias", {
        metodo: "POST",
        corpo: { idOrigem, idDestino, valor },
        idempotencyKey: chave,
      });
      delete this._chaveIncerta[operacao];
      return resposta;
    } catch (erro) {
      // Resultado certo só com 400, 403, 404 ou 422: em qualquer outro caso (409,
      // 5xx, 401, sem resposta) a transferência pode ter acontecido, e a próxima
      // tentativa usa a mesma chave.
      if (![400, 403, 404, 422].includes(erro.status)) {
        this._chaveIncerta[operacao] = chave;
      } else {
        delete this._chaveIncerta[operacao];
      }
      throw erro;
    }
  },
};
