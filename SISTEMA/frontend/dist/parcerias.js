/* Modulo "Parcerias" da Faya Barreiros (tela /parcerias, 4 abas).
   1. Resumo: KPIs (em andamento, atencao, atrasadas, faturado/a receber) + ranking de parceiros.
   2. Fila: demandas externas de calculo por prazo INTERNO (prazo do parceiro - 2 dias uteis, calendario do tribunal);
      gaveta com status (inclui Cancelada), tribunal, valor, anexos (upload e download so com login), cobranca Asaas
      (simulada sem chave) e exportacao CSV.
   3. Parceiros: cadastro, edicao (dados, ativo, CPF/CNPJ) e link de pedido (/api/parcerias/publico/pedido/<token>).
   4. Como funciona: fluxo do POP-PREV-06 e link do artefato "Fluxo de Parcerias Previdenciarias".
   Item "Parcerias" no menu lateral. Molde: tributario.js. Depende de advp-base.js (window.ESCR). Sem emoji. */
(function () {
  "use strict";
  if (window.__escParcerias || !window.ESCR) return;
  window.__escParcerias = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/parcerias", ROTA = "/parcerias";
  var ARTEFATO = "https://claude.ai/artifact/5LaBRsrasXTd6WyihC4dx7";
  var EXTENSOES = ".pdf,.jpg,.jpeg,.png,.doc,.docx,.xls,.xlsx,.csv,.txt,.zip";

  var CSS = ".parc-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}"
    + ".parc-cab{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}"
    + ".parc-cab h1{font-family:Newsreader,serif;font-size:24px;margin:0;color:var(--text)}"
    + ".parc-cab p{margin:6px 0 0;font-size:13.5px;color:var(--muted);max-width:72ch}"
    + ".parc-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:16px 0}"
    + ".parc-kpi{display:grid;gap:4px;padding:12px 14px;border-radius:14px;border:1px solid var(--border);background:var(--surface-solid,var(--surface))}"
    + ".parc-kpi b{font-family:'Public Sans',system-ui,sans-serif;font-size:20px;color:var(--text)}"
    + ".parc-kpi small{font-size:12px;color:var(--muted)}"
    + ".parc-tab{margin-top:18px}"
    + ".parc-tblwrap{width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}"
    + ".parc-tbl{width:100%;border-collapse:collapse;font-size:13.5px}"
    + ".parc-tbl th,.parc-tbl td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--border);white-space:nowrap}"
    + ".parc-tbl td.parc-caso{white-space:normal;min-width:180px}"
    + ".parc-tbl th{font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}"
    + ".parc-linha{cursor:pointer}.parc-linha:hover{background:var(--surface-2)}"
    + ".parc-link{word-break:break-all;font-family:'Public Sans',system-ui,sans-serif;font-size:12.5px}"
    + ".parc-aviso{padding:10px 12px;border-radius:10px;background:var(--surface-2);font-size:13px;color:var(--muted);margin:10px 0}"
    + ".parc-sit{font-size:12.5px;font-weight:600}"
    + ".parc-sit-atrasada,.parc-sit-critica{color:var(--esc-vermelho)}.parc-sit-atencao{color:var(--esc-ambar,var(--gold))}"
    + ".parc-sit-cancelada{color:var(--muted);text-decoration:line-through}"
    + ".parc-filtros,.parc-acoes{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0;align-items:center}"
    + ".parc-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}"
    + ".parc-cards .ry-card{margin:0}"
    + ".parc-ajuda{font-size:12px;color:var(--muted)}"
    + "@media (max-width:900px){.parc-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.parc-cards{grid-template-columns:minmax(0,1fr)}.parc-tela{padding:18px 16px 40px}}"
    + "@media (max-width:480px){.parc-kpis{grid-template-columns:minmax(0,1fr)}.parc-cab h1{font-size:21px}}";

  var ABAS = [["resumo", "Resumo", "balanca"], ["fila", "Fila de demandas", "lista"], ["parceiros", "Parceiros", "pasta"], ["como", "Como funciona a parceria", "doc"]];
  var STATUS_ROT = { recebida: "Recebida", em_calculo: "Em cálculo", revisao: "Revisão", entregue: "Entregue", faturada: "Faturada", paga: "Paga", cancelada: "Cancelada" };
  var STATUS_PADRAO = [["recebida", "Recebida"], ["em_calculo", "Em cálculo"], ["revisao", "Revisão"], ["entregue", "Entregue"], ["faturada", "Faturada"], ["paga", "Paga"], ["cancelada", "Cancelada"]];
  var estado = { aberta: false, pendenteReload: location.pathname === ROTA, raiz: null, conteudo: null, displayAnterior: "", aba: "fila", resumo: null, demandas: [], parceiros: [], filtro: "" };

  function injetarCss() {
    if (document.getElementById("ss-parc-estilos")) return;
    var s = el("style", { id: "ss-parc-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }
  function brl(v) { return v == null || isNaN(Number(v)) ? "-" : Number(v).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }); }
  function dataBR(iso) { if (!iso) return "-"; var p = String(iso).slice(0, 10).split("-"); return p.length === 3 ? p[2] + "/" + p[1] + "/" + p[0] : iso; }
  function msgErro(e) { return String((e && e.message) || e || "Algo não deu certo. Tente de novo."); }
  function aviso(txt, erro) { R.aviso(txt, erro ? "erro" : "ok"); }
  function vazio(txt) { return el("p", { class: "parc-aviso", text: txt }); }
  function statusOpcoes() { return (estado.resumo && estado.resumo.status_opcoes) || STATUS_PADRAO; }
  function tribunais() { return (estado.resumo && estado.resumo.tribunais) || ["TJBA"]; }
  function tipos() { return (estado.resumo && estado.resumo.tipos) || []; }

  /* ------------------------------------------------------------ menu e tela */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-parc]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-parc]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-parc", href: ROTA, "data-esc-parc": "1", title: "Parcerias", "aria-label": "Parcerias",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("pasta", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Parcerias";
    }
    var casos = bar.querySelector('a.nav-item[href="/casos"]');
    if (casos && casos.nextElementSibling !== item) casos.insertAdjacentElement("afterend", item);
    else if (!casos) {
      var seps = bar.querySelectorAll(".nav-sep");
      var adm = Array.prototype.find.call(seps, function (s) { return /Administra/i.test(s.textContent); });
      if (adm && adm.previousElementSibling !== item) adm.parentNode.insertBefore(item, adm);
    }
    if (estado.aberta) item.classList.add("active");
  }
  function tituloTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (h1 && estado.aberta && h1.textContent !== "Parcerias") h1.textContent = "Parcerias";
  }
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    estado.conteudo = conteudo;
    estado.displayAnterior = conteudo.style.display;
    conteudo.style.display = "none";
    estado.raiz = el("div", { class: "parc-tela", "data-esc-parc-tela": "1" });
    conteudo.parentNode.insertBefore(estado.raiz, conteudo);
    estado.aberta = true;
    marcarMenu(true);
    tituloTopo();
    carregarTudo();
    return true;
  }
  function fecharTela() {
    if (estado.raiz) estado.raiz.remove();
    if (estado.conteudo) estado.conteudo.style.display = estado.displayAnterior;
    estado.raiz = null; estado.conteudo = null; estado.aberta = false;
    marcarMenu(false);
  }
  function sincronizar() {
    if (location.pathname === ROTA) {
      if (!R.token()) { if (estado.aberta) fecharTela(); return; }
      if (estado.aberta && (!estado.raiz || !estado.raiz.isConnected || !estado.conteudo || !estado.conteudo.isConnected)) {
        estado.aberta = false; estado.raiz = null; estado.conteudo = null;
      }
      if (!estado.aberta) abrirTela();
      else if (estado.conteudo.style.display !== "none") estado.conteudo.style.display = "none";
      marcarMenu(true);
      return;
    }
    /* recarga em ROTA: o bundle manda para "/" (rota desconhecida); volta o endereco e mantem a tela */
    if (location.pathname === "/" && estado.pendenteReload) { estado.pendenteReload = false; history.replaceState(history.state, "", ROTA); return; }
    estado.pendenteReload = false;
    if (estado.aberta) fecharTela();
  }

  /* ------------------------------------------------------------ dados */
  function carregarTudo() {
    desenhar();
    Promise.all([
      R.api(API + "/resumo").then(function (r) { estado.resumo = r; }),
      R.api(API + "/demandas").then(function (r) { estado.demandas = r.demandas || []; }),
      R.api(API + "/parceiros").then(function (r) { estado.parceiros = r.parceiros || []; })
    ]).catch(function (e) { aviso(msgErro(e), true); }).then(desenhar);
  }

  /* ------------------------------------------------------------ desenho */
  function desenhar() {
    var raiz = estado.raiz;
    if (!raiz) return;
    raiz.innerHTML = "";
    raiz.appendChild(el("header", { class: "parc-cab" }, [
      el("div", {}, [
        el("h1", { text: "Parcerias" }),
        el("p", { text: "Demandas externas de cálculo de advogados parceiros. O prazo interno é o prazo do parceiro menos 2 dias úteis, pelo calendário do tribunal da demanda." })
      ])
    ]));
    var abas = el("div", { class: "ry-abas parc-tab", role: "tablist" });
    ABAS.forEach(function (a) {
      var sel = a[0] === estado.aba;
      abas.appendChild(el("button", { type: "button", class: "ry-aba", role: "tab", "aria-selected": String(sel),
        on: { click: function () { estado.aba = a[0]; desenhar(); } } }, [el("span", { text: a[1] })]));
    });
    raiz.appendChild(abas);
    var corpo = el("div", { class: "parc-tab" });
    raiz.appendChild(corpo);
    if (estado.aba === "resumo") abaResumo(corpo);
    else if (estado.aba === "fila") abaFila(corpo);
    else if (estado.aba === "parceiros") abaParceiros(corpo);
    else abaComo(corpo);
  }

  function kpi(rot, valor) { return el("div", { class: "parc-kpi" }, [el("small", { text: rot }), el("b", { text: valor })]); }

  function abaResumo(c) {
    var r = estado.resumo;
    if (!r) { c.appendChild(vazio("Carregando...")); return; }
    c.appendChild(el("div", { class: "parc-kpis" }, [
      kpi("Em andamento", String(r.em_andamento)),
      kpi("Atenção (prazo interno em 2 dias ou sem prazo)", String(r.atencao)),
      kpi("Atrasadas", String(r.atrasadas)),
      kpi("Faturado no mês", brl(r.faturado_mes)),
      kpi("A receber", brl(r.a_receber)),
      kpi("Recebido no mês", brl(r.recebido_mes)),
      kpi("Entregues no mês", String(r.entregues_mes)),
      kpi("Pontualidade", r.pontualidade == null ? "-" : r.pontualidade + "%")
    ]));
    c.appendChild(el("h3", { text: "Ranking de parceiros" }));
    if (!r.parceiros.length) { c.appendChild(vazio("Nenhum parceiro com demandas ainda.")); return; }
    var t = el("table", { class: "parc-tbl" });
    t.appendChild(el("thead", {}, [el("tr", {}, ["Parceiro", "Demandas", "Ativas", "Valor total", "A receber"].map(function (h) { return el("th", { text: h }); }))]));
    var tb = el("tbody");
    r.parceiros.forEach(function (p) {
      tb.appendChild(el("tr", {}, [el("td", { text: p.nome }), el("td", { text: String(p.qtd) }), el("td", { text: String(p.ativos) }),
        el("td", { text: brl(p.valor) }), el("td", { text: brl(p.a_receber) })]));
    });
    t.appendChild(tb);
    c.appendChild(el("div", { class: "parc-tblwrap" }, [t]));
  }

  function abaFila(c) {
    var filtrosStatus = [["", "Todas"]].concat(statusOpcoes());
    var topo = el("div", { class: "parc-filtros" });
    filtrosStatus.forEach(function (f) {
      var n = f[0] === "" ? estado.demandas.length : estado.demandas.filter(function (d) { return d.status === f[0]; }).length;
      topo.appendChild(el("button", { type: "button", class: "ry-peq", "aria-pressed": String(estado.filtro === f[0]),
        on: { click: function () { estado.filtro = f[0]; desenhar(); } } }, [el("span", { text: f[1] + " (" + n + ")" })]));
    });
    var acoes = el("div", { class: "parc-acoes" }, [
      R.botao("Exportar CSV", "baixar", "ry-peq", function () {
        var q = estado.filtro ? "?status=" + encodeURIComponent(estado.filtro) : "";
        R.baixar(API + "/demandas/exportar.csv" + q, "demandas_parcerias.csv").catch(function (e) { aviso(msgErro(e), true); });
      }),
      R.botao("Nova demanda", "mais", "ry-pri", function () { gavetaNova(); })
    ]);
    c.appendChild(el("div", { class: "parc-cab" }, [acoes]));
    c.appendChild(topo);
    var lista = estado.demandas.filter(function (d) { return !estado.filtro || d.status === estado.filtro; });
    if (!lista.length) { c.appendChild(vazio("Nenhuma demanda nesta fila. Demandas chegam pelo link do parceiro ou pelo botão Nova demanda.")); return; }
    var t = el("table", { class: "parc-tbl" });
    t.appendChild(el("thead", {}, [el("tr", {}, ["Protocolo", "Parceiro", "Caso", "Tribunal", "Prazo interno", "Situação", "Status", "Anexos", "Valor"].map(function (h) { return el("th", { text: h }); }))]));
    var tb = el("tbody");
    lista.forEach(function (d) {
      tb.appendChild(el("tr", { class: "parc-linha", tabindex: "0", on: { click: function () { gavetaDemanda(d.id); },
        keydown: function (ev) { if (ev.key === "Enter") gavetaDemanda(d.id); } } }, [
        el("td", { text: d.protocolo }), el("td", { text: d.parceiro_nome }), el("td", { class: "parc-caso", text: d.caso }),
        el("td", { text: d.tribunal || "-" }), el("td", { text: dataBR(d.prazo_interno) }),
        el("td", {}, [el("span", { class: "parc-sit parc-sit-" + d.situacao, text: d.situacao_texto })]),
        el("td", { text: d.status_rotulo }), el("td", { text: String(d.anexos || 0) }), el("td", { text: brl(d.valor) })
      ]));
    });
    t.appendChild(tb);
    c.appendChild(el("div", { class: "parc-tblwrap" }, [t]));
  }

  function abaParceiros(c) {
    c.appendChild(el("div", { class: "parc-cab" }, [R.botao("Novo parceiro", "mais", "ry-pri", function () { gavetaParceiro(null); })]));
    if (!estado.parceiros.length) { c.appendChild(vazio("Nenhum parceiro cadastrado.")); return; }
    var grade = el("div", { class: "parc-cards", style: "margin-top:10px" });
    estado.parceiros.forEach(function (p) {
      var link = location.origin + p.link;
      grade.appendChild(el("section", { class: "ry-card" }, [
        el("h3", { text: p.nome + (p.oab ? " (" + p.oab + ")" : "") + (p.ativo ? "" : " · inativo") }),
        el("p", { class: "parc-aviso parc-link", text: "Link de pedido (envie só para este parceiro): " + link }),
        el("p", { class: "parc-aviso", text: "Demandas: " + p.demandas + (p.email ? " · " + p.email : "") + (p.whatsapp ? " · " + p.whatsapp : "") }),
        el("div", { class: "parc-acoes" }, [
          R.botao("Copiar link", "baixar", "ry-peq", function () {
            if (navigator.clipboard) navigator.clipboard.writeText(link).then(function () { aviso("Link copiado."); }, function () { aviso("Não consegui copiar. Copie manualmente.", true); });
            else aviso("Copie o link manualmente.", true);
          }),
          R.botao("Editar", "doc", "ry-peq", function () { gavetaParceiro(p); }),
          R.botao("Gerar novo link", "atualizar", "ry-peq", function () {
            if (!window.confirm("O link antigo deixa de funcionar. Gerar um novo para " + p.nome + "?")) return;
            R.api(API + "/parceiros/" + p.id + "/novo-token", { method: "POST" }).then(function () { aviso("Novo link gerado."); carregarTudo(); }).catch(function (e) { aviso(msgErro(e), true); });
          })
        ])
      ]));
    });
    c.appendChild(grade);
  }

  function abaComo(c) {
    c.appendChild(el("section", { class: "ry-card" }, [
      el("h3", { text: "Fluxo da parceria (POP-PREV-06)" }),
      el("ol", { class: "parc-lista" }, [
        "Entrada: o parceiro pede pelo link (entra sozinho) ou o pedido chega por e-mail/WhatsApp e é lançado em Nova demanda, no mesmo dia.",
        "Anexos: os documentos enviados pelo link ficam em pasta privada do sistema, separados por protocolo CE-AAAA-NNNN. Só abrem com login; o escritório também pode anexar arquivos na demanda.",
        "Prazo: o prazo interno é o prazo do parceiro menos 2 dias úteis, pelo calendário do tribunal da demanda (TJBA por padrão). Demanda sem prazo: perguntar antes de aceitar.",
        "Conferência dos documentos em até 1 dia útil; se faltar algo, pedir ao parceiro no mesmo dia.",
        "Cálculo conferido pelo calculista e entregue até o prazo interno. Marque Entregue ao enviar.",
        "Cobrança: emitir pelo botão Cobrar (no modo simulado nada é emitido). Marque Faturada e, quando pagar, Paga.",
        "Desistência ou demanda que não será feita: marque Cancelada (não entra mais na fila nem na cobrança).",
        "Regras: critérios de correção e juros são os do título; dado do cliente do parceiro segue a LGPD."
      ].map(function (t) { return el("li", { text: t }); })),
      el("p", { class: "parc-aviso", text: "Fluxo completo (artefato): " + ARTEFATO })
    ]));
  }

  /* ------------------------------------------------------------ gavetas */
  function campoTxt(nome, valor, tipo) {
    var i = el("input", { class: "ry-inp", type: tipo || "text", name: nome });
    if (valor != null) i.value = valor;
    return i;
  }
  function gavetaNova() {
    if (!estado.parceiros.length) { aviso("Cadastre um parceiro antes de lançar uma demanda.", true); return; }
    var g = R.gaveta({ titulo: "Nova demanda", sub: "Lançamento manual (quando o pedido não veio pelo link)." });
    var par = R.selecao(estado.parceiros.filter(function (p) { return p.ativo; }).map(function (p) { return [p.id, p.nome]; }), null, "Escolha o parceiro");
    var tipo = R.selecao(tipos().map(function (t) { return [t, t]; }), null, "Escolha o tipo");
    var trib = R.selecao(tribunais().map(function (t) { return [t, t]; }), "TJBA");
    var caso = campoTxt("caso"), proc = campoTxt("processo"), prazo = campoTxt("prazo", null, "date"), valor = campoTxt("valor", null, "number");
    var msg = el("div", { class: "ry-erro", role: "alert" });
    var btn = R.botao("Lançar demanda", "check", "ry-pri", function () {
      if (!par.value || !tipo.value || caso.value.trim().length < 2) { msg.textContent = "Escolha o parceiro, o tipo e descreva o caso."; return; }
      btn.disabled = true;
      R.api(API + "/demandas", { method: "POST", body: { parceiro_id: Number(par.value), tipo: tipo.value, caso: caso.value.trim(),
        tribunal: trib.value, processo: proc.value.trim(), prazo_parceiro: prazo.value || null, valor: valor.value ? Number(valor.value) : null } })
        .then(function () { g.fechar(); aviso("Demanda lançada."); carregarTudo(); })
        .catch(function (e) { msg.textContent = msgErro(e); btn.disabled = false; });
    });
    g.corpo.appendChild(el("div", { class: "trib-form" }, [
      R.campo("Parceiro", par, null, true), R.campo("Tipo de cálculo", tipo, null, true), R.campo("Tribunal (calendário do prazo)", trib),
      R.campo("Caso (sem nome completo do segurado)", caso, null, true),
      R.campo("Processo (opcional)", proc), R.campo("Prazo do parceiro (fatal)", prazo), R.campo("Valor (R$)", valor), msg, btn
    ]));
  }

  /* novo (p = null) ou edicao de parceiro */
  function gavetaParceiro(p) {
    var editando = !!p;
    var g = R.gaveta({ titulo: editando ? "Editar parceiro" : "Novo parceiro",
      sub: editando ? "Trocar o link não muda os dados. Para invalidar o link antigo, use Gerar novo link." : "Depois de salvar, copie o link de pedido na aba Parceiros." });
    var f = { nome: campoTxt("nome", editando ? p.nome : null), oab: campoTxt("oab", editando ? p.oab : null),
      email: campoTxt("email", editando ? p.email : null), whatsapp: campoTxt("whatsapp", editando ? p.whatsapp : null),
      documento: campoTxt("documento", null) };
    var ativo = R.selecao([["sim", "Sim (link funciona)"], ["nao", "Não (link desligado)"]], editando && !p.ativo ? "nao" : "sim");
    var msg = el("div", { class: "ry-erro", role: "alert" });
    var btn = R.botao(editando ? "Salvar alterações" : "Salvar parceiro", "check", "ry-pri", function () {
      if (f.nome.value.trim().length < 2) { msg.textContent = "Informe o nome do parceiro."; return; }
      btn.disabled = true;
      var corpo = { nome: f.nome.value.trim(), oab: f.oab.value.trim(), email: f.email.value.trim(), whatsapp: f.whatsapp.value.trim() };
      if (f.documento.value.trim() || !editando) corpo.documento = f.documento.value.trim();
      var req = editando ? R.api(API + "/parceiros/" + p.id, { method: "PATCH", body: Object.assign(corpo, { ativo: ativo.value === "sim" }) })
        : R.api(API + "/parceiros", { method: "POST", body: corpo });
      req.then(function () { g.fechar(); aviso(editando ? "Parceiro atualizado." : "Parceiro cadastrado."); estado.aba = "parceiros"; carregarTudo(); })
        .catch(function (e) { msg.textContent = msgErro(e); btn.disabled = false; });
    });
    var docTxt = editando ? (p.documento ? "CPF/CNPJ já cadastrado. Preencha só para trocar." : "Sem CPF/CNPJ: preencha para emitir cobrança.") : "Só para emitir a cobrança no Asaas.";
    var campos = [R.campo("Nome", f.nome, null, true), R.campo("OAB", f.oab), R.campo("E-mail", f.email), R.campo("WhatsApp", f.whatsapp),
      R.campo("CPF ou CNPJ (para cobrança)", f.documento, docTxt, true)];
    if (editando) campos.push(R.campo("Situação do link", ativo, "Não aceita novos pedidos enquanto estiver desligado.", true));
    campos.push(msg, btn);
    g.corpo.appendChild(el("div", { class: "trib-form" }, campos));
  }

  function gavetaDemanda(id) {
    var g = R.gaveta({ titulo: "Demanda", sub: "Carregando..." });
    R.api(API + "/demandas/" + id).then(function (d) {
      g.corpo.innerHTML = "";
      g.raiz.querySelector(".ry-gaveta-tit h2").textContent = d.protocolo + " · " + d.parceiro_nome;
      g.raiz.querySelector(".ry-gaveta-tit p").textContent = d.caso + " · " + d.tipo;
      var st = R.selecao(statusOpcoes(), d.status);
      var trib = R.selecao(tribunais().map(function (t) { return [t, t]; }), d.tribunal || "TJBA");
      var valor = campoTxt("valor", d.valor, "number");
      var prazo = campoTxt("prazo", d.prazo_parceiro, "date");
      var msg = el("div", { class: "ry-erro", role: "alert" });
      var cancelada = d.status === "cancelada";
      var salvar = R.botao("Salvar", "check", "ry-pri", function () {
        if (st.value === "cancelada" && d.status !== "cancelada" && !window.confirm("Cancelar esta demanda? Ela sai da fila e da cobrança.")) return;
        R.api(API + "/demandas/" + id, { method: "PATCH", body: { status: st.value, valor: valor.value ? Number(valor.value) : null,
          prazo_parceiro: prazo.value || null, tribunal: trib.value } })
          .then(function () { aviso("Demanda atualizada."); g.fechar(); carregarTudo(); })
          .catch(function (e) { msg.textContent = msgErro(e); });
      });
      var cobrar = R.botao("Cobrar no Asaas", "nuvem", "ry-peq", function () {
        R.api(API + "/demandas/" + id + "/cobrar", { method: "POST" }).then(function (r) {
          var txt = r.modo === "simulado" ? "Modo simulado: nada foi emitido. Valor R$ " + (r.payload && r.payload.value) + "." : "Cobrança emitida no Asaas.";
          aviso(txt, r.erros && r.erros.length ? true : false); carregarTudo(); g.fechar();
        }).catch(function (e) { msg.textContent = msgErro(e); });
      });
      if (cancelada) cobrar.disabled = true;
      /* anexos: download so com login (R.baixar manda o Bearer) */
      var listaAnx = (d.anexos_lista || []).map(function (a) {
        return el("li", {}, [el("a", { href: a.url, text: a.nome + " (" + Math.max(1, Math.round((a.tamanho || 0) / 1024)) + " KB)",
          on: { click: function (ev) { ev.preventDefault(); R.baixar(a.url, a.nome).catch(function (e) { msg.textContent = msgErro(e); }); } } })]);
      });
      var anx = el("ul", { class: "trib-lista" }, listaAnx);
      if (!listaAnx.length) anx = vazio("Nenhum anexo.");
      var escolha = el("input", { type: "file", multiple: "multiple", accept: EXTENSOES, "aria-label": "Escolher anexos" });
      var enviarAnx = R.botao("Enviar anexos", "mais", "ry-peq", function () {
        if (!escolha.files || !escolha.files.length) { msg.textContent = "Escolha pelo menos um arquivo."; return; }
        var fd = new FormData();
        Array.prototype.forEach.call(escolha.files, function (f) { fd.append("arquivos", f, f.name); });
        enviarAnx.disabled = true;
        R.api(API + "/demandas/" + id + "/anexos", { method: "POST", body: fd }).then(function (r) {
          aviso(r.arquivos + " anexo(s) incluído(s)."); g.fechar(); gavetaDemanda(id); carregarTudo();
        }).catch(function (e) { msg.textContent = msgErro(e); enviarAnx.disabled = false; });
      });
      var hist = el("ul", { class: "trib-lista" }, (d.historico || []).slice(-8).map(function (h) { return el("li", { text: dataBR(h.em) + " - " + h.o_que }); }));
      g.corpo.appendChild(el("div", { class: "trib-form" }, [
        el("p", { class: "parc-aviso", text: "Prazo interno: " + dataBR(d.prazo_interno) + " · " + d.situacao_texto + " · tribunal " + (d.tribunal || "TJBA") }),
        R.campo("Status", st, null, true), R.campo("Tribunal (calendário do prazo)", trib), R.campo("Valor (R$)", valor), R.campo("Prazo do parceiro (fatal)", prazo),
        el("h3", { text: "Anexos" }), anx,
        R.campo("Incluir anexos do escritório", escolha, "Até 10 arquivos por demanda, 20 MB cada.", true), enviarAnx,
        el("h3", { text: "Histórico" }), hist, msg,
        el("div", { class: "trib-acoes" }, [salvar, cobrar])
      ]));
    }).catch(function (e) { g.corpo.innerHTML = ""; g.corpo.appendChild(vazio(msgErro(e))); });
  }

  /* ------------------------------------------------------------ partida */
  injetarCss();
  R.vigiar(function () {
    try { montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[parcerias]", e); }
  });
  window.ESCParcerias = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
