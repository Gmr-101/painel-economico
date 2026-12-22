import { LADOS, el, falhou, ler, tabela } from "./dados.js";
import { data, mes } from "./formato.js";
import { idioma, t } from "./idioma.js";

const onde = document.getElementById("cartas");
const SENTIMENTOS = {
  positivo: [t("Positivo"), "d1"], neutro: [t("Neutro"), "d0"], cauteloso: [t("Cauteloso"), "d0"], negativo: [t("Negativo"), "d-1"],
  sem_opiniao: [t("Sem opinião"), "d0"],
};
const nome = (s) => SENTIMENTOS[s][0];
const marcado = (s, marca = "span") => el(marca, { classe: `${marca === "p" ? "frase " : ""}${SENTIMENTOS[s][1]}` }, nome(s));

function carta(c) {
  const titulo = `${c.gestora} ${c.fundo}`.trim();
  const paginas = c.temas.some((x) => x.pagina);
  return el("article", { classe: "carta" },
    el("h2", {}, `${titulo}, ${mes(c.mes)}`),
    el("p", { classe: "nota" }, el("a", { href: c.link, rel: "noreferrer" }, t("Carta original")), ` · ${t("Lida em {data}", { data: data(c.lida_em) })}`),
    el("div", { classe: "lados resumos" }, Object.keys(LADOS).map((l) => el("div", {}, el("h3", {}, LADOS[l]), marcado(c[l], "p")))),
    el("p", { classe: "nota" }, c.antes
      ? t("Em {mes}: Brasil, {brasil}; Mundo, {mundo}.", { mes: mes(c.antes.mes), brasil: nome(c.antes.brasil), mundo: nome(c.antes.mundo) })
      : t("Primeira carta deste fundo no painel.")),
    el("h3", {}, t("Resumo da carta")), el("p", {}, c.resumo[idioma]),
    el("h3", {}, t("Leitura do painel")), el("p", {}, c.leitura[idioma]),
    tabela([{ t: t("Tema") }, { t: t("Sentimento") }, { t: t("O que a gestora fez") }, ...(paginas ? [{ t: t("Página"), n: true }] : [])],
      c.temas.map((x) => [x.tema[idioma], marcado(x.sentimento), x.posicao[idioma], ...(paginas ? [String(x.pagina)] : [])]),
      t("Sentimento por tema, {nome}", { nome: titulo })));
}

try {
  const cartas = await ler("cartas");
  onde.replaceChildren(...(cartas.length ? cartas.map(carta) : [el("p", {}, t("Nenhuma carta por enquanto."))]));
} catch (e) {
  falhou(onde, e);
}
