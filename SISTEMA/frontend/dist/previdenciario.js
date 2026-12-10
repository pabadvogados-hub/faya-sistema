/* Modulo "Previdenciario" da Faya Barreiros (tela /previdenciario, 3 abas).
   1. Calculo EC 103: POST /api/previdenciario/calculo -> uma linha por regra (cumpre? data? coeficiente? RMI de referencia).
   2. Analise do caso: ficha, CNIS colado (POST /cnis/interpretar), checklist de documentos, salvar por cliente
      (prev_analises), resumo imprimivel (GET /analises/{id}/resumo).
   3. Beneficios: referencia rapida (GET /referencia).
   Item "Previdenciario" no menu lateral, logo depois de "Clientes e Processos" (mesmo molde do tributario.js).
   Depende de advp-base.js (window.ESCR). Nao mexe no bundle. Sem emoji. */
(function () {
  "use strict";
  if (window.__escPrevidenciario || !window.ESCR) return;
  window.__escPrevidenciario = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/previdenciario", ROTA = "/previdenciario";

  var CSS = ".prev-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}" +
    ".prev-cab h1{font-family:Newsreader,Spectral,Merriweather,Georgia,serif;font-size:24px;margin:0;color:var(--text)}" +
    ".prev-cab p{margin:6px 0 0;font-size:13.5px;color:var(--muted);max-width:72ch}" +
    ".prev-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start;margin-top:14px}" +
    ".prev-grid>.ry-card{margin:0;min-width:0}.prev-larg{grid-column:1/-1}" +
    ".prev-tab{width:100%;border-collapse:collapse;font-size:13px;margin-top:8px}" +
    ".prev-tab th,.prev-tab td{border-bottom:1px solid var(--border);padding:7px 8px;text-align:left;vertical-align:top}" +
    ".prev-tab th{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}" +
    ".prev-tab input,.prev-tab select{width:100%;min-width:0}" +
    ".prev-acoes{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;align-items:center}" +
    ".prev-erro{color:var(--esc-vermelho);font-size:13px;min-height:1em}" +
    ".prev-nota{font-size:12.5px;color:var(--muted);line-height:1.5;margin:6px 0 0}" +
    ".prev-ben h3{font-family:Newsreader,Spectral,Merriweather,Georgia,serif;font-size:16px;margin:0 0 4px}" +
    ".prev-ben ul{margin:4px 0 8px;padding-left:18px;font-size:13px;line-height:1.5}" +
    ".prev-chip{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 8px;border-radius:999px;background:var(--surface-2);color:var(--muted)}" +
    ".prev-tab-ativo{font-weight:700}" +
    "@media (max-width:760px){.prev-tela{padding:18px 14px 40px}.prev-grid{grid-template-columns:minmax(0,1fr)}.prev-tab{font-size:12.5px}}";

  function injetarCss() {
    if (document.getElementById("ss-prev-estilos")) return;
    var s = el("style", { id: "ss-prev-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  var ABAS = [["calculo", "Cálculo EC 103", "balanca"], ["analise", "Análise do caso", "pasta"], ["beneficios", "Benefícios", "doc"]];
  var TIPOS = [["comum", "Comum"], ["especial25", "Especial 25 anos"], ["especial20", "Especial 20 anos"], ["especial15", "Especial 15 anos"], ["professor", "Professor (magistério)"]];
  var ESTADOS = [["", "Não verificado"], ["ok", "OK"], ["pendente", "Pendente"], ["nao_se_aplica", "Não se aplica"]];
  var BENEFICIO_OPC = ["Aposentadoria por tempo/pontos", "Aposentadoria por idade", "Aposentadoria especial", "Aposentadoria PcD", "Aposentadoria por incapacidade permanente", "Auxílio por incapacidade temporária", "BPC/LOAS", "Pensão por morte", "Salário-maternidade", "Auxílio-acidente", "Revisão de benefício", "Outro"];

  var estado = { aberta: false, raiz: null, conteudo: null, displayAnterior: "", aba: "calculo",
    calc: { periodos: [{ inicio: "", fim: "", tipo: "comum", descricao: "" }] }, resultado: null,
    analise: null, docs: null, referencia: null, lista: [], erroCalc: "" };

  function erroTxt(e) { return (e && e.message) || "Erro inesperado"; }
  function pct(v) { return v == null ? "–" : String(v).replace(".", ",") + "%"; }
  function brl(v) { return v == null ? "–" : Number(v).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }); }
  function dataBr(s) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ""); return m ? m[3] + "/" + m[2] + "/" + m[1] : (s || "–"); }

  function cartao(titulo, icone, larg) {
    var c = el("section", { class: "ry-card" + (larg ? " prev-larg" : "") });
    var h = el("h3"); h.innerHTML = ico(icone, 16) + "<span></span>"; h.querySelector("span").textContent = titulo;
    c.appendChild(h);
    return c;
  }
  function campo(rot, controle) { return el("label", { class: "ry-campo" }, [el("span", { class: "ry-rot", text: rot }), controle]); }
  function inp(v, tipo) { var i = el("input", { class: "ry-inp", type: tipo || "text" }); i.value = v == null ? "" : v; return i; }
  function botao(t, icone, cls, fn) { return R.botao(t, icone, cls || "ry-peq", fn); }

  /* ---------------------------------------------------------- menu e tela */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-prev]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-prev]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-prev", href: ROTA, "data-esc-prev": "1", title: "Previdenciário", "aria-label": "Previdenciário",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("doc", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Previdenciário";
    }
    var casos = bar.querySelector('a.nav-item[href="/casos"]');
    if (casos) { if (casos.nextElementSibling !== item) casos.insertAdjacentElement("afterend", item); }
    else {
      var itens = bar.querySelectorAll("a.nav-item"), ult = itens[itens.length - 1];
      if (ult && ult.nextElementSibling !== item) ult.insertAdjacentElement("afterend", item);
    }
    if (estado.aberta) item.classList.add("active");
  }
  var vigiaTitulo = null;
  function tituloTopo() {
    var h1 = document.querySelector(".topbar h1");
    if (!h1) return;
    var aplicar = function () { if (estado.aberta && h1.textContent !== "Previdenciário") h1.textContent = "Previdenciário"; };
    aplicar();
    if (vigiaTitulo) vigiaTitulo.disconnect();
    vigiaTitulo = new MutationObserver(function () { if (!estado.aberta) { vigiaTitulo.disconnect(); vigiaTitulo = null; return; } aplicar(); });
    vigiaTitulo.observe(h1, { childList: true, characterData: true, subtree: true });
  }
  function abrirTela() {
    var main = document.querySelector(".main"), conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return false;
    estado.conteudo = conteudo; estado.displayAnterior = conteudo.style.display; conteudo.style.display = "none";
    estado.raiz = el("div", { class: "prev-tela", "data-esc-prev-tela": "1" });
    conteudo.parentNode.insertBefore(estado.raiz, conteudo);
    estado.aberta = true; marcarMenu(true); tituloTopo();
    carregarReferencia();
    desenhar();
    return true;
  }
  function fecharTela() {
    if (estado.raiz) estado.raiz.remove();
    if (estado.conteudo) estado.conteudo.style.display = estado.displayAnterior;
    estado.raiz = null; estado.conteudo = null; estado.aberta = false; marcarMenu(false);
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
    if (estado.aberta) fecharTela();
  }

  function carregarReferencia() {
    if (estado.referencia) return;
    R.api(API + "/referencia").then(function (j) { estado.referencia = j; if (estado.aberta) desenhar(); }).catch(function () {});
  }

  function desenhar() {
    var raiz = estado.raiz;
    if (!raiz) return;
    raiz.innerHTML = "";
    raiz.appendChild(el("header", { class: "prev-cab" }, [
      el("h1", { text: "Previdenciário" }),
      el("p", { text: "Cálculo de regras de aposentadoria da EC 103/2019, análise do caso com planejamento por cliente e referência de benefícios. Apoio de cálculo: o número oficial é o da advogada." })
    ]));
    var abas = el("div", { class: "ry-abas", role: "tablist", "aria-label": "Seções do Previdenciário", style: "margin:16px 0" });
    ABAS.forEach(function (a) {
      var sel = a[0] === estado.aba;
      var b = el("button", { type: "button", class: "ry-aba" + (sel ? " prev-tab-ativo" : ""), role: "tab", "aria-selected": String(sel),
        on: { click: function () { estado.aba = a[0]; desenhar(); } } });
      b.innerHTML = ico(a[2], 15) + "<span></span>"; b.querySelector("span").textContent = a[1];
      abas.appendChild(b);
    });
    raiz.appendChild(abas);
    var corpo = el("div", { role: "tabpanel" });
    raiz.appendChild(corpo);
    if (estado.aba === "calculo") abaCalculo(corpo);
    else if (estado.aba === "analise") abaAnalise(corpo);
    else abaBeneficios(corpo);
  }

  /* ---------------------------------------------------------- aba 1: calculo */
  function abaCalculo(c) {
    var f = estado.calc;
    var sexo = el("select", { class: "ry-inp" }, [el("option", { value: "F", text: "Feminino" }), el("option", { value: "M", text: "Masculino" })]);
    sexo.value = f.sexo || "F";
    sexo.addEventListener("change", function () { f.sexo = sexo.value; });
    var nasc = inp(f.nascimento, "date"), base = inp(f.data_base || "", "date"), media = inp(f.media || "", "number");
    media.step = "0.01";
    var proj = el("input", { type: "checkbox" }); proj.checked = !!f.projetar;
    var metodo = el("select", { class: "ry-inp" }, [el("option", { value: "amd", text: "Anos/meses/dias (base 30/360)" }), el("option", { value: "decimal", text: "Decimal (dias/365,25)" })]);
    metodo.value = f.metodo || "amd";
    nasc.addEventListener("input", function () { f.nascimento = nasc.value; });
    base.addEventListener("input", function () { f.data_base = base.value; });
    media.addEventListener("input", function () { f.media = media.value; });
    proj.addEventListener("change", function () { f.projetar = proj.checked; });
    metodo.addEventListener("change", function () { f.metodo = metodo.value; });

    var dados = cartao("Segurado", "pasta");
    dados.appendChild(el("div", { class: "prev-grid", style: "margin-top:8px" }, [
      campo("Sexo", sexo), campo("Nascimento", nasc), campo("Data-base (vazio = hoje)", base), campo("Média dos salários de contribuição (R$)", media)
    ]));
    dados.appendChild(el("label", { class: "prev-nota", style: "display:flex;gap:8px;align-items:center;margin-top:8px" }, [proj, "Projetar contribuição contínua após a data-base (datas futuras)"]));
    dados.appendChild(el("label", { style: "display:block;margin-top:8px" }, [el("span", { class: "ry-rot", text: "Método de contagem dos pontos [CONFERIR]" }), metodo]));

    var linhas = f.periodos.map(function (p, i) { return linhaPeriodo(p, i); });
    var tbody = el("tbody", {}, linhas);
    var periodos = cartao("Períodos de contribuição", "lista", true);
    periodos.appendChild(el("table", { class: "prev-tab" }, [
      el("thead", {}, [el("tr", {}, ["Início", "Fim (vazio = em aberto)", "Tipo", "Descrição", ""].map(function (t) { return el("th", { text: t }); }))]),
      tbody
    ]));
    periodos.appendChild(el("div", { class: "prev-acoes" }, [
      botao("Adicionar período", "mais", "ry-peq", function () { f.periodos.push({ inicio: "", fim: "", tipo: "comum", descricao: "" }); desenhar(); })
    ]));

    var erro = el("div", { class: "prev-erro", role: "alert", text: estado.erroCalc });
    var acoes = el("div", { class: "prev-acoes" }, [
      botao("Calcular regras", "raio", "ry-pri", function () { calcular(); })
    ]);
    c.appendChild(el("div", { class: "prev-grid" }, [dados, periodos, el("section", { class: "ry-card prev-larg" }, [erro, acoes])]));
    if (estado.resultado) c.appendChild(resultadoEl(estado.resultado));
  }

  function linhaPeriodo(p, i) {
    var a = inp(p.inicio, "date"), b = inp(p.fim, "date"), d = inp(p.descricao);
    var t = el("select", { class: "ry-inp" }, TIPOS.map(function (x) { return el("option", { value: x[0], text: x[1] }); }));
    t.value = p.tipo || "comum";
    a.addEventListener("input", function () { p.inicio = a.value; });
    b.addEventListener("input", function () { p.fim = b.value; });
    d.addEventListener("input", function () { p.descricao = d.value; });
    t.addEventListener("change", function () { p.tipo = t.value; });
    var rm = el("button", { type: "button", class: "ry-icobtn", title: "Remover período", "aria-label": "Remover período", html: ico("x", 14),
      on: { click: function () { estado.calc.periodos.splice(i, 1); if (!estado.calc.periodos.length) estado.calc.periodos.push({ inicio: "", fim: "", tipo: "comum", descricao: "" }); desenhar(); } } });
    return el("tr", {}, [el("td", {}, [a]), el("td", {}, [b]), el("td", {}, [t]), el("td", {}, [d]), el("td", {}, [rm])]);
  }

  function calcular() {
    var f = estado.calc;
    estado.erroCalc = "";
    var corpo = {
      sexo: f.sexo || "F", nascimento: f.nascimento, data_base: f.data_base || null,
      media_salarial: f.media ? Number(f.media) : null, projetar_contribuicao: !!f.projetar, metodo_pontos: f.metodo || "amd",
      periodos: f.periodos.filter(function (p) { return p.inicio; }).map(function (p) {
        return { inicio: p.inicio, fim: p.fim || null, tipo: p.tipo || "comum", descricao: p.descricao || "" };
      })
    };
    if (!corpo.nascimento) { estado.erroCalc = "Informe a data de nascimento."; desenhar(); return; }
    R.api(API + "/calculo", { method: "POST", body: corpo }).then(function (j) {
      estado.resultado = j; desenhar();
      R.aviso("Cálculo atualizado.", "ok");
    }).catch(function (e) { estado.erroCalc = erroTxt(e); desenhar(); });
  }

  function resultadoEl(r) {
    var box = el("div", { class: "prev-grid", style: "margin-top:14px" });
    var resumo = cartao("Situação", "check");
    resumo.appendChild(el("p", { class: "prev-nota", text: "Idade na data-base: " + r.segurado.idade_na_data_base + ". Data-base: " + dataBr(r.data_base) + "." }));
    if (r.tempo) {
      resumo.appendChild(el("p", { class: "prev-nota", text: "Tempo de contribuição: " + r.tempo.tempo_contribuicao + " · carência: " + r.tempo.carencia_meses + " contribuições · magistério: " + (r.tempo.tempo_magisterio || "–") }));
    }
    if (r.qualidade) resumo.appendChild(el("p", { class: "prev-nota", text: "Qualidade de segurado: " + r.qualidade.situacao + (r.qualidade.perde_em ? " (perde em " + dataBr(r.qualidade.perde_em) + ")" : "") }));
    if (r.aviso_sem_periodos) resumo.appendChild(el("p", { class: "prev-nota", text: r.aviso_sem_periodos }));
    box.appendChild(resumo);

    var melhor = cartao("Melhor cenário", "raio");
    var nomes = {}; (r.regras || []).forEach(function (x) { nomes[x.codigo] = x; });
    var ul = el("ul", { style: "margin:4px 0 0;padding-left:18px;font-size:13.5px;line-height:1.55" });
    if (r.melhores.por_data) { var a = nomes[r.melhores.por_data]; ul.appendChild(el("li", { text: "Pela data mais próxima: " + a.nome + ", em " + dataBr(a.data_cumprimento) + " (coeficiente " + pct(a.coeficiente_pct) + (a.com_fator ? " x FP" : "") + ")." })); }
    if (r.melhores.por_coeficiente) { var b = nomes[r.melhores.por_coeficiente]; ul.appendChild(el("li", { text: "Maior coeficiente sem fator: " + b.nome + ", " + pct(b.coeficiente_pct) + " em " + dataBr(b.data_cumprimento) + "." })); }
    if (!ul.childNodes.length) ul.appendChild(el("li", { text: "Nenhuma regra cumprida dentro do horizonte simulado." }));
    melhor.appendChild(ul);
    melhor.appendChild(el("p", { class: "prev-nota", text: "O coeficiente não é o valor do benefício. Regras com fator previdenciário dependem do FP, que não é calculado aqui." }));
    box.appendChild(melhor);

    var tab = el("table", { class: "prev-tab" });
    tab.appendChild(el("thead", {}, [el("tr", {}, ["Regra", "Cumpre na data-base", "Data em que cumpre", "Coeficiente", "RMI de referência"].map(function (t) { return el("th", { text: t }); }))]));
    var tb = el("tbody");
    (r.regras || []).forEach(function (x) {
      if (!x.aplicavel) {
        tb.appendChild(el("tr", {}, [el("td", { text: x.nome }), el("td", { colspan: "4", text: "Não se aplica: " + x.motivo_inaplicavel })]));
        return;
      }
      var rmi = x.rmi_estimada != null ? brl(x.rmi_estimada) : x.rmi_antes_do_fator != null ? brl(x.rmi_antes_do_fator) + " antes do FP" : "–";
      var td = el("td", { text: x.nome });
      td.appendChild(el("small", { style: "display:block;color:var(--muted)", text: x.fundamento }));
      if (x.faltantes && x.faltantes.length && !x.cumpre_na_data_base) {
        var fl = el("ul", { style: "margin:4px 0 0;padding-left:16px;color:var(--muted);font-size:12px" });
        x.faltantes.forEach(function (t) { fl.appendChild(el("li", { text: t })); });
        td.appendChild(fl);
      }
      tb.appendChild(el("tr", {}, [td, el("td", { text: x.cumpre_na_data_base ? "Sim" : "Não" }), el("td", { text: dataBr(x.data_cumprimento) }),
        el("td", { text: pct(x.coeficiente_pct) + (x.com_fator ? " x FP" : "") }), el("td", { text: rmi })]));
    });
    tab.appendChild(tb);
    var regras = cartao("Regras da EC 103/2019", "balanca", true);
    regras.appendChild(tab);
    regras.appendChild(el("p", { class: "prev-nota", text: r.aviso }));
    box.appendChild(regras);
    return box;
  }

  /* ---------------------------------------------------------- aba 2: analise */
  function abaAnalise(c) {
    if (!estado.analise) novaAnalise();
    var a = estado.analise;
    var cliente = inp(a.cliente), cpf = inp(a.cpf), ben = el("select", { class: "ry-inp" }, BENEFICIO_OPC.map(function (x) { return el("option", { value: x, text: x }); }));
    ben.value = a.beneficio || BENEFICIO_OPC[0];
    cliente.addEventListener("input", function () { a.cliente = cliente.value; });
    cpf.addEventListener("input", function () { a.cpf = cpf.value; });
    ben.addEventListener("change", function () { a.beneficio = ben.value; });
    var ficha = cartao("Ficha do caso", "doc");
    ficha.appendChild(el("div", { class: "prev-grid", style: "margin-top:8px" }, [campo("Cliente", cliente), campo("CPF (XXX.XXX.XXX-XX, opcional)", cpf), campo("Benefício pretendido", ben)]));
    var obs = inp(a.ficha_obs || ""); obs.addEventListener("input", function () { a.ficha_obs = obs.value; });
    ficha.appendChild(campo("Observações do caso", obs));
    ficha.appendChild(el("div", { class: "prev-acoes" }, [
      botao("Salvar análise", "check", "ry-pri", salvarAnalise),
      botao("Imprimir / PDF", "baixar", "ry-peq", imprimirAnalise),
      botao("Nova análise", "mais", "ry-peq", function () { novaAnalise(); desenhar(); })
    ]));
    ficha.appendChild(el("div", { class: "prev-erro", role: "alert", text: a.erro || "" }));

    var cnis = cartao("CNIS colado (opcional)", "anexo");
    var txt = el("textarea", { class: "ry-inp", rows: "5", placeholder: "Uma linha por vínculo: Empresa 01/03/2000 a 30/06/2005" });
    txt.value = a.cnis_texto || "";
    txt.addEventListener("input", function () { a.cnis_texto = txt.value; });
    cnis.appendChild(txt);
    cnis.appendChild(el("div", { class: "prev-acoes" }, [botao("Interpretar e preencher períodos", "lupa", "ry-peq", interpretarCnis)]));
    cnis.appendChild(el("p", { class: "prev-nota", text: "Texto colado é interpretado linha a linha. Conferir cada período com o CNIS antes de calcular." }));
    var pend = el("ul", { style: "margin:6px 0 0;padding-left:18px;font-size:13px" });
    (a.pendencias || []).forEach(function (p) { pend.appendChild(el("li", { text: p })); });
    cnis.appendChild(el("div", { class: "ry-rot", style: "margin-top:8px", text: "Pendências do CNIS" }));
    cnis.appendChild(pend.childNodes.length ? pend : el("p", { class: "prev-nota", text: "Nenhuma pendência automática." }));

    var checklist = cartao("Documentos para análise", "lista", true);
    var docs = (estado.referencia && estado.referencia.documentos) || [];
    var tb = el("tbody");
    docs.forEach(function (d) {
      var sel = el("select", { class: "ry-inp" }, ESTADOS.map(function (x) { return el("option", { value: x[0], text: x[1] }); }));
      sel.value = a.documentos[d.id] || "";
      sel.addEventListener("change", function () { a.documentos[d.id] = sel.value; });
      tb.appendChild(el("tr", {}, [el("td", { text: d.titulo }), el("td", { text: d.para }), el("td", { text: d.onde }), el("td", {}, [sel])]));
    });
    checklist.appendChild(el("table", { class: "prev-tab" }, [
      el("thead", {}, [el("tr", {}, ["Documento", "Para qual caso", "Onde pegar", "Situação"].map(function (t) { return el("th", { text: t }); }))]), tb]));

    var periodos = cartao("Períodos do CNIS (usados no cálculo)", "lista", true);
    periodos.appendChild(el("p", { class: "prev-nota", text: a.periodos.length ? a.periodos.length + " período(s). Edite os períodos na aba Cálculo EC 103 e salve a análise para guardar o cálculo." : "Nenhum período. Cole o CNIS acima ou preencha na aba Cálculo EC 103." }));
    var salvos = cartao("Análises salvas", "pasta", true);
    var lista = el("ul", { style: "margin:6px 0 0;padding-left:18px;font-size:13.5px;line-height:1.6" });
    estado.lista.forEach(function (it) {
      lista.appendChild(el("li", {}, [
        el("button", { type: "button", class: "ry-peq", on: { click: function () { abrirAnalise(it.id); } }, text: it.cliente + " · " + (it.beneficio || "sem benefício") + " · " + dataBr((it.atualizado_em || "").slice(0, 10)) }),
        " ", el("button", { type: "button", class: "ry-peq", on: { click: function () { apagarAnalise(it.id); } }, text: "Excluir" })
      ]));
    });
    salvos.appendChild(lista.childNodes.length ? lista : el("p", { class: "prev-nota", text: "Nenhuma análise salva." }));
    c.appendChild(el("div", { class: "prev-grid" }, [ficha, cnis, checklist, periodos, salvos]));
    if (!estado.listaCarregada) carregarLista();
  }

  function novaAnalise() {
    estado.analise = { id: null, cliente: "", cpf: "", beneficio: BENEFICIO_OPC[0], ficha_obs: "", cnis_texto: "", pendencias: [], documentos: {}, periodos: [], calculo: null, erro: "" };
  }
  function carregarLista() {
    estado.listaCarregada = true;
    R.api(API + "/analises?limite=50").then(function (j) { estado.lista = j.itens || []; if (estado.aberta && estado.aba === "analise") desenhar(); }).catch(function () {});
  }
  function abrirAnalise(id) {
    R.api(API + "/analises/" + id).then(function (j) {
      estado.analise = { id: j.id, cliente: j.cliente, cpf: j.cpf || "", beneficio: j.beneficio, ficha_obs: (j.ficha || {}).obs || "",
        cnis_texto: "", pendencias: j.pendencias_cnis || [], documentos: j.documentos || {}, periodos: j.periodos || [], calculo: j.calculo, erro: "" };
      if (j.periodos && j.periodos.length) estado.calc.periodos = j.periodos.map(function (p) { return Object.assign({}, p); });
      if (j.calculo) estado.resultado = j.calculo;
      desenhar();
    }).catch(function (e) { R.aviso(erroTxt(e), "erro"); });
  }
  function apagarAnalise(id) {
    if (!window.confirm("Excluir esta análise salva?")) return;
    R.api(API + "/analises/" + id, { method: "DELETE" }).then(function () { if (estado.analise && estado.analise.id === id) novaAnalise(); carregarLista(); })
      .catch(function (e) { R.aviso(erroTxt(e), "erro"); });
  }
  function interpretarCnis() {
    var a = estado.analise;
    R.api(API + "/cnis/interpretar", { method: "POST", body: { texto: a.cnis_texto || "" } }).then(function (j) {
      a.periodos = j.periodos; a.pendencias = j.pendencias;
      estado.calc.periodos = j.periodos.length ? j.periodos.map(function (p) { return Object.assign({}, p); }) : estado.calc.periodos;
      R.aviso(j.periodos.length + " período(s) lido(s). Conferir antes de calcular.", "ok");
      desenhar();
    }).catch(function (e) { a.erro = erroTxt(e); desenhar(); });
  }
  function salvarAnalise() {
    var a = estado.analise;
    a.erro = "";
    if (!a.cliente || a.cliente.trim().length < 2) { a.erro = "Informe o nome do cliente."; desenhar(); return; }
    var corpo = {
      id: a.id, cliente: a.cliente, cpf: a.cpf || "", beneficio: a.beneficio || "", ficha: { obs: a.ficha_obs || "" },
      periodos: (estado.calc.periodos || []).filter(function (p) { return p.inicio; }),
      pendencias_cnis: a.pendencias || [], documentos: a.documentos || {}, calculo: estado.resultado || null
    };
    R.api(API + "/analises", { method: "POST", body: corpo }).then(function (j) {
      a.id = j.id; a.periodos = j.periodos; a.pendencias = j.pendencias_cnis;
      R.aviso("Análise salva.", "ok"); carregarLista(); desenhar();
    }).catch(function (e) { a.erro = erroTxt(e); desenhar(); });
  }
  function imprimirAnalise() {
    var a = estado.analise;
    if (!a.id) { a.erro = "Salve a análise antes de imprimir."; desenhar(); return; }
    R.fetch(API + "/analises/" + a.id + "/resumo", { headers: { Authorization: "Bearer " + R.token() } }).then(function (r) {
      if (!r.ok) throw new Error("Erro " + r.status);
      return r.text();
    }).then(function (t) {
      var url = URL.createObjectURL(new Blob([t], { type: "text/html;charset=utf-8" }));
      window.open(url, "_blank", "noopener");
      setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
    }).catch(function (e) { a.erro = erroTxt(e); desenhar(); });
  }

  /* ---------------------------------------------------------- aba 3: beneficios */
  function abaBeneficios(c) {
    var ben = (estado.referencia && estado.referencia.beneficios) || [];
    if (!ben.length) { c.appendChild(el("p", { class: "prev-nota", text: "Carregando referência..." })); return; }
    var grid = el("div", { class: "prev-grid" });
    ben.forEach(function (b) {
      var card = el("section", { class: "ry-card prev-ben" });
      card.appendChild(el("span", { class: "prev-chip", text: b.grupo }));
      card.appendChild(el("h3", { text: b.nome, style: "margin-top:6px" }));
      card.appendChild(el("p", { class: "prev-nota", text: "Base: " + b.base }));
      card.appendChild(el("strong", { style: "font-size:13px", text: "Requisitos" }));
      var u1 = el("ul"); b.requisitos.forEach(function (t) { u1.appendChild(el("li", { text: t })); }); card.appendChild(u1);
      card.appendChild(el("strong", { style: "font-size:13px", text: "Documentos" }));
      var u2 = el("ul"); b.documentos.forEach(function (t) { u2.appendChild(el("li", { text: t })); }); card.appendChild(u2);
      grid.appendChild(card);
    });
    c.appendChild(grid);
    c.appendChild(el("p", { class: "prev-nota", style: "margin-top:12px", text: "Referência de apoio. Conferir a redação vigente da norma no banco de leis do pacote antes de citar em peça. Não prometer resultado ao cliente." }));
  }

  /* Carga direta da URL: o roteador do bundle manda qualquer rota desconhecida (*) para "/".
     Se a pessoa abriu ROTA direto, devolvemos a URL logo depois do redirecionamento (uma vez, por ate 4 s). */
  var rotaInicialPendente = location.pathname === ROTA;
  if (rotaInicialPendente) setTimeout(function () { rotaInicialPendente = false; }, 8000);
  function devolverRotaInicial() {
    if (!rotaInicialPendente) return;
    if (location.pathname === "/") { rotaInicialPendente = false; history.pushState({}, "", ROTA); }
  }

  injetarCss();
  R.vigiar(function () {
    try { devolverRotaInicial(); montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[previdenciario]", e); }
  });
  window.ESCPrevidenciario = { abrir: function () { if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } };
})();
