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
  const linhas = s.datas.map((d, i) => `${d};${String(s.valores[i]).replace(".", ",")}\n`).join("");
  return `# ${s.nome} (${s.unidade}). Fonte: ${s.atribuicao}, ${s.link}\ndata;valor\n${linhas}`;
}

export function idValido(id, ids) {
  return typeof id === "string" && ids.includes(id);
}

export function regraEmTexto(regra) {
  if (regra === "positivo") return "Melhora quando a média de três meses está acima de zero.";
  const lado = regra === "sobe" ? "maior" : "menor";
  return `Melhora quando a média dos últimos três meses é ${lado} que a de seis meses antes.`;
}

const NA_PAGINA_DE_JUROS = { curva_br: "curvas", bancos_centrais: "bancos" };

export function enderecoDaSerie(id) {
  const parte = NA_PAGINA_DE_JUROS[id];
  return parte ? `tema.html?t=juros#${parte}` : `indicador.html?id=${id}`;
}
