import { enderecoDaSerie, regraEmTexto } from "./calculo.js";
import { LADOS, TEMAS, el, falhou, ler, tabela } from "./dados.js";
import { mes } from "./formato.js";
import { linha } from "./grafico.js";

const porId = (id) => document.getElementById(id);

function antecedencia(e) {
  if (!e.dados_antes) return "não dá para medir: faltam dados anteriores";
  if (e.meses_de_antecedencia === null) return "não apareceu";
  const n = e.meses_de_antecedencia;
  const m = `${Math.abs(n)} ${Math.abs(n) === 1 ? "mês" : "meses"}`;
  return n > 0 ? `${m} antes` : n < 0 ? `${m} depois do início` : "no mês do início";
}

try {
  const [inicio, c, fontes] = await Promise.all([ler("inicio"), ler("comparacao"), ler("fontes")]);
  porId("regras-lista").replaceChildren(tabela([{ t: "Lado" }, { t: "Sinal" }, { t: "Regra" }],
    Object.entries(inicio.regioes).flatMap(([l, r]) => r.sinais.map((s) =>
      [LADOS[l], s.nome, regraEmTexto(s.regra) + (s.publicado ? "" : " Fora da contagem: a fonte ainda não autorizou a publicação.")])), "Regra de cada sinal"));
  const h = inicio.regioes.brasil.historico;
  porId("fgv-corpo").replaceChildren(
    tabela([{ t: "Situação segundo a FGV" }, { t: "Meses", n: true }, { t: "Com “Predominam pioras”", n: true }], [
      ["Em recessão", String(c.meses_recessao), String(c.pioras_recessao)],
      ["Fora de recessão", String(c.meses_normais), String(c.pioras_normais)]], "Meses de recessão e sinais"),
    el("p", {}, `Os sinais não mostraram pioras em ${c.meses_recessao - c.pioras_recessao} dos ${c.meses_recessao} meses de recessão. Mostraram pioras em ${c.pioras_normais} meses em que não havia recessão.`),
    tabela([{ t: "Recessão" }, { t: "Primeira vez com “Predominam pioras”" }, { t: "Distância do início" }],
      c.episodios.map((e) => [`${mes(e.inicio)} a ${mes(e.fim)}`, e.primeira_piora ? mes(e.primeira_piora) : "não apareceu", antecedencia(e)]), "Cada recessão"),
    el("h3", {}, "Sinais do Brasil piorando, em % dos sinais"),
    el("p", { classe: "nota" }, "As áreas sombreadas são as recessões da FGV. A linha tracejada marca dois terços."),
    linha({ nome: "Sinais do Brasil piorando", datas: h.map((x) => `${x[0]}-01`), valores: h.map((x) => (x[2] / x[3]) * 100),
      unidade: "%", limites: [0, 100], faixas: c.recessoes, guias: [200 / 3] }));
  porId("fontes-lista").replaceChildren(tabela([{ t: "Indicador" }, { t: "Tema" }, { t: "Fonte" }, { t: "Valores no site" }],
    fontes.map((f) => [el("a", { href: enderecoDaSerie(f.id) }, f.nome), TEMAS[f.tema],
      el("a", { href: f.link, rel: "noreferrer" }, f.atribuicao), f.publicavel ? "sim" : "não"]), "Fontes"));
  if (location.hash === "#fontes") porId("fontes").scrollIntoView();
} catch (e) {
  falhou(porId("fgv-corpo"), e);
}
