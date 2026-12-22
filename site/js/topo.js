// Roda antes de a página aparecer, para não piscar com a cor ou o idioma errado.
(function () {
  var raiz = document.documentElement;
  var OPCOES = { idioma: ["pt", "en"], moeda: ["brl", "usd"], cor: ["claro", "escuro"] };
  var NO_LINK = { idioma: "lang", moeda: "moeda" };
  var ROTULOS = {
    pt: { claro: "Mudar para o modo escuro", escuro: "Mudar para o modo claro" },
    en: { claro: "Switch to dark mode", escuro: "Switch to light mode" },
  };
  function valido(nome, v) { return OPCOES[nome].indexOf(v) >= 0 ? v : null; }
  function lido(nome) { try { return valido(nome, localStorage.getItem(nome)); } catch (e) { return null; } }
  function guardar(nome, v) {
    try { if (v) localStorage.setItem(nome, v); else localStorage.removeItem(nome); } catch (e) { /* vale só nesta página */ }
  }

  var link = new URLSearchParams(location.search);
  Object.keys(NO_LINK).forEach(function (nome) {
    var pedido = valido(nome, link.get(NO_LINK[nome]));
    if (pedido) guardar(nome, pedido);
    raiz.dataset[nome] = pedido || lido(nome) || OPCOES[nome][0];
  });
  raiz.lang = raiz.dataset.idioma === "en" ? "en" : "pt-BR";
  // A página em inglês só aparece traduzida; se algo falhar, aparece mesmo assim.
  setTimeout(function () { raiz.dataset.pronto = ""; }, 4000);

  var sistema = matchMedia("(prefers-color-scheme: dark)");
  var escolhida = lido("cor");
  function doSistema() { return sistema.matches ? "escuro" : "claro"; }
  function aplicar() { raiz.dataset.cor = escolhida || doSistema(); }
  aplicar();

  document.addEventListener("DOMContentLoaded", function () {
    var botao = document.getElementById("cor");
    function rotulo() {
      var texto = ROTULOS[raiz.dataset.idioma][raiz.dataset.cor];
      botao.setAttribute("aria-label", texto);
      botao.setAttribute("title", texto);
    }
    function mudou() { aplicar(); rotulo(); document.dispatchEvent(new Event("cor")); }
    rotulo();
    botao.addEventListener("click", function () {
      var nova = raiz.dataset.cor === "escuro" ? "claro" : "escuro";
      escolhida = nova === doSistema() ? null : nova;
      guardar("cor", escolhida);
      mudou();
    });
    sistema.addEventListener("change", mudou);

    Object.keys(NO_LINK).forEach(function (nome) {
      document.querySelectorAll('[data-opcao="' + nome + '"]').forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.dataset.valor === raiz.dataset[nome]));
        b.addEventListener("click", function () {
          if (b.dataset.valor === raiz.dataset[nome]) return;
          raiz.dataset[nome] = b.dataset.valor;
          guardar(nome, b.dataset.valor);
          Object.keys(NO_LINK).forEach(function (n) { link.set(NO_LINK[n], raiz.dataset[n]); });
          history.replaceState(null, "", location.pathname + "?" + link + location.hash);
          location.reload();
        });
      });
    });
  });
})();
