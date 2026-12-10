/* Tela "Integracoes" da Faya Barreiros (/integracoes-prev, so admin).
   1. Status de cada conector (Notion, Tramitacao Inteligente, LegalMail) e botao "Testar".
   2. Notion: importar prazos ou processos (modo simulado sem token) + mapeamento de colunas.
   3. LegalMail: ler a caixa (IMAP, se configurado), upload manual ou exemplo simulado.
   4. Historico de importacoes, com CSV para download.
   5. Enviar uma importacao para a Agenda (prazos e intimacoes) ou Processos: previa primeiro, gravacao so com confirmacao.
   Item "Integracoes" no menu lateral (so admin). Depende de advp-base.js (window.ESCR). Sem emoji. */
(function () {
  "use strict";
  if (window.__escIntegracoesPrev || !window.ESCR) return;
  window.__escIntegracoesPrev = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/integracoes_prev", ROTA = "/integracoes-prev";
  var estado = { aberta: false, pendenteReload: location.pathname === ROTA, raiz: null, conteudo: null, displayAnterior: "", status: null, resultado: null, msg: null, envio: null };

  var CSS = ".ip-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}" +
    ".ip-tela h1{font-family:Newsreader,serif;font-size:26px;color:#7A1F35;margin:0 0 4px}" +
    ".ip-tela .ip-sub{color:var(--muted,#6F5E63);margin:0 0 20px;font-size:14px}" +
    ".ip-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-bottom:22px}" +
    ".ip-card{background:var(--surface,#FFFFFF);border:1px solid #E3DADC;border-radius:10px;padding:16px 18px}" +
    ".ip-card h3{font-family:Newsreader,serif;margin:0 0 8px;font-size:17px;color:#2A1A1E}" +
    ".ip-chip{display:inline-block;font-size:12px;padding:2px 9px;border-radius:99px;margin-right:6px;background:#F1E3E7;color:#7A1F35}" +
    ".ip-chip.v{background:#DDEEE4;color:#2F6B4A}.ip-chip.a{background:#F8E9CF;color:#9A5B0C}" +
    ".ip-btn{background:#7A1F35;color:#FFFFFF;border:0;border-radius:7px;padding:7px 14px;cursor:pointer;font-size:13px;margin-top:8px}" +
    ".ip-btn:hover{background:#9A2E48}.ip-btn.s{background:#FFFFFF;color:#7A1F35;border:1px solid #7A1F35}" +
    ".ip-btn:disabled{opacity:.5;cursor:default}" +
    ".ip-lin{margin:4px 0;font-size:13px}.ip-nota{font-size:12px;color:#6F5E63;margin-top:8px}" +
    ".ip-campo{display:flex;justify-content:space-between;gap:10px;margin:5px 0;font-size:13px}" +
    ".ip-campo input{width:190px;padding:4px 6px;border:1px solid #E3DADC;border-radius:5px}" +
    ".ip-tab{width:100%;border-collapse:collapse;font-size:13px;margin-top:10px}" +
    ".ip-tab th,.ip-tab td{text-align:left;padding:6px 8px;border-bottom:1px solid #E3DADC;vertical-align:top}" +
    ".ip-tab th{color:#7A1F35;font-weight:600}.ip-teor{max-width:460px;font-size:12px;color:#6F5E63}" +
    ".ip-msg{padding:8px 12px;border-radius:7px;margin:8px 0;font-size:13px;background:#F1E3E7;color:#2A1A1E}" +
    ".ip-msg.erro{background:#F7E0E1;color:#A3262F}";

  function injetarCss() {
    if (document.getElementById("ss-ip-estilos")) return;
    var s = el("style", { id: "ss-ip-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }
  function admin() { try { return !!R.eu().admin; } catch (e) { return false; } }

  /* ------------------------------------------------------------ menu */
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-ip]");
    if (!admin()) { if (item) item.remove(); return; }
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-ip", href: ROTA, "data-esc-ip": "1", title: "Integrações", "aria-label": "Integrações",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("anexo", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Integrações";
    }
    var trib = bar.querySelector("[data-esc-trib]");
    var casos = bar.querySelector('a.nav-item[href="/casos"]');
    var ancora = trib || casos;
    if (ancora && ancora.nextElementSibling !== item) ancora.insertAdjacentElement("afterend", item);
    else if (!ancora) bar.appendChild(item);
    if (estado.aberta) item.classList.add("active");
  }

  function marcarTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (h1 && estado.aberta && h1.textContent !== "Integrações") h1.textContent = "Integrações";
  }

  /* ------------------------------------------------------------ tela */
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    estado.conteudo = conteudo;
    estado.displayAnterior = conteudo.style.display;
    conteudo.style.display = "none";
    estado.raiz = el("div", { class: "ip-tela", "data-esc-ip-tela": "1" });
    conteudo.parentNode.insertBefore(estado.raiz, conteudo);
    estado.aberta = true;
    montarMenu();
    marcarTopo();
    carregarStatus();
    return true;
  }
  function fecharTela() {
    if (estado.raiz) estado.raiz.remove();
    if (estado.conteudo) estado.conteudo.style.display = estado.displayAnterior;
    estado.raiz = null; estado.conteudo = null; estado.aberta = false;
    montarMenu();
  }
  function sincronizar() {
    var p = location.pathname;
    montarMenu();
    if (p === ROTA) {
      if (!admin()) { if (estado.aberta) fecharTela(); location.replace("/"); return; }
      if (estado.aberta && (!estado.raiz || !estado.raiz.isConnected)) { estado.aberta = false; estado.raiz = null; }
      if (!estado.aberta) abrirTela();
      else if (estado.conteudo && estado.conteudo.style.display !== "none") estado.conteudo.style.display = "none";
      montarMenu(); marcarTopo();
      return;
    }
    /* recarga em ROTA: o bundle manda para "/" (rota desconhecida); volta o endereco e mantem a tela */
    if (location.pathname === "/" && estado.pendenteReload) { estado.pendenteReload = false; history.replaceState(history.state, "", ROTA); return; }
    estado.pendenteReload = false;
    if (estado.aberta) fecharTela();
  }

  function carregarStatus() {
    R.api(API + "/status").then(function (d) {
      estado.status = d; desenhar();
    }).catch(function (e) { estado.msg = { tipo: "erro", texto: e.message }; desenhar(); });
  }
  function msg(texto, erro) { estado.msg = { tipo: erro ? "erro" : "ok", texto: texto }; desenhar(); }

  function chip(t, c) { return el("span", { class: "ip-chip " + (c || ""), text: t }); }

  function cardConector(c) {
    var modo = c.modo === "real" || c.modo === "imap" ? "Real" : (c.modo === "simulado" || c.modo === "upload" ? "Simulado / manual" : "Esqueleto");
    var cls = c.configurado ? "v" : "a";
    var nomes = { notion: "Notion", tramitacao: "Tramitação Inteligente", legalmail: "LegalMail" };
    var card = el("section", { class: "ip-card" }, [
      el("h3", { text: nomes[c.conector] || c.nome }),
      el("div", {}, [chip(modo, cls), chip(c.configurado ? "Configurado" : "Não configurado", cls)]),
      el("p", { class: "ip-nota", text: c.observacao || "" })
    ]);
    if (c.faltando && c.faltando.length) card.appendChild(el("p", { class: "ip-nota", text: "Faltam variáveis: " + c.faltando.join(", ") }));
    var botao = el("button", { class: "ip-btn s", text: "Testar", on: { click: function () { testar(c.conector, botao); } } });
    card.appendChild(botao);
    return card;
  }

  function testar(conector, botao) {
    botao.disabled = true;
    R.api(API + "/" + conector + "/testar", { method: "POST" }).then(function (r) {
      msg((r.ok ? "Teste ok: " : "Falhou: ") + r.mensagem, !r.ok);
    }).catch(function (e) { msg(e.message, true); });
  }

  function cardNotion() {
    var card = el("section", { class: "ip-card" }, [el("h3", { text: "Notion: importar bases" })]);
    var sel = el("select", {}, [el("option", { value: "prazos", text: "Base de prazos" }), el("option", { value: "processos", text: "Base de processos" })]);
    card.appendChild(el("div", { class: "ip-campo" }, [el("span", { text: "Base" }), sel]));
    var botao = el("button", { class: "ip-btn", text: "Importar do Notion", on: { click: function () {
      botao.disabled = true;
      R.api(API + "/notion/importar", { method: "POST", body: { tipo: sel.value } }).then(function (r) {
        estado.resultado = { titulo: "Notion: " + sel.value + " (" + r.modo + ")", dados: r, destino: sel.value === "prazos" ? "agenda" : "processos" };
        estado.envio = null;
        msg("Lidos " + r.total + " registros. Importação " + r.importacao_id + " guardada.");
      }).catch(function (e) { msg(e.message, true); });
    } } });
    card.appendChild(botao);
    card.appendChild(el("button", { class: "ip-btn s", text: "Editar mapeamento de colunas", on: { click: function () { mapeamento(sel.value); } } }));
    return card;
  }

  function mapeamento(tipo) {
    R.api(API + "/notion/mapeamento").then(function (todos) {
      var atual = todos[tipo] || {};
      var campos = Object.keys(atual);
      var inputs = {};
      var lista = el("div", {}, campos.map(function (c) {
        inputs[c] = el("input", { value: atual[c] || "" });
        return el("div", { class: "ip-campo" }, [el("span", { text: c }), inputs[c]]);
      }));
      var gaveta = R.gaveta({ titulo: "Mapeamento: " + tipo, sub: "Nome de cada coluna na base do Notion. Vazio = campo não importado." });
      gaveta.corpo.appendChild(lista);
      gaveta.corpo.appendChild(el("button", { class: "ip-btn", text: "Salvar mapeamento", on: { click: function () {
        var cols = {}; campos.forEach(function (c) { cols[c] = inputs[c].value; });
        R.api(API + "/notion/mapeamento/" + tipo, { method: "PUT", body: { colunas: cols } })
          .then(function () { msg("Mapeamento salvo."); gaveta.fechar(); })
          .catch(function (e) { msg(e.message, true); });
      } } }));
    }).catch(function (e) { msg(e.message, true); });
  }

  function cardLegalmail() {
    var card = el("section", { class: "ip-card" }, [el("h3", { text: "LegalMail: intimações" }),
      el("p", { class: "ip-nota", text: "Via 1: caixa de e-mail (IMAP, só leitura). Via 2: arquivo recebido (.eml, .txt, .html, .pdf, .json)." })]);
    var arq = el("input", { type: "file", accept: ".eml,.txt,.html,.htm,.pdf,.json" });
    card.appendChild(el("button", { class: "ip-btn", text: "Ler caixa de e-mail", on: { click: function () {
      R.api(API + "/legalmail/ler-caixa", { method: "POST", body: {} }).then(function (r) {
        estado.resultado = { titulo: "LegalMail: caixa de e-mail", dados: r, destino: "agenda" };
        estado.envio = null;
        msg(r.total + " intimação(ões) em " + r.mensagens + " mensagem(ns).");
      }).catch(function (e) { msg(e.message, true); });
    } } }));
    card.appendChild(el("div", { class: "ip-campo" }, [arq, el("button", { class: "ip-btn s", text: "Enviar arquivo", on: { click: function () {
      if (!arq.files || !arq.files[0]) { msg("Escolha um arquivo.", true); return; }
      var f = new FormData(); f.append("arquivo", arq.files[0]);
      R.api(API + "/legalmail/upload", { method: "POST", body: f }).then(function (r) {
        estado.resultado = { titulo: "LegalMail: " + arq.files[0].name, dados: r, destino: "agenda" };
        estado.envio = null;
        msg(r.total + " intimação(ões) lida(s).");
      }).catch(function (e) { msg(e.message, true); });
    } } })]));
    card.appendChild(el("button", { class: "ip-btn s", text: "Usar exemplo (simulado)", on: { click: function () {
      R.api(API + "/legalmail/exemplo", { method: "POST" }).then(function (r) {
        estado.resultado = { titulo: "LegalMail: exemplo ficticio", dados: r, destino: "agenda" };
        estado.envio = null;
        msg("Exemplo lido: " + r.total + " intimações.");
      }).catch(function (e) { msg(e.message, true); });
    } } }));
    return card;
  }

  function tabelaResultado(r) {
    if (!r) return null;
    var d = r.dados, itens = d.itens || [];
    var cols = itens.length ? Object.keys(itens[0]).filter(function (k) { return k !== "origem_id" && k !== "origem"; }) : [];
    var sec = el("section", { class: "ip-card", style: "margin-top:18px" }, [el("h3", { text: r.titulo + " · " + itens.length + " item(ns)" })]);
    (d.avisos || []).forEach(function (a) { sec.appendChild(el("p", { class: "ip-msg erro", text: a })); });
    if (!itens.length) { sec.appendChild(el("p", { class: "ip-nota", text: "Nenhum item." })); return sec; }
    var tab = el("table", { class: "ip-tab" }, [
      el("thead", {}, [el("tr", {}, cols.map(function (c) { return el("th", { text: c }); }))]),
      el("tbody", {}, itens.slice(0, 200).map(function (it) {
        return el("tr", {}, cols.map(function (c) { return el("td", { class: c === "teor" ? "ip-teor" : "", text: String(it[c] == null ? "" : it[c]) }); }));
      }))
    ]);
    sec.appendChild(el("div", { style: "overflow:auto" }, [tab]));
    if (d.importacao_id) {
      sec.appendChild(el("button", { class: "ip-btn s", text: "Baixar CSV para importar", on: { click: function () { baixarCsv(d.importacao_id); } } }));
      if (r.destino) {
        sec.appendChild(el("button", { class: "ip-btn", text: "Enviar para a Agenda / Processos", on: { click: function () { enviarPrevia(r); } } }));
      }
    }
    return sec;
  }

  /* ------------------------------------------------------------ envio aos modulos (previa antes de gravar) */
  function enviarPrevia(r) {
    var id = r.dados.importacao_id, destino = r.destino;
    R.api(API + "/importacoes/" + id + "/enviar", { method: "POST", body: { destino: destino, confirmar: false } }).then(function (p) {
      estado.envio = { previa: p, importacaoId: id, destino: destino };
      msg("Prévia pronta. Nada foi gravado ainda: confira e confirme.");
    }).catch(function (e) { msg(e.message, true); });
  }

  function confirmarEnvio() {
    var e = estado.envio;
    if (!e) return;
    R.api(API + "/importacoes/" + e.importacaoId + "/enviar", { method: "POST", body: { destino: e.destino, confirmar: true } }).then(function (p) {
      estado.envio = null;
      if (e.destino === "agenda") {
        msg("Agenda: " + p.criados + " criado(s), " + p.duplicados + " já existiam.");
      } else {
        msg("Processos: " + p.novas + " novo(s), " + (p.ja_cadastradas || []).length + " já cadastrado(s).");
      }
    }).catch(function (err) { msg(err.message, true); });
  }

  function cancelarEnvio() {
    estado.envio = null;
    desenhar();
  }

  function tabelaSimples(rows) {
    var cols = rows.length ? Object.keys(rows[0]) : [];
    return el("div", { style: "overflow:auto" }, [el("table", { class: "ip-tab" }, [
      el("thead", {}, [el("tr", {}, cols.map(function (c) { return el("th", { text: c }); }))]),
      el("tbody", {}, rows.slice(0, 300).map(function (row) {
        return el("tr", {}, cols.map(function (c) { return el("td", { text: String(row[c] == null ? "" : row[c]) }); }));
      }))
    ])]);
  }

  function secaoEnvio() {
    var e = estado.envio, p = e.previa, agenda = e.destino === "agenda";
    var sec = el("section", { class: "ip-card", style: "margin-top:18px" }, [
      el("h3", { text: "Prévia: enviar para " + (agenda ? "a Agenda" : "Processos") })
    ]);
    var erros = p.erros || [], ja = p.ja_cadastradas || [];
    if (agenda) {
      sec.appendChild(el("p", { class: "ip-lin", text: p.total_validas + " pronto(s) para gravar; " + erros.length + " com erro ou pendente(s)." }));
    } else {
      sec.appendChild(el("p", { class: "ip-lin", text: (p.novas || 0) + " nova(s); " + ja.length + " já cadastrada(s); " + erros.length + " com erro." }));
    }
    sec.appendChild(el("p", { class: "ip-nota", text: "Prévia: nada foi gravado ainda." }));
    if (agenda && p.validas && p.validas.length) {
      sec.appendChild(el("p", { class: "ip-nota", text: "Serão gravados:" }));
      sec.appendChild(tabelaSimples(p.validas));
    }
    if (ja.length) {
      sec.appendChild(el("p", { class: "ip-nota", text: "Já cadastrados (não serão gravados de novo):" }));
      sec.appendChild(tabelaSimples(ja));
    }
    if (erros.length) {
      sec.appendChild(el("p", { class: "ip-nota", text: "Não serão gravados (conferir no Notion/LegalMail):" }));
      sec.appendChild(tabelaSimples(erros));
    }
    var podeGravar = agenda ? p.total_validas > 0 : (p.novas || 0) > 0;
    var confirmar = el("button", { class: "ip-btn", text: "Confirmar gravação", on: { click: function () {
      confirmar.disabled = true; confirmarEnvio();
    } } });
    confirmar.disabled = !podeGravar;
    sec.appendChild(el("div", {}, [confirmar, el("button", { class: "ip-btn s", text: "Cancelar", on: { click: cancelarEnvio } })]));
    return sec;
  }

  function baixarCsv(id) {
    R.baixar(API + "/importacoes/" + id + "/csv", "importacao_" + id + ".csv").catch(function (e) { msg(e.message, true); });
  }

  function historico() {
    var sec = el("section", { class: "ip-card", style: "margin-top:18px" }, [el("h3", { text: "Histórico de importações" })]);
    R.api(API + "/importacoes").then(function (d) {
      if (!d.importacoes.length) { sec.appendChild(el("p", { class: "ip-nota", text: "Nenhuma importação ainda." })); return; }
      sec.appendChild(el("table", { class: "ip-tab" }, [
        el("thead", {}, [el("tr", {}, ["Data", "Conector", "Tipo", "Modo", "Itens", "CSV"].map(function (h) { return el("th", { text: h }); }))]),
        el("tbody", {}, d.importacoes.map(function (x) {
          return el("tr", {}, [
            el("td", { text: (x.criado_em || "").replace("T", " ").slice(0, 16) }),
            el("td", { text: x.conector }), el("td", { text: x.tipo }), el("td", { text: x.modo }),
            el("td", { text: String(x.total) }),
            el("td", {}, [el("button", { class: "ip-btn s", text: "CSV", on: { click: function () { baixarCsv(x.id); } } })])
          ]);
        }))
      ]));
    }).catch(function (e) { sec.appendChild(el("p", { class: "ip-msg erro", text: e.message })); });
    return sec;
  }

  function desenhar() {
    var raiz = estado.raiz;
    if (!raiz) return;
    raiz.innerHTML = "";
    raiz.appendChild(el("h1", { text: "Integrações" }));
    raiz.appendChild(el("p", { class: "ip-sub", text: "Dados das ferramentas da Faya (Notion, Tramitação Inteligente, LegalMail). Sem token, os conectores rodam em modo simulado com dados de exemplo." }));
    if (estado.msg) raiz.appendChild(el("div", { class: "ip-msg" + (estado.msg.tipo === "erro" ? " erro" : ""), text: estado.msg.texto }));
    if (estado.status) {
      var grid = el("div", { class: "ip-grid" });
      estado.status.conectores.forEach(function (c) { grid.appendChild(cardConector(c)); });
      grid.appendChild(cardNotion());
      grid.appendChild(cardLegalmail());
      raiz.appendChild(grid);
    }
    var res = tabelaResultado(estado.resultado);
    if (res) raiz.appendChild(res);
    if (estado.envio) raiz.appendChild(secaoEnvio());
    raiz.appendChild(historico());
  }

  /* ------------------------------------------------------------ partida */
  injetarCss();
  R.vigiar(function () {
    try { sincronizar(); } catch (e) { if (window.console) console.warn("[integracoes-prev]", e); }
  });
  window.ESCIntegracoesPrev = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
