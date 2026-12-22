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

export function direcao(d) {
  if (d === 1) return { seta: "↑", texto: "melhorando" };
  if (d === -1) return { seta: "↓", texto: "piorando" };
  if (d === 0) return { seta: "→", texto: "estável" };
  return { seta: "·", texto: "sem dado" };
}
