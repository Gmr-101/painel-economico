const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

export function numero(v, casas = 1) {
  if (v === null || v === undefined) return "sem dado";
  const texto = Math.abs(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  const zero = !/[1-9]/.test(texto);
  return (v < 0 && !zero ? "−" : "") + texto;
}

export function data(iso) {
  return iso ? iso.slice(0, 10).split("-").reverse().join("/") : "sem data";
}

export function mes(anoMes) {
  return anoMes ? `${MESES[Number(anoMes.slice(5, 7)) - 1]}/${anoMes.slice(0, 4)}` : "sem data";
}

/** Um dado mensal ou trimestral não tem dia. */
export function dataDe(iso, frequencia) {
  if (iso && frequencia === "trimestral") return `${Math.ceil(Number(iso.slice(5, 7)) / 3)}º tri/${iso.slice(0, 4)}`;
  return frequencia === "mensal" ? mes(iso) : data(iso);
}

export function direcao(d) {
  if (d === 1) return { seta: "↑", texto: "melhorando" };
  if (d === -1) return { seta: "↓", texto: "piorando" };
  if (d === 0) return { seta: "→", texto: "estável" };
  return { seta: "·", texto: "sem dado" };
}

const MULTIPLOS = { mil: 1e3, "milhões": 1e6, "bilhões": 1e9 };

/** "R$ milhões" vira R$ com fator de um milhão, para mostrar o valor por inteiro. */
export function escala(unidade) {
  const m = unidade.match(/^(\S+ )?(mil|milhões|bilhões)(?=[ ,]|$)/);
  if (!m) return { fator: 1, unidade };
  return { fator: MULTIPLOS[m[2]], unidade: ((m[1] ?? "") + unidade.slice(m[0].length).trim()).trim().replace(" ,", ",") };
}

function encurtar(v) {
  const a = Math.abs(v);
  for (const [limite, nome] of [[1e12, "tri"], [1e9, "bi"], [1e6, "mi"]]) {
    if (a >= limite) return `${numero(v / limite, 2)} ${nome}`;
  }
  return numero(v, a >= 1000 ? 0 : a >= 100 ? 1 : 2);
}

export function valor(v, unidade) {
  if (v === null || v === undefined) return "sem dado";
  const e = escala(unidade);
  const n = encurtar(v * e.fator);
  if (e.unidade.startsWith("índice")) return n;
  if (e.unidade.startsWith("%")) return n + e.unidade;
  const moeda = e.unidade.match(/^(R\$|US\$|€)(?=[ ,]|$)/);
  if (moeda) return `${moeda[0]} ${n}${e.unidade.slice(moeda[0].length)}`;
  return `${n} ${e.unidade}`;
}

/** Só o número, já encurtado, para eixos e tabelas. */
export function curto(v, unidade) {
  return v === null || v === undefined ? "sem dado" : encurtar(v * escala(unidade).fator);
}

/** Rótulos do eixo: mesma ordem de grandeza e mesmas casas decimais em todos. */
export function marcas(valores, unidade) {
  const e = escala(unidade);
  const v = valores.map((x) => x * e.fator);
  const maior = Math.max(0, ...v.map(Math.abs));
  const [divisor, nome] = [[1e12, " tri"], [1e9, " bi"], [1e6, " mi"]].find(([l]) => maior >= l) ?? [1, ""];
  const passo = v.length > 1 ? Math.abs(v[1] - v[0]) / divisor : 1;
  let casas = 0;
  while (casas < 4 && Math.abs(passo * 10 ** casas - Math.round(passo * 10 ** casas)) > 1e-6) casas += 1;
  return v.map((x) => numero(x / divisor, casas) + nome + (e.unidade.startsWith("%") ? "%" : ""));
}
