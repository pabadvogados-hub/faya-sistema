/* Bloco "Meu benefício" do Portal do Segurado (Faya Barreiros Advocacia).
   Entra na tela inicial (lista de processos) sem mexer no restante do portal.
   Texto simples, sem prometer resultado e sem valor de benefício. */
(function () {
  "use strict";
  var ID = "pv-meu-beneficio";
  var CSS = ".pv-bloco{background:#FFFFFF;border:1px solid #E3DADC;border-radius:16px;padding:18px;margin:0 0 14px;display:grid;gap:14px;font-family:'Public Sans',Inter,system-ui,sans-serif;color:#2A1A1E}" +
    ".pv-selo{font-size:11px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#A67C1E}" +
    ".pv-topo h2{font-family:Newsreader,Spectral,Georgia,serif;font-size:22px;color:#7A1F35;margin:4px 0 0}" +
    ".pv-grupo h3{font-family:Newsreader,Spectral,Georgia,serif;font-size:17px;color:#7A1F35;margin:0 0 6px}" +
    ".pv-aviso{font-size:13px;background:#F1E3E7;border-radius:10px;padding:10px 12px;margin:0;color:#2A1A1E}" +
    ".pv-nota{font-size:13px;color:#6F5E63;margin:4px 0}" +
    ".pv-caso{border-top:1px solid #E3DADC;padding-top:10px}.pv-caso summary{cursor:pointer;font-size:15px}.pv-caso small{display:block;color:#6F5E63}" +
    ".pv-fases,.pv-orient,.pv-docs{padding-left:20px;margin:6px 0;display:grid;gap:6px;font-size:14px}" +
    ".pv-fases span,.pv-docs span{display:block;color:#2A1A1E}.pv-docs small{display:block;color:#6F5E63}" +
    ".pv-botao{display:inline-block;background:#7A1F35;color:#FFFFFF;border:0;border-radius:10px;padding:10px 14px;font-weight:700;text-decoration:none;cursor:pointer;font-size:14px}" +
    ".pv-botao:hover{background:#9A2E48}";
  function estilo() {
    if (document.getElementById("pv-estilo")) return;
    var st = document.createElement("style");
    st.id = "pv-estilo";
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function data(iso) {
    if (!iso) return "";
    var p = String(iso).slice(0, 10).split("-");
    return p.length === 3 ? p[2] + "/" + p[1] + "/" + p[0] : iso;
  }

  function fases(lista) {
    return '<ol class="pv-fases">' + lista.map(function (f) {
      return "<li><b>" + esc(f.nome) + "</b><span>" + esc(f.explicacao) + "</span></li>";
    }).join("") + "</ol>";
  }

  function montar(d) {
    var casos = (d.processos || []).map(function (p) {
      var tit = p.tipo === "judicial" ? "Ação na Justiça" : "Pedido no INSS";
      var situ = p.andamento ? "Em andamento" : "Encerrado";
      var ultimo = p.ultimo_andamento ? " · última movimentação em " + esc(data(p.ultimo_andamento)) : "";
      return '<details class="pv-caso"><summary><b>' + tit + "</b> · " + situ + ultimo +
        "<small>Nº " + esc(p.numero) + "</small></summary>" +
        '<p class="pv-nota">Estas são as etapas pelas quais o caso costuma passar. O escritório confirma em que pé está o seu.</p>' +
        fases(p.fases) + "</details>";
    }).join("");

    var pericia = d.pericia || {};
    var orient = (pericia.orientacoes || []).map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("");
    var docs = (d.documentos || []).map(function (x) {
      return "<li><b>" + esc(x.nome) + "</b><span>" + esc(x.para) + "</span><small>Onde conseguir: " + esc(x.onde) + "</small></li>";
    }).join("");

    return '<section class="pv-bloco" aria-labelledby="pv-t">' +
      '<div class="pv-topo"><span class="pv-selo">Meu benefício</span><h2 id="pv-t">Seu caso no INSS e na Justiça</h2></div>' +
      '<p class="pv-aviso">' + esc(d.aviso || "") + "</p>" +
      (casos ? '<div class="pv-lista">' + casos + "</div>" :
        '<p class="pv-nota">Ainda não há processo liberado para acompanhar aqui. Fale com o escritório.</p>') +

      '<div class="pv-grupo"><h3>Perícia: como se preparar</h3>' +
      '<ul class="pv-orient">' + orient + "</ul>" +
      (pericia.material ? '<a class="pv-botao" href="' + esc(pericia.material) + '" target="_blank" rel="noopener">Abrir o material de orientação da perícia</a>' : "") +
      "</div>" +

      '<div class="pv-grupo"><h3>Documentos que podem estar faltando</h3>' +
      '<p class="pv-nota">Se você tiver algum destes, envie pelo WhatsApp do escritório. Nem todos se aplicam ao seu caso.</p>' +
      '<ul class="pv-docs">' + docs + "</ul></div>" +

      '<div class="pv-grupo"><h3>Contrato e procuração</h3>' +
      '<p class="pv-nota">Os documentos assinados do seu caso ficam guardados aqui.</p>' +
      '<button type="button" class="pv-botao" id="pv-contrato">Ver contrato e procuração</button></div>' +
      "</section>";
  }

  // O index.html guarda o login em localStorage (chave esc_portal_token);
  // a variavel TOKEN dele e um "let" e nao fica em window.
  function tokenDoPortal() {
    try { return localStorage.getItem("esc_portal_token") || ""; } catch (e) { return ""; }
  }

  function carregar(alvo) {
    var token = tokenDoPortal();
    if (!token) return;
    estilo();
    fetch("/api/portal/previdenciario", { headers: { Authorization: "Bearer " + token } })
      .then(function (r) { if (!r.ok) throw new Error("status " + r.status); return r.json(); })
      .then(function (d) {
        var box = document.createElement("div");
        box.id = ID;
        box.innerHTML = montar(d);
        alvo.parentNode.insertBefore(box, alvo);
        var btn = document.getElementById("pv-contrato");
        if (btn) btn.onclick = function () { if (typeof telaContratacao === "function") telaContratacao(); };
      })
      .catch(function () { /* sem bloco: a lista de processos segue normal */ });
  }

  var feito = false;
  var obs = new MutationObserver(function () {
    var ola = document.querySelector("#app .pl-ola");
    if (ola && !feito && !document.getElementById(ID)) {
      feito = true;
      carregar(ola);
    }
    if (!ola) feito = false;
  });
  obs.observe(document.getElementById("app") || document.body, { childList: true, subtree: true });
})();
