/* Modulo "Modelos e leis" da Faya Barreiros (tela /modelos-prev, 3 abas).
   1. Biblioteca: modelos de pecas por grupo, busca, preview do texto e avisos [CONFERIR].
   2. Gerar peca: escolhe o modelo, preenche os {{CAMPOS}} e baixa o DOCX no timbrado (trava se faltar campo).
   3. Leis: busca por norma e palavra, e texto de um artigo (banco de leis previdenciario).
   Item "Modelos e leis" no menu lateral. Tela montada sobre a area de conteudo.
   Depende de advp-base.js (window.ESCR). Nao mexe no bundle. Sem emoji. */
(function () {
  "use strict";
  if (window.__escModelosPrev || !window.ESCR) return;
  window.__escModelosPrev = true;
  var R = window.ESCR, el = R.el, ico = R.ico;
  var API = "/api/modelos_prev", ROTA = "/modelos-prev";
  var ABAS = [["biblioteca", "Biblioteca", "doc"], ["gerar", "Gerar peça", "caneta"], ["leis", "Leis", "lupa"]];
  var estado = { aberta: false, raiz: null, conteudo: null, displayAnterior: "", aba: "biblioteca",
    modelos: [], grupos: {}, nomesGrupos: {}, sel: null, normas: null, corpo: null };

  var CSS = ".mprev-tela{flex:1 1 auto;min-height:0;overflow:auto;box-sizing:border-box;width:100%;max-width:1180px;padding:26px 30px 48px;color:var(--text)}" +
    ".mprev-tela h1{font-family:Merriweather,Georgia,serif;font-size:24px;margin:0;color:var(--text)}" +
    ".mprev-tela .mprev-sub{margin:6px 0 0;font-size:13.5px;color:var(--muted)}" +
    ".mprev-cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:14px;align-items:start;margin-top:16px}" +
    ".mprev-lista{display:grid;gap:4px;max-height:70vh;overflow:auto}" +
    ".mprev-item{text-align:left;border:1px solid transparent;background:transparent;color:var(--text);padding:9px 10px;border-radius:10px;font:inherit;font-size:13.5px;cursor:pointer}" +
    ".mprev-item:hover,.mprev-item[aria-pressed=true]{border-color:var(--gold);background:color-mix(in srgb,var(--gold) 9%,transparent)}" +
    ".mprev-item small{display:block;color:var(--muted);font-size:12px;margin-top:2px}" +
    ".mprev-grupo{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin:14px 0 4px}" +
    ".mprev-texto{white-space:pre-wrap;font-family:Georgia,serif;font-size:13px;line-height:1.55;max-height:60vh;overflow:auto;padding:12px;border:1px solid var(--border);border-radius:10px;background:var(--surface-solid,var(--surface))}" +
    ".mprev-aviso{font-size:12.5px;color:var(--esc-ambar,#A67C1E);margin:8px 0}" +
    ".mprev-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}" +
    ".mprev-falta{outline:2px solid var(--esc-vermelho,#b00020);border-radius:8px}" +
    ".mprev-erro{color:var(--esc-vermelho,#b00020);font-size:13px}" +
    ".mprev-trecho mark{background:color-mix(in srgb,var(--gold) 35%,transparent);color:inherit}" +
    "@media (max-width:900px){.mprev-cols,.mprev-grid{grid-template-columns:minmax(0,1fr)}.mprev-tela{padding:18px 16px 40px}}";

  function injetarCss() {
    if (document.getElementById("ss-mprev-estilos")) return;
    var s = el("style", { id: "ss-mprev-estilos" });
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }
  function msg(e) {
    var m = e && e.message ? e.message : String(e || "");
    return m || "Algo não deu certo. Tente de novo.";
  }
  function aviso(txt, erro) {
    return el("div", { class: erro ? "mprev-erro" : "mprev-aviso", role: erro ? "alert" : "status", text: txt });
  }
  function rotulo(campo) {
    return campo.replace(/_/g, " ").toLowerCase().replace(/^./, function (c) { return c.toUpperCase(); });
  }

  /* ------------------------------------------------------------ menu e tela */
  function marcarMenu(ativo) {
    var item = document.querySelector("[data-esc-modprev]");
    if (!item) return;
    if (ativo) {
      document.querySelectorAll(".sidebar a.nav-item.active").forEach(function (a) { if (a !== item) a.classList.remove("active"); });
      item.classList.add("active");
    } else item.classList.remove("active");
  }
  function montarMenu() {
    var bar = document.querySelector(".sidebar");
    if (!bar || !R.token()) return;
    var item = bar.querySelector("[data-esc-modprev]");
    if (!item) {
      item = el("a", { class: "nav-item ry-nav-modprev", href: ROTA, "data-esc-modprev": "1", title: "Modelos e leis", "aria-label": "Modelos e leis",
        on: { click: function (ev) { ev.preventDefault(); if (location.pathname !== ROTA) history.pushState({}, "", ROTA); } } });
      item.innerHTML = '<span class="ico">' + ico("doc", 18) + '</span><span class="ry-nav-txt"></span>';
      item.querySelector(".ry-nav-txt").textContent = "Modelos e leis";
    }
    var adm = Array.prototype.find.call(bar.querySelectorAll(".nav-sep"), function (s) { return /Administra/i.test(s.textContent); });
    if (adm) { if (adm.previousElementSibling !== item) adm.parentNode.insertBefore(item, adm); }
    else if (!item.isConnected) bar.appendChild(item);
    if (estado.aberta) item.classList.add("active");
  }
  function abrirTela() {
    var main = document.querySelector(".main");
    var conteudo = main && main.querySelector(".content");
    if (!conteudo || !R.token()) return;
    estado.conteudo = conteudo;
    estado.displayAnterior = conteudo.style.display;
    conteudo.style.display = "none";
    estado.raiz = el("div", { class: "mprev-tela", "data-esc-modprev-tela": "1" });
    conteudo.parentNode.insertBefore(estado.raiz, conteudo);
    estado.aberta = true;
    marcarMenu(true);
    var h1 = document.querySelector(".topbar h1");
    if (h1) h1.textContent = "Modelos e leis";
    carregarModelos();
    desenhar();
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
    if (estado.aberta) fecharTela();
  }

  /* ------------------------------------------------------------ dados */
  function carregarModelos() {
    return R.api(API + "/modelos").then(function (j) {
      estado.modelos = j.itens || []; estado.grupos = j.grupos || {}; estado.nomesGrupos = j.nomes_grupos || {};
      if (estado.aba === "biblioteca" || estado.aba === "gerar") desenharAba();
    }).catch(function (e) { mostrarErro(e); });
  }
  function mostrarErro(e) {
    if (!estado.corpo) return;
    estado.corpo.appendChild(aviso(msg(e), true));
  }

  function desenhar() {
    var raiz = estado.raiz;
    if (!raiz) return;
    raiz.innerHTML = "";
    raiz.appendChild(el("header", {}, [el("h1", { text: "Modelos e leis" }),
      el("p", { class: "mprev-sub", text: "Biblioteca de peças previdenciárias, geração no timbrado e busca na base de leis." })]));
    var abas = el("div", { class: "ry-abas", role: "tablist", "aria-label": "Seções" });
    ABAS.forEach(function (a) {
      var sel = a[0] === estado.aba;
      var b = el("button", { type: "button", class: "ry-aba", role: "tab", "aria-selected": String(sel),
        on: { click: function () { estado.aba = a[0]; desenhar(); } } });
      b.innerHTML = ico(a[2], 15) + "<span></span>";
      b.querySelector("span").textContent = a[1];
      abas.appendChild(b);
    });
    raiz.appendChild(el("div", { style: "margin:16px 0" }, [abas]));
    estado.corpo = el("div", { role: "tabpanel" });
    raiz.appendChild(estado.corpo);
    desenharAba();
  }
  function desenharAba() {
    if (!estado.corpo) return;
    estado.corpo.innerHTML = "";
    if (estado.aba === "biblioteca") abaBiblioteca();
    else if (estado.aba === "gerar") abaGerar();
    else abaLeis();
  }

  /* ------------------------------------------------------------ biblioteca */
  function abaBiblioteca() {
    var inp = el("input", { type: "search", class: "ry-inp", placeholder: "Buscar por benefício, tipo ou juízo", "aria-label": "Buscar modelo" });
    var lista = el("div", { class: "mprev-lista" });
    var prev = el("div", {});
    function desenharLista() {
      lista.innerHTML = "";
      var atual = "";
      estado.modelos.forEach(function (m) {
        if (m.grupo !== atual) { atual = m.grupo; lista.appendChild(el("div", { class: "mprev-grupo", text: m.grupo_nome })); }
        var b = el("button", { type: "button", class: "mprev-item", "aria-pressed": String(estado.sel === m.tipo),
          on: { click: function () { abrirModelo(m.tipo, prev); desenharLista(); } } });
        b.textContent = m.titulo;
        b.appendChild(el("small", { text: (m.campos_n ? m.campos_n + " campos" : "sem campos") + (m.pendencias_n ? " · " + m.pendencias_n + " marcas [CONFERIR]" : "") }));
        lista.appendChild(b);
      });
      if (!estado.modelos.length) lista.appendChild(aviso("Nenhum modelo encontrado.", false));
    }
    var t = null;
    inp.addEventListener("input", function () {
      clearTimeout(t);
      t = setTimeout(function () {
        R.api(API + "/modelos?q=" + encodeURIComponent(inp.value)).then(function (j) { estado.modelos = j.itens || []; desenharLista(); }).catch(mostrarErro);
      }, 250);
    });
    estado.corpo.appendChild(el("div", { class: "mprev-cols" }, [
      el("section", { class: "ry-card" }, [inp, lista]),
      el("section", { class: "ry-card" }, [prev])
    ]));
    desenharLista();
    if (estado.sel) abrirModelo(estado.sel, prev);
    else prev.appendChild(aviso("Escolha um modelo à esquerda para ver o texto.", false));
  }
  function abrirModelo(tipo, alvo) {
    estado.sel = tipo;
    alvo.innerHTML = "";
    alvo.appendChild(aviso("Carregando…", false));
    R.api(API + "/modelos/" + encodeURIComponent(tipo)).then(function (d) {
      alvo.innerHTML = "";
      alvo.appendChild(el("h3", { text: d.titulo }));
      alvo.appendChild(el("p", { class: "mprev-sub", text: (d.juizo ? "Juízo: " + d.juizo : "") }));
      if (d.pendencias.length) {
        alvo.appendChild(aviso("Marcas [CONFERIR] e pendências neste modelo (" + d.pendencias.length + "). A peça gerada sai como minuta até resolver.", false));
        alvo.appendChild(el("ul", { class: "mprev-sub" }, d.pendencias.slice(0, 12).map(function (p) { return el("li", { text: p }); })));
      }
      alvo.appendChild(el("div", { class: "mprev-texto", text: d.texto }));
      var bt = el("button", { type: "button", class: "ry-btn ry-pri", on: { click: function () { estado.aba = "gerar"; estado.sel = tipo; desenhar(); } } });
      bt.textContent = "Gerar peça com este modelo";
      alvo.appendChild(el("div", { style: "margin-top:12px" }, [bt]));
    }).catch(function (e) { alvo.innerHTML = ""; alvo.appendChild(aviso(msg(e), true)); });
  }

  /* ------------------------------------------------------------ gerar peca */
  function abaGerar() {
    var sel = el("select", { class: "ry-inp", "aria-label": "Modelo" });
    estado.modelos.forEach(function (m) { sel.appendChild(el("option", { value: m.tipo, text: m.titulo })); });
    if (estado.sel) sel.value = estado.sel;
    var form = el("div", { style: "margin-top:12px" });
    var status = el("div", {});
    function carregarCampos() {
      estado.sel = sel.value;
      form.innerHTML = "";
      if (!sel.value) return;
      R.api(API + "/modelos/" + encodeURIComponent(sel.value)).then(function (d) {
        form.innerHTML = "";
        form.appendChild(el("p", { class: "mprev-sub", text: d.campos.length + " campos. Preencha todos; sem eles o DOCX não é gerado." }));
        var grid = el("div", { class: "mprev-grid" });
        var inputs = {};
        d.campos.forEach(function (c) {
          var i = el("input", { class: "ry-inp", type: "text", "data-campo": c, "aria-label": rotulo(c), maxlength: "4000" });
          inputs[c] = i;
          grid.appendChild(el("label", { class: "ry-campo" }, [el("span", { class: "ry-rot", text: rotulo(c) }), i]));
        });
        var bt = el("button", { type: "button", class: "ry-btn ry-pri", style: "margin-top:14px" });
        bt.textContent = "Gerar DOCX no timbrado";
        bt.addEventListener("click", function () {
          status.innerHTML = "";
          var dados = {};
          Object.keys(inputs).forEach(function (k) { dados[k] = inputs[k].value; inputs[k].classList.remove("mprev-falta"); });
          var vazios = Object.keys(inputs).filter(function (k) { return !dados[k].trim(); });
          if (vazios.length) {
            vazios.forEach(function (k) { inputs[k].classList.add("mprev-falta"); });
            status.appendChild(aviso("Faltam " + vazios.length + " campo(s): " + vazios.map(rotulo).join(", ") + ".", true));
            return;
          }
          bt.disabled = true;
          baixarDocx(sel.value, dados).then(function (nome) {
            status.appendChild(aviso("Documento gerado: " + nome + ". Revise antes de protocolar.", false));
          }).catch(function (e) {
            if (e && e.faltando) {
              e.faltando.forEach(function (k) { if (inputs[k]) inputs[k].classList.add("mprev-falta"); });
              status.appendChild(aviso("Faltam campos: " + e.faltando.map(rotulo).join(", ") + ".", true));
            } else status.appendChild(aviso(msg(e), true));
          }).then(function () { bt.disabled = false; });
        });
        form.appendChild(grid);
        form.appendChild(bt);
      }).catch(function (e) { form.appendChild(aviso(msg(e), true)); });
    }
    sel.addEventListener("change", carregarCampos);
    estado.corpo.appendChild(el("section", { class: "ry-card" }, [sel, form, status]));
    carregarCampos();
  }
  function baixarDocx(tipo, dados) {
    return R.fetch(API + "/modelos/" + encodeURIComponent(tipo) + "/docx", {
      method: "POST",
      headers: { Authorization: "Bearer " + R.token(), "Content-Type": "application/json" },
      body: JSON.stringify({ dados: dados })
    }).then(function (r) {
      if (r.ok) return r.blob().then(function (b) {
        var cd = r.headers.get("content-disposition") || "";
        var m = /filename\*=UTF-8''([^;]+)/i.exec(cd);
        var nome = m ? decodeURIComponent(m[1]) : tipo + ".docx";
        var url = URL.createObjectURL(b), a = document.createElement("a");
        a.href = url; a.download = nome; document.body.appendChild(a); a.click();
        setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
        return nome;
      });
      return r.json().catch(function () { return {}; }).then(function (j) {
        var d = j && j.detail;
        if (d && typeof d === "object" && d.faltando) { var e = new Error(d.mensagem); e.faltando = d.faltando; throw e; }
        throw new Error(String((d && d.mensagem) || d || ("Erro " + r.status)));
      });
    });
  }

  /* ------------------------------------------------------------ leis */
  function trechoEl(txt) {
    var box = el("div", { class: "mprev-trecho" });
    String(txt || "").split(/(\[[^\[\]]*\])/).forEach(function (p) {
      if (/^\[[^\[\]]*\]$/.test(p)) box.appendChild(el("mark", { text: p.slice(1, -1) }));
      else if (p) box.appendChild(document.createTextNode(p));
    });
    return box;
  }
  function abaLeis() {
    var selNorma = el("select", { class: "ry-inp", "aria-label": "Norma" });
    selNorma.appendChild(el("option", { value: "", text: "Todas as normas" }));
    var inpQ = el("input", { class: "ry-inp", type: "search", placeholder: "Palavra ou expressão (ex.: qualidade de segurado)", "aria-label": "Termo da busca" });
    var inpArt = el("input", { class: "ry-inp", type: "text", placeholder: "Artigo (ex.: 15 ou 29-C)", "aria-label": "Artigo" });
    var res = el("div", { style: "margin-top:12px" });
    R.api(API + "/leis/normas").then(function (j) {
      (j.itens || []).forEach(function (n) { selNorma.appendChild(el("option", { value: n.sigla, text: n.sigla + " - " + n.nome })); });
    }).catch(function (e) { res.appendChild(aviso(msg(e), true)); });
    function buscar() {
      res.innerHTML = "";
      var q = "/leis/busca?q=" + encodeURIComponent(inpQ.value) + (selNorma.value ? "&lei=" + encodeURIComponent(selNorma.value) : "");
      R.api(API + q).then(function (j) {
        if (!j.itens.length) { res.appendChild(aviso("Nada encontrado.", false)); return; }
        j.itens.forEach(function (it) {
          res.appendChild(el("div", { class: "ry-card", style: "margin-bottom:8px" }, [
            el("b", { text: it.sigla + " - art. " + it.art }), trechoEl(it.trecho)]));
        });
      }).catch(function (e) { res.appendChild(aviso(msg(e), true)); });
    }
    function artigo() {
      res.innerHTML = "";
      if (!selNorma.value || !inpArt.value.trim()) { res.appendChild(aviso("Escolha a norma e o artigo.", true)); return; }
      R.api(API + "/leis/artigo?lei=" + encodeURIComponent(selNorma.value) + "&art=" + encodeURIComponent(inpArt.value.trim())).then(function (j) {
        var c = el("div", { class: "ry-card" }, [el("b", { text: j.sigla + " - art. " + j.art + (j.baixado_em ? " (baixado em " + j.baixado_em + ")" : "") })]);
        j.textos.forEach(function (t) { c.appendChild(el("div", { class: "mprev-texto", text: t, style: "margin-top:8px" })); });
        res.appendChild(c);
      }).catch(function (e) { res.appendChild(aviso(msg(e), true)); });
    }
    inpQ.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { ev.preventDefault(); buscar(); } });
    inpArt.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { ev.preventDefault(); artigo(); } });
    var bq = el("button", { type: "button", class: "ry-btn ry-pri", on: { click: buscar } }); bq.textContent = "Buscar";
    var ba = el("button", { type: "button", class: "ry-btn", on: { click: artigo } }); ba.textContent = "Ver artigo";
    estado.corpo.appendChild(el("section", { class: "ry-card" }, [
      el("div", { class: "mprev-grid" }, [selNorma, inpArt]),
      el("div", { style: "margin-top:8px" }, [inpQ]),
      el("div", { style: "margin-top:8px;display:flex;gap:8px" }, [bq, ba]),
      res
    ]));
  }

  /* ------------------------------------------------------------ partida */
  /* Carga direta da URL: o roteador do bundle manda rota desconhecida (*) para "/". Devolvemos a URL (uma vez, por ate 8 s). */
  var rotaInicialPendente = location.pathname === ROTA;
  if (rotaInicialPendente) setTimeout(function () { rotaInicialPendente = false; }, 8000);
  function devolverRotaInicial() {
    if (!rotaInicialPendente) return;
    if (location.pathname === "/") { rotaInicialPendente = false; history.pushState({}, "", ROTA); }
  }

  injetarCss();
  R.vigiar(function () {
    try { devolverRotaInicial(); montarMenu(); sincronizar(); } catch (e) { if (window.console) console.warn("[modelos-prev]", e); }
  });
})();
