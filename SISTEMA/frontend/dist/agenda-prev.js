/* Modulo "Agenda do escritorio" da Faya Barreiros (tela /agenda-prev).
   Calendario mensal (arrastar para remarcar), listas por responsavel, avisos de hoje e amanha,
   edicao completa (gaveta), relatorio mensal (imprimir/PDF e copiar) e importacao (LegalMail e CSV).
   Backend: /api/agenda-prev (routers/agenda_prev.py). Depende de advp-base.js (window.ESCR).
   Item "Agenda do escritorio" no menu lateral. A rota nao existe no bundle: a tela e montada sobre
   a area de conteudo (menu e topo continuam). Nao mexe no bundle. Sem emoji: icones pelo ico(). */
(function () {
  "use strict";
  if (window.__escAgendaPrev || !window.ESCR) return;
  window.__escAgendaPrev = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/agenda-prev", ROTA = "/agenda-prev";
  var COR = { Deadline: "#A67C1E", Hearing: "#7A1F35", Event: "#4a6b8a", Task: "#2b8079", Meeting: "#7a5aa6",
    Dispatch: "#7b7b7b", MedicalExam: "#3f8a3a", CalculoPrev: "#a83e8c", Protocolo: "#2f55c4" };
  var SITUACOES = [["", "Todas"], ["p", "Pendentes"], ["v", "Vencidas"], ["c", "Concluídas"]];

  var CSS = ".agp-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}" +
    ".agp-tela .agp-num,.agp-num{font-family:\"JetBrains Mono\",ui-monospace,Consolas,monospace;font-variant-numeric:tabular-nums}" +
    ".agp-cab h1{font-family:Merriweather,Georgia,serif;font-size:24px;line-height:1.2;margin:0;color:var(--text)}" +
    ".agp-cab p{margin:6px 0 0;font-size:13.5px;line-height:1.5;color:var(--muted);max-width:72ch}" +
    ".agp-kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:18px 0 14px}" +
    ".agp-kpi{position:relative;border:1px solid var(--border);border-radius:14px;background:var(--surface-solid,var(--surface));padding:10px 14px 10px 16px;min-width:0;overflow:hidden}" +
    ".agp-kpi::before{content:\"\";position:absolute;left:0;top:10px;bottom:10px;width:2px;border-radius:2px;background:var(--gold)}" +
    ".agp-kpi b{display:block;font-family:\"JetBrains Mono\",ui-monospace,Consolas,monospace;font-size:22px;color:var(--text);font-variant-numeric:tabular-nums}" +
    ".agp-kpi span{font-size:10.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--esc-rotulo,var(--muted))}" +
    ".agp-kpi.atr::before{background:var(--esc-vermelho,#b3261e)}.agp-kpi.atr b{color:var(--esc-vermelho,#b3261e)}" +
    ".agp-avisos{border:1px solid color-mix(in srgb,var(--gold) 40%,transparent);border-radius:16px;padding:14px 16px;background:var(--surface-solid,var(--surface));margin-bottom:14px}" +
    ".agp-av-tit{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--esc-rotulo,var(--muted));margin:0 0 10px}" +
    ".agp-av-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}" +
    ".agp-av b{font-size:13.5px;color:var(--text)}" +
    ".agp-av-item{display:block;width:100%;text-align:left;background:none;border:0;border-bottom:1px solid var(--border);padding:6px 2px;color:var(--text);font:inherit;font-size:13px;cursor:pointer}" +
    ".agp-av-item:hover{color:var(--gold)}" +
    ".agp-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;margin:6px 0 4px}" +
    ".agp-grupo{display:flex;flex-wrap:wrap;gap:8px;align-items:center}" +
    ".agp-mes{font-family:Merriweather,Georgia,serif;font-size:18px;margin:0 8px;min-width:200px;text-align:center;color:var(--text)}" +
    ".agp-filtros{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0 8px}" +
    ".agp-filtros .ry-inp{max-width:210px}" +
    ".agp-busca{min-width:240px;flex:1 1 240px;max-width:360px}" +
    ".agp-pressionado[aria-pressed=\"true\"]{background:var(--gold);color:#fff;border-color:var(--gold)}" +
    ".agp-legenda{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--muted);margin:6px 0 10px}" +
    ".agp-legenda i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}" +
    ".agp-restrito{font-size:12.5px;color:var(--muted);margin:0 0 8px}" +
    ".agp-cal{display:flex;flex-direction:column;border:1px solid var(--border);border-radius:14px;overflow:hidden;background:var(--surface-solid,var(--surface))}" +
    ".agp-dow,.agp-sem{display:grid;grid-template-columns:repeat(7,minmax(0,1fr))}" +
    ".agp-dow div{padding:8px 10px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);border-bottom:1px solid var(--border)}" +
    ".agp-dia{min-height:128px;padding:6px;border-right:1px solid var(--border);border-bottom:1px solid var(--border);display:flex;flex-direction:column;gap:5px;min-width:0}" +
    ".agp-dia:nth-child(7n){border-right:0}" +
    ".agp-sem:last-child .agp-dia{border-bottom:0}" +
    ".agp-dia.fora{background:color-mix(in srgb,var(--text) 3%,transparent);opacity:.6}" +
    ".agp-dia.hoje{background:color-mix(in srgb,var(--gold) 12%,transparent)}" +
    ".agp-dia.sobre{outline:2px dashed var(--gold);outline-offset:-3px}" +
    ".agp-dh{display:flex;justify-content:space-between;align-items:center;font-variant-numeric:tabular-nums;font-weight:700;font-size:13px;color:var(--text)}" +
    ".agp-dh small{font-weight:400;color:var(--muted);margin-left:4px;text-transform:capitalize}" +
    ".agp-dia.hoje .agp-dh{color:var(--gold)}" +
    ".agp-mais{border:0;background:none;color:var(--muted);padding:0 6px;font-size:16px;line-height:1;cursor:pointer}" +
    ".agp-mais:hover{color:var(--gold)}" +
    ".agp-chip{--agp-c:#777;text-align:left;width:100%;background:var(--surface,#fff);border:1px solid var(--border);border-left:4px solid var(--agp-c);border-radius:6px;padding:4px 6px;display:block;cursor:pointer;font:inherit;font-size:12px;line-height:1.3;color:var(--text)}" +
    ".agp-chip:hover{border-color:var(--agp-c)}" +
    ".agp-chip:focus-visible,.agp-lmain:focus-visible,.agp-av-item:focus-visible{outline:2px solid var(--gold);outline-offset:2px}" +
    ".agp-chip .agp-cn{display:block;font-weight:600;overflow-wrap:anywhere}" +
    ".agp-chip .agp-cm{display:block;color:var(--muted);overflow-wrap:anywhere}" +
    ".agp-chip .agp-ch{font-variant-numeric:tabular-nums;color:var(--agp-c);font-weight:700}" +
    ".agp-chip .agp-src{display:inline-block;font-size:10px;letter-spacing:.05em;text-transform:uppercase;border:1px solid var(--border);border-radius:3px;padding:0 4px;margin-left:4px;color:var(--muted)}" +
    ".agp-chip .agp-hon{display:block;color:var(--esc-verde,#2f7d57);font-weight:600}" +
    ".agp-chip.atrasado{background:color-mix(in srgb,var(--esc-vermelho,#b3261e) 10%,transparent);--agp-c:var(--esc-vermelho,#b3261e)}" +
    ".agp-chip.atrasado .agp-cn,.agp-chip.atrasado .agp-ch{color:var(--esc-vermelho,#b3261e)}" +
    ".agp-chip.feito{opacity:.55}.agp-chip.feito .agp-cn{text-decoration:line-through}" +
    ".agp-chip.arrastando{opacity:.35}" +
    ".agp-vazio{color:var(--muted);padding:14px;text-align:center;font-size:13.5px}" +
    ".agp-nota{font-size:12.5px;line-height:1.5;color:var(--muted);margin:0}" +
    ".agp-alerta{font-size:13px;padding:8px 10px;border-radius:8px;border:1px solid var(--border);background:var(--surface-2,transparent);color:var(--text)}" +
    ".agp-alerta.erro{border-color:var(--esc-vermelho,#b3261e);color:var(--esc-vermelho,#b3261e)}" +
    ".agp-listas{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}" +
    ".agp-lista{border:1px solid var(--border);border-radius:14px;background:var(--surface-solid,var(--surface));padding:14px 16px;min-width:0}" +
    ".agp-lista h2{font-family:Merriweather,Georgia,serif;font-size:15px;margin:0;color:var(--text)}" +
    ".agp-lista .agp-cnt{font-size:12.5px;color:var(--muted);margin:4px 0 8px}" +
    ".agp-lista .agp-cnt b{color:var(--esc-vermelho,#b3261e)}" +
    ".agp-lrow{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:10px;align-items:center;padding:7px 4px;border-top:1px solid var(--border)}" +
    ".agp-lrow.feito{opacity:.6}.agp-lrow.feito .agp-ln{text-decoration:line-through}" +
    ".agp-lrow.atrasado .agp-ld,.agp-lrow.atrasado .agp-ln{color:var(--esc-vermelho,#b3261e)}" +
    ".agp-lmain{text-align:left;background:none;border:0;padding:0;color:var(--text);font:inherit;cursor:pointer;min-width:0;display:grid;gap:2px}" +
    ".agp-ld{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}" +
    ".agp-ln{font-size:13.5px;font-weight:600;overflow-wrap:anywhere}" +
    ".agp-lm{font-size:12px;color:var(--muted);overflow-wrap:anywhere}" +
    ".agp-lrow select{max-width:150px}" +
    ".agp-form{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 14px}" +
    ".agp-form .agp-full{grid-column:1/-1}" +
    ".agp-form textarea.ry-inp{min-height:12em;resize:vertical;line-height:1.5}" +
    ".agp-chk{display:flex;gap:8px;align-items:center;font-size:13.5px;color:var(--text)}" +
    ".agp-chks{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:6px 12px}" +
    ".agp-chks label{display:flex;gap:7px;align-items:center;font-size:13px;color:var(--text);text-transform:capitalize}" +
    ".agp-acoes{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-top:14px}" +
    ".agp-acoes div{display:flex;gap:8px;flex-wrap:wrap}" +
    ".agp-perigo{color:var(--esc-vermelho,#b3261e)}" +
    ".agp-erro-form{color:var(--esc-vermelho,#b3261e);font-size:13px;min-height:1em}" +
    ".agp-txt{font-family:\"JetBrains Mono\",ui-monospace,Consolas,monospace;font-size:12px;width:100%}" +
    ".agp-sec{display:grid;gap:10px;padding:14px;border:1px solid var(--border);border-radius:12px;margin-bottom:14px}" +
    ".agp-sec h3{font-family:Merriweather,Georgia,serif;font-size:15px;margin:0;color:var(--text)}" +
    ".agp-res{display:grid;gap:8px;margin-top:10px}" +
    ".agp-res h3{font-size:13px;margin:8px 0 0;color:var(--text)}" +
    ".agp-res .agp-lin{font-size:12.5px;color:var(--text);border-top:1px solid var(--border);padding:5px 0;overflow-wrap:anywhere}" +
    ".agp-tab{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:8px}" +
    ".agp-tab th,.agp-tab td{border-bottom:1px solid var(--border);padding:6px 6px;text-align:left;vertical-align:top}" +
    ".agp-tab th{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}" +
    ".agp-tab .dir,.agp-tab th.dir{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}" +
    ".agp-tot{margin:12px 0 0;display:grid;gap:4px;font-size:13px;color:var(--text)}" +
    ".agp-tot .grande{font-weight:700;font-size:14px}" +
    ".agp-rel-topo{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px}" +
    ".agp-print-tit{font-family:Merriweather,Georgia,serif;font-size:18px;margin:0 0 4px;color:#000}" +
    "@media (prefers-reduced-motion:reduce){.agp-chip{transition:none}}" +
    "@media (max-width:900px){.agp-tela{padding:18px 16px 40px}.agp-listas,.agp-av-cols{grid-template-columns:minmax(0,1fr)}}" +
    "@media (max-width:760px){.agp-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.agp-dow{display:none}.agp-sem{grid-template-columns:minmax(0,1fr)}.agp-dia{min-height:0;border-right:0}.agp-dia.vazio{display:none}.agp-form{grid-template-columns:minmax(0,1fr)}.agp-mes{min-width:0}}" +
    "#agp-print{display:none}" +
    "@media print{body>*:not(#agp-print){display:none!important}#agp-print{display:block!important;position:static;padding:14px;color:#000;background:#fff;font:11pt Georgia,serif}#agp-print table{width:100%;border-collapse:collapse;font-size:10pt}#agp-print th,#agp-print td{border-bottom:1px solid #999;padding:4px;text-align:left}#agp-print .dir{text-align:right}#agp-print .agp-tot{margin-top:10px}}";

  function injetarCss() {
    if (document.getElementById("ss-agp-estilos")) return;
    var s = el("style", { id: "ss-agp-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  var est = {
    aberta: false, raiz: null, conteudo: null, displayAnterior: "", pendenteReload: location.pathname === ROTA,
    meta: null, itens: [], avisos: null, view: "cal", mes: "", dia: "",
    f: { tipo: "", servico: "", situacao: "", responsavel: "", q: "" },
    reqId: 0, timerBusca: null, gaveta: null, els: null, relAtual: null
  };

  /* ------------------------------------------------------------ utilitarios */
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function isoDe(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parseIso(s) { var p = s.split("-").map(Number); return new Date(p[0], p[1] - 1, p[2]); }
  function brData(s) { return s ? s.split("-").reverse().join("/") : ""; }
  function brl(v) { return Number(v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }); }
  function mesNome(m) {
    var p = m.split("-").map(Number);
    var t = new Date(p[0], p[1] - 1, 1).toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
    return t.charAt(0).toUpperCase() + t.slice(1);
  }
  function rotuloMeses(ms) { return ms.map(mesNome).join(", "); }
  function formatMoeda(n) { return new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n || 0); }
  function parseMoeda(s) {
    s = String(s || "").replace(/[^\d,.\-]/g, "");
    if (!s) return 0;
    if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
    else if ((s.match(/\./g) || []).length > 1 || /\.\d{3}$/.test(s)) s = s.replace(/\./g, "");
    var n = parseFloat(s);
    return isFinite(n) ? Math.round(n * 100) / 100 : 0;
  }
  function msgErro(e) {
    var m = String((e && e.message) || e || "");
    if (/Failed to fetch|NetworkError|Load failed/i.test(m)) return "Não consegui falar com o servidor agora. Verifique a conexão e tente de novo.";
    if (/^Erro 403/.test(m)) return "Você não tem permissão para esta ação.";
    if (/^Erro 401/.test(m)) return "Sua sessão expirou. Entre de novo no sistema.";
    return m || "Algo não deu certo. Tente de novo.";
  }
  function erro(e) { R.aviso(msgErro(e), "erro"); }
  function alerta(tipo, txt) { return el("div", { class: "agp-alerta " + (tipo || ""), role: tipo === "erro" ? "alert" : "status", text: txt }); }
  function podeEditar() { return !!(est.meta && est.meta.pode_editar_tudo); }
  function hojeIso() { return est.meta ? est.meta.hoje : isoDe(new Date()); }
  function resumoResp(r) { return r ? String(r).split(" ")[0] : ""; }
  function detalhe(i) {
    return [i.contratante ? "Contratante: " + i.contratante : "", i.cliente ? "Cliente: " + i.cliente : "",
      i.servico || "", i.tipo_rotulo || ""].filter(Boolean).join(" · ");
  }
  function selResp(valor, vazio) {
    var ops = est.meta.responsaveis.map(function (n) { return [n, n]; });
    if (valor && ops.every(function (x) { return x[0] !== valor; })) ops.push([valor, valor]);
    return R.selecao(ops, valor || "", vazio);
  }

  /* ------------------------------------------------------------ dados */
  function carregarItens() {
    var p = { tipo: est.f.tipo, servico: est.f.servico, situacao: est.f.situacao, responsavel: est.f.responsavel, q: est.f.q };
    if (est.view === "cal") { var g = grade(); p.inicio = g[0]; p.fim = g[g.length - 1]; }
    var qs = Object.keys(p).filter(function (k) { return p[k]; })
      .map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(p[k]); });
    var id = ++est.reqId;
    return R.api(API + "/itens" + (qs.length ? "?" + qs.join("&") : "")).then(function (r) {
      if (id === est.reqId) est.itens = r.itens;
    });
  }
  function atualizar() {
    if (!est.meta) return Promise.resolve();
    return Promise.all([
      carregarItens(),
      R.api(API + "/avisos").then(function (a) { est.avisos = a; }).catch(function () { est.avisos = null; })
    ]).then(desenhar).catch(erro);
  }
  function grade() {
    var p = est.mes.split("-").map(Number), y = p[0], mo = p[1];
    var ini = new Date(y, mo - 1, 1), fim = new Date(y, mo, 0);
    ini.setDate(ini.getDate() - ini.getDay());
    fim.setDate(fim.getDate() + (6 - fim.getDay()));
    var out = [];
    for (var d = new Date(ini); d <= fim; d.setDate(d.getDate() + 1)) out.push(isoDe(d));
    return out;
  }

  /* ------------------------------------------------------------ montagem da tela */
  function montarShell() {
    var m = est.meta, admin = podeEditar();
    var E = est.els = {};
    var tipos = m.tipos.map(function (t) { return [t.chave, t.rotulo]; });

    E.kpis = el("div", { class: "agp-kpis" });
    E.avisos = el("div");
    E.mes = el("h2", { class: "agp-mes" });
    E.visaoCal = R.botao("Calendário", "calendario", "agp-pressionado", function () { trocarVisao("cal"); });
    E.visaoLista = R.botao("Listas por responsável", "lista", "", function () { trocarVisao("lista"); });
    var acoes = [];
    if (admin) {
      acoes.push(R.botao("Novo prazo", "mais", "ry-pri", function () { abrirEdicao(null, hojeIso()); }));
      acoes.push(R.botao("Importar", "baixar", "", abrirImportacao));
      acoes.push(R.botao("Relatório mensal", "doc", "", abrirRelatorio));
    }
    var barra = el("div", { class: "agp-bar" }, [
      el("div", { class: "agp-grupo" }, [
        R.botao("Anterior", "", "", function () { mudarMes(-1); }, { "aria-label": "Mês anterior" }),
        E.mes,
        R.botao("Próximo", "", "", function () { mudarMes(1); }, { "aria-label": "Próximo mês" }),
        R.botao("Hoje", "", "", function () { est.mes = hojeIso().slice(0, 7); atualizar(); })
      ]),
      el("div", { class: "agp-grupo" }, [E.visaoCal, E.visaoLista])
    ]);
    var acoesBar = admin ? el("div", { class: "agp-grupo" }, acoes) : null;

    var busca = el("input", { class: "ry-inp agp-busca", type: "search", placeholder: "Buscar título, cliente, processo, observação",
      "aria-label": "Buscar prazos", value: est.f.q || "" });
    busca.addEventListener("input", function () {
      clearTimeout(est.timerBusca);
      est.timerBusca = setTimeout(function () { est.f.q = busca.value.trim(); atualizar(); }, 250);
    });
    var filtro = function (txt, valor, opcoes, campo) {
      var s = R.selecao(opcoes, valor, null);
      s.setAttribute("aria-label", txt);
      s.addEventListener("change", function () { est.f[campo] = s.value; atualizar(); });
      return el("label", { class: "agp-rot-f" }, [txt, s]);
    };
    var filtros = el("div", { class: "agp-filtros" }, [
      filtro("Tipo", est.f.tipo, [["", "Todos os tipos"]].concat(tipos), "tipo"),
      filtro("Serviço", est.f.servico, [["", "Todos os serviços"]].concat(m.servicos.map(function (s) { return [s, s]; })), "servico"),
      filtro("Situação", est.f.situacao, SITUACOES, "situacao"),
      admin ? filtro("Responsável", est.f.responsavel, [["", "Todos"]].concat(m.responsaveis.map(function (n) { return [n, n]; })), "responsavel") : null,
      busca
    ]);
    var legenda = el("div", { class: "agp-legenda" }, m.tipos.map(function (t) {
      return el("span", {}, [el("i", { style: "background:" + (COR[t.chave] || "#777") }), t.rotulo]);
    }).concat([el("span", {}, [el("i", { style: "background:var(--esc-vermelho,#b3261e)" }), "Vencido (data passada e não concluído)"])]));
    E.corpo = el("div");

    var topo = [el("header", { class: "agp-cab" }, [
      el("h1", { text: "Agenda do escritório" }),
      el("p", { text: "Prazos, audiências, perícias e compromissos da equipe. Os prazos importados do LegalMail já vêm com o prazo final calculado." })
    ])];
    if (m.restrito_a) topo.push(el("p", { class: "agp-restrito", text: "Exibindo somente os prazos de " + m.restrito_a + ". Você pode marcar como concluído e editar as observações." }));

    est.raiz.replaceChildren();
    est.raiz.appendChild(el("div", { class: "agp-wrap" }, topo.concat([
      E.kpis, E.avisos, barra,
      acoesBar ? el("div", { class: "agp-bar" }, [el("span"), acoesBar]) : null,
      filtros, legenda, E.corpo
    ])));
    E.visaoCal.setAttribute("aria-pressed", "true");
    E.visaoLista.setAttribute("aria-pressed", "false");
  }
  function desenhar() {
    if (!est.els) return;
    var E = est.els;
    E.mes.textContent = mesNome(est.mes);
    E.visaoCal.setAttribute("aria-pressed", String(est.view === "cal"));
    E.visaoLista.setAttribute("aria-pressed", String(est.view === "lista"));
    E.visaoCal.classList.toggle("agp-pressionado", est.view === "cal");
    E.visaoLista.classList.toggle("agp-pressionado", est.view === "lista");
    renderKpis();
    renderAvisos();
    E.corpo.replaceChildren(est.view === "cal" ? calendario() : listas());
  }
  function renderKpis() {
    var hoje = hojeIso();
    var doMes = est.itens.filter(function (i) { return (i.data || "").slice(0, 7) === est.mes; });
    var k = [
      [doMes.length, "Prazos no mês", ""],
      [doMes.filter(function (i) { return !i.concluido; }).length, "Pendentes", ""],
      [doMes.filter(function (i) { return i.concluido; }).length, "Concluídos", ""],
      [doMes.filter(function (i) { return i.vencido; }).length, "Vencidos no mês", "atr"],
      [est.itens.filter(function (i) { return i.data === hoje && !i.concluido; }).length, "Hoje", ""]
    ];
    est.els.kpis.replaceChildren.apply(est.els.kpis, k.map(function (x) {
      return el("div", { class: "agp-kpi " + x[2] }, [el("b", { text: String(x[0]) }), el("span", { text: x[1] })]);
    }));
  }
  function renderAvisos() {
    var box = est.els.avisos;
    box.replaceChildren();
    var a = est.avisos;
    if (!a) return;
    var coluna = function (tit, lista) {
      var c = el("div", { class: "agp-av" }, [el("b", { text: tit + " · " + lista.length + (lista.length === 1 ? " prazo" : " prazos") })]);
      if (!lista.length) c.appendChild(el("p", { class: "agp-nota", text: "Nada pendente." }));
      lista.forEach(function (i) {
        c.appendChild(el("button", { type: "button", class: "agp-av-item", on: { click: function () { abrirEdicao(i, null); } } },
          [(i.hora ? i.hora + " · " : "") + i.titulo + (i.processo ? " · " + i.processo : "")]));
      });
      return c;
    };
    box.appendChild(el("section", { class: "agp-avisos" }, [
      el("h2", { class: "agp-av-tit", text: "Avisos de prazo" }),
      el("div", { class: "agp-av-cols" }, [
        coluna("Hoje, " + brData(a.hoje), a.prazos_hoje),
        coluna("Amanhã, " + brData(a.amanha), a.prazos_amanha)
      ])
    ]));
  }

  /* ------------------------------------------------------------ calendario */
  function podeArrastar() { return podeEditar(); }
  function calendario() {
    var hoje = hojeIso(), gr = grade(), mesAtual = est.mes;
    var porDia = {};
    est.itens.forEach(function (i) { (porDia[i.data] = porDia[i.data] || []).push(i); });
    Object.keys(porDia).forEach(function (d) {
      porDia[d].sort(function (a, b) { return (a.hora || "").localeCompare(b.hora || "") || String(a.titulo).localeCompare(String(b.titulo)); });
    });
    var cal = el("div", { class: "agp-cal" });
    cal.appendChild(el("div", { class: "agp-dow" }, ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"].map(function (d) { return el("div", { text: d }); })));
    for (var w = 0; w < gr.length; w += 7) {
      var sem = el("div", { class: "agp-sem" });
      gr.slice(w, w + 7).forEach(function (dia) {
        var fora = dia.slice(0, 7) !== mesAtual, lista = porDia[dia] || [];
        var celula = el("div", { class: "agp-dia" + (fora ? " fora" : "") + (dia === hoje ? " hoje" : "") + (!lista.length && fora ? " vazio" : ""), "data-dia": dia });
        var dt = parseIso(dia);
        var cab = el("div", { class: "agp-dh" }, [
          el("span", {}, [pad(dt.getDate()) + "/" + pad(dt.getMonth() + 1),
            el("small", { text: dt.toLocaleDateString("pt-BR", { weekday: "short" }).replace(".", "") })])
        ]);
        if (podeEditar()) cab.appendChild(el("button", { type: "button", class: "agp-mais", "aria-label": "Novo prazo em " + brData(dia), text: "+", on: { click: function () { abrirEdicao(null, dia); } } }));
        celula.appendChild(cab);
        lista.forEach(function (i) { celula.appendChild(chip(i)); });
        if (podeArrastar()) {
          celula.addEventListener("dragover", function (ev) {
            ev.preventDefault();
            ev.dataTransfer.dropEffect = "move";
            celula.classList.add("sobre");
          });
          celula.addEventListener("dragleave", function () { celula.classList.remove("sobre"); });
          celula.addEventListener("drop", function (ev) {
            ev.preventDefault();
            celula.classList.remove("sobre");
            var id = ev.dataTransfer.getData("text/plain");
            if (id) remarcar(id, dia);
          });
        }
        sem.appendChild(celula);
      });
      cal.appendChild(sem);
    }
    return cal;
  }
  function chip(i) {
    var cor = i.vencido ? "var(--esc-vermelho,#b3261e)" : (COR[i.tipo] || "#777");
    var c = el("div", { class: "agp-chip" + (i.concluido ? " feito" : "") + (i.vencido ? " atrasado" : ""), role: "button",
      tabindex: "0", style: "--agp-c:" + cor, title: i.titulo });
    if (podeArrastar()) {
      c.setAttribute("draggable", "true");
      c.addEventListener("dragstart", function (ev) {
        ev.dataTransfer.setData("text/plain", String(i.id));
        ev.dataTransfer.effectAllowed = "move";
        c.classList.add("arrastando");
      });
      c.addEventListener("dragend", function () { c.classList.remove("arrastando"); });
    }
    c.addEventListener("click", function () { abrirEdicao(i, null); });
    c.addEventListener("keydown", function (ev) { if (ev.key === "Enter") abrirEdicao(i, null); });
    var nome = el("span", { class: "agp-cn" }, [i.hora ? el("span", { class: "agp-ch", text: i.hora + " " }) : null, i.titulo || "(sem título)",
      i.responsavel ? el("span", { class: "agp-src", text: resumoResp(i.responsavel) }) : null]);
    c.appendChild(nome);
    var meta = [i.cliente, i.servico].filter(Boolean).join(" · ");
    if (meta) c.appendChild(el("span", { class: "agp-cm", text: meta }));
    if (i.honorarios > 0) c.appendChild(el("span", { class: "agp-hon", text: "Honorários " + brl(i.honorarios) }));
    return c;
  }
  function remarcar(id, dia) {
    var it = est.itens.filter(function (x) { return String(x.id) === String(id); })[0];
    if (!it || it.data === dia) return;
    R.api(API + "/itens/" + it.id, { method: "PUT", body: { data: dia } }).then(function () {
      R.aviso("Prazo remarcado para " + brData(dia) + ".", "ok");
      return atualizar();
    }).catch(erro);
  }

  /* ------------------------------------------------------------ listas por responsavel */
  function listas() {
    var m = est.meta, box = el("div", { class: "agp-listas" });
    var grupos = m.responsaveis.map(function (n) { return { nome: n, chave: n }; });
    grupos.push({ nome: "Sem responsável definido", chave: "" });
    grupos.forEach(function (g) {
      if (m.restrito_a && g.chave !== m.restrito_a) return;
      var l = est.itens.filter(function (i) {
        var dono = g.chave ? i.responsavel === g.chave : m.responsaveis.indexOf(i.responsavel) < 0;
        return dono && (!i.concluido || (i.data || "").slice(0, 7) === est.mes);
      });
      l.sort(function (a, b) {
        return (!!a.concluido - !!b.concluido) || String(a.data || "9").localeCompare(String(b.data || "9")) ||
          (a.hora || "").localeCompare(b.hora || "");
      });
      var pend = l.filter(function (i) { return !i.concluido; }).length;
      var atr = l.filter(function (i) { return i.vencido; }).length;
      var conc = l.length - pend;
      var cnt = el("div", { class: "agp-cnt" }, [pend + " pendente" + (pend === 1 ? "" : "s")]);
      if (atr) cnt.appendChild(el("span", {}, [" · ", el("b", { text: atr + " vencido" + (atr > 1 ? "s" : "") })]));
      cnt.appendChild(document.createTextNode(" · " + conc + " concluído" + (conc === 1 ? "" : "s")));
      var card = el("section", { class: "agp-lista" }, [el("h2", { text: g.nome }), cnt]);
      if (!l.length) card.appendChild(el("div", { class: "agp-vazio", text: "Nenhum prazo nesta lista." }));
      l.forEach(function (i) {
        var ck = el("input", { type: "checkbox", "aria-label": "Marcar como concluído" });
        ck.checked = !!i.concluido;
        ck.addEventListener("change", function () { alternar(i, ck.checked); });
        var principal = el("button", { type: "button", class: "agp-lmain", on: { click: function () { abrirEdicao(i, null); } } }, [
          el("span", { class: "agp-ld", text: (i.data ? brData(i.data).slice(0, 5) : "s/d") + (i.hora ? " " + i.hora : "") }),
          el("span", { class: "agp-ln", text: i.titulo || "(sem título)" }),
          el("span", { class: "agp-lm", text: detalhe(i) })
        ]);
        var linha = el("div", { class: "agp-lrow" + (i.concluido ? " feito" : "") + (i.vencido ? " atrasado" : "") }, [ck, principal]);
        if (podeEditar()) {
          var sel = selResp(i.responsavel || "", "Sem responsável");
          sel.setAttribute("aria-label", "Responsável do prazo");
          sel.addEventListener("change", function () { direcionar(i, sel.value); });
          linha.appendChild(sel);
        }
        card.appendChild(linha);
      });
      box.appendChild(card);
    });
    return box;
  }
  function alternar(i, v) {
    R.api(API + "/itens/" + i.id, { method: "PUT", body: { concluido: !!v } }).then(atualizar).catch(function (e) { erro(e); atualizar(); });
  }
  function direcionar(i, v) {
    R.api(API + "/itens/" + i.id, { method: "PUT", body: { responsavel: v } }).then(function () {
      R.aviso("Prazo direcionado.", "ok");
      return atualizar();
    }).catch(function (e) { erro(e); atualizar(); });
  }

  /* ------------------------------------------------------------ navegacao de mes e visao */
  function mudarMes(delta) {
    var p = est.mes.split("-").map(Number);
    var d = new Date(p[0], p[1] - 1 + delta, 1);
    est.mes = d.getFullYear() + "-" + pad(d.getMonth() + 1);
    atualizar();
  }
  function trocarVisao(v) {
    if (est.view === v) return;
    est.view = v;
    atualizar();
  }

  /* ------------------------------------------------------------ edicao (gaveta) */
  function fecharGaveta() {
    if (est.gaveta) { var g = est.gaveta; est.gaveta = null; g.fechar(); }
  }
  function abrirEdicao(i, dia) {
    var novo = !i, admin = podeEditar();
    if (novo && !admin) return;
    fecharGaveta();
    est.dia = dia || est.dia;
    var base = i || { titulo: "", cliente: "", contratante: "", servico: "", processo: "", tribunal: "", data: dia || hojeIso(),
      hora: "", tipo: "Deadline", responsavel: "", honorarios: 0, obs: "", concluido: false, url: "" };
    var restrito = !admin;
    var g = R.gaveta({ titulo: novo ? "Novo prazo" : "Editar prazo", sub: i && i.processo ? "Processo " + i.processo : "", largura: 760 });
    est.gaveta = g;

    var c = {};
    c.titulo = el("input", { class: "ry-inp", type: "text", maxlength: "300", value: base.titulo || "" });
    c.cliente = el("input", { class: "ry-inp", type: "text", maxlength: "200", value: base.cliente || "" });
    c.contratante = el("input", { class: "ry-inp", type: "text", maxlength: "200", value: base.contratante || "" });
    var servicos = est.meta.servicos.map(function (s) { return [s, s]; });
    if (base.servico && est.meta.servicos.indexOf(base.servico) < 0) servicos.push([base.servico, base.servico]);
    c.servico = R.selecao(servicos, base.servico || "", "Escolha o serviço");
    c.processo = el("input", { class: "ry-inp", type: "text", maxlength: "60", value: base.processo || "" });
    c.tribunal = el("input", { class: "ry-inp", type: "text", maxlength: "60", value: base.tribunal || "" });
    c.data = el("input", { class: "ry-inp", type: "date", value: base.data || "" });
    c.hora = el("input", { class: "ry-inp", type: "time", value: base.hora || "" });
    c.tipo = R.selecao(est.meta.tipos.map(function (t) { return [t.chave, t.rotulo]; }), base.tipo || "Deadline", null);
    c.responsavel = selResp(base.responsavel || "", "(sem responsável)");
    c.honorarios = el("input", { class: "ry-inp", type: "text", inputmode: "decimal", value: base.honorarios ? formatMoeda(base.honorarios) : "" });
    c.obs = el("textarea", { class: "ry-inp", rows: "8", "aria-label": "Observações" });
    c.obs.value = base.obs || "";
    c.concluido = el("input", { type: "checkbox" });
    c.concluido.checked = !!base.concluido;
    if (restrito) {
      ["titulo", "cliente", "contratante", "servico", "processo", "tribunal", "data", "hora", "tipo", "responsavel", "honorarios"]
        .forEach(function (k) { c[k].disabled = true; });
    }
    var erroForm = el("div", { class: "agp-erro-form", role: "alert" });
    var campo = function (rot, ctl, full) {
      var l = R.campo(rot, ctl);
      if (full) l.classList.add("agp-full");
      return l;
    };
    var form = el("div", { class: "agp-form" }, [
      campo("Título", c.titulo, true),
      campo("Cliente", c.cliente),
      campo("Contratante", c.contratante),
      campo("Serviço", c.servico),
      campo("Processo", c.processo),
      campo("Tribunal", c.tribunal),
      campo("Data", c.data),
      campo("Horário (vazio = dia inteiro)", c.hora),
      campo("Tipo", c.tipo),
      campo("Responsável", c.responsavel),
      campo("Honorários (R$)", c.honorarios),
      el("label", { class: "agp-chk agp-full" }, [c.concluido, " Concluído"]),
      campo("Observações", c.obs, true)
    ]);
    if (base.url) form.appendChild(el("div", { class: "agp-full agp-nota" }, [
      el("a", { href: base.url, target: "_blank", rel: "noopener", text: "Abrir na Tramitação Inteligente" })
    ]));
    form.appendChild(erroForm);

    var del = null;
    if (admin && !novo) {
      del = R.botao("Excluir", "x", "agp-perigo", function () {
        if (del.dataset.armado !== "1") {
          del.dataset.armado = "1";
          del.querySelector("span").textContent = "Confirmar exclusão";
          return;
        }
        R.api(API + "/itens/" + i.id, { method: "DELETE" }).then(function () {
          fecharGaveta();
          R.aviso("Prazo excluído.", "ok");
          return atualizar();
        }).catch(function (e) { erroForm.textContent = msgErro(e); });
      });
    }
    var salvar = R.botao("Salvar", "check", "ry-pri", function () {
      var body;
      if (restrito) {
        body = { concluido: c.concluido.checked, obs: c.obs.value.trim() };
      } else {
        body = {
          titulo: c.titulo.value.trim(), cliente: c.cliente.value.trim(), contratante: c.contratante.value.trim(),
          servico: c.servico.value, processo: c.processo.value.trim(), tribunal: c.tribunal.value.trim(),
          data: c.data.value, hora: c.hora.value, tipo: c.tipo.value, responsavel: c.responsavel.value,
          honorarios: parseMoeda(c.honorarios.value), obs: c.obs.value.trim(), concluido: c.concluido.checked
        };
        if (!body.titulo) { erroForm.textContent = "Título é obrigatório."; return; }
        if (!body.data) { erroForm.textContent = "Informe a data (AAAA-MM-DD ou pelo calendário)."; return; }
      }
      var p = novo ? R.api(API + "/itens", { method: "POST", body: body })
        : R.api(API + "/itens/" + i.id, { method: "PUT", body: body });
      p.then(function () {
        fecharGaveta();
        R.aviso("Prazo salvo.", "ok");
        return atualizar();
      }).catch(function (e) { erroForm.textContent = msgErro(e); });
    });
    var cancelar = R.botao("Cancelar", "", "", function () { fecharGaveta(); });
    g.corpo.appendChild(form);
    g.corpo.appendChild(el("div", { class: "agp-acoes" }, [
      el("div", {}, del ? [del] : []),
      el("div", {}, [cancelar, salvar])
    ]));
  }

  /* ------------------------------------------------------------ relatorio mensal */
  function tabelaRel(r, ms) {
    var no = el("div", { class: "agp-rel-no" });
    no.appendChild(el("p", { class: "agp-nota", text: "Trabalhos concluídos em " + rotuloMeses(ms) + " (" + r.total_concluidos + ")" }));
    if (!r.linhas.length) {
      no.appendChild(el("div", { class: "agp-vazio", text: "Nenhum trabalho concluído neste período." }));
    } else {
      var cab = ["Data", "Cliente", "Contratante", "Serviço", "Responsável", "Honorários"];
      var tb = el("tbody");
      r.linhas.forEach(function (l) {
        tb.appendChild(el("tr", {}, [
          el("td", { text: brData(l.data) }), el("td", { text: l.cliente || "" }), el("td", { text: l.contratante || "—" }),
          el("td", { text: l.servico || "—" }), el("td", { text: l.responsavel || "—" }),
          el("td", { class: "dir", text: l.honorarios > 0 ? brl(l.honorarios) : "—" })
        ]));
      });
      no.appendChild(el("table", { class: "agp-tab" }, [
        el("thead", {}, [el("tr", {}, cab.map(function (t, k) { return el("th", { class: k === 5 ? "dir" : "", text: t }); }))]), tb
      ]));
    }
    var linhas = [
      "Trabalhos concluídos: " + r.total_concluidos,
      "Honorários dos concluídos: " + brl(r.honorarios_total),
      "Total de prazos inseridos no mês: " + r.total_prazos_mes,
      "Concluídos: " + r.total_concluidos + " · Pendentes: " + r.pendentes + " (vencidos: " + r.vencidos + ")"
    ];
    no.appendChild(el("div", { class: "agp-tot" }, linhas.map(function (t, k) {
      return el("div", { class: k === 1 ? "grande" : "", text: t });
    }).concat(r.sem_valor ? [el("div", { class: "agp-nota", text: r.sem_valor + " concluído(s) sem valor lançado: conferir antes de enviar." })] : [])));
    return no;
  }
  function textoRel(r, ms) {
    var cab = ["Data", "Cliente", "Contratante", "Serviço", "Responsável", "Honorários"].join("\t");
    var lin = r.linhas.map(function (l) {
      return [brData(l.data), l.cliente || "", l.contratante || "—", l.servico || "—", l.responsavel || "—", l.honorarios > 0 ? brl(l.honorarios) : "—"].join("\t");
    });
    return ["RELATÓRIO MENSAL - " + rotuloMeses(ms).toUpperCase(), "", cab].concat(lin).concat([
      "", "Trabalhos concluídos: " + r.total_concluidos, "Honorários dos concluídos: " + brl(r.honorarios_total),
      "Total de prazos inseridos no mês: " + r.total_prazos_mes,
      "Concluídos: " + r.total_concluidos + " | Pendentes: " + r.pendentes + " (vencidos: " + r.vencidos + ")"
    ]).join("\n");
  }
  function abrirRelatorio() {
    if (!podeEditar()) return;
    fecharGaveta();
    var g = R.gaveta({ titulo: "Relatório mensal", sub: "Trabalhos concluídos por mês e contratante", largura: 960 });
    est.gaveta = g;
    var mesHoje = hojeIso().slice(0, 7);
    var meses = [];
    for (var k = 0; k < 14; k++) {
      var d = parseIso(mesHoje + "-01");
      d.setMonth(d.getMonth() - k);
      meses.push(isoDe(d).slice(0, 7));
    }
    var caixa = el("div", { class: "agp-chks" });
    var marcados = {};
    marcados[mesHoje] = true;
    meses.forEach(function (mm) {
      var cb = el("input", { type: "checkbox", value: mm });
      cb.checked = !!marcados[mm];
      cb.addEventListener("change", function () { atualizarRel(); });
      caixa.appendChild(el("label", {}, [cb, document.createTextNode(mesNome(mm))]));
    });
    var contr = R.selecao([], "", "Todos");
    contr.setAttribute("aria-label", "Contratante");
    contr.addEventListener("change", function () { atualizarRel(); });
    var corpoRel = el("div", { class: "agp-res" });
    var msg = el("div", { class: "agp-nota", role: "status" });
    var copiar = R.botao("Copiar relatório", "doc", "", function () {
      if (!est.relAtual) return;
      var txt = est.relAtual.texto;
      var fallback = function () {
        var ta = el("textarea", { style: "position:fixed;left:-9999px;top:0" });
        ta.value = txt;
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
        ta.remove();
        msg.textContent = ok ? "Relatório copiado." : "Não consegui copiar. Use o botão Imprimir / PDF.";
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(function () { msg.textContent = "Relatório copiado."; }, fallback);
      } else fallback();
    });
    var imprimir = R.botao("Imprimir / PDF", "baixar", "ry-pri", function () {
      if (!est.relAtual) return;
      var area = el("div", { id: "agp-print" });
      area.appendChild(el("h2", { class: "agp-print-tit", text: "Faya Barreiros Advocacia" }));
      area.appendChild(el("p", { class: "agp-nota", text: "Relatório mensal · " + rotuloMeses(est.relAtual.ms) }));
      area.appendChild(est.relAtual.no.cloneNode(true));
      document.body.appendChild(area);
      window.print();
      setTimeout(function () { area.remove(); }, 1500);
    });
    g.corpo.appendChild(el("div", { class: "agp-sec" }, [
      el("h3", { text: "Meses do relatório" }), caixa,
      el("div", { class: "agp-grupo" }, [el("span", { class: "agp-nota", text: "Contratante" }), contr])
    ]));
    g.corpo.appendChild(el("div", { class: "agp-rel-topo" }, [copiar, imprimir, msg]));
    g.corpo.appendChild(corpoRel);

    function atualizarRel() {
      var ms = Array.prototype.map.call(caixa.querySelectorAll("input:checked"), function (x) { return x.value; }).sort();
      if (!ms.length) {
        corpoRel.replaceChildren(el("div", { class: "agp-vazio", text: "Marque ao menos um mês." }));
        est.relAtual = null;
        return;
      }
      var q = "?meses=" + encodeURIComponent(ms.join(",")) + (contr.value ? "&contratante=" + encodeURIComponent(contr.value) : "");
      R.api(API + "/relatorio" + q).then(function (r) {
        var cur = contr.value;
        contr.replaceChildren.apply(contr, [new Option("Todos", "")].concat(r.contratantes.map(function (c) { return new Option(c.nome, c.chave); })));
        contr.value = r.contratantes.some(function (c) { return c.chave === cur; }) ? cur : "";
        var no = tabelaRel(r, ms);
        corpoRel.replaceChildren(no);
        est.relAtual = { ms: ms, no: no, texto: textoRel(r, ms) };
      }).catch(function (e) { corpoRel.replaceChildren(alerta("erro", msgErro(e))); });
    }
    atualizarRel();
  }

  /* ------------------------------------------------------------ importacao */
  function lerArquivo(file, ta, nomeEl) {
    if (!file) return;
    if (/\.pdf$/i.test(file.name)) {
      R.aviso("PDF não é lido aqui: copie o texto das intimações e cole na caixa.", "erro");
      return;
    }
    var fr = new FileReader();
    fr.onload = function () {
      ta.value = String(fr.result || "");
      nomeEl.textContent = "Arquivo carregado: " + file.name;
    };
    fr.onerror = function () { R.aviso("Não consegui ler o arquivo.", "erro"); };
    fr.readAsText(file, "utf-8");
  }
  function enviarImport(rota, corpo, saida) {
    if (!corpo.texto || !corpo.texto.trim()) {
      saida.replaceChildren(alerta("erro", "Cole o texto ou escolha um arquivo antes de importar."));
      return;
    }
    saida.replaceChildren(el("p", { class: "agp-nota", text: "Importando…" }));
    R.api(API + rota, { method: "POST", body: corpo }).then(function (r) {
      mostrarResultado(saida, rota, r);
      return atualizar();
    }).catch(function (e) { saida.replaceChildren(alerta("erro", msgErro(e))); });
  }
  function mostrarResultado(saida, rota, r) {
    var pend = rota === "/importar/legalmail" ? r.pendentes : (r.erros || []).map(function (e) { return { processo: "linha " + e.linha, motivo: e.motivo }; });
    var resumo = rota === "/importar/legalmail"
      ? "Entraram " + r.criados + " prazo(s). Já existiam " + r.duplicados + ". Ficaram pendentes " + r.pendentes.length + " (conferir antes de usar)."
      : "Entraram " + r.criados + " linha(s). Já existiam " + r.duplicados + ". Com erro " + (r.erros || []).length + ".";
    var box = el("div", { class: "agp-res" }, [alerta(pend.length ? "" : "ok", resumo)]);
    if (pend.length) {
      box.appendChild(el("h3", { text: rota === "/importar/legalmail" ? "Pendentes (não gravados)" : "Linhas com erro" }));
      pend.forEach(function (p) { box.appendChild(el("div", { class: "agp-lin", text: (p.processo || "") + " · " + p.motivo })); });
    }
    saida.replaceChildren(box);
    if (rota === "/importar/legalmail" && r.ids && r.ids.length) {
      R.api(API + "/itens").then(function (todos) {
        var mapa = {};
        r.ids.forEach(function (id) { mapa[id] = true; });
        var novos = todos.itens.filter(function (i) { return mapa[i.id]; });
        box.appendChild(el("h3", { text: "Entraram na agenda" }));
        novos.forEach(function (i) {
          box.appendChild(el("div", { class: "agp-lin", text: brData(i.data) + (i.hora ? " " + i.hora : "") + " · " + i.titulo +
            (i.processo ? " · " + i.processo : "") + " · " + (i.responsavel || "sem responsável") }));
        });
      }).catch(function () {});
    }
  }
  function abrirImportacao() {
    if (!podeEditar()) return;
    fecharGaveta();
    var g = R.gaveta({ titulo: "Importar prazos", sub: "LegalMail (texto, CSV ou e-mail) ou planilha em lote", largura: 820 });
    est.gaveta = g;
    var saidaLM = el("div", { class: "agp-res" });
    var taLM = el("textarea", { class: "ry-inp agp-txt", rows: "8", "aria-label": "Texto das intimações do LegalMail",
      placeholder: "Cole aqui o texto das intimações do LegalMail (ou o CSV exportado). Exemplo fictício: Processo 0000000-00.0000.0.00.0000 · disponibilizado em 01/12/2026 · prazo de 15 dias úteis." });
    var nomeLM = el("div", { class: "agp-nota" });
    var fileLM = el("input", { type: "file", accept: ".txt,.csv,.eml,.html,.htm", "aria-label": "Arquivo do LegalMail" });
    fileLM.addEventListener("change", function () { lerArquivo(fileLM.files[0], taLM, nomeLM); });
    var respLM = R.selecao(est.meta.responsaveis.map(function (n) { return [n, n]; }), "", "Sem responsável definido");
    respLM.setAttribute("aria-label", "Responsável pelos prazos importados");
    var btnLM = R.botao("Importar LegalMail", "baixar", "ry-pri", function () {
      enviarImport("/importar/legalmail", { texto: taLM.value, responsavel: respLM.value }, saidaLM);
    });
    g.corpo.appendChild(el("section", { class: "agp-sec" }, [
      el("h3", { text: "LegalMail (intimações)" }),
      el("p", { class: "agp-nota", text: "Aceita o texto colado, o CSV ou o e-mail das intimações. O prazo final é calculado pelo motor de prazos do sistema. Repetir a mesma importação não duplica." }),
      taLM,
      el("div", { class: "agp-grupo" }, [el("span", { class: "agp-nota", text: "Ou arquivo:" }), fileLM]),
      nomeLM,
      el("div", { class: "agp-grupo" }, [respLM, btnLM]),
      saidaLM
    ]));

    var saidaCsv = el("div", { class: "agp-res" });
    var taCsv = el("textarea", { class: "ry-inp agp-txt", rows: "6", "aria-label": "Planilha CSV",
      placeholder: "titulo;data;hora;cliente;contratante;servico;responsavel\nExemplo fictício;2026-12-15;10:00;Cliente Teste;Contratante Teste;Petição;Faya Barreiros" });
    var nomeCsv = el("div", { class: "agp-nota" });
    var fileCsv = el("input", { type: "file", accept: ".csv,.txt", "aria-label": "Planilha CSV" });
    fileCsv.addEventListener("change", function () { lerArquivo(fileCsv.files[0], taCsv, nomeCsv); });
    var btnCsv = R.botao("Importar planilha", "baixar", "ry-pri", function () {
      enviarImport("/importar/csv", { texto: taCsv.value }, saidaCsv);
    });
    g.corpo.appendChild(el("section", { class: "agp-sec" }, [
      el("h3", { text: "Planilha em lote (CSV)" }),
      el("p", { class: "agp-nota", text: "Colunas: titulo e data (obrigatórias); hora, cliente, contratante, servico, tipo, responsavel, honorarios, obs, concluido, processo, tribunal, url. Separador ;, , ou TAB. Linha repetida não é gravada de novo." }),
      taCsv,
      el("div", { class: "agp-grupo" }, [el("span", { class: "agp-nota", text: "Ou arquivo:" }), fileCsv]),
      nomeCsv,
      el("div", {}, [btnCsv]),
      saidaCsv
    ]));
  }

  /* ------------------------------------------------------------ menu, topo, rota e tela */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-agenda-prev]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-agenda-prev]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-agp", href: ROTA, "data-esc-agenda-prev": "1", title: "Agenda do escritório", "aria-label": "Agenda do escritório",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("calendario", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Agenda do escritório";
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
    var aplicar = function () { if (est.aberta && h1.textContent !== "Agenda do escritório") h1.textContent = "Agenda do escritório"; };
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
    est.raiz = el("div", { class: "agp-tela", "data-esc-agenda-prev-tela": "1" });
    conteudo.parentNode.insertBefore(est.raiz, conteudo);
    est.aberta = true;
    est.els = null;
    marcarMenu(true);
    tituloTopo();
    est.raiz.appendChild(el("p", { class: "agp-nota", text: "Carregando a agenda…" }));
    var raiz = est.raiz;
    R.api(API + "/meta").then(function (m) {
      if (!est.aberta || est.raiz !== raiz) return;
      est.meta = m;
      if (!est.mes) est.mes = m.hoje.slice(0, 7);
      montarShell();
      return atualizar();
    }).catch(function (e) {
      if (est.raiz === raiz) raiz.replaceChildren(alerta("erro", msgErro(e)));
    });
    return true;
  }
  function fecharTela() {
    clearTimeout(est.timerBusca);
    fecharGaveta();
    if (est.raiz) est.raiz.remove();
    if (est.conteudo) est.conteudo.style.display = est.displayAnterior;
    est.raiz = null; est.conteudo = null; est.aberta = false; est.els = null;
    marcarMenu(false);
  }
  /* roda a cada mudanca de tela (advp-base): abre, fecha ou mantem a tela de /agenda-prev */
  function sincronizar() {
    var p = location.pathname;
    if (p === ROTA) {
      if (!R.token()) { if (est.aberta) fecharTela(); return; }
      if (est.aberta && (!est.raiz || !est.raiz.isConnected || !est.conteudo || !est.conteudo.isConnected)) {
        est.aberta = false;
        est.raiz = null; est.conteudo = null;
      }
      if (!est.aberta) abrirTela();
      else if (est.conteudo.style.display !== "none") est.conteudo.style.display = "none";
      marcarMenu(true);
      return;
    }
    /* recarga em /agenda-prev: o bundle manda para "/" (rota desconhecida); volta o endereco e mantem a tela */
    if (p === "/" && est.pendenteReload) {
      est.pendenteReload = false;
      history.replaceState(history.state, "", ROTA);
      return;
    }
    est.pendenteReload = false;
    if (est.aberta) fecharTela();
  }

  /* ------------------------------------------------------------ partida */
  injetarCss();
  R.vigiar(function () {
    try { montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[agenda-prev]", e); }
  });
  window.ESCAgendaPrev = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
