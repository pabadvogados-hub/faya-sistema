/* Modulo "Processos e RPVs" da Faya Barreiros (tela /processos-prev, duas abas).
   1. Processos: lista com busca, filtros de tribunal e parceiro, novo/editar/excluir (mascara CNJ),
      importacao CSV com previa e modelo para baixar.
   2. RPVs e precatorios: KPIs (a receber, valor conhecido, a conferir, ja pagos, honorario previsto),
      filtro por etapa, marcar pago, previsao de pagamento (prazo por tipo), importacao CSV.
   Item "Processos e RPVs" no menu lateral, logo depois de "Clientes e Processos".
   Recebe a query da tela INSS (origem, cliente, beneficio, nb, protocolo...) e abre o formulario
   de novo processo preenchido. A rota nao existe no bundle: a tela e montada sobre a area de conteudo.
   Depende de advp-base.js (window.ESCR). Nao mexe no bundle. Sem emoji: icones pelo ico(). */
(function () {
  "use strict";
  if (window.__escProcessosPrev || !window.ESCR) return;
  window.__escProcessosPrev = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/processos-prev", ROTA = "/processos-prev";

  /* query da tela INSS: lida na carga do script (o bundle pode reescrever a URL depois) */
  var pedidoInicial = (function () {
    try {
      if (location.pathname !== ROTA) return null;
      var q = new URLSearchParams(location.search), o = {}, achou = false;
      q.forEach(function (v, k) { o[k] = v; achou = true; });
      if (achou) history.replaceState(history.state, "", ROTA);
      return achou ? o : null;
    } catch (e) { return null; }
  })();

  /* Cores: so os codigos da paleta da Dra. Faya (PALETA_FAYA.md), claro e escuro, pelo [data-tema] do sistema. */
  var CSS = ".ppr-tela{--ppr-fg:#F2E8EA;--ppr-muted:#B3A2A7;--ppr-line:#3A2D32;--ppr-panel:#211A1D;--ppr-bordo:#D2677F;--ppr-bordo-2:#E08297;--ppr-bordo-soft:#3A1F28;--ppr-ouro:#D9B45A;--ppr-ouro-soft:#3A3120;--ppr-ok:#7CC49B;--ppr-ok-soft:#1E3327;--ppr-warn:#E3AE62;--ppr-warn-soft:#3B2D17;--ppr-bad:#F08A90;--ppr-bad-soft:#3D1D22;--ppr-on-bordo:#FBF1E4;flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--ppr-fg)}\n" +
    "[data-tema=\"claro\"] .ppr-tela{--ppr-fg:#2A1A1E;--ppr-muted:#6F5E63;--ppr-line:#E3DADC;--ppr-panel:#FFFFFF;--ppr-bordo:#7A1F35;--ppr-bordo-2:#9A2E48;--ppr-bordo-soft:#F1E3E7;--ppr-ouro:#A67C1E;--ppr-ouro-soft:#F4EAD2;--ppr-ok:#2F6B4A;--ppr-ok-soft:#DDEEE4;--ppr-warn:#9A5B0C;--ppr-warn-soft:#F8E9CF;--ppr-bad:#A3262F;--ppr-bad-soft:#F7E0E1;--ppr-on-bordo:#FBF1E4}\n" +
    ".ppr-tela .ppr-mono{font-family:\"JetBrains Mono\",ui-monospace,SFMono-Regular,Consolas,\"Liberation Mono\",monospace;font-variant-numeric:tabular-nums}\n" +
    ".ppr-cab{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px 24px;margin-bottom:6px}\n" +
    ".ppr-cab h1{font-family:Newsreader,Georgia,serif;font-weight:500;font-size:24px;line-height:1.2;margin:0;color:var(--ppr-fg)}\n" +
    ".ppr-cab p{margin:6px 0 0;font-size:13.5px;line-height:1.5;color:var(--ppr-muted);max-width:72ch}\n" +
    ".ppr-abas{margin:16px 0 4px}\n" +
    ".ppr-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0 6px}\n" +
    ".ppr-busca{flex:1 1 240px;max-width:380px;min-width:0}\n" +
    ".ppr-sel{flex:0 1 210px;min-width:0}\n" +
    ".ppr-fim{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap}\n" +
    ".ppr-contagem{font-size:12.5px;color:var(--ppr-muted);margin:4px 0 10px}\n" +
    ".ppr-kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:14px 0 4px}\n" +
    ".ppr-kpi{position:relative;display:grid;gap:4px;align-content:start;padding:12px 14px 12px 16px;border-radius:14px;border:1px solid var(--ppr-line);background:var(--ppr-panel);min-width:0;overflow:hidden}\n" +
    ".ppr-kpi::before{content:\"\";position:absolute;left:0;top:10px;bottom:10px;width:3px;border-radius:2px;background:var(--ppr-ouro)}\n" +
    ".ppr-kpi.ppr-kpi-alerta{background:var(--ppr-bad-soft)}\n" +
    ".ppr-kpi.ppr-kpi-alerta::before{background:var(--ppr-bad)}\n" +
    ".ppr-kpi .ry-rot{margin:0;font-size:10.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--ppr-muted)}\n" +
    ".ppr-kpi-v{font-family:\"JetBrains Mono\",ui-monospace,Consolas,monospace;font-size:20px;font-weight:700;line-height:1.15;color:var(--ppr-fg);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}\n" +
    ".ppr-kpi small{font-size:12px;color:var(--ppr-muted);line-height:1.4}\n" +
    ".ppr-chips{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0 4px}\n" +
    ".ppr-chip{appearance:none;border:1px solid var(--ppr-line);background:transparent;color:var(--ppr-muted);border-radius:999px;padding:5px 12px;font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}\n" +
    ".ppr-chip:hover{border-color:var(--ppr-ouro);color:var(--ppr-fg)}\n" +
    ".ppr-chip[aria-pressed=\"true\"]{color:var(--ppr-fg);border-color:var(--ppr-ouro);background:var(--ppr-ouro-soft)}\n" +
    ".ppr-chip:focus-visible,.ppr-tela .ry-btn:focus-visible,.ppr-tela .ry-aba:focus-visible{outline:2px solid var(--ppr-ouro);outline-offset:2px}\n" +
    ".ppr-tab-wrap{margin-top:10px;border:1px solid var(--ppr-line);border-radius:14px;background:var(--ppr-panel);overflow:hidden}\n" +
    ".ppr-tab-wrap .ry-tabela th{white-space:nowrap;color:var(--ppr-muted)}\n" +
    ".ppr-tela .ry-tabela td{color:var(--ppr-fg)}\n" +
    ".ppr-cli{font-weight:700;color:var(--ppr-fg)}\n" +
    ".ppr-sub{display:block;margin-top:2px;font-size:12px;color:var(--ppr-muted)}\n" +
    ".ppr-conf td{background:var(--ppr-bad-soft)}\n" +
    ".ppr-conf td:first-child{box-shadow:inset 4px 0 0 var(--ppr-bad)}\n" +
    ".ppr-tag-conf{display:inline-block;margin-top:4px;font-size:11px;font-weight:700;color:var(--ppr-bad)}\n" +
    ".ppr-tag{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap;border:1px solid transparent}\n" +
    ".ppr-tag-ouro{background:var(--ppr-ouro-soft);color:var(--ppr-ouro)}\n" +
    ".ppr-tag-bordo{background:var(--ppr-bordo-soft);color:var(--ppr-bordo)}\n" +
    ".ppr-tag-ok{background:var(--ppr-ok-soft);color:var(--ppr-ok)}\n" +
    ".ppr-tag-warn{background:var(--ppr-warn-soft);color:var(--ppr-warn)}\n" +
    ".ppr-tag-bad{background:var(--ppr-bad-soft);color:var(--ppr-bad)}\n" +
    ".ppr-tag-muted{background:transparent;color:var(--ppr-muted);border-color:var(--ppr-line)}\n" +
    ".ppr-acoes{white-space:nowrap;text-align:right}\n" +
    ".ppr-acoes .ry-btn{margin-left:6px}\n" +
    ".ppr-pri{background:var(--ppr-bordo);color:var(--ppr-on-bordo);border-color:transparent}\n" +
    ".ppr-pri:hover:not(:disabled){background:var(--ppr-bordo-2);color:var(--ppr-on-bordo);border-color:transparent}\n" +
    ".ppr-perigo{color:var(--ppr-bad);border-color:var(--ppr-bad)}\n" +
    ".ppr-perigo:hover:not(:disabled){background:var(--ppr-bad-soft);border-color:var(--ppr-bad)}\n" +
    ".ppr-verde{color:var(--ppr-ok);border-color:var(--ppr-ok)}\n" +
    ".ppr-verde:hover:not(:disabled){background:var(--ppr-ok-soft);border-color:var(--ppr-ok)}\n" +
    ".ppr-alerta{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border-radius:10px;border:1px solid var(--ppr-ouro);background:var(--ppr-ouro-soft);color:var(--ppr-fg);font-size:13px;line-height:1.5}\n" +
    ".ppr-alerta-bad{border-color:var(--ppr-bad);background:var(--ppr-bad-soft)}\n" +
    ".ppr-msg{min-height:18px;margin:0;font-size:12.5px;color:var(--ppr-muted)}\n" +
    ".ppr-msg.erro{color:var(--ppr-bad)}\n" +
    ".ppr-msg.ok{color:var(--ppr-ok)}\n" +
    ".ppr-form{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}\n" +
    ".ppr-form .ry-cheio{grid-column:1/-1}\n" +
    ".ppr-check{display:flex;gap:9px;align-items:center;font-size:13.5px;color:var(--ppr-fg);cursor:pointer}\n" +
    ".ppr-check input{width:18px;height:18px;accent-color:var(--ppr-ouro)}\n" +
    ".ppr-foot{display:flex;gap:8px;justify-content:flex-end;align-items:center;flex-wrap:wrap;margin-top:16px}\n" +
    ".ppr-foot .ppr-msg{margin-right:auto}\n" +
    ".ppr-dl{display:grid;grid-template-columns:minmax(0,max-content) minmax(0,1fr);gap:4px 12px;margin:8px 0 0;font-size:13px}\n" +
    ".ppr-dl dt{font-weight:700;color:var(--ppr-muted);font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;align-self:center}\n" +
    ".ppr-dl dd{margin:0;overflow-wrap:anywhere;color:var(--ppr-fg)}\n" +
    ".ppr-bloco{display:grid;gap:12px}\n" +
    ".ppr-bloco > p{margin:0;font-size:13.5px;line-height:1.55;color:var(--ppr-fg)}\n" +
    ".ppr-previsao{display:grid;grid-template-columns:minmax(0,1fr) 120px;gap:10px 14px;align-items:center;font-size:13.5px;color:var(--ppr-fg)}\n" +
    ".ppr-erros{margin:6px 0 0;padding-left:18px;font-size:13px;line-height:1.5;color:var(--ppr-fg)}\n" +
    ".ppr-resumo{display:flex;gap:8px;flex-wrap:wrap}\n" +
    ".ppr-arquivo{font-size:12.5px;color:var(--ppr-muted)}\n" +
    ".ppr-texto{min-height:150px;font-family:\"JetBrains Mono\",ui-monospace,Consolas,monospace;font-size:12.5px}\n" +
    ".ppr-vazio{display:grid;justify-items:center;gap:8px;padding:28px 12px;text-align:center;color:var(--ppr-muted);font-size:14px}\n" +
    "@media (max-width:1000px){.ppr-kpis{grid-template-columns:repeat(3,minmax(0,1fr))}}\n" +
    "@media (max-width:900px){.ppr-tela{padding:18px 16px 40px}.ppr-busca,.ppr-sel{flex:1 1 100%;max-width:none}.ppr-fim{margin-left:0}}\n" +
    "@media (max-width:700px){.ppr-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.ppr-form{grid-template-columns:minmax(0,1fr)}.ppr-cab h1{font-size:21px}}\n";

  var BRL = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  var ABAS = [["processos", "Processos", "lista"], ["rpvs", "RPVs e precatórios", "balanca"]];
  var TIPO_TOM = { g1: "ppr-tag ppr-tag-ouro", g2: "ppr-tag ppr-tag-bordo", g3: "ppr-tag ppr-tag-warn", g4: "ppr-tag ppr-tag-muted", pago: "ppr-tag ppr-tag-ok" };
  var ORIGENS_INSS = { inss_adm: "INSS administrativo" };

  var est = {
    aberta: false, raiz: null, conteudo: null, displayAnterior: "", aba: "processos",
    opc: null, corpo: null, faixa: null, pendenteReload: location.pathname === ROTA,
    prefill: pedidoInicial,
    proc: { q: "", tribunal: "", parceiro: "", dados: null, seq: 0, timer: null },
    rpv: { q: "", filtro: "aberto", dados: null, seq: 0, timer: null },
    gaveta: null, vigiaTitulo: null
  };

  /* ------------------------------------------------------------ utilitarios */
  function injetarCss() {
    if (document.getElementById("ss-ppr-estilos")) return;
    var s = el("style", { id: "ss-ppr-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }
  function brl(v) {
    if (v == null || v === "" || isNaN(Number(v))) return "–";
    return BRL.format(Number(v));
  }
  function msgErro(e) { return (e && e.message) || "Não foi possível concluir agora."; }
  function dataOuNull(v) { return v ? String(v) : null; }
  /* "12.345,67" -> 12345.67; vazio -> null; texto invalido -> NaN */
  function parseValor(s) {
    s = String(s || "").replace(/R\$/g, "").replace(/\s/g, "");
    if (!s) return null;
    if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
    var n = Number(s);
    return isFinite(n) && n >= 0 ? Math.round(n * 100) / 100 : NaN;
  }
  /* mascara CNJ NNNNNNN-DD.AAAA.J.TR.OOOO quando houver 20 digitos; senao devolve o texto limpo */
  function formatarCnj(v) {
    var t = String(v || "").trim(), d = t.replace(/\D/g, "");
    if (d.length !== 20) return t;
    return d.slice(0, 7) + "-" + d.slice(7, 9) + "." + d.slice(9, 13) + "." + d.slice(13, 14) + "." + d.slice(14, 16) + "." + d.slice(16);
  }
  var UF = ["", "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SE", "SP", "TO"];
  /* tribunal sugerido pelo segmento e pelo TR do CNJ (so dica; o servidor valida o digito) */
  function tribunalDoCnj(n) {
    var m = /^\d{7}-\d{2}\.\d{4}\.(\d)\.(\d{2})\.\d{4}$/.exec(n || "");
    if (!m) return "";
    var j = m[1], tr = Number(m[2]);
    if (j === "4" && tr >= 1 && tr <= 6) return "TRF" + tr;
    if (j === "5" && tr >= 1 && tr <= 24) return "TRT" + tr;
    if (j === "8" && tr >= 1 && tr <= 27) return "TJ" + UF[tr];
    if (j === "3") return "STJ";
    if (j === "1") return "STF";
    return "";
  }
  function datalist(id, valores) {
    return el("datalist", { id: id }, (valores || []).filter(Boolean).map(function (v) { return el("option", { value: v }); }));
  }
  function baixarTexto(nome, texto) {
    var b = new Blob(["﻿" + texto], { type: "text/csv;charset=utf-8" });
    var url = URL.createObjectURL(b), a = el("a", { href: url, download: nome });
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
  }
  function tag(txt, classe) { return el("span", { class: classe || "ppr-tag ppr-tag-ouro", text: txt }); }
  function kpi(rot, valor, sub, alerta) {
    return el("div", { class: "ppr-kpi" + (alerta ? " ppr-kpi-alerta" : "") }, [
      el("span", { class: "ry-rot", text: rot }),
      el("b", { class: "ppr-kpi-v", text: valor }),
      el("small", { text: sub })
    ]);
  }
  function dl(pares) {
    var d = el("dl", { class: "ppr-dl" });
    pares.forEach(function (p) { d.appendChild(el("dt", { text: p[0] })); d.appendChild(el("dd", { text: p[1] || "–" })); });
    return d;
  }
  function vazioBox(icone, txt) {
    return el("div", { class: "ry-vazio" }, [el("span", { html: ico(icone, 22) }), el("div", { text: txt })]);
  }
  function preencherSelect(sel, opcoes, valor) {
    sel.textContent = "";
    opcoes.forEach(function (o) { sel.appendChild(el("option", { value: o[0], text: o[1] })); });
    sel.value = valor;
    if (sel.value !== valor) sel.value = opcoes.length ? opcoes[0][0] : "";
  }

  /* ------------------------------------------------------------ menu lateral e topo */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-ppr]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-ppr]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-ppr", href: ROTA, "data-esc-ppr": "1", title: "Processos e RPVs", "aria-label": "Processos e RPVs",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("lista", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Processos e RPVs";
    }
    var casos = bar.querySelector('a.nav-item[href="/casos"]');
    if (casos) {
      if (casos.nextElementSibling !== item) casos.insertAdjacentElement("afterend", item);
    } else {
      var seps = bar.querySelectorAll(".nav-sep");
      var adm = Array.prototype.find.call(seps, function (s) { return /Administra/i.test(s.textContent); });
      if (adm) { if (adm.previousElementSibling !== item) adm.parentNode.insertBefore(item, adm); }
      else {
        var itens = bar.querySelectorAll("a.nav-item");
        var ult = itens[itens.length - 1];
        if (ult && ult.nextElementSibling !== item) ult.insertAdjacentElement("afterend", item);
      }
    }
    if (est.aberta) item.classList.add("active");
  }
  /* o topo do bundle mostra "Central" (rota desconhecida): mantem o titulo da tela */
  function tituloTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (!h1) return;
    var aplicar = function () { if (est.aberta && h1.textContent !== "Processos e RPVs") h1.textContent = "Processos e RPVs"; };
    aplicar();
    if (est.vigiaTitulo) est.vigiaTitulo.disconnect();
    est.vigiaTitulo = new MutationObserver(function () {
      if (!est.aberta) { est.vigiaTitulo.disconnect(); est.vigiaTitulo = null; return; }
      aplicar();
    });
    est.vigiaTitulo.observe(h1, { childList: true, characterData: true, subtree: true });
  }

  /* ------------------------------------------------------------ tela */
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    est.conteudo = conteudo;
    est.displayAnterior = conteudo.style.display;
    conteudo.style.display = "none";
    est.raiz = el("div", { class: "ppr-tela", "data-esc-ppr-tela": "1" });
    conteudo.parentNode.insertBefore(est.raiz, conteudo);
    est.aberta = true;
    marcarMenu(true);
    tituloTopo();
    desenhar();
    carregarOpcoes().then(function () {
      if (est.prefill) { var p = est.prefill; est.prefill = null; formProcesso(null, p); }
    }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
    return true;
  }
  function fecharTela() {
    if (est.gaveta) { var g = est.gaveta; est.gaveta = null; g.fechar(); }
    clearTimeout(est.proc.timer); clearTimeout(est.rpv.timer);
    if (est.raiz) est.raiz.remove();
    if (est.conteudo) est.conteudo.style.display = est.displayAnterior;
    est.raiz = null; est.conteudo = null; est.aberta = false; est.corpo = null;
    marcarMenu(false);
  }
  /* roda a cada mudanca de tela (advp-base): abre, fecha ou mantem a tela de /processos-prev */
  function sincronizar() {
    var p = location.pathname;
    if (p === ROTA) {
      if (!R.token()) { if (est.aberta) fecharTela(); return; }
      if (est.aberta && (!est.raiz || !est.raiz.isConnected || !est.conteudo || !est.conteudo.isConnected)) {
        est.aberta = false; est.raiz = null; est.conteudo = null;
      }
      if (!est.aberta) abrirTela();
      else if (est.conteudo.style.display !== "none") est.conteudo.style.display = "none";
      marcarMenu(true);
      return;
    }
    /* recarga em /processos-prev: o bundle manda para "/"; volta o endereco e mantem a tela */
    if (p === "/" && est.pendenteReload) {
      est.pendenteReload = false;
      history.replaceState(history.state, "", ROTA);
      return;
    }
    est.pendenteReload = false;
    if (est.aberta) fecharTela();
  }

  function desenhar() {
    var raiz = est.raiz;
    if (!raiz) return;
    raiz.innerHTML = "";
    raiz.appendChild(el("header", { class: "ppr-cab" }, [
      el("div", {}, [
        el("h1", { text: "Processos e RPVs" }),
        el("p", { text: "Processos protocolados e recebíveis de RPV e precatórios da Faya Barreiros. Os dados ficam só nesta tela." })
      ])
    ]));
    var abas = el("div", { class: "ry-abas ppr-abas", role: "tablist" });
    ABAS.forEach(function (a) {
      abas.appendChild(el("button", {
        type: "button", class: "ry-aba", role: "tab", "data-aba": a[0],
        "aria-selected": String(est.aba === a[0]),
        on: { click: function () { mostrarAba(a[0]); } }
      }, [el("span", { html: ico(a[2], 15) }), el("span", { text: " " + a[1] })]));
    });
    raiz.appendChild(abas);
    est.corpo = el("div", { class: "ppr-corpo" });
    raiz.appendChild(est.corpo);
    mostrarAba(est.aba);
  }
  function mostrarAba(k) {
    est.aba = k;
    if (!est.raiz) return;
    est.raiz.querySelectorAll("[data-aba]").forEach(function (b) {
      b.setAttribute("aria-selected", String(b.getAttribute("data-aba") === k));
    });
    est.corpo.textContent = "";
    if (k === "processos") desenharProcessos(); else desenharRpvs();
  }
  function carregarOpcoes() {
    return R.api(API + "/opcoes").then(function (o) { est.opc = o; return o; });
  }
  /* ------------------------------------------------------------ aba Processos */
  function desenharProcessos() {
    var P = est.proc;
    var busca = el("input", { class: "ry-inp ppr-busca", type: "search", placeholder: "Buscar cliente, número, parceiro, benefício ou fase",
      value: P.q, "aria-label": "Buscar processos" });
    busca.addEventListener("input", function () {
      P.q = busca.value;
      clearTimeout(P.timer);
      P.timer = setTimeout(carregarProcessos, 250);
    });
    var selTrib = el("select", { class: "ry-inp ppr-sel", "aria-label": "Filtrar por tribunal" });
    var selParc = el("select", { class: "ry-inp ppr-sel", "aria-label": "Filtrar por parceiro" });
    selTrib.addEventListener("change", function () { P.tribunal = selTrib.value; carregarProcessos(); });
    selParc.addEventListener("change", function () { P.parceiro = selParc.value; carregarProcessos(); });
    est.proc.selTrib = selTrib; est.proc.selParc = selParc;
    est.proc.contagem = el("div", { class: "ppr-contagem", "aria-live": "polite" });
    est.proc.faixa = el("div", { class: "ppr-faixa" });
    est.proc.tabela = el("div", { class: "ppr-tab-wrap" });
    est.corpo.appendChild(el("div", { class: "ppr-bar" }, [
      busca, selTrib, selParc,
      el("div", { class: "ppr-fim" }, [
        R.botao("Importar CSV", "doc", "ry-peq", function () { importar("processos"); }),
        R.botao("Novo processo", "mais", "ppr-pri", function () { formProcesso(null, null); })
      ])
    ]));
    est.corpo.appendChild(est.proc.contagem);
    est.corpo.appendChild(est.proc.faixa);
    est.corpo.appendChild(est.proc.tabela);
    carregarProcessos();
  }
  function preencherFiltrosProcesso(j) {
    var P = est.proc;
    var trib = [["", "Todos os tribunais"]].concat((j.tribunais || []).map(function (t) { return [t, t]; }));
    var parc = [["", "Todos os parceiros"], ["__sem", "Sem parceiro"]].concat((j.parceiros || []).map(function (p) { return [p, p]; }));
    var tribAtual = trib.some(function (o) { return o[0] === P.tribunal; }) ? P.tribunal : "";
    var parcAtual = parc.some(function (o) { return o[0] === P.parceiro; }) ? P.parceiro : "";
    P.tribunal = tribAtual; P.parceiro = parcAtual;
    preencherSelect(P.selTrib, trib, tribAtual);
    preencherSelect(P.selParc, parc, parcAtual);
  }
  function carregarProcessos() {
    var P = est.proc, seq = ++P.seq;
    if (!est.corpo || est.aba !== "processos") return;
    var qs = new URLSearchParams();
    if (P.q.trim()) qs.set("q", P.q.trim());
    if (P.tribunal) qs.set("tribunal", P.tribunal);
    if (P.parceiro) qs.set("parceiro", P.parceiro);
    if (!P.dados) P.tabela.appendChild(el("div", { class: "ry-carregando", text: "Carregando os processos…" }));
    R.api(API + "/processos?" + qs.toString()).then(function (j) {
      if (seq !== P.seq || est.aba !== "processos") return;
      P.dados = j;
      preencherFiltrosProcesso(j);
      P.contagem.textContent = j.total
        ? j.total + (j.total === 1 ? " processo" : " processos") + " · " + j.com_parceiro + " com parceiro" +
          (j.itens.length !== j.total ? " · " + j.itens.length + " exibidos" : "")
        : "Nenhum processo cadastrado";
      P.faixa.textContent = "";
      renderTabelaProcessos(j);
    }).catch(function (e) {
      if (seq !== P.seq) return;
      P.tabela.textContent = "";
      P.faixa.textContent = "";
      P.faixa.appendChild(el("div", { class: "ppr-alerta ppr-alerta-bad", text: msgErro(e) }));
    });
  }
  function renderTabelaProcessos(j) {
    var P = est.proc;
    P.tabela.textContent = "";
    if (!j.total) {
      P.tabela.appendChild(el("div", { class: "ry-vazio" }, [
        el("b", { text: "Nenhum processo ainda" }),
        el("div", { text: "Clique em Novo processo para cadastrar o primeiro, ou importe uma planilha." })
      ]));
      return;
    }
    if (!j.itens.length) { P.tabela.appendChild(vazioBox("lupa", "Nenhum processo com esse filtro.")); return; }
    var corpo = el("tbody");
    j.itens.forEach(function (p) {
      corpo.appendChild(el("tr", {}, [
        el("td", {}, [el("span", { class: "ppr-cli", text: p.cliente }), p.fase ? el("span", { class: "ppr-sub", text: p.fase }) : null]),
        el("td", { class: "ry-num ppr-mono", text: p.numero }),
        el("td", {}, [tag(p.tribunal)]),
        el("td", { class: "ry-num", text: R.dataBR(p.protocolado_em) || "–" }),
        el("td", { text: p.parceiro || "–" }),
        el("td", { text: p.beneficio || "–" }),
        el("td", { class: "ppr-acoes" }, [
          p.link_autos ? el("a", { class: "ry-btn ry-peq", href: p.link_autos, target: "_blank", rel: "noopener", text: "Autos" }) : null,
          el("button", { type: "button", class: "ry-btn ry-peq", text: "Editar", on: { click: function () { formProcesso(p, null); } } }),
          el("button", { type: "button", class: "ry-btn ry-peq ppr-perigo", text: "Excluir", on: { click: function () { excluirProcesso(p); } } })
        ])
      ]));
    });
    P.tabela.appendChild(el("div", { class: "ry-rolar" }, [el("table", { class: "ry-tabela" }, [
      el("thead", {}, [el("tr", {}, ["Cliente", "Número", "Tribunal", "Protocolado em", "Parceiro", "Benefício", ""].map(function (t) {
        return el("th", { text: t });
      }))]),
      corpo
    ])]));
  }
  function excluirProcesso(p) {
    if (!window.confirm("Excluir o processo de " + p.cliente + " (" + p.numero + ")? Não tem volta.")) return;
    R.api(API + "/processos/" + p.id, { method: "DELETE" }).then(function () {
      R.aviso("Processo excluído.");
      carregarProcessos();
    }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
  }
  function formProcesso(p, pre) {
    var ed = p || null, base = p || {}, pr = pre || {};
    var c = {
      cliente: el("input", { class: "ry-inp", type: "text", maxlength: "200", value: base.cliente || pr.cliente || "" }),
      numero: el("input", { class: "ry-inp ppr-mono", type: "text", maxlength: "60", placeholder: "0000000-00.0000.0.00.0000", value: base.numero || "" }),
      tribunal: el("input", { class: "ry-inp", type: "text", maxlength: "40", list: "ppr-dl-trib", value: base.tribunal || "" }),
      protocolo: el("input", { class: "ry-inp", type: "date", value: base.protocolado_em || "" }),
      parceiro: el("input", { class: "ry-inp", type: "text", maxlength: "200", list: "ppr-dl-parc", value: base.parceiro || "" }),
      beneficio: el("input", { class: "ry-inp", type: "text", maxlength: "200", value: base.beneficio || pr.beneficio || "" }),
      fase: el("input", { class: "ry-inp", type: "text", maxlength: "120", value: base.fase || "" }),
      link: el("input", { class: "ry-inp", type: "url", maxlength: "600", placeholder: "https://", value: base.link_autos || "" })
    };
    var dica = el("small", { class: "ry-ajuda" });
    var msg = el("p", { class: "ppr-msg", role: "status" });
    c.numero.addEventListener("blur", function () {
      c.numero.value = formatarCnj(c.numero.value);
      var t = tribunalDoCnj(c.numero.value);
      dica.className = "ry-ajuda";
      dica.textContent = "";
      if (!c.numero.value) return;
      if (t) {
        dica.textContent = "Tribunal pelo número: " + t;
        if (!c.tribunal.value.trim()) c.tribunal.value = t;
      } else if (!/^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$/.test(c.numero.value)) {
        dica.className = "ry-ajuda"; dica.style.color = "var(--ppr-warn)";
        dica.textContent = "Fora do padrão CNJ. Confira o número (processos de conselho ou número próprio são aceitos).";
      }
    });
    var salvar = R.botao(ed ? "Salvar alterações" : "Salvar processo", "check", "ppr-pri", function () { gravar(); });
    function gravar() {
      var body = {
        cliente: c.cliente.value.trim(), numero: c.numero.value.trim(), tribunal: c.tribunal.value.trim(),
        protocolado_em: dataOuNull(c.protocolo.value), parceiro: c.parceiro.value.trim(), beneficio: c.beneficio.value.trim(),
        fase: c.fase.value.trim(), link_autos: c.link.value.trim()
      };
      if (!body.cliente || !body.numero || !body.tribunal) {
        msg.className = "ppr-msg erro"; msg.textContent = "Preencha cliente, número do processo e tribunal.";
        return;
      }
      salvar.disabled = true; msg.className = "ppr-msg"; msg.textContent = "Salvando…";
      R.api(ed ? API + "/processos/" + ed.id : API + "/processos", { method: ed ? "PUT" : "POST", body: body }).then(function () {
        R.aviso("Processo salvo.");
        if (est.gaveta) { est.gaveta.fechar(); }
        carregarProcessos();
      }).catch(function (e) {
        msg.className = "ppr-msg erro"; msg.textContent = msgErro(e);
        salvar.disabled = false;
      });
    }
    var corpoForm = el("div", { class: "ppr-bloco" });
    if (pr && (pr.origem || pr.nb || pr.protocolo || pr.indeferimento || pr.recurso_prazo)) {
      corpoForm.appendChild(el("div", { class: "ppr-alerta", html: ico("doc", 16) }));
      corpoForm.lastChild.appendChild(el("div", {}, [
        el("b", { text: "Veio do " + (ORIGENS_INSS[pr.origem] || pr.origem || "outra tela") + ". " }),
        el("span", { text: "Confira os dados abaixo e complete o número do processo judicial, que não vem do INSS." }),
        dl([
          ["NB", pr.nb], ["Protocolo INSS", pr.protocolo],
          ["Ciência do indeferimento", pr.indeferimento], ["Prazo do recurso", pr.recurso_prazo]
        ])
      ]));
    }
    corpoForm.appendChild(el("div", { class: "ppr-form" }, [
      R.campo("Cliente", c.cliente, null, true),
      R.campo("Número do processo", c.numero, "Padrão CNJ: a máscara é aplicada ao sair do campo."),
      R.campo("Tribunal", c.tribunal, "Escolha da lista ou digite (ex.: TJBA, TRF1, CRPS)."),
      R.campo("Protocolado em", c.protocolo),
      R.campo("Parceiro", c.parceiro, "Deixe em branco se o caso não é de parceria.", false),
      R.campo("Benefício / assunto", c.beneficio),
      R.campo("Fase", c.fase),
      R.campo("Link dos autos", c.link, "Opcional. Começa com https://", false),
      el("div", { class: "ry-cheio" }, [dica]),
      datalist("ppr-dl-trib", (est.opc && est.opc.tribunais) || []),
      datalist("ppr-dl-parc", est.proc.dados ? est.proc.dados.parceiros : [])
    ]));
    corpoForm.appendChild(el("div", { class: "ppr-foot" }, [msg,
      R.botao("Cancelar", null, "", function () { est.gaveta && est.gaveta.fechar(); }), salvar]));
    abrirGaveta(ed ? "Editar processo" : "Novo processo", ed ? (ed.numero || "") : "Cadastro de processo protocolado", corpoForm, c.cliente);
  }

  /* ------------------------------------------------------------ aba RPVs */
  function desenharRpvs() {
    var V = est.rpv;
    var busca = el("input", { class: "ry-inp ppr-busca", type: "search", placeholder: "Buscar cliente, número, origem, situação ou próximo passo",
      value: V.q, "aria-label": "Buscar RPVs e precatórios" });
    busca.addEventListener("input", function () {
      V.q = busca.value;
      clearTimeout(V.timer);
      V.timer = setTimeout(carregarRpvs, 250);
    });
    V.chips = el("div", { class: "ppr-chips", role: "group", "aria-label": "Filtrar por etapa" });
    V.kpis = el("div", { class: "ppr-kpis" });
    V.contagem = el("div", { class: "ppr-contagem", "aria-live": "polite" });
    V.faixa = el("div", { class: "ppr-faixa" });
    V.tabela = el("div", { class: "ppr-tab-wrap" });
    est.corpo.appendChild(V.kpis);
    est.corpo.appendChild(el("div", { class: "ppr-bar" }, [
      busca,
      el("div", { class: "ppr-fim" }, [
        R.botao("Previsão de pagamento", "calendario", "ry-peq", abrirPrevisao),
        R.botao("Importar CSV", "doc", "ry-peq", function () { importar("rpvs"); }),
        R.botao("Novo caso", "mais", "ppr-pri", function () { formRpv(null); })
      ])
    ]));
    est.corpo.appendChild(V.chips);
    est.corpo.appendChild(V.contagem);
    est.corpo.appendChild(V.faixa);
    est.corpo.appendChild(V.tabela);
    desenharChips();
    carregarRpvs();
  }
  function desenharChips() {
    var V = est.rpv;
    if (!V.chips || !est.opc) return;
    V.chips.textContent = "";
    var opcoes = [["aberto", "Em aberto"]].concat(est.opc.etapas.map(function (e) { return [e.id, e.nome]; }), [["todos", "Todos"]]);
    opcoes.forEach(function (o) {
      V.chips.appendChild(el("button", {
        type: "button", class: "ppr-chip", "aria-pressed": String(V.filtro === o[0]), text: o[1],
        on: { click: function () { V.filtro = o[0]; desenharChips(); carregarRpvs(); } }
      }));
    });
  }
  function carregarRpvs() {
    var V = est.rpv, seq = ++V.seq;
    if (!est.corpo || est.aba !== "rpvs" || !V.tabela) return;
    var qs = new URLSearchParams();
    if (V.q.trim()) qs.set("q", V.q.trim());
    qs.set("filtro", V.filtro);
    if (!V.dados) V.tabela.appendChild(el("div", { class: "ry-carregando", text: "Carregando os casos…" }));
    R.api(API + "/rpvs?" + qs.toString()).then(function (j) {
      if (seq !== V.seq || est.aba !== "rpvs") return;
      V.dados = j;
      if (!est.opc) carregarOpcoes().then(desenharChips);
      renderKpis(j.kpis);
      V.contagem.textContent = j.total
        ? j.itens.length + (j.itens.length === 1 ? " caso exibido" : " casos exibidos") + " de " + j.total
        : "Nenhum caso cadastrado";
      V.faixa.textContent = "";
      renderTabelaRpvs(j);
    }).catch(function (e) {
      if (seq !== V.seq) return;
      V.tabela.textContent = "";
      V.faixa.textContent = "";
      V.faixa.appendChild(el("div", { class: "ppr-alerta ppr-alerta-bad", text: msgErro(e) }));
    });
  }
  function renderKpis(k) {
    var V = est.rpv;
    V.kpis.textContent = "";
    V.kpis.appendChild(kpi("A receber", String(k.abertos), "casos em aberto"));
    V.kpis.appendChild(kpi("Valor conhecido", brl(k.valor_abertos), k.sem_valor_abertos ? k.sem_valor_abertos + " sem valor informado" : "todos com valor"));
    V.kpis.appendChild(kpi("A conferir", String(k.a_conferir), k.a_conferir ? "marcados em vermelho na lista" : "nada pendente", k.a_conferir > 0));
    V.kpis.appendChild(kpi("Já pagos", String(k.pagos), brl(k.valor_pago) + " recebidos"));
    V.kpis.appendChild(kpi("Honorário previsto", brl(k.honorario_previsto), "sobre os casos em aberto"));
  }
  function renderTabelaRpvs(j) {
    var V = est.rpv;
    V.tabela.textContent = "";
    if (!j.total) {
      V.tabela.appendChild(el("div", { class: "ry-vazio" }, [
        el("b", { text: "Nenhum caso ainda" }),
        el("div", { text: "Use Novo caso para incluir o primeiro, ou importe uma planilha." })
      ]));
      return;
    }
    if (!j.itens.length) { V.tabela.appendChild(vazioBox("lupa", "Nenhum caso com esse filtro.")); return; }
    var corpo = el("tbody");
    j.itens.forEach(function (x) {
      var pago = x.etapa === "pago";
      var previsao = pago ? "Pago em " + (R.dataBR(x.pago_em) || "–") : (x.previsao ? R.dataBR(x.previsao) : "–");
      var previsaoSub = pago ? "" : (x.previsao ? (x.previsao_automatica ? "automática" : "manual") : "informe a data-base");
      var acoes = [];
      if (!pago) acoes.push(el("button", { type: "button", class: "ry-btn ry-peq ppr-verde", text: "Marcar pago", on: { click: function () { marcarPago(x); } } }));
      acoes.push(el("button", { type: "button", class: "ry-btn ry-peq", text: "Editar", on: { click: function () { formRpv(x); } } }));
      acoes.push(el("button", { type: "button", class: "ry-btn ry-peq ppr-perigo", text: "Excluir", on: { click: function () { excluirRpv(x); } } }));
      corpo.appendChild(el("tr", { class: (x.conferir ? "ppr-conf " : "") + (pago ? "ppr-pago" : "") }, [
        el("td", {}, [
          el("span", { class: "ppr-cli", text: x.cliente }),
          el("span", { class: "ppr-sub", text: x.origem || "" }),
          x.conferir ? el("span", { class: "ppr-tag-conf", text: "A conferir" }) : null
        ]),
        el("td", { class: "ry-num ppr-mono", text: x.numero || "–" }),
        el("td", { text: x.tipo }),
        el("td", {}, [tag(x.etapa_nome, TIPO_TOM[x.etapa] || "ppr-tag ppr-tag-muted")]),
        el("td", { class: "ry-num", text: brl(x.valor) }),
        el("td", {}, [el("span", { text: x.situacao || "–" }), el("span", { class: "ppr-sub", text: x.proximo || "" })]),
        el("td", { class: "ry-num", text: R.dataBR(x.data_doc) || "–" }),
        el("td", { class: "ry-num" }, [el("span", { text: previsao }), previsaoSub ? el("span", { class: "ppr-sub", text: previsaoSub }) : null]),
        el("td", { class: "ry-num" }, [
          el("span", { text: x.honorario != null ? brl(x.honorario) : "–" }),
          x.honorario_pct != null ? el("span", { class: "ppr-sub", text: x.honorario_pct + "%" }) : null
        ]),
        el("td", { class: "ppr-acoes" }, acoes)
      ]));
    });
    V.tabela.appendChild(el("div", { class: "ry-rolar" }, [el("table", { class: "ry-tabela" }, [
      el("thead", {}, [el("tr", {}, ["Cliente", "Nº do processo", "Tipo", "Etapa", "Valor", "Situação / próximo passo", "Último doc.", "Previsão", "Honorário", ""].map(function (t) {
        return el("th", { text: t });
      }))]),
      corpo
    ])]));
  }
  function marcarPago(x) {
    if (!window.confirm("Marcar o caso de " + x.cliente + " como pago na data de hoje?")) return;
    R.api(API + "/rpvs/" + x.id + "/pagar", { method: "POST" }).then(function () {
      R.aviso("Caso marcado como pago.");
      carregarRpvs();
    }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
  }
  function excluirRpv(x) {
    if (!window.confirm("Excluir o caso de " + x.cliente + "? Não tem volta.")) return;
    R.api(API + "/rpvs/" + x.id, { method: "DELETE" }).then(function () {
      R.aviso("Caso excluído.");
      carregarRpvs();
    }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
  }
  function formRpv(x) {
    var ed = x || null, base = x || {}, O = est.opc || { tipos: [], etapas: [], pastas: [] };
    var origens = est.rpv.dados ? est.rpv.dados.origens : [];
    var c = {
      cliente: el("input", { class: "ry-inp", type: "text", maxlength: "200", value: base.cliente || "" }),
      numero: el("input", { class: "ry-inp ppr-mono", type: "text", maxlength: "60", placeholder: "Em branco vira [CONFERIR]", value: base.numero && base.numero !== "[CONFERIR]" ? base.numero : "" }),
      origem: el("input", { class: "ry-inp", type: "text", maxlength: "120", list: "ppr-dl-origem", value: base.origem || "" }),
      situacao: el("input", { class: "ry-inp", type: "text", maxlength: "300", value: base.situacao || "" }),
      proximo: el("input", { class: "ry-inp", type: "text", maxlength: "300", value: base.proximo || "" }),
      valor: el("input", { class: "ry-inp", type: "text", placeholder: "12.345,67", value: base.valor != null ? Number(base.valor).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "" }),
      data_doc: el("input", { class: "ry-inp", type: "date", value: base.data_doc || "" }),
      conferido: el("input", { class: "ry-inp", type: "date", value: base.conferido_em || "" }),
      honorario: el("input", { class: "ry-inp", type: "number", min: "0", max: "100", step: "0.5", value: base.honorario_pct != null ? String(base.honorario_pct) : "" }),
      previsao: el("input", { class: "ry-inp", type: "date", value: base.previsao_manual || "" }),
      tipo: el("select", { class: "ry-inp" }),
      etapa: el("select", { class: "ry-inp" }),
      pasta: el("select", { class: "ry-inp" }),
      conferir: el("input", { type: "checkbox", checked: !!base.conferir })
    };
    preencherSelect(c.tipo, O.tipos.map(function (t) { return [t, t]; }), base.tipo || "RPV");
    preencherSelect(c.etapa, O.etapas.map(function (e) { return [e.id, e.nome]; }), base.etapa || "g3");
    preencherSelect(c.pasta, O.pastas.map(function (p) { return [p, p]; }), base.pasta || "Em andamento");
    var msg = el("p", { class: "ppr-msg", role: "status" });
    var salvar = R.botao(ed ? "Salvar alterações" : "Salvar caso", "check", "ppr-pri", function () { gravar(); });
    function gravar() {
      var valor = parseValor(c.valor.value);
      if (Number.isNaN(valor)) { msg.className = "ppr-msg erro"; msg.textContent = "Valor inválido. Use o formato 12.345,67 ou deixe em branco."; return; }
      var hon = c.honorario.value === "" ? null : Number(c.honorario.value);
      if (hon != null && (!isFinite(hon) || hon < 0 || hon > 100)) { msg.className = "ppr-msg erro"; msg.textContent = "Honorário deve ficar entre 0 e 100%."; return; }
      if (!c.cliente.value.trim()) { msg.className = "ppr-msg erro"; msg.textContent = "Informe o nome do cliente."; return; }
      var body = {
        cliente: c.cliente.value.trim(), numero: formatarCnj(c.numero.value), origem: c.origem.value.trim(),
        tipo: c.tipo.value, etapa: c.etapa.value, valor: valor, pasta: c.pasta.value,
        data_doc: dataOuNull(c.data_doc.value), situacao: c.situacao.value.trim(),
        conferido_em: dataOuNull(c.conferido.value), proximo: c.proximo.value.trim(),
        conferir: c.conferir.checked, honorario_pct: hon, previsao_manual: dataOuNull(c.previsao.value)
      };
      salvar.disabled = true; msg.className = "ppr-msg"; msg.textContent = "Salvando…";
      R.api(ed ? API + "/rpvs/" + ed.id : API + "/rpvs", { method: ed ? "PUT" : "POST", body: body }).then(function () {
        R.aviso("Caso salvo.");
        if (est.gaveta) est.gaveta.fechar();
        carregarRpvs();
      }).catch(function (e) {
        msg.className = "ppr-msg erro"; msg.textContent = msgErro(e);
        salvar.disabled = false;
      });
    }
    var form = el("div", { class: "ppr-bloco" }, [
      el("div", { class: "ppr-form" }, [
        R.campo("Cliente", c.cliente, null, true),
        R.campo("Nº do processo", c.numero, "Em branco fica como [CONFERIR] e o caso vai para a faixa de conferência."),
        R.campo("Origem", c.origem, "Escritório ou parceiro de onde veio o caso."),
        R.campo("Tipo", c.tipo),
        R.campo("Etapa", c.etapa),
        R.campo("Valor (R$)", c.valor, "Em branco se ainda não aparece nos documentos."),
        R.campo("Pasta", c.pasta),
        R.campo("Último documento", c.data_doc, "Data do último documento da pasta."),
        R.campo("Situação", c.situacao, null, true),
        R.campo("Andamento conferido em", c.conferido, "A previsão de pagamento conta a partir desta data."),
        R.campo("Próximo passo / responsável", c.proximo),
        R.campo("Honorário (%)", c.honorario, "Percentual sobre o valor, para o honorário previsto."),
        R.campo("Previsão manual", c.previsao, "Deixe em branco para usar o prazo do tipo."),
        el("label", { class: "ppr-check" }, [c.conferir, el("span", { text: "Marcar para conferir (aparece em vermelho na lista)" })]),
        datalist("ppr-dl-origem", origens)
      ]),
      el("div", { class: "ppr-foot" }, [msg,
        R.botao("Cancelar", null, "", function () { est.gaveta && est.gaveta.fechar(); }), salvar])
    ]);
    abrirGaveta(ed ? "Editar caso" : "Novo caso", "RPV, precatório, alvará ou requisitório", form, c.cliente);
  }

  /* previsao: prazo em dias por tipo (usado quando o caso nao tem previsao manual) */
  function abrirPrevisao() {
    var O = est.opc;
    if (!O) return;
    var campos = {};
    var msg = el("p", { class: "ppr-msg", role: "status" });
    var linhas = O.tipos.map(function (t) {
      campos[t] = el("input", { class: "ry-inp", type: "number", min: "0", max: "3650", step: "1", value: String(O.previsao_dias[t] != null ? O.previsao_dias[t] : O.previsao_padrao[t] || 60) });
      return el("div", { class: "ppr-lin" }, [el("span", { text: t }), campos[t]]);
    });
    var salvar = R.botao("Salvar prazos", "check", "ppr-pri", function () {
      var dias = {};
      for (var k in campos) {
        var n = Number(campos[k].value);
        if (!Number.isInteger(n) || n < 0 || n > 3650) { msg.className = "ppr-msg erro"; msg.textContent = "Prazo de " + k + " deve ser um número de 0 a 3650 dias."; return; }
        dias[k] = n;
      }
      salvar.disabled = true;
      R.api(API + "/previsao-dias", { method: "PUT", body: { dias: dias } }).then(function (j) {
        O.previsao_dias = j.dias;
        R.aviso("Prazos salvos.");
        if (est.gaveta) est.gaveta.fechar();
        carregarRpvs();
      }).catch(function (e) { msg.className = "ppr-msg erro"; msg.textContent = msgErro(e); salvar.disabled = false; });
    });
    var corpo = el("div", { class: "ppr-bloco" }, [
      el("p", { text: "Dias entre a data-base (andamento conferido em, ou último documento se não houver conferência) e o pagamento. Vale para os casos sem previsão manual." }),
      el("div", { class: "ppr-previsao" }, linhas),
      el("div", { class: "ppr-foot" }, [msg, R.botao("Cancelar", null, "", function () { est.gaveta && est.gaveta.fechar(); }), salvar])
    ]);
    abrirGaveta("Previsão de pagamento", "Prazo médio por tipo de requisição", corpo, null);
  }

  /* ------------------------------------------------------------ importacao CSV */
  function importar(tipo) {
    var O = est.opc;
    if (!O) return;
    var titulo = tipo === "processos" ? "Importar processos" : "Importar RPVs e precatórios";
    var modelo = tipo === "processos" ? O.modelo_processos : O.modelo_rpvs;
    var nomeModelo = tipo === "processos" ? "modelo_processos.csv" : "modelo_rpvs.csv";
    var texto = el("textarea", { class: "ry-inp ppr-texto", placeholder: modelo, "aria-label": "Conteúdo do CSV" });
    var arquivo = el("input", { type: "file", accept: ".csv,text/csv", "aria-label": "Escolher arquivo CSV" });
    var previa = el("div", { class: "ppr-bloco" });
    var msg = el("p", { class: "ppr-msg", role: "status" });
    var btnPrevia = R.botao("Conferir prévia", "lupa", "ppr-pri", function () { rodar(false); });
    var btnGravar = null;
    arquivo.addEventListener("change", function () {
      var f = arquivo.files && arquivo.files[0];
      if (!f) return;
      var lendo = new FileReader();
      lendo.onload = function () { texto.value = String(lendo.result || "").replace(/^﻿/, ""); previa.textContent = ""; };
      lendo.readAsText(f, "utf-8");
    });
    texto.addEventListener("input", function () { previa.textContent = ""; });
    function rodar(confirmar) {
      if (!texto.value.trim()) { msg.className = "ppr-msg erro"; msg.textContent = "Escolha um arquivo ou cole o conteúdo da planilha."; return; }
      var caminho = tipo === "processos" ? API + "/processos/importar" : API + "/rpvs/importar";
      msg.className = "ppr-msg"; msg.textContent = confirmar ? "Gravando…" : "Conferindo…";
      R.api(caminho, { method: "POST", body: { csv: texto.value, confirmar: !!confirmar } }).then(function (r) {
        if (confirmar) {
          R.aviso(r.novas ? (r.novas + (r.novas === 1 ? " linha gravada." : " linhas gravadas.")) : "Nada novo para gravar.");
          if (est.gaveta) est.gaveta.fechar();
          if (tipo === "processos") carregarProcessos(); else carregarRpvs();
          return;
        }
        msg.textContent = "";
        mostrarPrevia(r);
      }).catch(function (e) { msg.className = "ppr-msg erro"; msg.textContent = msgErro(e); });
    }
    function mostrarPrevia(r) {
      previa.textContent = "";
      previa.appendChild(el("div", { class: "ppr-resumo" }, [
        tag("Lidas: " + r.lidas, "ppr-tag ppr-tag-muted"),
        tag("Novas: " + r.novas, "ppr-tag ppr-tag-ok"),
        r.ja_cadastradas.length ? tag("Já cadastradas: " + r.ja_cadastradas.length, "ppr-tag ppr-tag-warn") : null,
        r.erros.length ? tag("Com erro: " + r.erros.length, "ppr-tag ppr-tag-bad") : null
      ]));
      if (r.erros.length) {
        previa.appendChild(el("p", { class: "ry-ajuda", text: "Linhas com erro não entram. Corrija a planilha e confira de novo:" }));
        previa.appendChild(el("ul", { class: "ppr-erros" }, r.erros.map(function (e) {
          return el("li", { text: "Linha " + e.linha + (e.cliente ? " (" + e.cliente + ")" : "") + ": " + e.motivo });
        })));
      }
      if (r.ja_cadastradas.length) {
        previa.appendChild(el("p", { class: "ry-ajuda", text: "Já estão cadastradas e não serão gravadas de novo:" }));
        previa.appendChild(el("ul", { class: "ppr-erros" }, r.ja_cadastradas.map(function (j) {
          return el("li", { text: (j.cliente || "") + " · " + (j.numero || "") });
        })));
      }
      if (r.novas > 0) {
        btnGravar = R.botao("Gravar " + r.novas + (r.novas === 1 ? " linha" : " linhas"), "check", "ppr-pri", function () { rodar(true); });
        previa.appendChild(el("div", { class: "ppr-foot" }, [btnGravar]));
      } else {
        previa.appendChild(el("p", { class: "ppr-msg", text: "Nenhuma linha nova para gravar." }));
      }
    }
    var corpo = el("div", { class: "ppr-bloco" }, [
      el("p", { text: "Use a planilha no modelo: separador ponto e vírgula (;) ou vírgula, cabeçalho na primeira linha. Confira a prévia antes de gravar; nada é gravado nessa etapa." }),
      el("div", { class: "ppr-bar" }, [
        R.botao("Baixar modelo CSV", "baixar", "ry-peq", function () { baixarTexto(nomeModelo, modelo + "\n"); }),
        el("span", { class: "ppr-arquivo" }, [arquivo])
      ]),
      el("div", { class: "ppr-bloco" }, [R.campo("Conteúdo da planilha", texto, "Você pode colar o conteúdo direto aqui.", true)]),
      el("div", { class: "ppr-foot" }, [msg, btnPrevia]),
      previa
    ]);
    abrirGaveta(titulo, "Prévia antes de gravar", corpo, null);
  }

  /* ------------------------------------------------------------ gaveta */
  function abrirGaveta(titulo, sub, corpo, focar) {
    if (est.gaveta) est.gaveta.fechar();
    var g = R.gaveta({ titulo: titulo, sub: sub, largura: 860 });
    g.corpo.appendChild(corpo);
    est.gaveta = g;
    g.aoFechar = function () { est.gaveta = null; };
    if (focar && focar.focus) setTimeout(function () { focar.focus(); }, 40);
    return g;
  }

  /* ------------------------------------------------------------ montagem */
  function iniciar() {
    injetarCss();
    R.vigiar(function () {
      montarMenu();
      sincronizar();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
