// Roda antes de a página aparecer, para não piscar com a cor errada.
(function () {
  var ordem = ["sistema", "claro", "escuro"];
  var cor = "sistema";
  try { cor = localStorage.getItem("cor") || cor; } catch (e) { /* sem armazenamento */ }
  if (ordem.indexOf(cor) < 0) cor = "sistema";
  function aplicar() {
    if (cor === "sistema") document.documentElement.removeAttribute("data-cor");
    else document.documentElement.setAttribute("data-cor", cor);
  }
  aplicar();
  document.addEventListener("DOMContentLoaded", function () {
    var botao = document.getElementById("cor");
    function rotulo() { botao.textContent = "Cores: " + cor; }
    rotulo();
    botao.addEventListener("click", function () {
      cor = ordem[(ordem.indexOf(cor) + 1) % ordem.length];
      try { localStorage.setItem("cor", cor); } catch (e) { /* vale só nesta página */ }
      aplicar();
      rotulo();
      document.dispatchEvent(new Event("cor"));
    });
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () { document.dispatchEvent(new Event("cor")); });
  });
})();
