import { enderecoDaSerie, regraDiferente } from "./calculo.js";
import { LADOS, TEMAS, el, falhou, ler, tabela } from "./dados.js";
import { mes } from "./formato.js";
import { linha } from "./grafico.js";
import { atribuicao, t } from "./idioma.js";

const porId = (id) => document.getElementById(id);

function antecedencia(e) {
  if (!e.dados_antes) return t("não dá para medir: faltam dados anteriores");
  if (e.meses_de_antecedencia === null) return t("não apareceu");
  const n = e.meses_de_antecedencia;
  if (n === 0) return t("no mês do início");
  if (n > 0) return n === 1 ? t("1 mês antes") : t("{n} meses antes", { n });
  return n === -1 ? t("1 mês depois do início") : t("{n} meses depois do início", { n: -n });
}

try {
  const [inicio, c, fontes] = await Promise.all([ler("inicio"), ler("comparacao"), ler("fontes")]);
  porId("regras-lista").replaceChildren(tabela([{ t: t("Lado") }, { t: t("Sinal") }, { t: t("Regra") }],
    Object.entries(inicio.regioes).flatMap(([l, r]) => r.sinais.filter(regraDiferente).map((s) =>
      [LADOS[l], t(s.nome), regraDiferente(s)])), t("Sinais com regra diferente")));
  const semDados = c.episodios.reduce((n, e) => n + e.meses - e.meses_com_dados, 0);
  const h = inicio.regioes.brasil.historico;
  porId("fgv-corpo").replaceChildren(
    tabela([{ t: t("Situação segundo a FGV") }, { t: t("Meses"), n: true }, { t: t("Com “Predominam pioras”"), n: true }], [
      [t("Em recessão"), String(c.meses_recessao), String(c.pioras_recessao)],
      [t("Sem recessão datada pela FGV"), String(c.meses_normais), String(c.pioras_normais)]], t("Meses de recessão e sinais")),
    el("p", {}, [
      t("Faltou “Predominam pioras” em {faltou} dos {total} meses de recessão. A frase apareceu em {falso} meses sem recessão datada.",
        { faltou: c.meses_recessao - c.pioras_recessao, total: c.meses_recessao, falso: c.pioras_normais }),
      semDados ? t("Outros {n} meses de recessão ficaram fora da conta, porque ainda não havia sinais suficientes.", { n: semDados }) : null,
      t("A FGV pode datar uma recessão muito depois, então os meses mais recentes ainda podem mudar de lado."),
    ].filter(Boolean).join(" ")),
    tabela([{ t: t("Recessão") }, { t: t("Primeira vez com “Predominam pioras”") }, { t: t("Distância do início") }, { t: t("O que diziam no primeiro mês") }, { t: t("Meses com pioras durante a recessão") }],
      c.episodios.map((e) => [t("{a} a {b}", { a: mes(e.inicio), b: mes(e.fim) }), e.primeira_piora ? mes(e.primeira_piora) : e.meses_com_dados ? t("não apareceu") : t("sem dados"), antecedencia(e),
        e.no_inicio ? t("{texto}: {n} de {v} melhorando", { texto: t(e.no_inicio.texto), n: e.no_inicio.melhorando, v: e.no_inicio.validos }) : t("sem sinais suficientes"),
        e.meses_com_dados ? t("{n} de {v}", { n: e.meses_com_piora, v: e.meses_com_dados }) : t("sem dados")]), t("Cada recessão")),
    el("p", {}, t("Um aviso antecipado pode ter durado só um mês. Compare com o que os sinais diziam no primeiro mês da recessão.")),
    el("h3", {}, t("Sinais do Brasil piorando, em % dos sinais")),
    el("p", { classe: "nota" }, t("As áreas sombreadas são as recessões da FGV. A linha tracejada marca dois terços.")),
    linha({ nome: t("Sinais do Brasil piorando"), datas: h.map((x) => `${x[0]}-01`), valores: h.map((x) => (x[2] / x[3]) * 100),
      unidade: "%", limites: [0, 100], faixas: c.recessoes, guias: [200 / 3] }));
  porId("fontes-lista").replaceChildren(el("details", {}, el("summary", {}, t("Ver os {n} indicadores e suas fontes", { n: fontes.length })), tabela([{ t: t("Indicador") }, { t: t("Tema") }, { t: t("Fonte") }, { t: t("Valores no site") }],
    fontes.map((f) => [el("a", { href: enderecoDaSerie(f.id) }, t(f.nome)), TEMAS[f.tema],
      el("a", { href: f.link, rel: "noreferrer" }, atribuicao(f.atribuicao)), f.publicavel ? t("sim") : t("não")]), t("Fontes"))));
  if (location.hash === "#fontes") porId("fontes").scrollIntoView();
} catch (e) {
  falhou(porId("fgv-corpo"), e);
}
