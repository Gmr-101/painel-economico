import { atribuicao, idioma, t } from "./idioma.js";

/** Mantém os últimos `anos` até o último dado; 0 mantém tudo. */
export function recortar(datas, valores, anos) {
  if (!anos || !datas.length) return { datas, valores };
  const ultima = datas[datas.length - 1];
  const inicio = `${Number(ultima.slice(0, 4)) - anos}${ultima.slice(4)}`;
  const i = datas.findIndex((d) => d >= inicio);
  return { datas: datas.slice(i), valores: valores.slice(i) };
}

function entre({ datas, valores }, inicio, fim) {
  const quais = datas.map((d, i) => [d, valores[i]]).filter(([d]) => d >= inicio && d <= fim);
  return { datas: quais.map(([d]) => d), valores: quais.map(([, v]) => v) };
}

/** Recorta duas séries para o período que elas têm em comum. */
export function alinhar(a, b) {
  if (!a.datas.length || !b.datas.length) return [entre(a, "9", "0"), entre(b, "9", "0")];
  const inicio = a.datas[0] > b.datas[0] ? a.datas[0] : b.datas[0];
  const [fa, fb] = [a.datas[a.datas.length - 1], b.datas[b.datas.length - 1]];
  const fim = fa < fb ? fa : fb;
  return [entre(a, inicio, fim), entre(b, inicio, fim)];
}

export function paraCsv(s) {
  const en = idioma === "en";
  const linhas = s.datas.map((d, i) => (en ? `${d},${s.valores[i]}\n` : `${d};${String(s.valores[i]).replace(".", ",")}\n`)).join("");
  return `# ${t(s.nome)} (${t(s.unidade)}). ${t("Fonte")}: ${atribuicao(s.atribuicao)}, ${s.link}\n${en ? "date,value" : "data;valor"}\n${linhas}`;
}

/** A série na moeda pedida. Só as que têm versão em dólar mudam. */
export function naMoeda(s, moeda) {
  return moeda === "usd" && s.usd ? { ...s, ...s.usd, convertida: true } : s;
}

export function idValido(id, ids) {
  return typeof id === "string" && ids.includes(id);
}

export function regraEmTexto(regra) {
  if (regra === "positivo") return t("Melhora quando a média de três meses está acima de zero.");
  return regra === "sobe"
    ? t("Melhora quando a média dos últimos três meses é maior que a de seis meses antes.")
    : t("Melhora quando a média dos últimos três meses é menor que a de seis meses antes.");
}

/** O que um sinal tem de diferente da regra geral, em que subir é melhora. Vazio quando não há nada. */
export function regraDiferente(s) {
  return [s.regra === "sobe" ? "" : regraEmTexto(s.regra),
    s.publicado ? "" : t("Fora da contagem: a fonte ainda não autorizou a publicação.")].filter(Boolean).join(" ");
}

/** A primeira carta de cada fundo; a lista já vem da mais nova para a mais antiga. */
export function maisRecentes(cartas) {
  const fundo = (c) => `${c.gestora}|${c.fundo}`;
  return cartas.filter((c, i) => cartas.findIndex((x) => fundo(x) === fundo(c)) === i);
}

const NA_PAGINA_DE_JUROS = { curva_br: "curvas", bancos_centrais: "bancos" };

export function enderecoDaSerie(id) {
  const parte = NA_PAGINA_DE_JUROS[id];
  return parte ? `tema.html?t=juros#${parte}` : `indicador.html?id=${id}`;
}
