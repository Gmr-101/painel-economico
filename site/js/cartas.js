import { maisRecentes } from "./calculo.js";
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

const tituloDe = (c) => `${c.gestora} ${c.fundo}`.trim();
const ancora = (c) => `${c.mes}-${tituloDe(c)}`.toLowerCase().replace(/[^\p{L}\d]+/gu, "-");

function visaoGeral(cartas) {
  return el("div", { classe: "texto visao" }, tabela([{ t: t("Gestora") }, { t: t("Mês") }, ...Object.values(LADOS).map((l) => ({ t: l }))],
    maisRecentes(cartas).map((c) => [el("a", { href: `#${ancora(c)}` }, tituloDe(c)), mes(c.mes), ...Object.keys(LADOS).map((l) => marcado(c[l]))]),
    t("Sentimento de cada gestora")));
}

function carta(c) {
  const titulo = tituloDe(c);
  const paginas = c.temas.some((x) => x.pagina);
  return el("article", { classe: "carta", id: ancora(c) },
    el("h2", {}, `${titulo}, ${mes(c.mes)}`),
    el("p", { classe: "nota" }, el("a", { href: c.link, rel: "noreferrer" }, t("Carta original")), ` · ${t("Lida em {data}", { data: data(c.lida_em) })}`),
    el("div", { classe: "lados resumos" }, Object.keys(LADOS).map((l) => el("div", {}, el("h3", {}, LADOS[l]), marcado(c[l], "p")))),
    c.antes ? el("p", { classe: "nota" },
      t("Em {mes}: Brasil, {brasil}; Mundo, {mundo}.", { mes: mes(c.antes.mes), brasil: nome(c.antes.brasil), mundo: nome(c.antes.mundo) })) : null,
    el("h3", {}, t("Resumo da carta")), el("p", {}, c.resumo[idioma]),
    el("h3", {}, t("Leitura do painel")), el("p", {}, c.leitura[idioma]),
    tabela([{ t: t("Tema") }, { t: t("Sentimento") }, { t: t("O que a gestora fez") }, ...(paginas ? [{ t: t("Página"), n: true }] : [])],
      c.temas.map((x) => [x.tema[idioma], marcado(x.sentimento), x.posicao[idioma], ...(paginas ? [String(x.pagina)] : [])]),
      t("Sentimento por tema, {nome}", { nome: titulo })));
}

try {
  const cartas = await ler("cartas");
  onde.replaceChildren(...(cartas.length ? [visaoGeral(cartas), ...cartas.map(carta)] : [el("p", {}, t("Nenhuma carta por enquanto."))]));
} catch (e) {
  falhou(onde, e);
}
