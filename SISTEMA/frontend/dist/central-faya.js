/* Central do escritorio da Faya Barreiros (tela /central-faya).
   Item "Materiais e POPs" no menu lateral. Montada sobre a area de conteudo (menu e topo continuam).
   Secoes = lista SECOES de faya_art/app.js: POPs e fluxos, Clientes e materiais, Institucional.
   Operacao e Financeiro viraram telas do sistema: aqui so atalhos (/agenda-prev, /processos-prev, /fin-faya).
   Cada cartao abre o artefato original no Claude, em nova aba. O "Calculos apos a EC 103/2019" abre a copia
   local (materiais/calculos-ec103.html), sem o runtime do Claude.
   Cartoes novos: a titular adiciona (titulo, tipo, descricao, link). Ficam no localStorage DESTE navegador.
   Exportar baixa um JSON com eles; Importar le esse JSON de volta sem duplicar.
   Depende de advp-base.js (window.ESCR). Sem emoji: icones pelo ico(). */
(function () {
  "use strict";
  if (window.__escCentralFaya || !window.ESCR) return;
  window.__escCentralFaya = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var ROTA = "/central-faya";
  var CHAVE = "faya_central_cartoes";
  var U = "https://claude.ai/artifact/";
  var TIPOS = ["Slides", "Página", "Design"];
  var NOTA_BAIXAR = "O conteúdo não é baixável. O cartão abre o material no Claude.";

  /* lista SECOES de faya_art/app.js (Operacao e Financeiro removidas: viraram telas do sistema) */
  var SECOES = [
    {id:'pops',nome:'POPs e fluxos',desc:'Como o escritório trabalha, passo a passo.',itens:[
      {t:'POP Planejamento Previdenciário',tipo:'Slides',d:'Procedimento do planejamento previdenciário.',u:'EJNSpQXnTiK5vYnYgDmyUC'},
      {t:'POP Documentos para Análise',tipo:'Slides',d:'Documentos para analisar casos previdenciários.',u:'3nvyefQV3tVKv6x743aPL2'},
      {t:'Fluxo de Parcerias Previdenciárias',tipo:'Slides',d:'Como funcionam as parcerias com outros advogados.',u:'5LaBRsrasXTd6WyihC4dx7'},
      {t:'Como Solicitar Informações',tipo:'Design',d:'Orientação para pedir informações ao escritório.',u:'FG63ovThVX1DXD7qUtZFDb'}]},
    {id:'materiais',nome:'Clientes e materiais',desc:'O que se entrega ou apresenta a clientes e parceiros.',itens:[
      {t:'Orientações para Perícia Médica',tipo:'Slides',d:'O que o cliente precisa saber antes da perícia.',u:'579apspKJG7qQAXwHWV8Ef'},
      {t:'Ementa da Consultoria em Planejamento',tipo:'Design',d:'Ementa da consultoria em planejamento previdenciário.',u:'VYsBkKBiZJopuJUSnqgPa1'},
      {t:'Comunidade Faya Barreiros',tipo:'Slides',d:'Apresentação da comunidade.',u:'MPDLZhGsu1w33eLWmDhqcQ'},
      {t:'Revisões Previdenciárias',tipo:'Slides',d:'Além da aposentadoria: as oportunidades nas revisões.',u:'7MeoiQSusTY1YvkNWtjkDh'},
      {t:'Cálculos após a EC 103/2019',tipo:'Página',d:'Material de cálculos previdenciários pós-reforma.',u:'U8FRkNBxpvvn2Bv1uBhCBL',local:'/materiais/calculos-ec103.html'},
      {t:'Cálculos pós EC 103/2019',tipo:'Slides',d:'Versão em slides do mesmo tema.',u:'Uheps7gypMoUVDdzC1zfu9'}]},
    {id:'institucional',nome:'Institucional',desc:'Identidade do escritório.',itens:[
      {t:'Missão, Visão e Valores',tipo:'Design',d:'Missão, visão e valores do escritório.',u:'9X2T7Hsdo8PeMimkyueHSs',nota:NOTA_BAIXAR}]}
  ];
  var ATALHOS = [
    {t:'Agenda e prazos', d:'Prazos e atividades da equipe.', rota:'/agenda-prev', icone:'calendario'},
    {t:'Processos', d:'Cliente, número, tribunal e parceiro.', rota:'/processos-prev', icone:'lista'},
    {t:'Financeiro', d:'Entradas, saídas, caixa e RPVs.', rota:'/fin-faya', icone:'balanca'}
  ];

  var estado = {
    aberta: false, raiz: null, conteudo: null, displayAnterior: "",
    busca: "", tipo: "TODOS", cartoes: [], lista: null, aviso: null, filtroBtns: [], form: null,
    pendenteReload: location.pathname === ROTA, vigiaTitulo: null
  };

  /* ------------------------------------------------------------ utilitarios */
  function norm(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function urlValida(u) { return /^https?:\/\/\S+$/i.test(String(u || "").trim()); }
  function tipoValido(t) { return TIPOS.indexOf(t) >= 0 ? t : "Página"; }
  function novoId() { return "c" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7); }
  function valido(c) { return !!c && typeof c.t === "string" && c.t.trim() !== "" && typeof c.u === "string" && urlValida(c.u); }
  function normalizar(c) {
    return {
      id: String(c.id || novoId()),
      t: String(c.t).trim().slice(0, 160),
      tipo: tipoValido(c.tipo),
      d: String(c.d || "").trim().slice(0, 300),
      u: String(c.u).trim()
    };
  }
  function lerCartoes() {
    try {
      var v = JSON.parse(localStorage.getItem(CHAVE) || "[]");
      return Array.isArray(v) ? v.filter(valido).map(normalizar) : [];
    } catch (e) { return []; }
  }
  function gravarCartoes() {
    try { localStorage.setItem(CHAVE, JSON.stringify(estado.cartoes)); return true; } catch (e) { return false; }
  }
  function mostrarAviso(txt, tipo) {
    if (!estado.aviso) return;
    estado.aviso.className = "cfa-aviso" + (tipo ? " " + tipo : "");
    estado.aviso.textContent = txt;
  }
  function filtrar(it) {
    var q = norm(estado.busca).trim();
    if (estado.tipo !== "TODOS" && it.tipo !== estado.tipo) return false;
    if (q && norm(it.t).indexOf(q) < 0) return false;
    return true;
  }

  /* ------------------------------------------------------------ cartoes */
  function rotuloAbre(txt, icone) {
    var s = el("span", { class: "cfa-abre" });
    s.innerHTML = ico(icone || "anexo", 14) + "<span></span>";
    s.querySelector("span").textContent = txt;
    return s;
  }
  /* it: {t, tipo, d, nota, u (id do artefato) | local (copia local) | href (cartao novo)} */
  function cartao(it, custom) {
    var href = custom ? it.u : (it.local || U + it.u);
    var card = el("article", { class: "cfa-card" + (custom ? " cfa-custom" : "") });
    card.appendChild(el("span", { class: "cfa-tipo", text: it.tipo }));
    card.appendChild(el("h3", {}, [el("a", { class: "cfa-tit", href: href, target: "_blank", rel: "noopener noreferrer", text: it.t })]));
    if (it.d) card.appendChild(el("p", { class: "cfa-desc", text: it.d }));
    if (it.nota) card.appendChild(el("p", { class: "cfa-nota", text: it.nota }));
    var rod = el("div", { class: "cfa-rod" });
    rod.appendChild(rotuloAbre(it.local ? "Abre a cópia local (nova aba)" : "Abre no Claude (nova aba)"));
    if (it.local) {
      rod.appendChild(el("a", { class: "cfa-sec", href: U + it.u, target: "_blank", rel: "noopener noreferrer", text: "Versão original no Claude" }));
    }
    if (custom) {
      rod.appendChild(el("button", { type: "button", class: "ry-btn ry-peq cfa-x", text: "Remover",
        on: { click: function () { remover(it.id); } } }));
    }
    card.appendChild(rod);
    return card;
  }
  function secaoEl(nome, desc, nos) {
    var s = el("section", { class: "cfa-bloco" });
    s.appendChild(el("h2", { text: nome }));
    s.appendChild(el("p", { text: desc }));
    s.appendChild(el("div", { class: "cfa-grid" }, nos));
    return s;
  }
  function desenharLista() {
    var box = estado.lista;
    if (!box) return;
    box.innerHTML = "";
    var total = 0;
    SECOES.forEach(function (s) {
      var itens = s.itens.filter(filtrar);
      if (!itens.length) return;
      total += itens.length;
      box.appendChild(secaoEl(s.nome, s.desc, itens.map(function (it) { return cartao(it, false); })));
    });
    var extras = estado.cartoes.filter(filtrar);
    if (extras.length) {
      total += extras.length;
      box.appendChild(secaoEl("Adicionados por você",
        "Cartões que você cadastrou nesta tela. Ficam guardados neste navegador.",
        extras.map(function (c) { return cartao(c, true); })));
    }
    if (!total) box.appendChild(el("div", { class: "ry-vazio", text: "Nenhum material com este título e tipo." }));
  }

  /* ------------------------------------------------------------ acoes dos cartoes novos */
  function remover(id) {
    if (!window.confirm("Remover este cartão da lista?")) return;
    estado.cartoes = estado.cartoes.filter(function (x) { return x.id !== id; });
    if (!gravarCartoes()) mostrarAviso("Não consegui atualizar a lista neste navegador.", "erro");
    else mostrarAviso("Cartão removido.", "ok");
    desenharLista();
  }
  function exportar() {
    var blob = new Blob([JSON.stringify({ versao: 1, cartoes: estado.cartoes }, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob), a = el("a", { href: url, download: "central-faya-cartoes.json" });
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
    mostrarAviso("Arquivo gerado com " + estado.cartoes.length + " cartão(ões).", "ok");
  }
  function importar(ev) {
    var arq = ev.target.files && ev.target.files[0];
    ev.target.value = "";
    if (!arq) return;
    var leitor = new FileReader();
    leitor.onload = function () {
      var dados;
      try { dados = JSON.parse(String(leitor.result)); } catch (e) { mostrarAviso("Este arquivo não é um JSON válido.", "erro"); return; }
      var lista = Array.isArray(dados) ? dados : (dados && Array.isArray(dados.cartoes) ? dados.cartoes : null);
      if (!lista) { mostrarAviso("O arquivo não tem a lista de cartões.", "erro"); return; }
      var novos = 0, ignorados = 0, repetidos = 0;
      lista.forEach(function (c) {
        if (!valido(c)) { ignorados++; return; }
        var n = normalizar(c);
        var chave = norm(n.t) + "|" + n.u;
        var ja = estado.cartoes.some(function (x) { return norm(x.t) + "|" + x.u === chave; });
        if (ja) { repetidos++; return; }
        estado.cartoes.push(n);
        novos++;
      });
      if (novos && !gravarCartoes()) { mostrarAviso("Não consegui guardar neste navegador (espaço cheio ou bloqueado).", "erro"); return; }
      desenharLista();
      mostrarAviso(novos + " cartão(ões) importado(s)." +
        (repetidos ? " " + repetidos + " já estavam na lista." : "") +
        (ignorados ? " " + ignorados + " ignorado(s): título vazio ou link inválido." : ""), novos ? "ok" : "");
    };
    leitor.readAsText(arq);
  }

  /* ------------------------------------------------------------ tela */
  function marcarFiltros() {
    estado.filtroBtns.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-tipo") === estado.tipo ? "true" : "false"); });
  }
  function formulario() {
    var f = {
      t: el("input", { class: "ry-inp", type: "text", maxlength: "160", autocomplete: "off", placeholder: "Ex.: Tabela de honorários" }),
      tipo: R.selecao(TIPOS.map(function (t) { return [t, t]; }), "Página"),
      d: el("textarea", { class: "ry-inp", rows: "2", maxlength: "300", placeholder: "Uma linha sobre o que o material traz" }),
      u: el("input", { class: "ry-inp", type: "url", autocomplete: "off", placeholder: "https://claude.ai/artifact/..." })
    };
    var erro = el("p", { class: "cfa-erro", role: "alert" });
    var form = el("form", { class: "cfa-form", novalidate: true });
    form.appendChild(el("div", { class: "cfa-linha" }, [
      R.campo("Título", f.t, null, true),
      R.campo("Tipo", f.tipo, null)
    ]));
    form.appendChild(R.campo("Descrição", f.d, "Opcional.", true));
    form.appendChild(R.campo("Link", f.u, "Endereço completo, começando com https://. O cartão abre esse link em nova aba.", true));
    form.appendChild(erro);
    form.appendChild(el("div", { class: "cfa-acoes" }, [R.botao("Adicionar cartão", "mais", "ry-pri", null, { type: "submit" })]));
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var t = f.t.value.trim(), u = f.u.value.trim();
      var msg = "";
      if (!t) msg = "Informe o título do cartão.";
      else if (!urlValida(u)) msg = "O link precisa começar com https:// (ou http://).";
      erro.textContent = msg;
      if (msg) return;
      estado.cartoes.push(normalizar({ t: t, tipo: f.tipo.value, d: f.d.value, u: u }));
      if (!gravarCartoes()) {
        estado.cartoes.pop();
        erro.textContent = "Não consegui guardar neste navegador (espaço cheio ou bloqueado).";
        return;
      }
      f.t.value = ""; f.d.value = ""; f.u.value = ""; f.tipo.value = "Página";
      desenharLista();
      mostrarAviso("Cartão adicionado à lista.", "ok");
      f.t.focus();
    });
    return { form: form, campos: f };
  }
  function atalhosEl() {
    var box = el("div", { class: "cfa-atalhos" });
    ATALHOS.forEach(function (a) {
      var link = el("a", { class: "cfa-atalho", href: a.rota, on: { click: function (ev) { ev.preventDefault(); R.ir(a.rota); } } });
      link.innerHTML = ico(a.icone, 20);
      var txt = el("span", {}, [el("b", { text: a.t }), el("small", { text: a.d })]);
      link.appendChild(txt);
      box.appendChild(link);
    });
    return box;
  }
  function desenhar() {
    var raiz = estado.raiz;
    raiz.innerHTML = "";
    raiz.appendChild(el("header", { class: "cfa-cab" }, [
      el("h1", { text: "Materiais e POPs" }),
      el("p", { text: "Procedimentos, materiais para clientes e parceiros e a identidade do escritório. Cada cartão abre o material em nova aba." })
    ]));
    raiz.appendChild(el("h2", { class: "cfa-rot", text: "Atalhos do escritório" }));
    raiz.appendChild(atalhosEl());

    var busca = el("input", { class: "ry-inp", type: "search", autocomplete: "off", placeholder: "Ex.: revisões, perícia, POP",
      on: { input: function (ev) { estado.busca = ev.target.value; desenharLista(); } } });
    var filtros = el("div", { class: "cfa-filtros", role: "group", "aria-label": "Filtrar por tipo" });
    estado.filtroBtns = [];
    [["TODOS", "Todos"], ["Slides", "Slides"], ["Página", "Página"], ["Design", "Design"]].forEach(function (o) {
      var b = el("button", { type: "button", class: "cfa-filtro", "data-tipo": o[0], "aria-pressed": "false", text: o[1],
        on: { click: function () { estado.tipo = o[0]; marcarFiltros(); desenharLista(); } } });
      estado.filtroBtns.push(b);
      filtros.appendChild(b);
    });
    marcarFiltros();
    raiz.appendChild(el("div", { class: "cfa-barra" }, [R.campo("Buscar por título", busca, null, true), filtros]));

    estado.lista = el("div", { class: "cfa-lista" });
    raiz.appendChild(estado.lista);
    desenharLista();

    var fm = formulario();
    estado.form = fm.campos;
    var importInput = el("input", { type: "file", accept: "application/json,.json", hidden: true,
      on: { change: importar } });
    estado.aviso = el("p", { class: "cfa-aviso", role: "status", "aria-live": "polite" });
    raiz.appendChild(el("section", { class: "ry-card cfa-add" }, [
      el("h2", { text: "Adicionar material" }),
      el("p", { class: "cfa-explica", text: "Os cartões que você adicionar ficam guardados neste navegador (no localStorage do computador), não no servidor. Para levar a outro computador ou fazer cópia de segurança, use Exportar e depois Importar lá." }),
      fm.form,
      el("div", { class: "cfa-acoes cfa-backup" }, [
        R.botao("Exportar JSON", "baixar", "ry-peq", exportar),
        R.botao("Importar JSON", "pasta", "ry-peq", function () { importInput.click(); }),
        importInput
      ]),
      estado.aviso
    ]));
  }

  /* ------------------------------------------------------------ CSS */
  var CSS = ".cfa-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}\n" +
    ".cfa-cab h1{font-family:Merriweather,Georgia,serif;font-size:24px;line-height:1.2;margin:0;color:var(--text)}\n" +
    ".cfa-cab p{margin:6px 0 0;font-size:13.5px;line-height:1.5;color:var(--muted);max-width:72ch}\n" +
    ".cfa-rot{font-family:Montserrat,system-ui,sans-serif;font-size:11px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--esc-rotulo,var(--muted));margin:22px 0 8px}\n" +
    ".cfa-atalhos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}\n" +
    ".cfa-atalho{display:flex;gap:12px;align-items:center;padding:12px 14px;border-radius:14px;border:1px solid var(--border);background:var(--surface-solid,var(--surface));color:var(--text);text-decoration:none;min-width:0}\n" +
    ".cfa-atalho:hover{border-color:var(--gold)}\n" +
    ".cfa-atalho .ry-ico{color:var(--gold)}\n" +
    ".cfa-atalho span{min-width:0}\n" +
    ".cfa-atalho b{display:block;font-size:14px}\n" +
    ".cfa-atalho small{display:block;font-size:12px;color:var(--muted);margin-top:2px}\n" +
    ".cfa-barra{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:flex-end;margin:22px 0 4px}\n" +
    ".cfa-barra .ry-campo{flex:1 1 260px;min-width:0}\n" +
    ".cfa-filtros{display:flex;gap:6px;flex-wrap:wrap}\n" +
    ".cfa-filtro{appearance:none;border:1px solid var(--border);background:transparent;color:var(--muted);border-radius:999px;padding:6px 12px;font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}\n" +
    ".cfa-filtro:hover{border-color:var(--gold);color:var(--text)}\n" +
    ".cfa-filtro[aria-pressed=\"true\"]{color:var(--text);border-color:var(--gold);background:color-mix(in srgb,var(--gold) 13%,transparent)}\n" +
    ".cfa-filtro:focus-visible,.cfa-tit:focus-visible,.cfa-atalho:focus-visible,.cfa-sec:focus-visible{outline:2px solid var(--gold);outline-offset:2px}\n" +
    ".cfa-bloco h2{font-family:Merriweather,Georgia,serif;font-size:18px;line-height:1.25;margin:0;color:var(--text)}\n" +
    ".cfa-bloco > p{margin:4px 0 12px;font-size:13px;color:var(--muted)}\n" +
    ".cfa-bloco{margin-top:26px}\n" +
    ".cfa-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}\n" +
    ".cfa-card{position:relative;display:flex;flex-direction:column;gap:8px;padding:16px 16px 14px 18px;border-radius:14px;border:1px solid var(--border);background:var(--surface-solid,var(--surface));min-width:0;overflow:hidden}\n" +
    ".cfa-card::before{content:\"\";position:absolute;left:0;top:12px;bottom:12px;width:2px;border-radius:2px;background:var(--gold)}\n" +
    ".cfa-card:hover{border-color:color-mix(in srgb,var(--gold) 55%,var(--border))}\n" +
    ".cfa-tipo{align-self:flex-start;font-size:10.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--esc-ambar,var(--gold));border:1px solid color-mix(in srgb,var(--gold) 40%,transparent);border-radius:999px;padding:2px 9px}\n" +
    ".cfa-card h3{margin:0;font-size:15px;line-height:1.3;font-family:Merriweather,Georgia,serif}\n" +
    ".cfa-tit{color:var(--text);text-decoration:none;overflow-wrap:anywhere}\n" +
    ".cfa-tit:hover{text-decoration:underline;text-underline-offset:3px}\n" +
    ".cfa-desc{margin:0;font-size:13px;line-height:1.5;color:var(--muted)}\n" +
    ".cfa-nota{margin:0;font-size:12px;line-height:1.45;color:var(--muted);font-style:italic}\n" +
    ".cfa-rod{display:flex;gap:8px 12px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-top:auto;padding-top:6px}\n" +
    ".cfa-abre{display:inline-flex;gap:6px;align-items:center;font-size:12.5px;font-weight:700;color:var(--esc-azul-forte,var(--gold))}\n" +
    ".cfa-sec{font-size:12px;color:var(--muted);text-underline-offset:3px}\n" +
    ".cfa-x{margin-left:auto}\n" +
    ".cfa-add{margin-top:30px}\n" +
    ".cfa-add h2{font-family:Merriweather,Georgia,serif;font-size:18px;margin:0 0 6px;color:var(--text)}\n" +
    ".cfa-explica{margin:0 0 14px;font-size:13px;line-height:1.5;color:var(--muted);max-width:80ch}\n" +
    ".cfa-form{display:grid;gap:12px}\n" +
    ".cfa-linha{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:12px}\n" +
    ".cfa-linha .ry-campo,.cfa-form > .ry-campo{min-width:0}\n" +
    ".cfa-form textarea.ry-inp{resize:vertical;min-height:52px}\n" +
    ".cfa-acoes{display:flex;gap:10px;flex-wrap:wrap;align-items:center}\n" +
    ".cfa-backup{margin-top:14px;padding-top:12px;border-top:1px solid var(--border-soft,var(--border))}\n" +
    ".cfa-erro{display:block;font-size:12.5px;color:var(--esc-vermelho)}\n" +
    ".cfa-erro:empty{display:none}\n" +
    ".cfa-aviso{font-size:13px;line-height:1.5;margin:10px 0 0;color:var(--muted)}\n" +
    ".cfa-aviso:empty{display:none}\n" +
    ".cfa-aviso.ok{color:var(--esc-verde)}\n" +
    ".cfa-aviso.erro{color:var(--esc-vermelho)}\n" +
    ".ry-nav-cfa .ry-nav-txt{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n" +
    ".sidebar.collapsed .ry-nav-cfa .ry-nav-txt{display:none}\n" +
    "@media (prefers-reduced-motion:reduce){.cfa-card,.cfa-atalho,.cfa-filtro{transition:none}}\n" +
    "@media (max-width:900px){.cfa-tela{padding:18px 16px 40px}.cfa-atalhos{grid-template-columns:minmax(0,1fr)}}\n" +
    "@media (max-width:760px){.cfa-linha{grid-template-columns:minmax(0,1fr)}.cfa-cab h1{font-size:21px}}\n";

  function injetarCss() {
    if (document.getElementById("ss-cfa-estilos")) return;
    var s = el("style", { id: "ss-cfa-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  /* ------------------------------------------------------------ menu lateral */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-cfa]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-cfa]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-cfa", href: ROTA, "data-esc-cfa": "1", title: "Materiais e POPs", "aria-label": "Materiais e POPs",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("doc", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Materiais e POPs";
    }
    /* antes do grupo "Administracao"; se nao houver, depois do ultimo item do menu */
    var seps = bar.querySelectorAll(".nav-sep");
    var adm = Array.prototype.find.call(seps, function (s) { return /Administra/i.test(s.textContent); });
    if (adm) { if (adm.previousElementSibling !== item) adm.parentNode.insertBefore(item, adm); }
    else {
      var itens = bar.querySelectorAll("a.nav-item");
      var ult = itens[itens.length - 1];
      if (ult && ult !== item && ult.nextElementSibling !== item) ult.insertAdjacentElement("afterend", item);
    }
    if (estado.aberta) item.classList.add("active");
  }

  /* o topo do bundle mostra o titulo da rota "/" ("Central"); enquanto a tela estiver aberta, mantem o nome do modulo */
  function tituloTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (!h1) return;
    var aplicar = function () { if (estado.aberta && h1.textContent !== "Central do escritório") h1.textContent = "Central do escritório"; };
    aplicar();
    if (estado.vigiaTitulo) estado.vigiaTitulo.disconnect();
    estado.vigiaTitulo = new MutationObserver(function () {
      if (!estado.aberta) { estado.vigiaTitulo.disconnect(); estado.vigiaTitulo = null; return; }
      aplicar();
    });
    estado.vigiaTitulo.observe(h1, { childList: true, characterData: true, subtree: true });
  }

  /* ------------------------------------------------------------ abrir / fechar */
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    estado.conteudo = conteudo;
    estado.displayAnterior = conteudo.style.display;
    conteudo.style.display = "none";
    estado.raiz = el("div", { class: "cfa-tela", "data-esc-cfa-tela": "1" });
    conteudo.parentNode.insertBefore(estado.raiz, conteudo);
    estado.aberta = true;
    estado.cartoes = lerCartoes();
    marcarMenu(true);
    tituloTopo();
    desenhar();
    return true;
  }
  function fecharTela() {
    if (estado.vigiaTitulo) { estado.vigiaTitulo.disconnect(); estado.vigiaTitulo = null; }
    if (estado.raiz) estado.raiz.remove();
    if (estado.conteudo) estado.conteudo.style.display = estado.displayAnterior;
    estado.raiz = null; estado.conteudo = null; estado.aberta = false; estado.lista = null; estado.aviso = null;
    marcarMenu(false);
  }
  /* roda a cada mudanca de tela (advp-base): abre, fecha ou mantem a tela de /central-faya */
  function sincronizar() {
    var p = location.pathname;
    if (p === ROTA) {
      if (!R.token()) { if (estado.aberta) fecharTela(); return; }
      if (estado.aberta && (!estado.raiz || !estado.raiz.isConnected || !estado.conteudo || !estado.conteudo.isConnected)) {
        estado.aberta = false;   /* o React trocou a area: monta de novo */
        estado.raiz = null; estado.conteudo = null;
      }
      if (!estado.aberta) abrirTela();
      else if (estado.conteudo.style.display !== "none") estado.conteudo.style.display = "none";
      marcarMenu(true);
      return;
    }
    /* recarga em /central-faya: o bundle manda para "/" (rota desconhecida); volta o endereco e mantem a tela */
    if (p === "/" && estado.pendenteReload) {
      estado.pendenteReload = false;
      history.replaceState(history.state, "", ROTA);
      return;
    }
    estado.pendenteReload = false;
    if (estado.aberta) fecharTela();
  }

  /* ------------------------------------------------------------ partida */
  injetarCss();
  R.vigiar(function () {
    try { montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[central-faya]", e); }
  });
  window.ESCCentralFaya = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
