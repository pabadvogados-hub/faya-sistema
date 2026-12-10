/* Financeiro do escritorio da Faya Barreiros (rota /fin-faya, 10 abas).
   Visao geral, Entradas, Servicos, Status (marcar pago em lote), Saidas, Despesas mensais (so o dono ve),
   Implantacao, Novo lancamento, Relatorio (imprimir / CSV) e Importar CSV (previa antes de gravar).
   API: /api/fin_faya (routers/fin_faya.py). 403 = "Sem acesso ao financeiro".
   Depende de advp-base.js (window.ESCR). Nao mexe no bundle. Sem emoji: icones pelo ico(). */
(function () {
  "use strict";
  if (window.__escFinFaya || !window.ESCR) return;
  window.__escFinFaya = true;
  var R = window.ESCR, ico = R.ico;
  var API = "/api/fin_faya", ROTA = "/fin-faya", TITULO = "Financeiro do escritório";

  var CSS = ""
  + ".ff-tela{--ff-bordo:#7A1F35;--ff-bordo-2:#9A2E48;--ff-bordo-soft:#F1E3E7;--ff-ouro:#A67C1E;--ff-ouro-hi:#EBCB7A;"
  + "--ff-ouro-soft:#F4EAD2;--ff-bg:#F5F2F2;--ff-panel:#FFFFFF;--ff-fg:#2A1A1E;--ff-muted:#6F5E63;--ff-linha:#E3DADC;"
  + "--ff-ok:#2F6B4A;--ff-ok-soft:#DDEEE4;--ff-warn:#9A5B0C;--ff-warn-soft:#F8E9CF;--ff-bad:#A3262F;--ff-bad-soft:#F7E0E1;"
  + "flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:18px 26px 48px;"
  + "color:var(--ff-fg);background:var(--ff-bg);font-family:'Public Sans',system-ui,sans-serif;font-size:14px;line-height:1.45}"
  + ".ff-tela *{box-sizing:border-box}.ff-tela [hidden]{display:none!important}"
  + "html[data-visual-tema][data-visual][data-tema][data-identidade] .ff-tela .ff-in,html[data-visual-tema][data-visual][data-tema][data-identidade] .ff-tela input.ff-in,html[data-visual-tema][data-visual][data-tema][data-identidade] .ff-tela select.ff-in,html[data-visual-tema][data-visual][data-tema][data-identidade] .ff-tela textarea{background:#FFFFFF!important;color:#2A1A1E!important;border:1px solid #A67C1E!important;opacity:1!important}"
  + ".ff-tela input[type=checkbox]{background:auto!important}"
  + "html[data-visual-tema][data-visual][data-tema][data-identidade] .ff-tela .ff-btn{background:#7A1F35!important;color:#FBF1E4!important;border:1px solid #7A1F35!important;opacity:1!important}"
  + ".ff-tela .ff-btn.ff-ghost{background:transparent!important;color:#7A1F35!important;border:1px solid #A67C1E!important}"
  + ".ff-tela .ff-btn.ff-ouro{background:#C9A23A!important;color:#2A1A1E!important;border-color:#C9A23A!important}"
  + ".ff-tela .ff-btn[disabled]{opacity:.5!important}"
  + ".ff-tela td,.ff-tela th{color:#2A1A1E}.ff-tela th{color:#7A1F35!important}"
  + ".ff-tela button,.ff-tela input,.ff-tela select{font:inherit;color:inherit}.ff-tela button{cursor:pointer}"
  + ".ff-tela :focus-visible{outline:2px solid var(--ff-ouro);outline-offset:2px}"
  + ".ff-top{border-radius:10px;padding:22px 24px;display:flex;flex-wrap:wrap;gap:16px;align-items:flex-end;justify-content:space-between;"
  + "background:linear-gradient(135deg,#4A0E20,#6E1A30 55%,#86263E);color:#FBF1E4;box-shadow:inset 0 -3px 0 #C9A23A}"
  + ".ff-eyebrow{margin:0 0 6px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:rgba(235,203,122,.85)}"
  + ".ff-top h1{font-family:Newsreader,Georgia,serif;font-weight:400;font-size:clamp(24px,3.6vw,34px);margin:0 0 6px;color:var(--ff-ouro-hi)}"
  + ".ff-sum{margin:0;max-width:46rem;color:rgba(251,241,228,.92)}.ff-sum b{color:#F6DD9B;font-weight:600}"
  + ".ff-top-r{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end}"
  + ".ff-mes{display:flex;flex-direction:column;gap:4px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--ff-ouro-hi)}"
  + ".ff-mes select{background:rgba(0,0,0,.25);border:1px solid #C9A23A;border-radius:6px;padding:7px 10px;color:#FBF1E4;min-width:11rem;font-size:15px}"
  + ".ff-mes select option{color:#2A1A1E;background:#fff}"
  + ".ff-tabs{display:flex;flex-wrap:wrap;gap:4px;border-bottom:2px solid var(--ff-ouro);margin-top:16px}"
  + ".ff-tab{all:unset;cursor:pointer;padding:9px 14px;font-weight:600;color:var(--ff-bordo);border-radius:6px 6px 0 0;margin-bottom:-2px}"
  + ".ff-tab:hover{background:var(--ff-ouro-soft)}"
  + ".ff-tab[aria-selected=true]{background:var(--ff-bordo);color:#FBF1E4;box-shadow:inset 0 -3px 0 #C9A23A}"
  + ".ff-tab:focus-visible{outline:2px solid var(--ff-ouro);outline-offset:2px}"
  + ".ff-page{display:flex;flex-direction:column;gap:14px;margin-top:16px}"
  + ".ff-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:12px}"
  + ".ff-card{background:var(--ff-panel);border:1px solid var(--ff-linha);border-radius:8px;padding:14px 16px;min-width:0;display:flex;flex-direction:column;gap:6px}"
  + ".ff-kpi .l{font-size:12px;letter-spacing:.07em;text-transform:uppercase;color:var(--ff-ouro);font-weight:600}"
  + ".ff-kpi .v{font-family:Newsreader,Georgia,serif;font-size:28px;line-height:1.15;color:var(--ff-bordo);font-variant-numeric:tabular-nums}"
  + ".ff-kpi .n{font-size:13px;color:var(--ff-muted)}.ff-kpi .n b{color:var(--ff-fg);font-weight:500}"
  + ".ff-card h2{margin:0;font-size:17px;font-weight:600;color:var(--ff-bordo);padding-left:10px;border-left:3px solid var(--ff-ouro)}"
  + ".ff-hint{margin:0;font-size:13px;color:var(--ff-muted)}"
  + ".ff-tools{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}"
  + ".ff-tools-r{display:flex;flex-wrap:wrap;gap:10px;align-items:center}"
  + ".ff-seg{display:inline-flex;border:1px solid var(--ff-ouro);border-radius:6px;overflow:hidden}"
  + ".ff-seg button{all:unset;cursor:pointer;padding:6px 12px;font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--ff-bordo)}"
  + ".ff-seg button+button{border-left:1px solid var(--ff-ouro)}.ff-seg button:hover{background:var(--ff-ouro-soft)}"
  + ".ff-seg button[aria-pressed=true]{background:var(--ff-bordo);color:#FBF1E4}"
  + ".ff-in{background:var(--ff-bg);border:1px solid var(--ff-ouro);border-radius:6px;padding:6px 10px;min-width:0;max-width:100%}"
  + ".ff-in:focus{outline:2px solid var(--ff-bordo);outline-offset:1px}"
  + ".ff-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:12px;align-items:end}"
  + ".ff-campo{display:flex;flex-direction:column;gap:4px;font-size:13px;font-weight:600;color:var(--ff-bordo);min-width:0}"
  + ".ff-campo.ff-cheio{grid-column:1/-1}.ff-campo.ff-row{flex-direction:row;align-items:center;gap:8px}"
  + ".ff-btn{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;gap:6px;padding:7px 14px;border-radius:6px;font-weight:600;background:var(--ff-bordo);color:#FBF1E4;border:1px solid var(--ff-bordo)}"
  + ".ff-btn:hover{background:var(--ff-bordo-2);border-color:var(--ff-bordo-2)}"
  + ".ff-btn.ff-ghost{background:transparent;color:var(--ff-bordo);border-color:var(--ff-ouro)}.ff-btn.ff-ghost:hover{background:var(--ff-ouro-soft)}"
  + ".ff-btn.ff-ouro{background:#C9A23A;border-color:#C9A23A;color:#2A1A1E}.ff-btn.ff-ouro:hover{background:#EBCB7A;border-color:#EBCB7A}"
  + ".ff-btn.ff-sm{padding:3px 10px;font-size:13px}.ff-btn.ff-perigo{color:var(--ff-bad);border-color:var(--ff-bad)}"
  + ".ff-btn[disabled]{opacity:.5;cursor:default}"
  + ".ff-tbox{overflow-x:auto;max-height:560px;overflow-y:auto}"
  + ".ff-tela table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}"
  + ".ff-tela th{position:sticky;top:0;background:var(--ff-panel);text-align:left;font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--ff-bordo);border-bottom:2px solid var(--ff-ouro);padding:7px 10px;white-space:nowrap;z-index:1}"
  + ".ff-tela th button{all:unset;cursor:pointer}"
  + ".ff-tela th[aria-sort=ascending] button::after{content:' \\25B2';font-size:.7em}"
  + ".ff-tela th[aria-sort=descending] button::after{content:' \\25BC';font-size:.7em}"
  + ".ff-tela td{padding:7px 10px;border-bottom:1px solid var(--ff-linha);vertical-align:middle}"
  + ".ff-tela tbody tr:hover td{background:var(--ff-ouro-soft)}"
  + ".ff-tela td.r,.ff-tela th.r{text-align:right}.ff-tela td.mut{color:var(--ff-muted)}"
  + ".ff-tela td.ff-pagaLinha input[type=text]{text-decoration:line-through;color:var(--ff-muted)}"
  + ".ff-tela td input.ff-cell{width:100%;background:transparent;border:1px solid transparent;border-radius:4px;padding:4px 6px}"
  + ".ff-tela td input.ff-cell:hover{border-color:var(--ff-linha)}.ff-tela td input.ff-cell:focus{background:var(--ff-bg);border-color:var(--ff-ouro)}"
  + ".ff-pill{display:inline-block;padding:1px 10px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}"
  + ".ff-pill.ok{background:var(--ff-ok-soft);color:var(--ff-ok)}.ff-pill.pend{background:var(--ff-warn-soft);color:var(--ff-warn)}"
  + ".ff-pill.late{background:var(--ff-bad-soft);color:var(--ff-bad)}"
  + ".ff-tag{display:inline-block;padding:0 7px;border-radius:4px;font-size:12px;background:var(--ff-ouro-soft);white-space:nowrap}"
  + ".ff-acoes{display:flex;gap:6px;flex-wrap:wrap}"
  + ".ff-chips{display:flex;flex-wrap:wrap;gap:6px}"
  + ".ff-chip{all:unset;cursor:pointer;display:inline-flex;gap:6px;padding:3px 12px;border-radius:999px;border:1px solid var(--ff-ouro);font-size:13px;font-weight:600;color:var(--ff-bordo);background:var(--ff-panel)}"
  + ".ff-chip:hover{background:var(--ff-ouro-soft)}.ff-chip[aria-pressed=true]{background:var(--ff-bordo);border-color:var(--ff-bordo);color:#FBF1E4}"
  + ".ff-chip .c{font-weight:400;opacity:.8}"
  + ".ff-grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px}"
  + ".ff-chart{position:relative;min-height:220px}.ff-chart svg{display:block;width:100%;height:auto;overflow:visible}"
  + ".ff-chart text{font-family:'Public Sans',system-ui,sans-serif;font-size:12px;fill:var(--ff-muted)}"
  + ".ff-chart .ff-forte{fill:var(--ff-bordo);font-weight:600}"
  + ".ff-leg{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--ff-muted)}"
  + ".ff-sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}"
  + ".ff-tip{position:absolute;pointer-events:none;background:var(--ff-panel);border:1px solid var(--ff-linha);border-radius:6px;box-shadow:0 4px 14px rgba(0,0,0,.2);padding:6px 10px;font-size:13px;white-space:nowrap;z-index:3}"
  + ".ff-bulk{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:10px 12px;border:1px dashed var(--ff-ouro);border-radius:8px;background:var(--ff-ouro-soft)}"
  + ".ff-bulk .t{flex:1 1 220px;min-width:0}"
  + ".ff-vazio{color:var(--ff-muted);margin:0;padding:12px 0}"
  + ".ff-msg{font-size:14px;margin:0}.ff-msg.ok{color:var(--ff-ok)}.ff-msg.bad{color:var(--ff-bad)}"
  + ".ff-alerta{padding:10px 14px;border-radius:8px;border:1px solid var(--ff-bad);background:var(--ff-bad-soft);color:var(--ff-bad);font-weight:600}"
  + ".ff-aviso{padding:10px 14px;border-radius:8px;border:1px solid var(--ff-ouro);background:var(--ff-ouro-soft);font-size:13px}"
  + ".ff-rel-tot{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));gap:10px}"
  + ".ff-rel-tot div{border:1px solid var(--ff-linha);border-radius:6px;padding:8px 12px}"
  + ".ff-rel-tot span{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--ff-ouro);font-weight:600}"
  + ".ff-rel-tot b{font-size:18px;color:var(--ff-bordo);font-variant-numeric:tabular-nums}"
  + ".ff-tela tfoot td{font-weight:600;border-top:2px solid var(--ff-ouro);border-bottom:0}"
  + ".ff-dnav{display:flex;align-items:center;gap:8px}.ff-dnav .mesd{font-family:Newsreader,Georgia,serif;font-size:22px;color:var(--ff-bordo);min-width:11rem;text-align:center}"
  + ".ff-priv{font-size:12px;color:var(--ff-muted)}"
  + ".ff-tela td input[type=checkbox]{width:18px;height:18px;accent-color:var(--ff-ok);cursor:pointer}"
  + "@media (max-width:760px){.ff-hm{display:none!important}.ff-tela{padding:14px 14px 40px}}"
  + "@media (max-width:520px){.ff-hs{display:none!important}.ff-top{padding:18px}}"
  + "@media print{.ff-noprint{display:none!important}body *{visibility:hidden}.ff-impr,.ff-impr *{visibility:visible}"
  + ".ff-impr{position:absolute;left:0;top:0;width:100%;max-width:none;background:#fff;padding:0}.ff-impr .ff-card{border:0;padding:0}.ff-impr .ff-tbox{max-height:none;overflow:visible}}";

  function injetarCss() {
    if (document.getElementById("ss-ff-estilos")) return;
    var s = document.createElement("style");
    s.id = "ss-ff-estilos";
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  /* ------------------------------------------------------------ utilitarios */
  var BRL = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  var BRLC = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", notation: "compact", maximumFractionDigits: 1 });
  var PCT = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });
  var DEC2 = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  var NS = "http://www.w3.org/2000/svg";
  var BOOL_PROP = { checked: 1, disabled: 1, hidden: 1, selected: 1 };

  function brl(v) { return v == null || isNaN(Number(v)) ? "—" : BRL.format(Number(v)); }
  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function mesLongo(m) {
    var p = m.split("-").map(Number);
    return new Intl.DateTimeFormat("pt-BR", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(p[0], p[1] - 1, 15)));
  }
  function mesCurto(m) {
    var p = m.split("-").map(Number);
    return new Intl.DateTimeFormat("pt-BR", { month: "short", timeZone: "UTC" }).format(new Date(Date.UTC(p[0], p[1] - 1, 15))).replace(".", "") + "/" + String(p[0]).slice(2);
  }
  function dataBR(d) { return d && d.length >= 10 ? d.slice(8, 10) + "/" + d.slice(5, 7) + "/" + d.slice(0, 4) : "—"; }
  function hojeISO() { var d = new Date(); return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()); }
  function mesHoje() { return hojeISO().slice(0, 7); }
  function mesMais(m, n) { var p = m.split("-").map(Number); var idx = p[0] * 12 + (p[1] - 1) + n; return Math.floor(idx / 12) + "-" + pad2(idx % 12 + 1); }
  function fimMes(m) { var p = m.split("-").map(Number); return m + "-" + pad2(new Date(Date.UTC(p[0], p[1], 0)).getUTCDate()); }
  function norm(s) { return String(s == null ? "" : s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim(); }
  /* lerValor: "1.250,00" / "1250.5" / 1250 -> numero (reais) */
  function lerValor(s) {
    s = String(s == null ? "" : s).replace(/[^\d,.\-]/g, "");
    if (!s) return null;
    if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
    else if ((s.match(/\./g) || []).length > 1 || /\.\d{3}$/.test(s)) s = s.replace(/\./g, "");
    var n = parseFloat(s);
    return isFinite(n) ? Math.round(n * 100) / 100 : null;
  }
  /* h(tag, attrs, filhos): filhos podem ser texto, nos ou arrays (achatados) */
  function h(tag, attrs, kids) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v == null || v === false) return;
      if (k === "class") n.className = v;
      else if (k === "text") n.textContent = v;
      else if (k === "on") Object.keys(v).forEach(function (ev) { n.addEventListener(ev, v[ev]); });
      else if (k === "value") n.value = v;
      else if (BOOL_PROP[k]) n[k] = !!v;
      else n.setAttribute(k, v === true ? "" : String(v));
    });
    function add(x) {
      if (x == null || x === false) return;
      if (Array.isArray(x)) x.forEach(add);
      else if (x.nodeType) n.appendChild(x);
      else n.appendChild(document.createTextNode(String(x)));
    }
    add(kids);
    return n;
  }
  function svgEl(tag, attrs, txt) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, String(attrs[k])); });
    if (txt != null) e.textContent = txt;
    return e;
  }
  function pill(txt, cls) { return h("span", { class: "ff-pill " + (cls || "") }, txt); }
  function vazio(txt) { return h("p", { class: "ff-vazio" }, txt); }
  function campo(rot, controle, extra) {
    return h("label", { class: "ff-campo" + (extra || "") }, [rot, controle]);
  }
  function opt(v, t) { return h("option", { value: v, text: t }); }
  function servTxt(r) { return r.servico || (r.tipo_servico && r.tipo_servico !== S.semServ ? r.tipo_servico : ""); }
  function posTip(tip, host, ev) {
    var b = host.getBoundingClientRect();
    var x = ev.clientX - b.left, y = ev.clientY - b.top;
    tip.hidden = false;
    tip.style.left = Math.max(0, Math.min(x + 12, b.width - tip.offsetWidth)) + "px";
    tip.style.top = Math.max(0, y - tip.offsetHeight - 8) + "px";
  }
  function baixarArq(nome, texto, mime) {
    var b = new Blob([texto], { type: mime || "text/csv;charset=utf-8" });
    var url = URL.createObjectURL(b);
    var a = h("a", { href: url, download: nome });
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
  }
  function ordenar(rows, sort) {
    var c = sort.c;
    return rows.slice().sort(function (a, b) {
      var va = a[c], vb = b[c];
      if (typeof va === "number" && typeof vb === "number") return (va - vb) * sort.d;
      va = norm(va); vb = norm(vb);
      return (va < vb ? -1 : va > vb ? 1 : 0) * sort.d;
    });
  }
  function ordemClique(sort, c) {
    if (sort.c === c) return { c: c, d: -sort.d };
    return { c: c, d: (c === "valor" || c === "caixa" || c === "data") ? -1 : 1 };
  }
  /* cabecalho ordenavel: cols = [{k, t, cls}] */
  function tabela(cols, linhas, sort, onSort) {
    var tr = h("tr", {}, cols.map(function (c) {
      var th = h("th", { class: c.cls || "" }, [c.k && onSort ? h("button", { type: "button", on: { click: function () { onSort(c.k); } } }, c.t) : c.t]);
      if (c.k && sort && sort.c === c.k) th.setAttribute("aria-sort", sort.d > 0 ? "ascending" : "descending");
      return th;
    }));
    return h("div", { class: "ff-tbox" }, [h("table", {}, [h("thead", {}, [tr]), h("tbody", {}, linhas)])]);
  }
  /* botao Excluir com confirmacao em dois cliques */
  function botaoExcluir(chave, fn) {
    var conf = S.delId === chave;
    var b = h("button", { class: "ff-btn ff-sm ff-ghost ff-perigo", type: "button" }, conf ? "Confirmar exclusão" : "Excluir");
    b.addEventListener("click", function () {
      if (S.delId !== chave) {
        S.delId = chave; clearTimeout(S.delT);
        S.delT = setTimeout(function () { S.delId = null; renderAba(); }, 4000);
        renderAba(); return;
      }
      clearTimeout(S.delT); S.delId = null; fn();
    });
    return b;
  }

  /* ------------------------------------------------------------ API */
  function erroDe(j, r) {
    var d = j && j.detail;
    if (Array.isArray(d)) d = d.map(function (x) { return x && (x.msg || ""); }).join("; ");
    return String(d || ("Erro " + r.status));
  }
  function api(caminho, op) {
    op = op || {};
    var body = op.body, cab = { Authorization: "Bearer " + R.token() };
    if (body !== undefined) { cab["Content-Type"] = "application/json"; body = JSON.stringify(body); }
    return R.fetch(API + caminho, { method: op.method || (body !== undefined ? "POST" : "GET"), headers: cab, body: body })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) {
          if (r.status === 401) throw new Error("Sua sessão expirou. Entre de novo no sistema.");
          if (r.status === 403) throw new Error("Sem acesso ao financeiro.");
          if (!r.ok) throw new Error(erroDe(j, r));
          return j;
        });
      });
  }
  function falhou(e) {
    var m = (e && e.message) || "Algo não deu certo. Tente de novo.";
    R.aviso(m, "erro");
    return m;
  }

  /* ------------------------------------------------------------ estado */
  var S = {
    aba: "geral", mes: null, meses: [], hoje: null, res: null, esc: "mes", serv: null,
    tipos: [], semServ: "Sem serviço", reqTok: 0, edit: null, delId: null, delT: null,
    ent: { atalho: "mes", de: "", ate: "", cli: "", con: "", tipo: "", st: "", min: "", max: "", sort: { c: "data", d: -1 } },
    stf: { st: "Pendente", per: "mes", serv: "", busca: "", sel: {}, sort: { c: "data", d: -1 } },
    sds: { sort: { c: "valor", d: -1 } },
    imp: { previa: null, texto: "" },
    tipoServ: null
  };
  var E = { aberta: false, raiz: null, conteudo: null, display: "", pendenteReload: location.pathname === ROTA, p: {}, tabs: {}, sel: null, sum: null, topo: null, vig: null };
  var ABAS = [["geral", "Visão geral"], ["entradas", "Entradas"], ["servicos", "Serviços"], ["status", "Status"], ["saidas", "Saídas"],
    ["despesas", "Despesas mensais"], ["implantacao", "Implantação"], ["novo", "Novo lançamento"], ["relatorio", "Relatório"], ["importar", "Importar CSV"]];

  /* ------------------------------------------------------------ dados e atualizacao */
  function atualizar() { return carregarBase(); }
  function carregarBase() {
    if (!S.mes) S.mes = mesHoje();
    var tok = ++S.reqTok;
    return api("/resumo?mes=" + S.mes).then(function (r) {
      if (!E.aberta) return;
      S.res = r; S.hoje = r.hoje;
      S.mes = r.mes;
      var lista = r.meses.map(function (x) { return x.mes; });
      [S.mes, mesHoje()].forEach(function (m) { if (lista.indexOf(m) < 0) lista.push(m); });
      S.meses = lista.sort().reverse();
      renderTopo();
      renderAba();
    }).catch(function (e) {
      if (tok !== S.reqTok) return;
      E.sum.textContent = falhou(e);
    });
  }
  function carregarTipos() {
    return api("/tipos").then(function (r) { S.tipos = r.tipos; S.semServ = r.sem_servico || S.semServ; }).catch(function () {});
  }

  /* ------------------------------------------------------------ topo */
  function renderTopo() {
    var a = S.res && S.res.atual;
    E.sel.textContent = "";
    S.meses.forEach(function (m) { E.sel.appendChild(opt(m, mesLongo(m))); });
    E.sel.value = S.mes;
    E.sum.textContent = "";
    if (a) {
      E.sum.append("Em ", h("b", {}, mesLongo(S.mes)), " entraram ", h("b", {}, brl(a.total)), " em ", h("b", {}, String(a.n)),
        a.n === 1 ? " lançamento: " : " lançamentos: ", h("b", {}, brl(a.caixa)), " vão para o caixa (12%) e o total do mês fica em ", h("b", {}, brl(a.liquido)), ".");
    } else {
      E.sum.textContent = "Nenhuma entrada com data em " + mesLongo(S.mes) + ".";
    }
  }
  function irAba(k) {
    S.aba = k;
    ABAS.forEach(function (a) {
      E.tabs[a[0]].setAttribute("aria-selected", String(a[0] === k));
      E.p[a[0]].hidden = a[0] !== k;
    });
    renderAba();
  }
  function renderAba() {
    if (!E.aberta) return;
    var k = S.aba, pn = E.p[k];
    var fn = { geral: vGeral, entradas: vEntradas, servicos: vServicos, status: vStatus, saidas: vSaidas, despesas: vDespesas,
      implantacao: vImplantacao, novo: vNovo, relatorio: vRelatorio, importar: vImportar }[k];
    var tok = ++S.reqTok;
    Promise.resolve().then(function () { return fn(pn, tok); }).catch(function (e) {
      if (tok !== S.reqTok) return;
      pn.textContent = "";
      pn.appendChild(h("p", { class: "ff-alerta" }, falhou(e)));
    });
  }

  /* ------------------------------------------------------------ grafico mensal (empilhado) */
  function grafMensal(host, lista) {
    host.textContent = "";
    if (!lista.length) { host.appendChild(vazio("Ainda não há entradas com data.")); return; }
    var W = Math.max(300, host.clientWidth || 700), H = 260, mb = 28, mt = 10, ml = 64, mr = 8;
    var max = Math.max.apply(null, lista.map(function (m) { return m.total; })) || 1;
    var y = function (v) { return H - mb - (v / max) * (H - mb - mt); };
    var svg = svgEl("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Entradas por mês, divididas em total líquido e caixa 12%" });
    for (var i = 0; i <= 4; i++) {
      var v = max * i / 4;
      svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y(v), y2: y(v), stroke: "#E3DADC", "stroke-width": 1 }));
      svg.appendChild(svgEl("text", { x: ml - 8, y: y(v) + 4, "text-anchor": "end" }, BRLC.format(v)));
    }
    var bw = (W - ml - mr) / lista.length, w = Math.min(34, bw * 0.7);
    var passo = Math.max(1, Math.ceil(lista.length / Math.floor((W - ml) / 52)));
    var tip = h("div", { class: "ff-tip", hidden: true });
    host.appendChild(tip);
    lista.forEach(function (m, idx) {
      var cx = ml + bw * idx + bw / 2, sel = m.mes === S.mes;
      var g = svgEl("g", { style: "cursor:pointer", opacity: sel ? 1 : 0.55 });
      g.appendChild(svgEl("rect", { x: cx - w / 2, y: y(m.liquido), width: w, height: Math.max(0, y(0) - y(m.liquido)), fill: "#7A1F35" }));
      g.appendChild(svgEl("rect", { x: cx - w / 2, y: y(m.total), width: w, height: Math.max(0, y(m.liquido) - y(m.total)), fill: "#A67C1E", rx: 2 }));
      g.appendChild(svgEl("rect", { x: cx - bw / 2, y: 0, width: bw, height: H - mb, fill: "transparent" }));
      g.addEventListener("click", function () { S.mes = m.mes; S.edit = null; atualizar(); });
      g.addEventListener("mousemove", function (ev) {
        tip.textContent = "";
        tip.append(h("div", {}, mesLongo(m.mes)), h("div", {}, "Entradas: " + brl(m.total)), h("div", {}, "Caixa 12%: " + brl(m.caixa)),
          h("div", {}, "Total líquido: " + brl(m.liquido)), h("div", {}, m.n + (m.n === 1 ? " lançamento" : " lançamentos")));
        posTip(tip, host, ev);
      });
      g.addEventListener("mouseleave", function () { tip.hidden = true; });
      svg.appendChild(g);
      if (idx % passo === 0 || m.mes === S.mes) {
        svg.appendChild(svgEl("text", { x: cx, y: H - 8, "text-anchor": "middle", class: m.mes === S.mes ? "ff-forte" : "" }, mesCurto(m.mes)));
      }
    });
    host.insertBefore(svg, tip);
  }

  /* ------------------------------------------------------------ Visao geral */
  function vGeral(pn, tok) {
    var r = S.res, a = r.atual, d = r.despesas;
    var kpi = function (l, v, n) { return h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, l), h("span", { class: "v" }, v), h("span", { class: "n" }, n)]); };
    var nDesp = d ? (d.previsao ? "Previsão das despesas fixas" : "Suas despesas do mês (só você vê)") : "Sem despesas registradas neste mês";
    var grafo = h("div", { class: "ff-chart" });
    pn.textContent = "";
    pn.append(
      h("div", { class: "ff-kpis" }, [
        kpi("Entradas do mês", a ? brl(a.total) : "—", ["Mês anterior: ", h("b", {}, a && a.ant != null ? brl(a.ant) : "—")]),
        kpi("Caixa 12%", a ? brl(a.caixa) : "—", "12% sobre as entradas do mês"),
        kpi("Total líquido", a ? brl(a.liquido) : "—", "Entradas menos o caixa 12%"),
        kpi("A receber", a ? brl(a.a_receber) : "—", ["Recebido: ", h("b", {}, a ? brl(a.pago) : "—"), " · Ticket médio: ", h("b", {}, a ? brl(a.ticket) : "—")]),
        kpi("Despesas mensais", d ? brl(d.total) : "—", nDesp),
        kpi("Líquido − despesas", S.res.sobra != null ? brl(S.res.sobra) : "—", "Total líquido menos as despesas mensais")
      ]),
      h("div", { class: "ff-card" }, [
        h("h2", {}, "Entradas por mês"),
        h("p", { class: "ff-hint" }, "Cada barra é o total do mês, dividido em total líquido e caixa 12%. Clique numa barra para abrir o mês."),
        h("div", { class: "ff-leg" }, [
          h("span", {}, [h("i", { class: "ff-sw", style: "background:#7A1F35" }), "Total líquido (88%)"]),
          h("span", {}, [h("i", { class: "ff-sw", style: "background:#A67C1E" }), "Caixa 12%"])
        ]),
        grafo
      ])
    );
    grafMensal(grafo, r.meses);
  }

  /* ------------------------------------------------------------ Entradas (filtros + tabela) */
  function paramsEntradas() {
    var e = S.ent, de = e.de, ate = e.ate, m = S.mes;
    if (e.atalho === "mes") { de = m + "-01"; ate = fimMes(m); }
    else if (e.atalho === "ant") { var p = mesMais(m, -1); de = p + "-01"; ate = fimMes(p); }
    else if (e.atalho === "tri") { de = mesMais(m, -2) + "-01"; ate = fimMes(m); }
    else if (e.atalho === "ano") { de = m.slice(0, 4) + "-01-01"; ate = m.slice(0, 4) + "-12-31"; }
    else if (e.atalho === "tudo") { de = ""; ate = ""; }
    var q = new URLSearchParams();
    if (de) q.set("de", de);
    if (ate) q.set("ate", ate);
    if (e.cli) q.set("cliente", e.cli);
    if (e.con) q.set("contratante", e.con);
    if (e.tipo) q.set("tipo", e.tipo);
    if (e.st) q.set("status", e.st);
    if (e.min !== "") q.set("minimo", e.min);
    if (e.max !== "") q.set("maximo", e.max);
    return q.toString();
  }
  function vEntradas(pn, tok) {
    var e = S.ent;
    return api("/entradas?" + paramsEntradas()).then(function (d) {
      if (tok !== S.reqTok) return;
      var rows = ordenar(d.itens, e.sort), t = d.totais;
      var atalhos = [["mes", "Mês selecionado"], ["ant", "Mês anterior"], ["tri", "Últimos 3 meses"], ["ano", "Ano inteiro"], ["tudo", "Todo o período"]];
      var inpCli = h("input", { class: "ff-in", id: "ff-e-cli", type: "search", list: "ff-e-cli-l", placeholder: "Todos", autocomplete: "off", value: e.cli,
        on: { input: function (ev) { e.cli = ev.target.value; renderFoco("ff-e-cli"); } } });
      var selCon = h("select", { class: "ff-in", on: { change: function (ev) { e.con = ev.target.value; renderAba(); } } },
        [opt("", "Todos"), opt("__sem", "(sem contratante)")].concat((d.contratantes || []).map(function (c) { return opt(c, c); })));
      selCon.value = e.con;
      var selTipo = h("select", { class: "ff-in", on: { change: function (ev) { e.tipo = ev.target.value; renderAba(); } } },
        [opt("", "Todos")].concat(S.tipos.map(function (c) { return opt(c, c); })));
      selTipo.value = e.tipo;
      var selSt = h("select", { class: "ff-in", on: { change: function (ev) { e.st = ev.target.value; renderAba(); } } },
        [opt("", "Todos"), opt("Pendente", "Pendente"), opt("Pago", "Pago")]);
      selSt.value = e.st;
      var campoData = function (k, rot) {
        return h("input", { class: "ff-in", type: "date", value: e[k], on: { change: function (ev) { e[k] = ev.target.value; e.atalho = "livre"; renderAba(); } } });
      };
      var campoValor = function (k) {
        return h("input", { class: "ff-in", type: "number", step: "0.01", min: "0", inputmode: "decimal", placeholder: "—", value: e[k],
          on: { change: function (ev) { e[k] = ev.target.value; renderAba(); } } });
      };
      var dl = h("datalist", { id: "ff-e-cli-l" }, (d.lista_clientes || []).map(function (c) { return opt(c, c); }));
      var chipsAt = h("div", { class: "ff-chips", role: "group", "aria-label": "Período rápido" }, atalhos.map(function (a) {
        return h("button", { type: "button", class: "ff-chip", "aria-pressed": String(e.atalho === a[0]), on: { click: function () { e.atalho = a[0]; e.de = ""; e.ate = ""; renderAba(); } } }, a[1]);
      }));
      var per = e.de || e.ate ? (e.de ? "de " + dataBR(e.de) : "desde o início") + (e.ate ? " até " + dataBR(e.ate) : " até hoje") : "todo o período";
      var nf = ["cli", "con", "tipo", "st", "min", "max"].filter(function (k) { return e[k] !== ""; }).length;
      var colunas = [
        { k: "data", t: "Data" }, { k: "cliente", t: "Cliente" }, { k: "contratante", t: "Contratante", cls: "ff-hs" },
        { k: "tipo_servico", t: "Serviço", cls: "ff-hm" }, { k: "valor", t: "Valor", cls: "r" }, { k: "caixa", t: "Caixa 12%", cls: "r ff-hs" },
        { k: "status", t: "Status" }, { t: "Ação" }
      ];
      var linhas = rows.map(function (r) {
        return h("tr", {}, [
          h("td", {}, dataBR(r.data)), h("td", {}, r.cliente || "(sem nome)"),
          h("td", { class: "ff-hs" + (r.contratante ? "" : " mut") }, r.contratante || "—"),
          h("td", { class: "ff-hm" }, [h("span", { class: "ff-tag" }, r.tipo_servico), servTxt(r) && servTxt(r) !== r.tipo_servico ? [" ", h("span", { class: "ff-hint" }, servTxt(r))] : null]),
          h("td", { class: "r" }, brl(r.valor)), h("td", { class: "r ff-hs" }, brl(r.caixa)),
          h("td", {}, [pill(r.status, r.pago ? "ok" : "pend"), r.pago && r.pago_em ? h("span", { class: "ff-hint" }, " em " + dataBR(r.pago_em)) : null]),
          h("td", {}, acoesEntrada(r))
        ]);
      });
      pn.textContent = "";
      pn.append(
        h("div", { class: "ff-card" }, [
          h("div", { class: "ff-tools" }, [h("h2", {}, "Filtro de entradas"),
            h("button", { class: "ff-btn ff-ghost ff-sm", type: "button", on: { click: function () { S.ent = { atalho: "mes", de: "", ate: "", cli: "", con: "", tipo: "", st: "", min: "", max: "", sort: e.sort }; renderAba(); } } }, "Limpar filtros")]),
          chipsAt,
          h("div", { class: "ff-form" }, [
            campo("De", campoData("de")), campo("Até", campoData("ate")),
            campo("Cliente", [inpCli, dl]), campo("Contratante", selCon), campo("Tipo de serviço", selTipo), campo("Status", selSt),
            campo("Valor mínimo (R$)", campoValor("min")), campo("Valor máximo (R$)", campoValor("max"))
          ]),
          h("p", { class: "ff-hint" }, "Período: " + per + (nf ? " · " + nf + (nf > 1 ? " filtros ativos" : " filtro ativo") : "") + ". Os atalhos seguem o mês escolhido no topo; mudar as datas à mão fixa um período livre.")
        ]),
        h("div", { class: "ff-kpis" }, [
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Total filtrado"), h("span", { class: "v" }, brl(t.total)), h("span", { class: "n" }, t.n + (t.n === 1 ? " lançamento" : " lançamentos"))]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Caixa 12%"), h("span", { class: "v" }, brl(t.caixa)), h("span", { class: "n" }, ["Total líquido: ", h("b", {}, brl(t.liquido))])]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Recebido"), h("span", { class: "v" }, brl(t.pago)), h("span", { class: "n" }, ["A receber: ", h("b", {}, brl(t.a_receber))])]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Ticket médio"), h("span", { class: "v" }, brl(t.ticket)), h("span", { class: "n" }, d.clientes_distintos + (d.clientes_distintos === 1 ? " cliente distinto" : " clientes distintos"))])
        ]),
        h("div", { class: "ff-card" }, [
          h("h2", {}, "Entradas encontradas"),
          rows.length ? null : vazio("Nenhuma entrada com esses filtros."),
          rows.length ? tabela(colunas, linhas, e.sort, function (c) { e.sort = ordemClique(e.sort, c); renderAba(); }) : null,
          h("p", { class: "ff-hint" }, rows.length ? rows.length + " lançamentos · soma " + brl(t.total) + " · caixa 12% " + brl(t.caixa) + " · líquido " + brl(t.liquido) : "")
        ])
      );
    });
  }
  function acoesEntrada(r) {
    return h("div", { class: "ff-acoes" }, [
      h("button", { type: "button", class: "ff-btn ff-sm" + (r.pago ? " ff-ghost" : ""), on: { click: function () { marcarEntradas([r.id], !r.pago); } } }, r.pago ? "Desfazer" : "Marcar pago"),
      h("button", { type: "button", class: "ff-btn ff-sm ff-ghost", on: { click: function () { editarEntrada(r); } } }, "Editar"),
      botaoExcluir("e" + r.id, function () { excluirEntradas([r.id]); })
    ]);
  }
  function marcarEntradas(ids, pago) {
    api("/entradas/status", { body: { ids: ids, pago: pago } }).then(function () {
      S.stf.sel = {};
      R.aviso(pago ? (ids.length > 1 ? ids.length + " lançamentos marcados como pagos" : "Lançamento marcado como pago") : "Voltou para pendente", "ok");
      atualizar();
    }).catch(falhou);
  }
  function excluirEntradas(ids) {
    api("/entradas/excluir", { body: { ids: ids } }).then(function () {
      S.stf.sel = {};
      R.aviso(ids.length > 1 ? ids.length + " lançamentos excluídos" : "Lançamento excluído", "ok");
      atualizar();
    }).catch(falhou);
  }
  function editarEntrada(r) {
    S.edit = { kind: "entrada", id: r.id, r: r };
    S.tipoServ = r.tipo_servico && r.tipo_servico !== S.semServ ? r.tipo_servico : null;
    irAba("novo");
  }

  /* ------------------------------------------------------------ Servicos */
  function grafServicos(host, lista) {
    host.textContent = "";
    if (!lista.length) { host.appendChild(vazio("Sem entradas neste período.")); return; }
    var W = Math.max(280, host.clientWidth || 460), rh = 30, H = lista.length * rh + 6;
    var lw = Math.min(W * 0.42, 170), vw = 70;
    var max = Math.max.apply(null, lista.map(function (r) { return r.total; })) || 1;
    var x = function (v) { return lw + (v / max) * (W - lw - vw); };
    var svg = svgEl("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Valor por tipo de serviço" });
    var tip = h("div", { class: "ff-tip", hidden: true });
    host.appendChild(tip);
    lista.forEach(function (r, i) {
      var g = svgEl("g", { transform: "translate(0," + (i * rh + 3) + ")", style: "cursor:pointer", opacity: !S.serv || S.serv === r.tipo ? 1 : 0.4 });
      var nome = r.tipo.length > 24 ? r.tipo.slice(0, 23) + "…" : r.tipo;
      g.appendChild(svgEl("text", { x: lw - 8, y: rh / 2 + 1, "text-anchor": "end", class: r.tipo === S.serv ? "ff-forte" : "" }, nome));
      var fim = x(r.total);
      g.appendChild(svgEl("rect", { x: lw, y: 4, width: Math.max(1, fim - lw), height: rh - 12, rx: 3, fill: "#7A1F35" }));
      g.appendChild(svgEl("rect", { x: lw + (fim - lw) * 0.88, y: 4, width: (fim - lw) * 0.12, height: rh - 12, rx: 2, fill: "#A67C1E" }));
      g.appendChild(svgEl("text", { x: fim + 6, y: rh / 2 + 1 }, BRLC.format(r.total)));
      g.appendChild(svgEl("rect", { x: 0, y: 0, width: W, height: rh, fill: "transparent" }));
      g.addEventListener("click", function () { S.serv = S.serv === r.tipo ? null : r.tipo; renderAba(); });
      g.addEventListener("mousemove", function (ev) {
        tip.textContent = "";
        tip.append(h("div", {}, r.tipo), h("div", {}, "Valor: " + brl(r.total)), h("div", {}, "Lançamentos: " + r.n), h("div", {}, "Caixa 12%: " + brl(r.caixa)));
        posTip(tip, host, ev);
      });
      g.addEventListener("mouseleave", function () { tip.hidden = true; });
      svg.appendChild(g);
    });
    host.insertBefore(svg, tip);
  }
  function vServicos(pn, tok) {
    var mes = S.esc === "todos" ? "todos" : S.mes;
    return api("/servicos?mes=" + mes).then(function (d) {
      if (tok !== S.reqTok) return;
      var lista = d.lista, all = d.totais;
      var cur = S.serv ? (lista.filter(function (r) { return r.tipo === S.serv; })[0] || { n: 0, total: 0, caixa: 0, a_receber: 0, ticket: 0, part: 0 }) : all;
      var chips = h("div", { class: "ff-chips" }, [
        h("button", { type: "button", class: "ff-chip", "aria-pressed": String(!S.serv), on: { click: function () { S.serv = null; renderAba(); } } }, ["Todos ", h("span", { class: "c" }, String(all.n))])
      ].concat(lista.map(function (r) {
        return h("button", { type: "button", class: "ff-chip", "aria-pressed": String(S.serv === r.tipo), on: { click: function () { S.serv = S.serv === r.tipo ? null : r.tipo; renderAba(); } } }, [r.tipo + " ", h("span", { class: "c" }, String(r.n))]);
      })));
      var filas = lista.map(function (r) {
        return h("tr", { style: "cursor:pointer" + (r.tipo === S.serv ? ";background:var(--ff-bordo-soft)" : ""), on: { click: function () { S.serv = S.serv === r.tipo ? null : r.tipo; renderAba(); } } }, [
          h("td", {}, r.tipo), h("td", { class: "r" }, String(r.n)), h("td", { class: "r" }, brl(r.total)),
          h("td", { class: "r ff-hs" }, brl(r.caixa)), h("td", { class: "r ff-hm" }, brl(r.a_receber)), h("td", { class: "r" }, PCT.format(r.part))
        ]);
      });
      var grafo = h("div", { class: "ff-chart" });
      pn.textContent = "";
      pn.append(
        h("div", { class: "ff-card" }, [
          h("div", { class: "ff-tools" }, [h("h2", {}, "Tipos de serviço"),
            h("div", { class: "ff-seg", role: "group", "aria-label": "Período" }, [
              h("button", { type: "button", "aria-pressed": String(S.esc !== "todos"), on: { click: function () { S.esc = "mes"; renderAba(); } } }, "Mês selecionado"),
              h("button", { type: "button", "aria-pressed": String(S.esc === "todos"), on: { click: function () { S.esc = "todos"; renderAba(); } } }, "Todos os meses")
            ])]),
          h("p", { class: "ff-hint" }, "Os serviços escritos livremente são agrupados por tipo (por exemplo, “Analise de revisao” e “Revisão” entram em Análise de revisão)."),
          chips
        ]),
        h("div", { class: "ff-kpis" }, [
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Valor do serviço"), h("span", { class: "v" }, brl(cur.total)), h("span", { class: "n" }, [h("b", {}, S.serv || "Todos os serviços"), " · ", h("b", {}, S.esc === "todos" ? "todos os meses" : mesLongo(S.mes))])]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Lançamentos"), h("span", { class: "v" }, String(cur.n)), h("span", { class: "n" }, ["Participação nas entradas: ", h("b", {}, PCT.format(cur.part || 0))])]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Caixa 12%"), h("span", { class: "v" }, brl(cur.caixa)), h("span", { class: "n" }, ["A receber: ", h("b", {}, brl(cur.a_receber))])]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Ticket médio"), h("span", { class: "v" }, brl(cur.ticket)), h("span", { class: "n" }, "Valor dividido pelos lançamentos")])
        ]),
        h("div", { class: "ff-grid2" }, [
          h("div", { class: "ff-card" }, [h("h2", {}, "Valor por tipo de serviço"), h("p", { class: "ff-hint" }, "Clique numa barra para filtrar por aquele tipo."), grafo]),
          h("div", { class: "ff-card" }, [
            h("div", { class: "ff-tools" }, [h("h2", {}, "Resumo por tipo"), h("button", { type: "button", class: "ff-btn ff-ghost ff-sm", on: { click: function () { S.stf.serv = S.serv || ""; irAba("status"); } } }, "Ver na aba Status")]),
            h("div", { class: "ff-tbox" }, [h("table", {}, [
              h("thead", {}, [h("tr", {}, [h("th", {}, "Tipo"), h("th", { class: "r" }, "Qtd."), h("th", { class: "r" }, "Valor"), h("th", { class: "r ff-hs" }, "Caixa 12%"), h("th", { class: "r ff-hm" }, "A receber"), h("th", { class: "r" }, "Part.")])]),
              h("tbody", {}, filas)
            ])])
          ])
        ])
      );
      grafServicos(grafo, lista);
    });
  }

  /* ------------------------------------------------------------ Status (marcar pago em lote) */
  function vStatus(pn, tok) {
    var f = S.stf, q = new URLSearchParams();
    if (f.per === "mes") q.set("mes", S.mes);
    if (f.st !== "todos") q.set("status", f.st);
    if (f.serv) q.set("tipo", f.serv);
    return api("/entradas?" + q.toString()).then(function (d) {
      if (tok !== S.reqTok) return;
      var busca = norm(f.busca);
      var rows = d.itens.filter(function (r) {
        return !busca || norm([r.cliente, r.contratante, r.servico, r.tipo_servico, r.status].join(" ")).indexOf(busca) >= 0;
      });
      rows = ordenar(rows, f.sort);
      var ids = {};
      rows.forEach(function (r) { ids[r.id] = true; });
      Object.keys(f.sel).forEach(function (k) { if (!ids[k]) delete f.sel[k]; });
      var sel = rows.filter(function (r) { return f.sel[r.id]; });
      var pend = rows.filter(function (r) { return !r.pago; });
      var alvo = sel.length ? sel.filter(function (r) { return !r.pago; }) : pend;
      var somaAlvo = alvo.reduce(function (s, r) { return s + r.valor; }, 0);
      var tipos = S.tipos;
      var linhas = rows.map(function (r) {
        var cb = h("input", { type: "checkbox", checked: !!f.sel[r.id], "aria-label": "Selecionar " + (r.cliente || "lançamento"),
          on: { change: function (ev) { if (ev.target.checked) f.sel[r.id] = true; else delete f.sel[r.id]; renderAba(); } } });
        return h("tr", {}, [
          h("td", {}, cb), h("td", {}, dataBR(r.data)), h("td", {}, r.cliente || "(sem nome)"),
          h("td", { class: "ff-hs" + (r.contratante ? "" : " mut") }, r.contratante || "—"),
          h("td", { class: "ff-hm" + (servTxt(r) ? "" : " mut") }, servTxt(r) || "—"),
          h("td", { class: "r" }, brl(r.valor)), h("td", { class: "r ff-hs" }, brl(r.caixa)),
          h("td", {}, [pill(r.status, r.pago ? "ok" : "pend"), r.pago && r.pago_em ? h("span", { class: "ff-hint" }, " em " + dataBR(r.pago_em)) : null]),
          h("td", {}, acoesEntrada(r))
        ]);
      });
      var colunas = [
        { t: "" }, { k: "data", t: "Data" }, { k: "cliente", t: "Cliente" }, { k: "contratante", t: "Contratante", cls: "ff-hs" },
        { k: "servico", t: "Serviço", cls: "ff-hm" }, { k: "valor", t: "Valor", cls: "r" }, { k: "caixa", t: "Caixa 12%", cls: "r ff-hs" },
        { k: "status", t: "Status" }, { t: "Ação" }
      ];
      var tab = tabela(colunas, linhas, f.sort, function (c) { f.sort = ordemClique(f.sort, c); renderAba(); });
      var bulk = h("div", { class: "ff-bulk" }, [
        h("span", { class: "t" }, sel.length
          ? sel.length + " selecionados · " + brl(sel.reduce(function (s, r) { return s + r.valor; }, 0))
          : pend.length + " pendentes na lista · " + brl(pend.reduce(function (s, r) { return s + r.valor; }, 0))),
        h("button", { type: "button", class: "ff-btn", disabled: !alvo.length, on: { click: function () {
          var ids2 = alvo.map(function (r) { return r.id; });
          if (!ids2.length) return;
          if (!sel.length && S.bulkC !== "ok") { S.bulkC = "ok"; clearTimeout(S.bulkT); S.bulkT = setTimeout(function () { S.bulkC = null; renderAba(); }, 4000); renderAba(); return; }
          S.bulkC = null; marcarEntradas(ids2, true);
        } } }, S.bulkC === "ok" && !sel.length ? "Confirmar: marcar " + alvo.length + " como pagos" : (sel.length ? "Marcar " + alvo.length + " como pagos" : "Marcar todos os " + alvo.length + " como pagos")),
        sel.length ? h("button", { type: "button", class: "ff-btn ff-ghost ff-perigo", on: { click: function () {
          var ids3 = sel.map(function (r) { return r.id; });
          if (S.bulkX !== "ok") { S.bulkX = "ok"; clearTimeout(S.bulkXT); S.bulkXT = setTimeout(function () { S.bulkX = null; renderAba(); }, 4000); renderAba(); return; }
          S.bulkX = null; excluirEntradas(ids3);
        } } }, S.bulkX === "ok" ? "Confirmar exclusão de " + sel.length : "Excluir " + sel.length + (sel.length > 1 ? " selecionados" : " selecionado")) : null,
        sel.length ? h("button", { type: "button", class: "ff-btn ff-ghost", on: { click: function () { f.sel = {}; renderAba(); } } }, "Limpar seleção") : null
      ]);
      var segSt = h("div", { class: "ff-seg", role: "group", "aria-label": "Filtrar por status" }, [["todos", "Todos"], ["Pendente", "Pendentes"], ["Pago", "Pagos"]].map(function (x) {
        return h("button", { type: "button", "aria-pressed": String(f.st === x[0]), on: { click: function () { f.st = x[0]; f.sel = {}; renderAba(); } } }, x[1]);
      }));
      var segPer = h("div", { class: "ff-seg", role: "group", "aria-label": "Período" }, [["mes", "Mês"], ["todos", "Todos os meses"]].map(function (x) {
        return h("button", { type: "button", "aria-pressed": String(f.per === x[0]), on: { click: function () { f.per = x[0]; f.sel = {}; renderAba(); } } }, x[1]);
      }));
      var selServ = h("select", { class: "ff-in", "aria-label": "Tipo de serviço", on: { change: function (ev) { f.serv = ev.target.value; f.sel = {}; renderAba(); } } },
        [opt("", "Todos os tipos")].concat(tipos.map(function (t) { return opt(t, t); })));
      selServ.value = f.serv;
      var inpBusca = h("input", { class: "ff-in", type: "search", placeholder: "Buscar cliente, contratante, serviço…", "aria-label": "Buscar", style: "width:18rem", value: f.busca,
        on: { input: function (ev) { f.busca = ev.target.value; vStatusLocal(pn); } } });
      pn.textContent = "";
      pn.append(h("div", { class: "ff-card" }, [
        h("div", { class: "ff-tools" }, [h("h2", {}, "Status dos lançamentos de entrada"), h("div", { class: "ff-tools-r" }, [segSt, segPer])]),
        h("div", { class: "ff-tools-r" }, [selServ, inpBusca]),
        bulk,
        h("p", { class: "ff-hint" }, "Marque as linhas e use o botão para passar de Pendente para Pago, ou clique em “Marcar pago” na própria linha. A data do recebimento fica registrada."),
        rows.length ? tab : vazio(d.itens.length ? "Nenhum lançamento com esses filtros." : "Nenhuma entrada registrada neste período."),
        h("p", { class: "ff-hint" }, rows.length ? rows.length + " lançamentos · soma " + brl(rows.reduce(function (s, r) { return s + r.valor; }, 0)) + " · caixa 12% " + brl(rows.reduce(function (s, r) { return s + r.caixa; }, 0)) : "")
      ]));
    });
  }
  /* busca local: re-desenha a aba e devolve o foco ao campo digitado */
  function renderFoco(id) {
    var t = document.getElementById(id);
    var pos = t ? t.selectionStart : null;
    renderAba();
    setTimeout(function () {
      var novo = document.getElementById(id);
      if (novo) { novo.focus(); if (pos != null) try { novo.setSelectionRange(pos, pos); } catch (e) {} }
    }, 60);
  }
  function vStatusLocal() { renderFoco(""); }

  /* ------------------------------------------------------------ Saidas */
  function vSaidas(pn, tok) {
    return api("/saidas").then(function (d) {
      if (tok !== S.reqTok) return;
      var colunas = [{ t: "Data" }, { t: "Descrição" }, { t: "Classificação" }, { t: "Tipo", cls: "ff-hm" }, { t: "Recorrência", cls: "ff-hm" }, { t: "Valor", cls: "r" }, { t: "Status" }, { t: "Ação" }];
      var linhas = d.itens.map(function (r) {
        return h("tr", {}, [
          h("td", { class: r.data ? "" : "mut" }, r.data ? dataBR(r.data) : "—"), h("td", {}, r.descricao || "(sem descrição)"),
          h("td", { class: r.classificacao ? "" : "mut" }, r.classificacao || "—"), h("td", { class: "ff-hm" }, r.tipo || "—"),
          h("td", { class: "ff-hm" }, r.recorrencia || "—"), h("td", { class: "r" }, brl(r.valor)),
          h("td", {}, [pill(r.status, r.pago ? "ok" : "pend"), r.pago && r.pago_em ? h("span", { class: "ff-hint" }, " em " + dataBR(r.pago_em)) : null]),
          h("td", {}, h("div", { class: "ff-acoes" }, [
            h("button", { type: "button", class: "ff-btn ff-sm" + (r.pago ? " ff-ghost" : ""), on: { click: function () {
              api("/saidas/status", { body: { ids: [r.id], pago: !r.pago } }).then(atualizar).catch(falhou);
            } } }, r.pago ? "Desfazer" : "Marcar pago"),
            h("button", { type: "button", class: "ff-btn ff-sm ff-ghost", on: { click: function () { S.edit = { kind: "saida", id: r.id, r: r }; irAba("novo"); } } }, "Editar"),
            botaoExcluir("s" + r.id, function () { api("/saidas/" + r.id, { method: "DELETE" }).then(function () { R.aviso("Saída excluída", "ok"); atualizar(); }).catch(falhou); })
          ]))
        ]);
      });
      var inpData = h("input", { class: "ff-in", type: "date", value: hojeISO(), id: "ff-sd-data" });
      var inpNome = h("input", { class: "ff-in", type: "text", placeholder: "Ex.: Aluguel da sala", required: true, id: "ff-sd-nome" });
      var inpValor = h("input", { class: "ff-in", type: "text", inputmode: "decimal", placeholder: "0,00", required: true, id: "ff-sd-valor" });
      var inpClass = h("input", { class: "ff-in", type: "text", list: "ff-sd-class-l", placeholder: "Ex.: Aluguel, Marketing", id: "ff-sd-class" });
      var selTipo = h("select", { class: "ff-in", id: "ff-sd-tipo" }, [opt("Fixa", "Fixa"), opt("Extra", "Extra")]);
      var selRec = h("select", { class: "ff-in", id: "ff-sd-rec" }, [opt("Única", "Única"), opt("Mensal", "Mensal")]);
      var selPago = h("select", { class: "ff-in", id: "ff-sd-pago" }, [opt("nao", "Pendente"), opt("sim", "Pago")]);
      var msg = h("p", { class: "ff-msg", role: "status" });
      var form = h("form", { class: "ff-form", autocomplete: "off", on: { submit: function (ev) {
        ev.preventDefault();
        if (!inpNome.value.trim() || !inpValor.value.trim()) { msg.className = "ff-msg bad"; msg.textContent = "Informe a descrição e o valor."; return; }
        var body = { data: inpData.value || null, descricao: inpNome.value.trim(), classificacao: inpClass.value.trim() || null,
          tipo: selTipo.value, recorrencia: selRec.value, valor: inpValor.value, pago: selPago.value === "sim" };
        api("/saidas", { body: body }).then(function () {
          msg.className = "ff-msg ok"; msg.textContent = "Despesa lançada em Saídas.";
          inpNome.value = ""; inpValor.value = ""; inpClass.value = "";
          atualizar();
        }).catch(function (e) { msg.className = "ff-msg bad"; msg.textContent = falhou(e); });
      } } }, [
        campo("Data", inpData), campo("Descrição", inpNome), campo("Valor (R$)", inpValor), campo("Classificação", [inpClass, h("datalist", { id: "ff-sd-class-l" }, d.classificacoes.map(function (c) { return opt(c, c); }))]),
        campo("Tipo de despesa", selTipo), campo("Recorrência", selRec), campo("Status", selPago),
        h("div", { class: "ff-campo ff-cheio ff-row" }, [h("button", { class: "ff-btn", type: "submit" }, "Adicionar despesa"), msg])
      ]);
      pn.textContent = "";
      pn.append(
        h("div", { class: "ff-kpis" }, [
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Saídas registradas"), h("span", { class: "v" }, brl(d.total)), h("span", { class: "n" }, "Todas as saídas, de qualquer data")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Pendentes"), h("span", { class: "v" }, brl(d.pendente)), h("span", { class: "n" }, ["Lançamentos de saída: ", h("b", {}, String(d.quantidade)), " · Sem data: ", h("b", {}, String(d.sem_data))])])
        ]),
        h("div", { class: "ff-card" }, [h("h2", {}, "Nova despesa"), h("p", { class: "ff-hint" }, "Lança a despesa direto nesta aba. Para despesas mensais que se repetem, use a aba Despesas mensais."), form]),
        h("div", { class: "ff-card" }, [h("h2", {}, "Saídas e despesas"), d.itens.length ? tabela(colunas, linhas) : vazio("Nenhuma saída registrada."),
          h("datalist", { id: "ff-sd-class-l-x" })])
      );
    });
  }

  /* ------------------------------------------------------------ Despesas mensais (privadas) */
  function atualizarDespesa(id, campos) {
    campos.mes = S.mes;
    api("/despesas/" + encodeURIComponent(id), { method: "PUT", body: campos }).then(atualizar).catch(falhou);
  }
  function vDespesas(pn, tok) {
    return api("/despesas?mes=" + S.mes).then(function (d) {
      if (tok !== S.reqTok) return;
      var itens = d.itens.slice().sort(function (a, b) { return ((a.dia == null ? 99 : a.dia) - (b.dia == null ? 99 : b.dia)) || norm(a.nome).localeCompare(norm(b.nome)); });
      var venc = itens.filter(function (i) { return !i.pago && i.classe === "late"; });
      var pagos = itens.filter(function (i) { return i.pago; }).length;
      var extras = itens.filter(function (i) { return i.extra; }).reduce(function (s, i) { return s + i.valor; }, 0);
      var pctPago = d.total ? Math.round(d.pago / d.total * 100) : 0;
      var inpNome = h("input", { class: "ff-in", type: "text", placeholder: "Ex.: Dentista", required: true });
      var inpDia = h("input", { class: "ff-in", type: "number", min: "1", max: "31", inputmode: "numeric", placeholder: "10" });
      var inpValor = h("input", { class: "ff-in", type: "text", inputmode: "decimal", placeholder: "0,00", required: true });
      var inpObs = h("input", { class: "ff-in", type: "text", placeholder: "Ex.: cartão Inter" });
      var selTipo = h("select", { class: "ff-in" }, [opt("extra", "Extra (só este mês)"), opt("fixa", "Fixa (todo mês)")]);
      var chkSaida = h("input", { type: "checkbox" });
      var msg = h("p", { class: "ff-msg", role: "status" });
      var form = h("form", { class: "ff-form", autocomplete: "off", on: { submit: function (ev) {
        ev.preventDefault();
        var valor = lerValor(inpValor.value);
        if (!inpNome.value.trim() || !valor) { msg.className = "ff-msg bad"; msg.textContent = "Informe a descrição e o valor."; return; }
        var dia = parseInt(inpDia.value, 10);
        api("/despesas", { body: { mes: S.mes, nome: inpNome.value.trim(), valor: valor, dia: dia >= 1 && dia <= 31 ? dia : null,
          obs: inpObs.value.trim() || null, tipo: selTipo.value, levar_saida: chkSaida.checked } }).then(function () {
          inpNome.value = ""; inpValor.value = ""; inpDia.value = ""; inpObs.value = "";
          msg.className = "ff-msg ok"; msg.textContent = "Despesa salva."; atualizar();
        }).catch(function (e) { msg.className = "ff-msg bad"; msg.textContent = falhou(e); });
      } } }, [
        campo("Dia", inpDia), campo("Descrição", inpNome, " ff-cheio"), campo("Valor (R$)", inpValor), campo("Observação", inpObs), campo("Tipo", selTipo),
        h("div", { class: "ff-campo ff-cheio ff-row" }, [h("button", { class: "ff-btn", type: "submit" }, "Adicionar"),
          h("label", { class: "ff-campo ff-row" }, [chkSaida, " Incluir também na aba Saídas ", h("span", { class: "ff-hint" }, "(cria uma saída com a mesma descrição, valor e data)")]), msg])
      ]);
      var linhas = itens.map(function (it) {
        var key = String(it.id);
        var td = function (cls, c) { return h("td", { class: cls || "" }, c); };
        var inpD = h("input", { class: "ff-in ff-cell", type: "number", min: "1", max: "31", value: it.dia == null ? "" : String(it.dia), placeholder: "—", "aria-label": "Dia de vencimento",
          on: { change: function (ev) { var v = parseInt(ev.target.value, 10); atualizarDespesa(key, { dia: v >= 1 && v <= 31 ? v : null }); } } });
        var inpN = h("input", { class: "ff-in ff-cell", type: "text", value: it.nome || "", "aria-label": "Despesa",
          on: { change: function (ev) { atualizarDespesa(key, { nome: ev.target.value.trim() || it.nome }); } } });
        var inpV = h("input", { class: "ff-in ff-cell", type: "text", value: DEC2.format(it.valor), "aria-label": "Valor", inputmode: "decimal", style: "text-align:right",
          on: { change: function (ev) { var v = lerValor(ev.target.value); if (v) atualizarDespesa(key, { valor: v }); else renderAba(); } } });
        var inpO = h("input", { class: "ff-in ff-cell", type: "text", value: it.obs || "", "aria-label": "Observação",
          on: { change: function (ev) { atualizarDespesa(key, { obs: ev.target.value.trim() || null }); } } });
        var chk = h("input", { type: "checkbox", checked: !!it.pago, "aria-label": "Marcar " + (it.nome || "despesa") + " como paga",
          on: { change: function (ev) { atualizarDespesa(key, { pago: ev.target.checked }); } } });
        var acoes;
        if (S.delId === "d" + key) {
          var btns = [];
          if (it.base_id && !it.extra) {
            btns.push(h("button", { type: "button", class: "ff-btn ff-sm ff-ghost ff-perigo", on: { click: function () { S.delId = null; apagarDespesa(key, "este"); } } }, "Só este mês"));
            btns.push(h("button", { type: "button", class: "ff-btn ff-sm ff-ghost ff-perigo", on: { click: function () { S.delId = null; apagarDespesa(key, "futuro"); } } }, "Este e próximos"));
          } else {
            btns.push(h("button", { type: "button", class: "ff-btn ff-sm ff-ghost ff-perigo", on: { click: function () { S.delId = null; apagarDespesa(key, "este"); } } }, "Confirmar exclusão"));
          }
          btns.push(h("button", { type: "button", class: "ff-btn ff-sm ff-ghost", on: { click: function () { S.delId = null; renderAba(); } } }, "Cancelar"));
          acoes = h("div", { class: "ff-acoes" }, btns);
        } else {
          acoes = h("div", { class: "ff-acoes" }, [h("button", { type: "button", class: "ff-btn ff-sm ff-ghost", on: { click: function () { S.delId = "d" + key; renderAba(); } } }, "Excluir")]);
        }
        return h("tr", { class: it.pago ? "ff-pagaLinha" : "" }, [
          td("", inpD), td("", [inpN, it.extra ? h("span", { class: "ff-tag" }, "extra") : null]), td("r", inpV), td("ff-hm", inpO),
          td("", chk), td("", pill(it.situacao, it.classe)), td("", acoes)
        ]);
      });
      var colunas = [{ t: "Dia" }, { t: "Despesa" }, { t: "Valor", cls: "r" }, { t: "Obs.", cls: "ff-hm" }, { t: "Pago" }, { t: "Situação" }, { t: "Ação" }];
      pn.textContent = "";
      pn.append(
        h("div", { class: "ff-tools" }, [
          h("div", { class: "ff-dnav", role: "group", "aria-label": "Mês das despesas" }, [
            h("button", { type: "button", class: "ff-btn ff-ghost ff-sm", "aria-label": "Mês anterior", on: { click: function () { S.mes = mesMais(S.mes, -1); atualizar(); } } }, "‹"),
            h("span", { class: "mesd" }, mesLongo(S.mes)),
            h("button", { type: "button", class: "ff-btn ff-ghost ff-sm", "aria-label": "Próximo mês", on: { click: function () { S.mes = mesMais(S.mes, 1); atualizar(); } } }, "›")
          ]),
          h("span", { class: "ff-priv" }, "Só você vê estas despesas.")
        ]),
        h("div", { class: "ff-kpis" }, [
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Total do mês"), h("span", { class: "v" }, brl(d.total)), h("span", { class: "n" }, itens.length + " despesas · " + pagos + " pagas")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Pago"), h("span", { class: "v" }, brl(d.pago)), h("span", { class: "n" }, pctPago + "% do total")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Em aberto"), h("span", { class: "v" }, brl(d.total - d.pago)), h("span", { class: "n" }, venc.length ? venc.length + (venc.length > 1 ? " vencidas · " : " vencida · ") + brl(venc.reduce(function (s, i) { return s + i.valor; }, 0)) : "Nada vencido")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Extras"), h("span", { class: "v" }, brl(extras)), h("span", { class: "n" }, "Despesas só deste mês")])
        ]),
        d.previsao ? h("p", { class: "ff-aviso" }, "Mês ainda não editado: a lista mostra as despesas fixas como previsão. Ao alterar qualquer linha ou incluir uma despesa, o mês é gravado.") : h("span", { hidden: true }),
        h("div", { class: "ff-card" }, [h("h2", {}, "Nova despesa"),
          h("p", { class: "ff-hint" }, "Extra vale só para o mês aberto. Fixa entra neste mês e se repete nos próximos. Estas despesas ficam guardadas só para você."), form]),
        h("div", { class: "ff-card" }, [h("h2", {}, "Vencimentos do mês"),
          h("p", { class: "ff-hint" }, "Em ordem de vencimento. Clique em qualquer campo para editar."),
          itens.length ? tabela(colunas, linhas) : vazio("Nenhuma despesa neste mês. Adicione a primeira acima."),
          h("p", { class: "ff-hint" }, itens.length ? "Total " + brl(d.total) + " · em aberto " + brl(d.total - d.pago) : "")])
      );
    });
  }
  function apagarDespesa(key, escopo) {
    api("/despesas/" + encodeURIComponent(key) + "?mes=" + S.mes + "&escopo=" + escopo, { method: "DELETE" })
      .then(function () { R.aviso("Despesa excluída", "ok"); atualizar(); }).catch(falhou);
  }

  /* ------------------------------------------------------------ Implantacao */
  function vImplantacao(pn, tok) {
    return api("/implantacao").then(function (d) {
      if (tok !== S.reqTok) return;
      var colunas = [{ t: "Data" }, { t: "Item" }, { t: "Fornecedor", cls: "ff-hm" }, { t: "Valor", cls: "r" }, { t: "Status" }, { t: "Ação" }];
      var linhas = d.itens.map(function (r) {
        return h("tr", {}, [
          h("td", {}, r.data ? dataBR(r.data) : "—"), h("td", {}, r.item), h("td", { class: "ff-hm" }, r.fornecedor || "—"), h("td", { class: "r" }, brl(r.valor)),
          h("td", {}, [pill(r.status || (r.pago ? "Pago" : "Pendente"), r.pago ? "ok" : "pend"), r.pago && r.pago_em ? h("span", { class: "ff-hint" }, " em " + dataBR(r.pago_em)) : null]),
          h("td", {}, h("div", { class: "ff-acoes" }, [
            h("button", { type: "button", class: "ff-btn ff-sm" + (r.pago ? " ff-ghost" : ""), on: { click: function () {
              api("/implantacao/status", { body: { ids: [r.id], pago: !r.pago } }).then(atualizar).catch(falhou);
            } } }, r.pago ? "Desfazer" : "Marcar pago"),
            botaoExcluir("i" + r.id, function () { api("/implantacao/" + r.id, { method: "DELETE" }).then(function () { R.aviso("Gasto excluído", "ok"); atualizar(); }).catch(falhou); })
          ]))
        ]);
      });
      var inpItem = h("input", { class: "ff-in", type: "text", placeholder: "Ex.: Mobiliário da sala", required: true });
      var inpForn = h("input", { class: "ff-in", type: "text" });
      var inpValor = h("input", { class: "ff-in", type: "text", inputmode: "decimal", placeholder: "0,00", required: true });
      var inpData = h("input", { class: "ff-in", type: "date" });
      var inpObs = h("input", { class: "ff-in", type: "text" });
      var selPago = h("select", { class: "ff-in" }, [opt("nao", "Pendente"), opt("sim", "Pago")]);
      var msg = h("p", { class: "ff-msg", role: "status" });
      var form = h("form", { class: "ff-form", autocomplete: "off", on: { submit: function (ev) {
        ev.preventDefault();
        if (!inpItem.value.trim() || !inpValor.value.trim()) { msg.className = "ff-msg bad"; msg.textContent = "Informe o item e o valor."; return; }
        api("/implantacao", { body: { item: inpItem.value.trim(), fornecedor: inpForn.value.trim() || null, valor: inpValor.value,
          data: inpData.value || null, pago: selPago.value === "sim", obs: inpObs.value.trim() || null } }).then(function () {
          inpItem.value = ""; inpValor.value = ""; inpForn.value = ""; inpObs.value = "";
          msg.className = "ff-msg ok"; msg.textContent = "Gasto de implantação salvo."; atualizar();
        }).catch(function (e) { msg.className = "ff-msg bad"; msg.textContent = falhou(e); });
      } } }, [
        campo("Item", inpItem), campo("Fornecedor", inpForn), campo("Valor (R$)", inpValor), campo("Data", inpData), campo("Observação", inpObs), campo("Status", selPago),
        h("div", { class: "ff-campo ff-cheio ff-row" }, [h("button", { class: "ff-btn", type: "submit" }, "Adicionar gasto"), msg])
      ]);
      pn.textContent = "";
      pn.append(
        h("div", { class: "ff-kpis" }, [
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Total da implantação"), h("span", { class: "v" }, brl(d.total)), h("span", { class: "n" }, d.itens.length + " itens")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Pago"), h("span", { class: "v" }, brl(d.pago)), h("span", { class: "n" }, "Gastos já quitados")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Em aberto"), h("span", { class: "v" }, brl(d.em_aberto)), h("span", { class: "n" }, "A pagar")])
        ]),
        h("div", { class: "ff-card" }, [h("h2", {}, "Novo gasto de implantação"), h("p", { class: "ff-hint" }, "Gastos com a montagem do escritório, separados das despesas mensais."), form]),
        h("div", { class: "ff-card" }, [h("h2", {}, "Gastos da implantação"), d.itens.length ? tabela(colunas, linhas) : vazio("Nenhum gasto registrado.")])
      );
    });
  }

  /* ------------------------------------------------------------ Novo lancamento (entrada ou saida) */
  function vNovo(pn) {
    var ed = S.edit, isSaida = ed ? ed.kind === "saida" : false, r = ed ? ed.r : {};
    var selTipo = h("select", { class: "ff-in", on: { change: function () { ajustaTipo(); } } }, [opt("Entrada", "Entrada"), opt("Saída", "Saída")]);
    selTipo.value = isSaida ? "Saída" : "Entrada";
    var inpData = h("input", { class: "ff-in", type: "date", value: r.data || "" });
    var inpValor = h("input", { class: "ff-in", type: "number", step: "0.01", min: "0", inputmode: "decimal", required: true, value: r.valor != null ? String(r.valor) : "" });
    var inpCli = h("input", { class: "ff-in", type: "text", required: true, value: isSaida ? (r.descricao || "") : (r.cliente || "") });
    var inpContr = h("input", { class: "ff-in", type: "text", value: r.contratante || "" });
    var inpServ = h("input", { class: "ff-in", type: "text", placeholder: "Ex.: Cálculo de RMI", value: r.servico || "" });
    var inpClass = h("input", { class: "ff-in", type: "text", list: "ff-n-class-l", placeholder: "Ex.: Aluguel, Marketing", value: r.classificacao || "" });
    var selDesp = h("select", { class: "ff-in" }, [opt("Fixa", "Fixa"), opt("Extra", "Extra")]);
    selDesp.value = r.tipo || "Extra";
    var selRec = h("select", { class: "ff-in" }, [opt("Única", "Única"), opt("Mensal", "Mensal")]);
    selRec.value = r.recorrencia || "Única";
    var inpObs = h("input", { class: "ff-in", type: "text", value: r.observacao || "" });
    var selPago = h("select", { class: "ff-in" }, [opt("nao", "Pendente"), opt("sim", "Pago")]);
    selPago.value = r.pago ? "sim" : "nao";
    var chipsBox = h("div", { class: "ff-chips", role: "group", "aria-label": "Tipo de serviço" });
    var tipoLabel = h("span", { class: "ff-campo" }, ["Tipo de serviço ", h("span", { class: "ff-hint" }, "(clique para escolher)")]);
    function desenhaChips() {
      chipsBox.textContent = "";
      S.tipos.forEach(function (t) {
        chipsBox.appendChild(h("button", { type: "button", class: "ff-chip", "aria-pressed": String(S.tipoServ === t), on: { click: function () { S.tipoServ = S.tipoServ === t ? null : t; desenhaChips(); } } }, t));
      });
    }
    desenhaChips();
    var grpEnt = [inpContr, inpServ];
    var boxServ = h("div", { class: "ff-campo ff-cheio" }, [tipoLabel, chipsBox]);
    var boxSaida = [inpClass, selDesp, selRec, inpObs];
    var rotCli = h("span", { class: "ff-campo" }, "Cliente / descrição");
    var msg = h("p", { class: "ff-msg", role: "status" });
    var btn = h("button", { class: "ff-btn", type: "submit" }, ed ? "Salvar alterações" : "Salvar lançamento");
    var elCampos = {
      entrada: [campo("Data do pagamento", inpData), campo("Valor (R$)", inpValor), h("label", { class: "ff-campo" }, [rotCli, inpCli]), campo("Contratante", inpContr), campo("Detalhe do serviço (opcional)", inpServ)],
      saida: [campo("Data", inpData), campo("Valor (R$)", inpValor), h("label", { class: "ff-campo" }, ["Descrição", inpCli]), campo("Classificação", [inpClass, h("datalist", { id: "ff-n-class-l" }, [])]),
        campo("Tipo de despesa", selDesp), campo("Recorrência", selRec), campo("Observação", inpObs)]
    };
    function ajustaTipo() {
      var s = selTipo.value === "Saída";
      rotCli.textContent = s ? "Descrição" : "Cliente / descrição";
      boxServ.hidden = s; inpContr.parentNode.hidden = s; inpServ.parentNode.hidden = s;
      inpClass.parentNode.hidden = !s; selDesp.parentNode.hidden = !s; selRec.parentNode.hidden = !s; inpObs.parentNode.hidden = !s;
    }
    var form = h("form", { class: "ff-form", autocomplete: "off", on: { submit: function (ev) {
      ev.preventDefault();
      var saida = selTipo.value === "Saída";
      var cli = inpCli.value.trim();
      if (!cli || !inpValor.value) { msg.className = "ff-msg bad"; msg.textContent = "Informe o valor e o cliente ou a descrição."; return; }
      var pago = selPago.value === "sim", p;
      btn.disabled = true;
      if (saida) {
        var corpoS = { data: inpData.value || null, descricao: cli, classificacao: inpClass.value.trim() || null, tipo: selDesp.value,
          recorrencia: selRec.value, valor: inpValor.value, pago: pago, observacao: inpObs.value.trim() || null };
        p = ed && isSaida ? api("/saidas/" + ed.id, { method: "PUT", body: corpoS }) : api("/saidas", { body: corpoS });
      } else {
        var corpoE = { data: inpData.value || "", cliente: cli, contratante: inpContr.value.trim() || null, servico: inpServ.value.trim() || null,
          tipo_servico: S.tipoServ || null, valor: inpValor.value, pago: pago };
        p = ed && !isSaida ? api("/entradas/" + ed.id, { method: "PUT", body: corpoE }) : api("/entradas", { body: corpoE });
      }
      p.then(function () {
        var mesNovo = inpData.value ? inpData.value.slice(0, 7) : S.mes;
        S.edit = null; S.tipoServ = null; S.mes = mesNovo;
        R.aviso(ed ? "Alterações salvas" : "Lançamento salvo", "ok");
        irAba(saida ? "saidas" : "status");
      }).catch(function (e) { msg.className = "ff-msg bad"; msg.textContent = falhou(e); btn.disabled = false; });
    } } }, [
      campo("Tipo", selTipo), elCampos.entrada, elCampos.saida, boxServ, campo("Status", selPago),
      h("div", { class: "ff-campo ff-cheio ff-row" }, [btn, ed ? h("button", { class: "ff-btn ff-ghost", type: "button", on: { click: function () { S.edit = null; S.tipoServ = null; irAba("novo"); } } }, "Cancelar edição") : null, msg])
    ]);
    pn.textContent = "";
    pn.append(h("div", { class: "ff-card" }, [
      h("h2", {}, ed ? "Editar lançamento" : "Novo lançamento"),
      h("p", { class: "ff-hint" }, ed ? "Altere os campos e salve. A data pode mudar de mês; o lançamento acompanha." : "Grava direto no sistema. Entradas entram no caixa de 12%; saídas aparecem na aba Saídas."),
      ed ? h("div", { class: "ff-bulk" }, [h("span", { class: "t" }, "Editando: " + (isSaida ? (r.descricao || "(sem descrição)") : (r.cliente || "(sem nome)")) + " · " + brl(r.valor))]) : null,
      form
    ]));
    ajustaTipo();
  }

  /* ------------------------------------------------------------ Relatorio */
  function vRelatorio(pn, tok) {
    return api("/relatorio?mes=" + S.mes).then(function (d) {
      if (tok !== S.reqTok) return;
      var t = d.totais, rows = d.itens;
      var linhas = rows.map(function (r) {
        return h("tr", {}, [h("td", {}, dataBR(r.data)), h("td", {}, r.cliente || "(sem nome)"), h("td", { class: r.contratante ? "" : "mut" }, r.contratante || "—"),
          h("td", { class: "ff-hm" + (servTxt(r) ? "" : " mut") }, servTxt(r) || "—"), h("td", { class: "r" }, brl(r.valor)),
          h("td", {}, [pill(r.status, r.pago ? "ok" : "pend"), r.pago && r.pago_em ? h("span", { class: "ff-hint" }, " em " + dataBR(r.pago_em)) : null])]);
      });
      var rodape = rows.length ? h("tfoot", {}, [h("tr", {}, [h("td", { colspan: "4" }, "Total do mês"), h("td", { class: "r" }, brl(t.total)), h("td")])]) : null;
      var tot = [["Total de entradas", t.total], ["Caixa 12%", t.caixa], ["Total líquido", t.liquido], ["Recebido", t.pago], ["A receber", t.a_receber]];
      pn.textContent = "";
      pn.append(h("div", { class: "ff-card ff-impr" }, [
        h("div", { class: "ff-tools" }, [
          h("div", {}, [h("h2", {}, "Relatório mensal de entradas — " + mesLongo(S.mes)), h("p", { class: "ff-hint" }, "Faya Barreiros Advocacia · " + rows.length + (rows.length === 1 ? " lançamento" : " lançamentos"))]),
          h("div", { class: "ff-acoes ff-noprint" }, [
            h("button", { class: "ff-btn", type: "button", disabled: !rows.length, on: { click: function () { window.print(); } } }, "Imprimir / salvar PDF"),
            h("button", { class: "ff-btn ff-ghost", type: "button", disabled: !rows.length, on: { click: function () { baixarArq("Relatorio de entradas " + S.mes + ".csv", csvRel(rows, t)); } } }, "Baixar planilha (CSV)"),
            h("button", { class: "ff-btn ff-ghost", type: "button", on: { click: function () { irAba("geral"); } } }, "Voltar")
          ])
        ]),
        h("p", { class: "ff-hint ff-noprint" }, "Para outro mês, troque o mês no topo da página. O relatório traz todas as entradas do mês, pagas e pendentes."),
        h("div", { class: "ff-rel-tot" }, tot.map(function (x) { return h("div", {}, [h("span", {}, x[0]), h("b", {}, brl(x[1]))]); })),
        rows.length ? h("div", { class: "ff-tbox" }, [h("table", {}, [
          h("thead", {}, [h("tr", {}, [h("th", {}, "Data"), h("th", {}, "Cliente"), h("th", {}, "Contratante"), h("th", { class: "ff-hm" }, "Serviço"), h("th", { class: "r" }, "Valor"), h("th", {}, "Status")])]),
          h("tbody", {}, linhas), rodape
        ])]) : vazio("Nenhuma entrada registrada neste mês."),
        h("p", { class: "ff-hint" }, "Gerado em " + new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" }).format(new Date()) + ".")
      ]));
    });
  }
  function csvRel(rows, t) {
    var c = function (v) { var s = String(v == null ? "" : v); return /[";\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    var n = function (v) { return DEC2.format(v); };
    var l = [["Data", "Cliente", "Contratante", "Serviço", "Valor", "Status", "Pago em"]];
    rows.forEach(function (r) { l.push([dataBR(r.data), r.cliente || "", r.contratante || "", servTxt(r), n(r.valor), r.status, r.pago_em ? dataBR(r.pago_em) : ""]); });
    l.push([]);
    [["Total de entradas", t.total], ["Caixa 12%", t.caixa], ["Total líquido", t.liquido], ["Recebido", t.pago], ["A receber", t.a_receber]]
      .forEach(function (x) { l.push([x[0], "", "", "", n(x[1])]); });
    return "﻿" + l.map(function (x) { return x.map(c).join(";"); }).join("\r\n");
  }

  /* ------------------------------------------------------------ Importar CSV (previa antes de gravar) */
  var EXEMPLO = "Data;Cliente;Contratante;Serviço;Valor;Status;Pago em\n"
    + "10/12/2026;Cliente Exemplo A;Escritório Exemplo;Cálculo de RMI;1.500,00;Pago;12/12/2026\n"
    + "11/12/2026;Cliente Exemplo B;;Petição inicial;800,00;Pendente;\n";
  function vImportar(pn) {
    var ta = h("textarea", { class: "ff-in", rows: "8", style: "width:100%;font-family:'Public Sans',system-ui,sans-serif", placeholder: "Cole aqui o conteúdo do CSV (com cabeçalho)", "aria-label": "Conteúdo do CSV" });
    ta.value = S.imp.texto;
    var selPadrao = h("select", { class: "ff-in" }, [opt("Entrada", "Entrada"), opt("Saída", "Saída")]);
    var arq = h("input", { type: "file", accept: ".csv,text/csv", "aria-label": "Arquivo CSV" });
    arq.addEventListener("change", function () {
      var f = arq.files && arq.files[0];
      if (!f) return;
      f.text().then(function (t) { ta.value = t; S.imp = { previa: null, texto: t }; }).catch(function () { R.aviso("Não consegui ler o arquivo.", "erro"); });
    });
    var resto = h("div", {});
    var msg = h("p", { class: "ff-msg", role: "status" });
    function mostra(r) {
      resto.textContent = "";
      var erros = (r.erros || []).map(function (e) { return h("li", {}, "Linha " + e.linha + ": " + e.erro); });
      var previa = r.previa || [];
      var colunas = [{ t: "Linha" }, { t: "Tipo" }, { t: "Data" }, { t: "Cliente / descrição" }, { t: "Valor", cls: "r" }, { t: "Status" }];
      resto.append(
        h("div", { class: "ff-kpis" }, [
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Linhas lidas"), h("span", { class: "v" }, String(r.lidas))]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Prontas para gravar"), h("span", { class: "v" }, String(r.validas)), h("span", { class: "n" }, r.ja_existiam + " já existiam e serão ignoradas")]),
          h("div", { class: "ff-card ff-kpi" }, [h("span", { class: "l" }, "Com erro"), h("span", { class: "v" }, String(erros.length))])
        ]),
        erros.length ? h("div", { class: "ff-alerta" }, [h("b", {}, "Linhas com erro (não serão gravadas):"), h("ul", {}, erros)]) : null,
        previa.length ? h("div", { class: "ff-tbox" }, [h("table", {}, [
          h("thead", {}, [h("tr", {}, colunas.map(function (c) { return h("th", { class: c.cls || "" }, c.t); }))]),
          h("tbody", {}, previa.map(function (x) {
            return h("tr", {}, [h("td", {}, String(x.linha)), h("td", {}, x.tipo), h("td", {}, dataBR(x.data)), h("td", {}, x.cliente || ""), h("td", { class: "r" }, brl(x.valor)), h("td", {}, x.pago ? "Pago" : "Pendente")]);
          }))
        ])]) : null,
        previa.length ? h("p", { class: "ff-hint" }, "Prévia com as primeiras " + previa.length + " linhas válidas. Nada foi gravado ainda.") : null,
        h("div", { class: "ff-acoes" }, [
          h("button", { class: "ff-btn", type: "button", disabled: !r.validas, on: { click: function () { gravar(); } } }, "Gravar " + r.validas + (r.validas === 1 ? " linha" : " linhas")),
          h("button", { class: "ff-btn ff-ghost", type: "button", on: { click: function () { S.imp.previa = null; resto.textContent = ""; } } }, "Cancelar")
        ])
      );
    }
    function conferir(simular) {
      var texto = ta.value;
      if (!texto.trim()) { msg.className = "ff-msg bad"; msg.textContent = "Cole ou escolha um arquivo CSV."; return; }
      msg.className = "ff-msg"; msg.textContent = simular ? "Conferindo…" : "Gravando…";
      api("/importar", { body: { texto: texto, tipo_padrao: selPadrao.value, simular: simular } }).then(function (r) {
        if (simular) {
          S.imp = { previa: r, texto: texto };
          msg.className = "ff-msg ok"; msg.textContent = "Prévia pronta. Confira antes de gravar.";
          mostra(r);
        } else {
          S.imp = { previa: null, texto: "" };
          msg.className = "ff-msg ok"; msg.textContent = r.importadas + (r.importadas === 1 ? " lançamento gravado." : " lançamentos gravados.");
          resto.textContent = "";
          ta.value = "";
          atualizar();
        }
      }).catch(function (e) { msg.className = "ff-msg bad"; msg.textContent = falhou(e); });
    }
    function gravar() {
      if (!S.imp.previa || S.imp.texto !== ta.value) { msg.className = "ff-msg bad"; msg.textContent = "Confira a prévia antes de gravar."; return; }
      conferir(false);
    }
    pn.textContent = "";
    pn.append(h("div", { class: "ff-card" }, [
      h("h2", {}, "Importar CSV"),
      h("p", { class: "ff-hint" }, "Aceita o CSV do relatório ou de planilha, com ; ou , como separador. Colunas: Data, Cliente (ou Descrição), Contratante, Serviço, Valor, Status (Pago/Pendente), Pago em. Para saídas, use Tipo = Saída ou escolha Saída abaixo. Confira a prévia antes de gravar."),
      h("div", { class: "ff-form" }, [campo("Arquivo", arq), campo("Tipo padrão das linhas", selPadrao)]),
      ta,
      h("div", { class: "ff-acoes" }, [
        h("button", { class: "ff-btn", type: "button", on: { click: function () { conferir(true); } } }, "Conferir (prévia)"),
        h("button", { class: "ff-btn ff-ghost", type: "button", on: { click: function () { ta.value = EXEMPLO; S.imp = { previa: null, texto: "" }; } } }, "Usar exemplo fictício")
      ]),
      msg,
      resto
    ]));
    if (S.imp.previa && S.imp.texto === ta.value) mostra(S.imp.previa);
  }

  /* ------------------------------------------------------------ montagem da tela */
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-fin-faya]");
    if (!item) {
      item = h("a", { class: "nav-item ry-nav-trib", href: ROTA, "data-esc-fin-faya": "1", title: TITULO, "aria-label": TITULO,
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("doc", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = TITULO;
    }
    var trib = bar.querySelector("[data-esc-trib]");
    var casos = bar.querySelector('a.nav-item[href="/casos"]');
    if (trib) { if (trib.nextElementSibling !== item) trib.insertAdjacentElement("afterend", item); }
    else if (casos) { if (casos.nextElementSibling !== item) casos.insertAdjacentElement("afterend", item); }
    else {
      var seps = bar.querySelectorAll(".nav-sep");
      var adm = Array.prototype.find.call(seps, function (s) { return /Administra/i.test(s.textContent); });
      if (adm) { if (adm.previousElementSibling !== item) adm.parentNode.insertBefore(item, adm); }
    }
    if (E.aberta) item.classList.add("active");
  }
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-fin-faya]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function tituloTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (!h1) return;
    var fixa = function () { if (E.aberta && h1.textContent !== TITULO) h1.textContent = TITULO; };
    fixa();
    if (E.vig) E.vig.disconnect();
    E.vig = new MutationObserver(function () {
      if (!E.aberta) { E.vig.disconnect(); E.vig = null; return; }
      fixa();
    });
    E.vig.observe(h1, { childList: true, characterData: true, subtree: true });
  }
  function construir() {
    E.raiz.textContent = "";
    E.sel = h("select", { "aria-label": "Mês", on: { change: function () { S.mes = E.sel.value; S.stf.sel = {}; S.edit = null; atualizar(); } } });
    E.sum = h("p", { class: "ff-sum", "aria-live": "polite" }, "Carregando lançamentos…");
    E.topo = h("header", { class: "ff-top" }, [
      h("div", {}, [h("p", { class: "ff-eyebrow" }, "Faya Barreiros Advocacia · Controle financeiro"), h("h1", {}, TITULO), E.sum]),
      h("div", { class: "ff-top-r" }, [
        h("label", { class: "ff-mes" }, ["Mês", E.sel]),
        h("button", { class: "ff-btn ff-ouro", type: "button", on: { click: function () { irAba("relatorio"); } } }, "Gerar relatório mensal")
      ])
    ]);
    var tabs = h("nav", { class: "ff-tabs", role: "tablist", "aria-label": "Seções do financeiro" });
    E.tabs = {}; E.p = {};
    ABAS.forEach(function (a) {
      var b = h("button", { class: "ff-tab", role: "tab", type: "button", "aria-selected": String(a[0] === S.aba), on: { click: function () { irAba(a[0]); } } }, a[1]);
      E.tabs[a[0]] = b;
      tabs.appendChild(b);
    });
    var paineis = ABAS.map(function (a) {
      var pn = h("section", { class: "ff-page", role: "tabpanel", hidden: a[0] !== S.aba });
      E.p[a[0]] = pn;
      return pn;
    });
    E.raiz.append(E.topo, tabs, h("div", {}, paineis));
    E.raiz.appendChild(h("datalist", { id: "ff-e-cli-l" }));
  }
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    E.conteudo = conteudo;
    E.display = conteudo.style.display;
    conteudo.style.display = "none";
    E.raiz = h("div", { class: "ff-tela", "data-ff-fin": "1" });
    conteudo.parentNode.insertBefore(E.raiz, conteudo);
    E.aberta = true;
    marcarMenu(true);
    tituloTopo();
    construir();
    S.mes = S.mes || mesHoje();
    carregarTipos().then(function () { if (E.aberta) carregarBase(); });
    return true;
  }
  function fecharTela() {
    clearTimeout(S.delT); clearTimeout(S.bulkT); clearTimeout(S.bulkXT);
    if (E.raiz) E.raiz.remove();
    if (E.conteudo) E.conteudo.style.display = E.display;
    E.raiz = null; E.conteudo = null; E.aberta = false;
    marcarMenu(false);
  }
  function sincronizar() {
    var p = location.pathname;
    if (p === ROTA) {
      if (!R.token()) { if (E.aberta) fecharTela(); return; }
      if (E.aberta && (!E.raiz || !E.raiz.isConnected || !E.conteudo || !E.conteudo.isConnected)) {
        E.aberta = false; E.raiz = null; E.conteudo = null;
      }
      if (!E.aberta) abrirTela();
      else if (E.conteudo.style.display !== "none") E.conteudo.style.display = "none";
      marcarMenu(true);
      return;
    }
    /* recarga em /fin-faya: o bundle manda para "/" (rota desconhecida); volta o endereco e mantem a tela */
    if (p === "/" && E.pendenteReload) {
      E.pendenteReload = false;
      history.replaceState(history.state, "", ROTA);
      return;
    }
    E.pendenteReload = false;
    if (E.aberta) fecharTela();
  }

  /* ------------------------------------------------------------ partida */
  injetarCss();
  R.vigiar(function () {
    try { montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[fin-faya]", e); }
  });
  window.ESCFinFaya = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
