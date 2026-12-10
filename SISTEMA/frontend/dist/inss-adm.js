/* Modulo "INSS" da Faya Barreiros (tela /inss-adm): fase administrativa previdenciaria.
   Abas: Requerimentos (lista + gaveta com exigencias, pericias e recurso), Pericoes da semana, Importar CSV.
   KPIs no topo e alertas de exigencias que vencem em 7 dias.
   API: /api/inss_adm (routers/inss_adm.py). Item "INSS" no menu lateral, depois de "Clientes e Processos".
   Nao envia nada ao cliente: a mensagem de pericia so e copiada. Nao grava nada em Processos Prev:
   o atalho "virar processo judicial" so abre a tela com os dados na query string.
   Depende de advp-base.js (window.ESCR). Sem emoji: icones pelo ico(). */
(function () {
  "use strict";
  if (window.__escInssAdm || !window.ESCR) return;
  window.__escInssAdm = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/inss_adm", ROTA = "/inss-adm";

  var CSS = ".inss-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}\n" +
    ":root{--ia-bordo:#7A1F35;--ia-bordo-h:#9A2E48;--ia-bordo-suave:#F1E3E7;--ia-dourado:#A67C1E;--ia-dourado-claro:#EBCB7A;--ia-ouro-soft:#F4EAD2;--ia-on-bordo:#FBF1E4}\n" +
    "html[data-tema=\"escuro\"]{--ia-bordo:#D2677F;--ia-bordo-h:#E08297;--ia-bordo-suave:#3A1F28;--ia-dourado:#D9B45A;--ia-ouro-soft:#3A3120;--ia-on-bordo:#FBF1E4}\n" +
    ".inss-tela .inss-num,.inss-mono{font-family:'Public Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums}\n" +
    ".inss-cab{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px 22px;padding-bottom:14px;border-bottom:2px solid var(--ia-bordo)}\n" +
    ".inss-cab h1{font-family:Newsreader,serif;font-size:25px;line-height:1.2;margin:0;color:var(--ia-bordo)}\n" +
    ".inss-cab p{margin:6px 0 0;font-size:13.5px;line-height:1.5;color:var(--muted);max-width:70ch}\n" +
    ".inss-acoes-top{display:flex;gap:8px;flex-wrap:wrap}\n" +
    ".inss-btn-p{background:var(--ia-bordo);color:var(--ia-on-bordo);border-color:transparent}\n" +
    ".inss-btn-p:hover:not(:disabled){background:var(--ia-bordo-h);color:var(--ia-on-bordo);border-color:transparent;filter:none}\n" +
    ".inss-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:18px 0}\n" +
    ".inss-kpi{position:relative;display:grid;gap:4px;padding:12px 14px 12px 16px;border-radius:14px;border:1px solid var(--border);background:var(--surface-solid,var(--surface));min-width:0;overflow:hidden}\n" +
    ".inss-kpi::before{content:\"\";position:absolute;left:0;top:10px;bottom:10px;width:3px;border-radius:3px;background:var(--ia-dourado)}\n" +
    ".inss-kpi b{font-family:'Public Sans',system-ui,sans-serif;font-size:24px;line-height:1.1;color:var(--text);font-variant-numeric:tabular-nums}\n" +
    ".inss-kpi span{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--esc-rotulo,var(--muted))}\n" +
    ".inss-grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}\n" +
    ".inss-card{margin:0;min-width:0}\n" +
    ".inss-card h3{font-family:Newsreader,serif;font-size:15px;font-weight:700;margin:0 0 8px;display:flex;align-items:center;gap:8px}\n" +
    ".inss-card h3 .ry-ico{color:var(--ia-bordo)}\n" +
    ".inss-alerta-titulo{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--esc-rotulo,var(--muted));margin:0 0 6px}\n" +
    ".inss-lista-simples{list-style:none;margin:0;padding:0;display:grid;gap:6px;font-size:13.5px}\n" +
    ".inss-lista-simples li{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;padding:8px 10px;border-radius:10px;background:var(--surface-2)}\n" +
    ".inss-filtros{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 10px}\n" +
    ".inss-filtro{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--border);background:transparent;color:var(--muted);border-radius:999px;padding:5px 11px;font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}\n" +
    ".inss-filtro[aria-pressed=\"true\"]{color:var(--ia-bordo);border-color:var(--ia-dourado);background:var(--ia-ouro-soft)}\n" +
    ".inss-barra-busca{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-bottom:10px}\n" +
    ".inss-barra-busca .ry-inp{min-width:260px;flex:1 1 280px;max-width:420px}\n" +
    ".inss-rows{list-style:none;margin:0;padding:0;display:grid;gap:6px}\n" +
    ".inss-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center;width:100%;padding:11px 12px;border-radius:12px;border:1px solid transparent;background:transparent;color:var(--text);text-align:left;font:inherit;cursor:pointer}\n" +
    ".inss-row:hover{background:var(--ia-ouro-soft);border-color:var(--border)}\n" +
    ".inss-row:focus-visible,.inss-filtro:focus-visible,.inss-link:focus-visible{outline:2px solid var(--ia-dourado);outline-offset:2px}\n" +
    ".inss-row-txt{min-width:0}\n" +
    ".inss-row-txt b{display:block;font-size:14px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n" +
    ".inss-row-txt small{display:block;margin-top:3px;font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n" +
    ".inss-row-dir{display:flex;flex-direction:column;align-items:flex-end;gap:5px}\n" +
    ".inss-dl{display:grid;grid-template-columns:minmax(0,max-content) minmax(0,1fr);gap:6px 14px;margin:0;font-size:13.5px}\n" +
    ".inss-dl dt{color:var(--esc-rotulo,var(--muted));font-weight:700;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;align-self:center}\n" +
    ".inss-dl dd{margin:0;min-width:0;overflow-wrap:anywhere}\n" +
    ".inss-bloco{display:grid;gap:10px;padding:14px;border-radius:12px;border:1px solid var(--border);background:var(--surface-2);margin-top:14px}\n" +
    ".inss-bloco h4{margin:0;font-family:Newsreader,serif;font-size:14.5px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}\n" +
    ".inss-item{border:1px solid var(--border);background:var(--surface-solid,var(--surface));border-radius:12px;padding:12px;display:grid;gap:9px}\n" +
    ".inss-item-cab{display:flex;gap:8px;flex-wrap:wrap;align-items:center;justify-content:space-between}\n" +
    ".inss-checklist{list-style:none;margin:0;padding:0;display:grid;gap:6px;font-size:13.5px}\n" +
    ".inss-checklist label{display:flex;gap:9px;align-items:flex-start;cursor:pointer;line-height:1.45}\n" +
    ".inss-checklist input{width:17px;height:17px;margin-top:2px;flex:none;accent-color:var(--ia-bordo)}\n" +
    ".inss-linha{display:flex;gap:8px;align-items:flex-end;flex-wrap:wrap}\n" +
    ".inss-linha > .ry-campo{flex:1 1 160px;min-width:0}\n" +
    ".inss-grade-form{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 14px}\n" +
    ".inss-grade-form .inss-larg{grid-column:1/-1}\n" +
    ".inss-nota{font-size:12.5px;line-height:1.5;color:var(--muted);margin:0}\n" +
    ".inss-aviso-norma{font-size:12px;color:var(--muted);border-left:3px solid var(--ia-dourado);padding:4px 0 4px 10px}\n" +
    ".inss-link{background:none;border:0;padding:0;font:inherit;font-weight:700;color:var(--ia-bordo);cursor:pointer;text-decoration:underline;text-underline-offset:3px}\n" +
    ".inss-texto-cliente{white-space:pre-wrap;font-size:13px;line-height:1.55;background:var(--surface-solid,var(--surface));border:1px dashed var(--ia-dourado);border-radius:10px;padding:10px 12px;max-height:240px;overflow:auto}\n" +
    ".inss-erro{color:var(--esc-vermelho);font-size:12.5px}\n" +
    "@media (max-width:900px){.inss-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.inss-grid2{grid-template-columns:minmax(0,1fr)}.inss-tela{padding:18px 16px 40px}}\n" +
    "@media (max-width:620px){.inss-grade-form{grid-template-columns:minmax(0,1fr)}.inss-row{grid-template-columns:minmax(0,1fr)}.inss-row-dir{align-items:flex-start}}\n" +
    "@media (prefers-reduced-motion:reduce){.inss-kpi{transition:none}}\n" +
    ".ry-nav-inss .ry-nav-txt{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n" +
    ".sidebar.collapsed .ry-nav-inss .ry-nav-txt{display:none}\n";

  function injetarCss() {
    if (document.getElementById("ss-inss-estilos")) return;
    var s = el("style", { id: "ss-inss-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  var ABAS = [["req", "Requerimentos", "pasta"], ["pericias", "Perícias da semana", "calendario"], ["importar", "Importar CSV", "anexo"]];
  var STATUS_COR = { em_analise: "k-cinza", exigencia: "k-ambar", pericia_agendada: "k-ciano", deferido: "k-verde",
    indeferido: "k-vermelho", recurso_crps: "k-ouro" };
  var SEMANA = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];

  var est = { aberta: false, pendenteReload: location.pathname === ROTA, raiz: null, conteudo: null, displayAnterior: "", aba: "req", filtro: "", q: "",
    cat: null, resumo: null, lista: null, corpo: null, gaveta: null, timer: null, reqAberto: null };

  /* ------------------------------------------------------------ utilitarios */
  function chip(txt, cor) { return el("span", { class: "ry-chip " + (cor || "k-cinza"), text: txt }); }
  function vazio(icone, txt) {
    var v = el("div", { class: "ry-vazio" });
    v.innerHTML = ico(icone, 26);
    v.appendChild(document.createTextNode(txt));
    return v;
  }
  function alerta(tipo, txt) {
    var a = el("div", { class: "ry-alerta " + (tipo || ""), role: tipo === "erro" ? "alert" : "status" });
    a.innerHTML = ico(tipo === "ok" ? "check" : "alerta") + "<span></span>";
    a.querySelector("span").textContent = txt;
    return a;
  }
  function msgErro(e) {
    var m = String((e && e.message) || e || "");
    if (/Failed to fetch|NetworkError|Load failed/i.test(m)) return "Não consegui falar com o servidor agora. Tente de novo.";
    var c = /^Erro (\d{3})$/.exec(m);
    if (c && Number(c[1]) >= 500) return "O servidor teve um problema. Tente de novo em instantes.";
    return m || "Algo não deu certo. Tente de novo.";
  }
  function dataBR(iso) { return iso ? R.dataBR(iso) : "–"; }
  function campo(rot, input, larg) {
    var wrap = el("label", { class: "ry-campo" + (larg ? " inss-larg" : "") });
    wrap.appendChild(el("span", { class: "ry-rot", text: rot }));
    wrap.appendChild(input);
    return wrap;
  }
  function inp(tipo, valor, extra) {
    var o = Object.assign({ type: tipo || "text", class: "ry-inp" }, extra || {});
    if (valor != null && valor !== "") o.value = String(valor);
    return el("input", o);
  }
  function sel(opcoes, valor, extra) {
    var s = el("select", Object.assign({ class: "ry-inp" }, extra || {}));
    Object.keys(opcoes).forEach(function (k) {
      s.appendChild(el("option", { value: k, text: opcoes[k], selected: k === valor }));
    });
    return s;
  }
  function btn(txt, icone, classe, fn, extra) {
    return R.botao(txt, icone, classe || "", fn, extra);
  }
  function opcoesDe(mapa) { return mapa || {}; }

  /* diasRestantes: texto + cor para prazos (exigencia e recurso) */
  function prazoInfo(iso, rotuloOk) {
    var d = R.diasAte(iso);
    if (d == null) return ["Sem prazo", "k-cinza"];
    if (d < 0) return ["Vencido há " + Math.abs(d) + (Math.abs(d) === 1 ? " dia" : " dias"), "k-vermelho"];
    if (d === 0) return ["Vence hoje", "k-vermelho"];
    if (d <= 7) return ["Vence em " + d + (d === 1 ? " dia" : " dias"), "k-ambar"];
    return [(rotuloOk || "Faltam") + " " + d + " dias", "k-verde"];
  }

  function api(caminho, op) { return R.api(API + caminho, op); }

  /* ------------------------------------------------------------ menu e tela */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-inss]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-inss]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-inss", href: ROTA, "data-esc-inss": "1", title: "INSS", "aria-label": "INSS",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("doc", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "INSS";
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
  var vigiaTitulo = null;
  function tituloTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (!h1) return;
    var aplicar = function () { if (est.aberta && h1.textContent !== "INSS administrativo") h1.textContent = "INSS administrativo"; };
    aplicar();
    if (vigiaTitulo) vigiaTitulo.disconnect();
    vigiaTitulo = new MutationObserver(function () {
      if (!est.aberta) { vigiaTitulo.disconnect(); vigiaTitulo = null; return; }
      aplicar();
    });
    vigiaTitulo.observe(h1, { childList: true, characterData: true, subtree: true });
  }
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    est.conteudo = conteudo;
    est.displayAnterior = conteudo.style.display;
    conteudo.style.display = "none";
    est.raiz = el("div", { class: "inss-tela", "data-esc-inss-tela": "1" });
    conteudo.parentNode.insertBefore(est.raiz, conteudo);
    est.aberta = true;
    marcarMenu(true);
    tituloTopo();
    desenharBase();
    carregarTudo();
    return true;
  }
  function fecharTela() {
    if (est.timer) { clearTimeout(est.timer); est.timer = null; }
    if (est.gaveta) { var g = est.gaveta; est.gaveta = null; try { g.fechar(); } catch (e) {} }
    if (est.raiz) est.raiz.remove();
    if (est.conteudo) est.conteudo.style.display = est.displayAnterior;
    est.raiz = null; est.conteudo = null; est.aberta = false;
    marcarMenu(false);
  }
  function sincronizar() {
    if (location.pathname === ROTA) {
      if (!R.token()) { if (est.aberta) fecharTela(); return; }
      if (est.aberta && (!est.raiz || !est.raiz.isConnected || !est.conteudo || !est.conteudo.isConnected)) {
        est.aberta = false; est.raiz = null; est.conteudo = null;
      }
      if (!est.aberta) abrirTela();
      else if (est.conteudo && est.conteudo.style.display !== "none") est.conteudo.style.display = "none";
      marcarMenu(true);
      return;
    }
    /* recarga em ROTA: o bundle manda para "/" (rota desconhecida); volta o endereco e mantem a tela */
    if (location.pathname === "/" && est.pendenteReload) { est.pendenteReload = false; history.replaceState(history.state, "", ROTA); return; }
    est.pendenteReload = false;
    if (est.aberta) fecharTela();
  }

  /* cabecalho, KPIs e abas (a area de conteudo e redesenhada a cada aba) */
  function desenharBase() {
    var raiz = est.raiz;
    if (!raiz) return;
    raiz.innerHTML = "";
    raiz.appendChild(el("header", { class: "inss-cab" }, [
      el("div", {}, [
        el("h1", { text: "INSS administrativo" }),
        el("p", { text: "Requerimentos, exigências, perícias e avaliações sociais, e prazos de recurso ao CRPS." })
      ]),
      el("div", { class: "inss-acoes-top" }, [
        btn("Importar CSV", "anexo", "", function () { trocarAba("importar"); }),
        btn("Novo requerimento", "mais", "inss-btn-p", function () { abrirForm(null); })
      ])
    ]));
    raiz.appendChild(el("div", { class: "inss-kpis", id: "inss-kpis" }));
    raiz.appendChild(el("div", { id: "inss-alertas" }));
    var abas = el("div", { class: "ry-abas", role: "tablist", "aria-label": "Seções do INSS" });
    ABAS.forEach(function (a) {
      var sel = a[0] === est.aba;
      var b = el("button", { type: "button", class: "ry-aba", role: "tab", id: "inss-tab-" + a[0], "aria-selected": String(sel),
        tabindex: sel ? "0" : "-1", on: { click: function () { trocarAba(a[0]); } } });
      b.innerHTML = ico(a[2], 15) + "<span></span>";
      b.querySelector("span").textContent = a[1];
      abas.appendChild(b);
    });
    raiz.appendChild(el("div", { style: "margin:18px 0" }, [abas]));
    est.corpo = el("div", { role: "tabpanel", id: "inss-pn" });
    raiz.appendChild(est.corpo);
    renderAba();
  }
  function trocarAba(k) {
    est.aba = k;
    if (!est.raiz) return;
    est.raiz.querySelectorAll(".ry-aba").forEach(function (b) {
      var sel = b.id === "inss-tab-" + k;
      b.setAttribute("aria-selected", String(sel));
      b.tabIndex = sel ? 0 : -1;
    });
    renderAba();
  }
  function renderAba() {
    if (!est.corpo) return;
    est.corpo.innerHTML = "";
    if (est.aba === "req") return renderReqs();
    if (est.aba === "pericias") return renderPericiasSemana();
    return renderImportar();
  }

  function carregarTudo() {
    var pe = api("/catalogo").then(function (c) { est.cat = c; });
    var re = api("/resumo").then(function (r) { est.resumo = r; });
    Promise.all([pe, re]).then(function () { atualizarKpis(); renderAba(); }).catch(function (e) {
      if (est.corpo) { est.corpo.innerHTML = ""; est.corpo.appendChild(alerta("erro", "Não consegui carregar o INSS: " + msgErro(e))); }
    });
  }
  function atualizarKpis() {
    var box = document.getElementById("inss-kpis");
    var r = est.resumo;
    if (box && r) {
      box.innerHTML = "";
      var k = r.kpis;
      [["Em análise", k.em_analise], ["Com exigência", k.com_exigencia], ["Perícias da semana", k.pericias_semana],
        ["Prazos de recurso abertos", k.recursos_abertos]].forEach(function (p) {
        box.appendChild(el("div", { class: "inss-kpi" }, [el("b", { class: "inss-num", text: String(p[1]) }), el("span", { text: p[0] })]));
      });
    }
    var al = document.getElementById("inss-alertas");
    if (al && r) {
      al.innerHTML = "";
      var lista = [];
      r.exigencias_vencidas.forEach(function (x) { lista.push(["Vencida", x, "k-vermelho"]); });
      r.exigencias_a_vencer_7d.forEach(function (x) { lista.push(["Vence em " + x.dias_restantes + (x.dias_restantes === 1 ? " dia" : " dias"), x, "k-ambar"]); });
      if (lista.length) {
        var card = el("section", { class: "ry-card inss-card" });
        card.appendChild(el("p", { class: "inss-alerta-titulo", text: "Exigências com prazo nos próximos 7 dias" }));
        var ul = el("ul", { class: "inss-lista-simples" });
        lista.forEach(function (p) {
          ul.appendChild(el("li", {}, [
            el("span", {}, [el("b", { text: x0(p[1]) }), document.createTextNode("  ·  prazo " + dataBR(p[1].prazo_fim))]),
            el("span", {}, [chip(p[0], p[2]), btn("Abrir", "lupa", "", function () { abrirReq(p[1].requerimento_id); })])
          ]));
        });
        card.appendChild(ul);
        al.appendChild(card);
      }
    }
  }
  function x0(x) { return x.cliente || "Requerimento " + x.requerimento_id; }

  /* ------------------------------------------------------------ requerimentos */
  function renderReqs() {
    var c = est.corpo;
    var busca = inp("search", est.q, { placeholder: "Buscar por cliente, protocolo, NB ou espécie", "aria-label": "Buscar requerimentos" });
    var tmr = null;
    busca.addEventListener("input", function () {
      est.q = busca.value;
      clearTimeout(tmr);
      tmr = setTimeout(carregarLista, 280);
    });
    c.appendChild(el("div", { class: "inss-barra-busca" }, [busca]));
    var filtros = el("div", { class: "inss-filtros", role: "group", "aria-label": "Filtrar por status" });
    var st = (est.cat && est.cat.status) || {};
    var todos = [["", "Todos"]].concat(Object.keys(st).map(function (k) { return [k, st[k]]; }));
    todos.forEach(function (p) {
      var b = el("button", { type: "button", class: "inss-filtro", "aria-pressed": String(est.filtro === p[0]),
        on: { click: function () { est.filtro = p[0]; renderReqs(); } } });
      b.textContent = p[1];
      filtros.appendChild(b);
    });
    c.appendChild(filtros);
    est.lista = el("ul", { class: "inss-rows" });
    c.appendChild(est.lista);
    carregarLista();
    setTimeout(function () { if (est.aba === "req" && est.q) busca.focus(); }, 0);
  }
  function carregarLista() {
    if (!est.lista) return;
    var qs = new URLSearchParams();
    if (est.q.trim()) qs.set("q", est.q.trim());
    if (est.filtro) qs.set("status", est.filtro);
    var lista = est.lista;
    api("/requerimentos?" + qs.toString()).then(function (j) {
      if (est.lista !== lista) return;
      lista.innerHTML = "";
      if (!j.itens.length) { lista.appendChild(vazio("pasta", "Nenhum requerimento ainda. Use “Novo requerimento” ou importe um CSV.")); return; }
      j.itens.forEach(function (r) {
        var li = el("li", {});
        var b = el("button", { type: "button", class: "inss-row", "aria-label": "Abrir " + r.cliente,
          on: { click: function () { abrirReq(r.id); } } });
        b.appendChild(el("span", { class: "inss-row-txt" }, [
          el("b", { text: r.cliente }),
          el("small", { text: [r.beneficio || "espécie –", "CPF " + r.cpf_mascarado, r.protocolo ? "protocolo " + r.protocolo : "", r.responsavel].filter(Boolean).join("  ·  ") })
        ]));
        b.appendChild(el("span", { class: "inss-row-dir" }, [
          chip(r.status_txt, STATUS_COR[r.status] || "k-cinza"),
          el("small", { class: "inss-mono", style: "font-size:11.5px;color:var(--muted)", text: r.ultima_consulta ? "consulta " + dataBR(r.ultima_consulta) : "sem consulta registrada" })
        ]));
        li.appendChild(b);
        lista.appendChild(li);
      });
    }).catch(function (e) {
      lista.innerHTML = "";
      lista.appendChild(alerta("erro", "Não consegui ler a lista: " + msgErro(e)));
    });
  }

  /* gaveta com o requerimento: dados, exigencias, pericias e recurso */
  function abrirReq(id) {
    if (est.gaveta) { var antiga = est.gaveta; est.gaveta = null; try { antiga.fechar(); } catch (e) {} }
    var g = R.gaveta({ titulo: "Requerimento", sub: "Carregando...", largura: 980 });
    est.gaveta = g;
    est.reqAberto = id;
    g.corpo.appendChild(el("p", { class: "inss-nota", text: "Carregando o requerimento..." }));
    recarregarReq(id, g);
  }
  function recarregarReq(id, g) {
    api("/requerimentos/" + id).then(function (d) {
      if (est.gaveta !== g) return;
      est.reqAtual = d;
      desenharDetalhe(g, d);
    }).catch(function (e) {
      g.corpo.innerHTML = "";
      g.corpo.appendChild(alerta("erro", "Não consegui abrir: " + msgErro(e)));
    });
  }
  function recarregarTudo() {
    api("/resumo").then(function (r) { est.resumo = r; atualizarKpis(); }).catch(function () {});
    if (est.aba === "req") carregarLista();
    if (est.aba === "pericias") renderPericiasSemana();
  }
  function payloadDe(d, extra) {
    var p = {
      cliente: d.cliente, cpf: "", beneficio: d.beneficio || "", protocolo: d.protocolo || "", der: d.der || null,
      nb: d.nb || "", canal: d.canal || "meu_inss", status: d.status || "em_analise",
      ciencia_indeferimento: d.ciencia_indeferimento || null, ultima_consulta: d.ultima_consulta || null,
      responsavel: d.responsavel || "", observacoes: d.observacoes || ""
    };
    return Object.assign(p, extra || {});
  }

  /* titulo e subtitulo da gaveta (g.topo e so o contêiner dos botoes: nao mexer nele) */
  function tituloGaveta(g, titulo, sub) {
    var h = g.raiz && g.raiz.querySelector(".ry-gaveta-tit h2");
    if (h) h.textContent = titulo;
    var p = g.raiz && g.raiz.querySelector(".ry-gaveta-tit p");
    if (p) p.textContent = sub || "";
  }
  function desenharDetalhe(g, d) {
    var corpo = g.corpo;
    corpo.innerHTML = "";
    tituloGaveta(g, d.cliente, "Requerimento administrativo");
    var cat = est.cat || { status: {}, canais: {} };
    corpo.appendChild(el("div", { class: "inss-linha", style: "margin-bottom:6px" }, [
      chip(d.status_txt, STATUS_COR[d.status] || "k-cinza"),
      chip(d.canal_txt, "k-cinza"),
      el("span", { class: "inss-nota", text: "Última consulta: " + dataBR(d.ultima_consulta) })
    ]));
    corpo.appendChild(el("dl", { class: "inss-dl" }, [
      el("dt", { text: "Espécie" }), el("dd", { text: d.beneficio ? d.beneficio + (d.beneficio_nome ? " · " + d.beneficio_nome : "") : "–" }),
      el("dt", { text: "CPF" }), el("dd", { text: d.cpf_mascarado }),
      el("dt", { text: "Protocolo" }), el("dd", { text: d.protocolo || "–" }),
      el("dt", { text: "NB" }), el("dd", { text: d.nb || "–" }),
      el("dt", { text: "DER" }), el("dd", { text: dataBR(d.der) }),
      el("dt", { text: "Responsável" }), el("dd", { text: d.responsavel || "–" })
    ]));
    corpo.appendChild(el("div", { class: "inss-linha", style: "margin-top:10px" }, [
      btn("Registrar consulta de hoje", "atualizar", "", function () {
        var hojeIso = new Date().toISOString().slice(0, 10);
        api("/requerimentos/" + d.id, { method: "PATCH", body: payloadDe(d, { ultima_consulta: hojeIso }) })
          .then(function () { R.aviso("Consulta registrada."); recarregarReq(d.id, g); recarregarTudo(); })
          .catch(function (e) { R.aviso(msgErro(e), "erro"); });
      }),
      btn("Editar dados", "caneta", "", function () { abrirForm(d, g); })
    ]));

    /* recurso ao CRPS */
    if (d.ciencia_indeferimento) {
      var pr = prazoInfo(d.recurso_prazo, "Faltam");
      var bloco = el("div", { class: "inss-bloco" }, [
        el("h4", {}, [el("span", { html: ico("alerta", 16) }), el("span", { text: "Indeferimento e recurso ao CRPS" })]),
        el("dl", { class: "inss-dl" }, [
          el("dt", { text: "Ciência do indeferimento" }), el("dd", { text: dataBR(d.ciencia_indeferimento) }),
          el("dt", { text: "Prazo do recurso" }), el("dd", { text: dataBR(d.recurso_prazo) })
        ]),
        el("div", {}, [chip(pr[0], pr[1])]),
        el("p", { class: "inss-aviso-norma", text: "Prazo de 30 dias contados da ciência da decisão (Decreto 3.048/99, art. 305, §1º), calculado como processo administrativo: exclui o dia da ciência e, se o vencimento cair em fim de semana ou feriado nacional, vai para o próximo dia útil (Lei 9.784/1999, art. 66). [CONFERIR] Base: Decreto 3.048/99, art. 305, §1º (texto integral no Planalto). Conferir antes de peticionar." }),
        el("div", { class: "inss-linha" }, [
          btn("Virar processo judicial", "raio", "inss-btn-p", function () { virarProcesso(d); })
        ]),
        el("p", { class: "inss-nota", text: "Abre a tela de Processos Prev com os dados já preenchidos. Nada é gravado aqui." })
      ]);
      corpo.appendChild(bloco);
    }

    /* exigencias */
    var bEx = el("div", { class: "inss-bloco" }, [el("h4", {}, [el("span", { html: ico("doc", 16) }), el("span", { text: "Exigências" })])]);
    bEx.appendChild(el("p", { class: "inss-aviso-norma", text: "Prazo de " + ((est.cat && est.cat.prazo_exigencia_dias) || 30) + " dias contados da ciência, na contagem do processo administrativo (Lei 9.784/1999, art. 66), com prorrogação para dia útil. Se a carta de exigência indicar outro prazo, vale o da carta. [CONFERIR] Base: IN PRES/INSS 128/2022, art. 566; a IN PRES/INSS 212/2026 alterou esse artigo (prazos suspensos na exigência e regra de desistência)." }));
    (d.exigencias || []).forEach(function (e) { bEx.appendChild(cardExigencia(d, e, g)); });
    if (!(d.exigencias || []).length) bEx.appendChild(el("p", { class: "inss-nota", text: "Nenhuma exigência registrada." }));
    bEx.appendChild(formExigencia(d, g));
    corpo.appendChild(bEx);

    /* pericias */
    var bPe = el("div", { class: "inss-bloco" }, [el("h4", {}, [el("span", { html: ico("calendario", 16) }), el("span", { text: "Perícias e avaliações sociais" })])]);
    (d.pericias || []).forEach(function (p) { bPe.appendChild(cardPericia(d, p, g)); });
    if (!(d.pericias || []).length) bPe.appendChild(el("p", { class: "inss-nota", text: "Nenhuma perícia agendada." }));
    bPe.appendChild(formPericia(d, g));
    corpo.appendChild(bPe);

    /* excluir */
    corpo.appendChild(el("div", { class: "inss-linha", style: "margin-top:16px;justify-content:flex-end" }, [
      btn("Excluir requerimento", "x", "ry-perigo", function () {
        if (!window.confirm("Excluir este requerimento e as exigências e perícias dele? Não tem volta.")) return;
        api("/requerimentos/" + d.id, { method: "DELETE" }).then(function () {
          R.aviso("Requerimento excluído.");
          if (est.gaveta === g) { est.gaveta = null; g.fechar(); }
          desenharBase(); carregarTudo();
        }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
      })
    ]));
  }

  function virarProcesso(d) {
    var qs = new URLSearchParams({ origem: "inss_adm", cliente: d.cliente || "", beneficio: d.beneficio || "",
      nb: d.nb || "", protocolo: d.protocolo || "", indeferimento: d.ciencia_indeferimento || "", recurso_prazo: d.recurso_prazo || "" });
    location.href = "/processos-prev?" + qs.toString();
  }

  function cardExigencia(d, e, g) {
    var pr = prazoInfo(e.prazo_fim, "Faltam");
    var card = el("div", { class: "inss-item" });
    card.appendChild(el("div", { class: "inss-item-cab" }, [
      el("span", { class: "inss-nota", text: "Ciência " + dataBR(e.ciencia) + "  ·  prazo " + dataBR(e.prazo_fim) }),
      el("span", { style: "display:flex;gap:6px;flex-wrap:wrap" }, [chip(pr[0], e.status === "aberta" ? pr[1] : "k-verde"), chip(e.status_txt, e.status === "aberta" ? "k-ambar" : "k-verde")])
    ]));
    if (e.descricao) card.appendChild(el("p", { class: "inss-nota", style: "color:var(--text)", text: e.descricao }));
    card.appendChild(checklistEl(e.checklist, function (lista) {
      api("/exigencias/" + e.id, { method: "PATCH", body: { checklist: lista } }).then(function () { recarregarReq(d.id, g); }).catch(function (er) { R.aviso(msgErro(er), "erro"); });
    }));
    var acoes = el("div", { class: "inss-linha" });
    if (e.status === "aberta") {
      acoes.appendChild(btn("Marcar como cumprida", "check", "ry-ok", function () {
        api("/exigencias/" + e.id, { method: "PATCH", body: { status: "cumprida" } }).then(function () {
          R.aviso("Exigência marcada como cumprida."); recarregarReq(d.id, g); recarregarTudo();
        }).catch(function (er) { R.aviso(msgErro(er), "erro"); });
      }));
    } else {
      acoes.appendChild(btn("Reabrir", "atualizar", "", function () {
        api("/exigencias/" + e.id, { method: "PATCH", body: { status: "aberta" } }).then(function () { recarregarReq(d.id, g); recarregarTudo(); });
      }));
    }
    card.appendChild(acoes);
    return card;
  }

  /* checklist editavel: marca/desmarca e acrescenta itens; chama salvar(lista) a cada mudanca */
  function checklistEl(itens, salvar) {
    var lista = (itens || []).map(function (i) { return { item: i.item, ok: !!i.ok }; });
    var wrap = el("div", {});
    var ul = el("ul", { class: "inss-checklist", "aria-label": "Checklist" });
    function desenhar() {
      ul.innerHTML = "";
      lista.forEach(function (i, idx) {
        var cb = el("input", { type: "checkbox", checked: !!i.ok });
        cb.addEventListener("change", function () { lista[idx].ok = cb.checked; salvar(lista.slice()); });
        ul.appendChild(el("li", {}, [el("label", {}, [cb, el("span", { text: i.item })])]));
      });
      if (!lista.length) ul.appendChild(el("li", { class: "inss-nota", text: "Checklist vazio." }));
    }
    desenhar();
    var novo = inp("text", "", { placeholder: "Acrescentar item ao checklist", "aria-label": "Novo item do checklist" });
    var add = btn("Acrescentar", "mais", "", function () {
      var t = novo.value.trim();
      if (!t) return;
      lista.push({ item: t, ok: false }); novo.value = ""; desenhar(); salvar(lista.slice());
    });
    wrap.appendChild(ul);
    wrap.appendChild(el("div", { class: "inss-linha", style: "margin-top:6px" }, [campo("Novo item", novo), add]));
    return wrap;
  }

  function formExigencia(d, g) {
    var ciencia = inp("date", "", { "aria-label": "Data da ciência" });
    var desc = el("textarea", { class: "ry-inp", rows: "2", "aria-label": "Descrição da exigência", placeholder: "O que o INSS pediu (texto da carta de exigência)" });
    var box = el("div", { class: "inss-bloco", style: "margin-top:10px;background:var(--surface-solid,var(--surface))" }, [
      el("h4", { text: "Registrar nova exigência" }),
      el("div", { class: "inss-linha" }, [campo("Data da ciência", ciencia), campo("Prazo (dias)", inp("number", R.PRAZO_EXIGENCIA_DIAS_DEFAULT || 30, { min: "1", max: "120" }))]),
      campo("Descrição", desc, true)
    ]);
    var prazoEl = box.querySelector('input[type="number"]');
    box.appendChild(el("div", { class: "inss-linha" }, [
      btn("Salvar exigência", "mais", "inss-btn-p", function () {
        if (!ciencia.value) { R.aviso("Informe a data da ciência.", "erro"); return; }
        api("/requerimentos/" + d.id + "/exigencias", { method: "POST", body: { ciencia: ciencia.value,
          prazo_dias: Number(prazoEl.value) || 30, descricao: desc.value, checklist: [] } })
          .then(function () { R.aviso("Exigência registrada."); recarregarReq(d.id, g); recarregarTudo(); })
          .catch(function (e) { R.aviso(msgErro(e), "erro"); });
      })
    ]));
    return box;
  }

  function cardPericia(d, p, g) {
    var card = el("div", { class: "inss-item" });
    card.appendChild(el("div", { class: "inss-item-cab" }, [
      el("b", { text: p.tipo_txt + "  ·  " + dataBR(p.data) + (p.hora ? " às " + p.hora : "") }),
      chip(p.situacao_txt, p.situacao === "agendada" ? "k-ciano" : p.situacao === "realizada" ? "k-verde" : "k-cinza")
    ]));
    card.appendChild(el("p", { class: "inss-nota", style: "color:var(--text)", text: "Local: " + (p.local || "–") }));
    card.appendChild(checklistEl(p.checklist, function (lista) {
      api("/pericias/" + p.id, { method: "PATCH", body: { checklist: lista } }).then(function () { recarregarReq(d.id, g); }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
    }));
    var situ = sel(opcoesDe(est.cat && est.cat.situacoes_pericia), p.situacao, { "aria-label": "Situação da perícia" });
    situ.addEventListener("change", function () {
      api("/pericias/" + p.id, { method: "PATCH", body: { situacao: situ.value } }).then(function () { recarregarReq(d.id, g); recarregarTudo(); });
    });
    card.appendChild(el("div", { class: "inss-linha" }, [
      campo("Situação", situ),
      btn("Copiar mensagem ao cliente", "baixar", "", function () { copiarMensagem(p.id); })
    ]));
    return card;
  }

  function copiarMensagem(pid) {
    api("/pericias/" + pid + "/mensagem").then(function (j) {
      var texto = j.texto;
      var area = el("div", { class: "inss-texto-cliente", text: texto });
      var copiar = btn("Copiar texto", "baixar", "inss-btn-p", function () {
        var ok = function () { R.aviso("Mensagem copiada. Envie pelo canal do escritório."); };
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(ok, function () { copiarFallback(texto); ok(); });
        else { copiarFallback(texto); ok(); }
      });
      var g = R.gaveta({ titulo: "Mensagem ao cliente", sub: "Revise, copie e envie. Nada é enviado automaticamente.", largura: 560 });
      g.corpo.appendChild(area);
      g.corpo.appendChild(el("div", { class: "inss-linha", style: "margin-top:12px" }, [copiar]));
    }).catch(function (e) { R.aviso(msgErro(e), "erro"); });
  }
  function copiarFallback(texto) {
    var ta = el("textarea", { style: "position:fixed;left:-9999px;top:0", text: texto });
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    ta.remove();
  }

  function formPericia(d, g) {
    var data = inp("date", ""), hora = inp("time", ""), local = inp("text", "", { placeholder: "Ex.: APS do bairro" });
    var tipo = sel(opcoesDe(est.cat && est.cat.tipos_pericia), "medica");
    var box = el("div", { class: "inss-bloco", style: "margin-top:10px;background:var(--surface-solid,var(--surface))" }, [
      el("h4", { text: "Agendar perícia ou avaliação" }),
      el("div", { class: "inss-linha" }, [campo("Data", data), campo("Horário", hora), campo("Tipo", tipo)]),
      campo("Local (APS)", local, true)
    ]);
    box.appendChild(el("p", { class: "inss-nota", text: "O checklist do que o cliente leva é preenchido pelo tipo e pode ser editado depois." }));
    box.appendChild(el("div", { class: "inss-linha" }, [
      btn("Salvar perícia", "mais", "inss-btn-p", function () {
        if (!data.value) { R.aviso("Informe a data.", "erro"); return; }
        api("/requerimentos/" + d.id + "/pericias", { method: "POST", body: { data: data.value, hora: hora.value,
          local: local.value, tipo: tipo.value } })
          .then(function () { R.aviso("Perícia registrada."); recarregarReq(d.id, g); recarregarTudo(); })
          .catch(function (e) { R.aviso(msgErro(e), "erro"); });
      })
    ]));
    return box;
  }

  /* formulario de cadastro/edicao (gaveta propria: ao salvar, volta para o requerimento) */
  function abrirForm(d, gPai) {
    var editando = !!d;
    var cat = est.cat || { status: {}, canais: {}, beneficios: [] };
    var g = R.gaveta({ titulo: editando ? "Editar requerimento" : "Novo requerimento", sub: editando ? d.cliente : "Cadastro do requerimento administrativo", largura: 760 });
    est.gaveta = g;
    var v = d || {};
    var cliente = inp("text", v.cliente, { required: true });
    var cpf = inp("text", "", { placeholder: editando ? "Guardado (mascarado). Digite só para trocar." : "000.000.000-00", inputmode: "numeric" });
    var beneficio = inp("text", v.beneficio, { list: "inss-especies", placeholder: "Ex.: B41" });
    var datalist = el("datalist", { id: "inss-especies" });
    var especies = {};
    (cat.beneficios || []).forEach(function (b) {
      var cod = typeof b === "string" ? b : b.codigo, nome = typeof b === "string" ? "" : b.nome;
      if (nome) especies[cod] = nome;
      datalist.appendChild(el("option", { value: cod, label: nome || cod }));
    });
    var dicaEspecie = el("p", { class: "inss-nota", "aria-live": "polite" });
    var mostrarDica = function () {
      var c = (beneficio.value || "").trim().toUpperCase();
      dicaEspecie.textContent = especies[c] ? c + " · " + especies[c] : (c && Object.keys(especies).length ? "Código fora da lista de espécies citadas: confira no extrato do benefício." : "");
    };
    beneficio.addEventListener("input", mostrarDica);
    mostrarDica();
    var protocolo = inp("text", v.protocolo);
    var der = inp("date", v.der);
    var nb = inp("text", v.nb);
    var canal = sel(cat.canais, v.canal || "meu_inss");
    var status = sel(cat.status, v.status || "em_analise");
    var ciencia = inp("date", v.ciencia_indeferimento, { "aria-label": "Ciência do indeferimento" });
    var resp = inp("text", v.responsavel);
    var obs = el("textarea", { class: "ry-inp", rows: "3", text: v.observacoes || "" });
    var erro = el("p", { class: "inss-erro", role: "alert" });
    var form = el("div", { class: "inss-grade-form" }, [
      campo("Cliente", cliente, true),
      campo("CPF (opcional)", cpf),
      el("div", {}, [campo("Espécie (código)", beneficio), dicaEspecie]), campo("Protocolo", protocolo),
      campo("DER", der), campo("NB", nb),
      campo("Canal", canal), campo("Status", status),
      campo("Ciência do indeferimento", ciencia), campo("Responsável", resp),
      campo("Observações", obs, true),
      erro, datalist
    ]);
    g.corpo.appendChild(form);
    g.corpo.appendChild(el("div", { class: "inss-linha", style: "margin-top:14px;justify-content:flex-end" }, [
      btn("Cancelar", "x", "", function () { g.fechar(); if (est.gaveta === g) est.gaveta = null; if (editando && gPai) abrirReq(d.id); }),
      btn("Salvar", "check", "inss-btn-p", function () {
        erro.textContent = "";
        if (!cliente.value.trim()) { erro.textContent = "Informe o cliente."; return; }
        var body = { cliente: cliente.value.trim(), cpf: cpf.value.trim(), beneficio: beneficio.value.trim(), protocolo: protocolo.value.trim(),
          der: der.value || null, nb: nb.value.trim(), canal: canal.value, status: status.value,
          ciencia_indeferimento: ciencia.value || null, responsavel: resp.value.trim(), observacoes: obs.value };
        if (editando) { body.ultima_consulta = v.ultima_consulta || null; }
        var op = editando ? api("/requerimentos/" + d.id, { method: "PATCH", body: body }) : api("/requerimentos", { method: "POST", body: body });
        op.then(function (r) {
          R.aviso(editando ? "Dados salvos." : "Requerimento cadastrado.");
          est.gaveta = null; g.fechar();
          recarregarTudo();
          abrirReq(r.id);
        }).catch(function (e) { erro.textContent = msgErro(e); });
      })
    ]));
  }

  /* ------------------------------------------------------------ pericias da semana */
  function renderPericiasSemana() {
    var c = est.corpo;
    c.innerHTML = "";
    c.appendChild(el("p", { class: "inss-nota", text: "Perícias e avaliações agendadas para os próximos 7 dias." }));
    var lista = el("ul", { class: "inss-rows", style: "margin-top:10px" });
    c.appendChild(lista);
    api("/pericias").then(function (j) {
      lista.innerHTML = "";
      if (!j.itens.length) { lista.appendChild(vazio("calendario", "Nenhuma perícia nos próximos 7 dias.")); return; }
      j.itens.forEach(function (p) {
        var li = el("li", {});
        var b = el("button", { type: "button", class: "inss-row", on: { click: function () { abrirReq(p.requerimento_id); } } });
        var dt = p.data ? new Date(p.data + "T12:00:00") : null;
        b.appendChild(el("span", { class: "inss-row-txt" }, [
          el("b", { text: p.cliente }),
          el("small", { text: (dt ? SEMANA[dt.getDay()] + ", " : "") + dataBR(p.data) + (p.hora ? " às " + p.hora : "") + "  ·  " + (p.local || "local não informado") })
        ]));
        b.appendChild(el("span", { class: "inss-row-dir" }, [chip(p.tipo_txt, "k-ciano"), chip(p.situacao_txt, "k-cinza")]));
        li.appendChild(b);
        lista.appendChild(li);
      });
    }).catch(function (e) { lista.appendChild(alerta("erro", "Não consegui ler as perícias: " + msgErro(e))); });
  }

  /* ------------------------------------------------------------ importar CSV */
  function renderImportar() {
    var c = est.corpo;
    c.innerHTML = "";
    var area = el("textarea", { class: "ry-inp", rows: "9", "aria-label": "Conteúdo do CSV", style: "font-family:'Public Sans',system-ui,sans-serif;font-size:12.5px",
      placeholder: "cliente;cpf;beneficio;protocolo;der;nb;canal;status;ciencia_indeferimento;responsavel;observacoes\nCLIENTE EXEMPLO;000.000.000-00;B41;EXEMPLO-001;01/02/2026;NB-EXEMPLO;Meu INSS;Em análise;;Responsável exemplo;" });
    var res = el("div", { style: "margin-top:12px" });
    function enviar(confirmar) {
      res.innerHTML = "";
      if (!area.value.trim()) { res.appendChild(alerta("erro", "Cole o conteúdo do CSV.")); return; }
      api("/importar", { method: "POST", body: { csv: area.value, confirmar: confirmar } }).then(function (j) {
        if (confirmar) {
          res.appendChild(alerta("ok", j.gravados + " requerimento(s) gravado(s)."));
          R.aviso(j.gravados + " requerimento(s) importado(s).");
          area.value = "";
          api("/resumo").then(function (r) { est.resumo = r; atualizarKpis(); });
          return;
        }
        res.appendChild(el("p", { class: "inss-nota", text: j.validas + " linha(s) válida(s). Conferidas antes de gravar:" }));
        if (j.previa && j.previa.length) {
          var ul = el("ul", { class: "inss-lista-simples", style: "margin-top:6px" });
          j.previa.forEach(function (p) { ul.appendChild(el("li", {}, [el("span", { text: p.cliente }), el("span", { class: "inss-mono", text: "CPF " + p.cpf_mascarado })])); });
          res.appendChild(ul);
        }
        if (j.erros && j.erros.length) {
          var ue = el("ul", { class: "inss-lista-simples", style: "margin-top:8px" });
          j.erros.forEach(function (e) { ue.appendChild(el("li", { class: "inss-erro" }, [el("span", { text: "Linha " + e.linha + ": " + e.erro })])); });
          res.appendChild(ue);
          res.appendChild(el("p", { class: "inss-nota", text: "Corrija as linhas com erro. Elas não serão gravadas." }));
        }
        if (j.validas) res.appendChild(btn("Gravar " + j.validas + " linha(s)", "check", "inss-btn-p", function () { enviar(true); }));
      }).catch(function (e) { res.appendChild(alerta("erro", msgErro(e))); });
    }
    c.appendChild(el("section", { class: "ry-card inss-card" }, [
      el("h3", { text: "Importar requerimentos por CSV" }),
      el("p", { class: "inss-nota", text: "Cabeçalho com a coluna cliente (obrigatória). Separador ; ou ,. Datas DD/MM/AAAA. Canal: Meu INSS, 135 ou APS. CPF é opcional e fica mascarado na lista." }),
      el("div", { style: "margin-top:10px" }, [area]),
      el("div", { class: "inss-linha", style: "margin-top:10px" }, [
        btn("Conferir", "lupa", "", function () { enviar(false); }),
      ]),
      res
    ]));
  }

  /* ------------------------------------------------------------ partida */
  injetarCss();
  R.vigiar(function () {
    try { montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[inss-adm]", e); }
  });
  window.ESCInssAdm = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
