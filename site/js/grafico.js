import uPlot from "../vendor/uplot/uPlot.esm.js";
import { el } from "./dados.js";
import { data, dataDe, marcas, mes, numero, valor } from "./formato.js";
import { idioma, t } from "./idioma.js";

const SVG = "http://www.w3.org/2000/svg";
const redesenhar = new Set();
document.addEventListener("cor", () => redesenhar.forEach((f) => f()));

const cor = (nome) => getComputedStyle(document.documentElement).getPropertyValue(`--${nome}`).trim();
const segundos = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +(iso.slice(8, 10) || 1)) / 1000;
const fonte = "12px Inter, system-ui, sans-serif";

export function mini(valores) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("class", "mini");
  svg.setAttribute("viewBox", "0 0 100 30");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  if (valores.length > 1) {
    const [min, max] = [Math.min(...valores), Math.max(...valores)];
    const y = (v) => (max === min ? 15 : 28 - ((v - min) / (max - min)) * 26);
    const p = document.createElementNS(SVG, "path");
    p.setAttribute("d", valores.map((v, i) => `${i ? "L" : "M"}${((i / (valores.length - 1)) * 100).toFixed(2)} ${y(v).toFixed(2)}`).join(""));
    svg.append(p);
  }
  return svg;
}

/** Recria o gráfico quando a largura ou as cores mudam, e aceita as setas do teclado. */
function montar(caixa, criar, pontos) {
  let u = null;
  let largura = 0;
  const voz = el("p", { classe: "so-voz", "aria-live": "polite" });
  caixa.append(voz);
  const desenhar = () => {
    if (!caixa.isConnected) { redesenhar.delete(desenhar); return; }
    largura = caixa.clientWidth;
    if (!largura) return;
    u?.destroy();
    u = criar(largura);
  };
  redesenhar.add(desenhar);
  new ResizeObserver(() => { if (caixa.clientWidth !== largura) desenhar(); }).observe(caixa);
  caixa.tabIndex = 0;
  caixa.addEventListener("keydown", (e) => {
    const passo = { ArrowLeft: -1, ArrowRight: 1, Home: -Infinity, End: Infinity }[e.key];
    if (!passo || !u) return;
    e.preventDefault();
    const i = Math.max(0, Math.min(pontos - 1, (u.cursor.idx ?? pontos - 1) + passo));
    u.setCursor({ left: u.valToPos(u.data[0][i], "x"), top: 10 });
    voz.textContent = caixa.querySelector(".dica")?.textContent ?? "";
  });
  caixa.addEventListener("blur", () => u?.setCursor({ left: -10, top: -10 }));
}

function comDica(linhas) {
  const dica = el("div", { classe: "dica", hidden: true });
  return { hooks: {
    init: (u) => u.over.append(dica),
    setCursor: (u) => {
      const i = u.cursor.idx;
      dica.hidden = i === null || i === undefined || u.cursor.left < 0;
      if (dica.hidden) return;
      dica.replaceChildren(...linhas(i));
      const x = u.valToPos(u.data[0][i], "x");
      dica.style.left = `${Math.max(0, Math.min(x + 10, u.over.clientWidth - dica.offsetWidth))}px`;
    },
  } };
}

function eixos(formatarX, formatarY, larguraY = 58) {
  const comum = { stroke: cor("apoio"), font: fonte, ticks: { show: false }, border: { show: false } };
  return [
    { ...comum, grid: { show: false }, values: formatarX, space: 60, size: 30 },
    { ...comum, grid: { stroke: cor("linha"), width: 1 }, values: formatarY, size: larguraY, space: 42 },
  ];
}

/** Linha no tempo. faixas: [["2008-10", "2009-03"], ...] ficam sombreadas. */
export function linha({ nome, datas, valores, unidade, frequencia = "mensal", alto = false, grupo = null, faixas = [], limites = null, guias = [] }) {
  const caixa = el("div", { classe: alto ? "grafico alto" : "grafico", role: "group" });
  if (!datas.length) return el("p", { classe: "nota" }, t("Sem dados para este período."));
  const n = datas.length - 1;
  caixa.setAttribute("aria-label",
    t("{nome}, de {inicio} a {fim}. Último valor: {valor}. Use as setas para percorrer.", {
      nome, inicio: dataDe(datas[0], frequencia), fim: dataDe(datas[n], frequencia), valor: valor(valores[n], unidade) }));
  const x = datas.map(segundos);
  const ano = 365 * 86400;
  const longo = x[n] - x[0] > 4 * ano;
  const sombra = { hooks: { drawClear: (u) => {
    u.ctx.save();
    u.ctx.fillStyle = cor("linha");
    for (const [a, b] of faixas) {
      const [i, f] = [u.valToPos(segundos(a), "x", true), u.valToPos(segundos(b) + 30 * 86400, "x", true)];
      const e = Math.max(i, u.bbox.left);
      if (f > e) u.ctx.fillRect(e, u.bbox.top, Math.min(f, u.bbox.left + u.bbox.width) - e, u.bbox.height);
    }
    u.ctx.restore();
  }, draw: (u) => {
    u.ctx.save();
    u.ctx.strokeStyle = cor("apoio");
    u.ctx.lineWidth = 1.5 * devicePixelRatio;
    u.ctx.setLineDash([6 * devicePixelRatio, 4 * devicePixelRatio]);
    for (const g of guias) {
      const y = u.valToPos(g, "y", true);
      u.ctx.beginPath();
      u.ctx.moveTo(u.bbox.left, y);
      u.ctx.lineTo(u.bbox.left + u.bbox.width, y);
      u.ctx.stroke();
    }
    u.ctx.restore();
  } } };
  montar(caixa, (largura) => new uPlot({
    width: largura, height: alto ? 320 : 180, padding: [10, 18, 0, 0], tzDate: (ts) => uPlot.tzDate(new Date(ts * 1000), "Etc/UTC"),
    legend: { show: false },
    cursor: { y: false, drag: { x: false, y: false }, points: { size: 9 }, sync: grupo ? { key: grupo } : undefined },
    scales: { y: limites ? { range: limites } : {} },
    axes: eixos(
      (u, xs) => xs.map((s) => {
        const d = new Date(s * 1000);
        return longo ? String(d.getUTCFullYear()) : idioma === "en" ? mes(d.toISOString()) : data(d.toISOString()).slice(3);
      }),
      (u, v) => marcas(v, unidade), 66)
      .map((e, i) => (i || !longo ? e : { ...e, incrs: [1, 2, 5, 10, 25].map((a) => a * ano) })),
    series: [{}, { stroke: cor("texto"), width: 2, points: { show: n < 1 } }],
    plugins: [sombra, comDica((i) => [el("b", {}, valor(valores[i], unidade)), ` ${dataDe(datas[i], frequencia)}`])],
  }, [x, valores], caixa), datas.length);
  return caixa;
}

const QUANDO = [
  { id: "hoje", nome: t("Hoje"), cor: "texto", largura: 2.5 },
  { id: "mes", nome: t("Há 1 mês"), cor: "meio", largura: 2 },
  { id: "ano", nome: t("Há 1 ano"), cor: "meio", largura: 2, tracos: [5, 4] },
];

export function legendaDaCurva() {
  return el("ul", { classe: "legenda" }, QUANDO.map((q) => {
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 26 8");
    svg.setAttribute("aria-hidden", "true");
    const l = document.createElementNS(SVG, "line");
    for (const [k, v] of Object.entries({ x1: 0, x2: 26, y1: 4, y2: 4, stroke: `var(--${q.cor})`, "stroke-width": q.largura, "stroke-dasharray": q.tracos?.join(" ") ?? "none" })) l.setAttribute(k, v);
    svg.append(l);
    return el("li", {}, svg, q.nome);
  }));
}

/** Curva de juros: prazo na horizontal, uma linha para cada data. */
export function curva({ nome, pontos }) {
  const caixa = el("div", { classe: "grafico", role: "group" });
  const x = pontos.map((p) => p.prazo);
  const series = QUANDO.map((q) => pontos.map((p) => p[q.id]?.taxa ?? null));
  if (series[0].every((v) => v === null)) return el("p", { classe: "nota" }, t("Sem dados recentes."));
  caixa.setAttribute("aria-label", t("{nome}. Hoje: {pontos}.", {
    nome: t(nome), pontos: pontos.map((p) => `${t("{n} anos", { n: p.prazo })}, ${numero(p.hoje?.taxa, 2)}%`).join("; ") }));
  montar(caixa, (largura) => new uPlot({
    width: largura, height: 180, padding: [10, 14, 0, 0], legend: { show: false },
    cursor: { y: false, drag: { x: false, y: false }, points: { size: 9 } },
    scales: { x: { time: false } },
    axes: eixos((u, m) => m.map(String), (u, v) => marcas(v, "%"), 52)
      .map((e, i) => (i ? e : { ...e, splits: () => x })),
    series: [{}, ...QUANDO.map((q) => ({ stroke: cor(q.cor), width: q.largura, dash: q.tracos, spanGaps: true, points: { show: true, size: 8, fill: cor(q.cor) } }))],
    plugins: [comDica((i) => [el("div", {}, t("{n} anos", { n: x[i] })), ...QUANDO.map((q, s) => el("div", {}, el("b", {}, series[s][i] === null ? t("sem dado") : `${numero(series[s][i], 2)}%`), ` ${q.nome}`))])],
  }, [x, ...series], caixa), x.length);
  return caixa;
}
