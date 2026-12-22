const raiz = globalThis.document?.documentElement;

export let idioma = raiz?.dataset?.idioma === "en" ? "en" : "pt";
export const moeda = raiz?.dataset?.moeda === "usd" ? "usd" : "brl";
let textos = {};

export function usar(novo, dicionario = {}) {
  idioma = novo;
  textos = dicionario;
}

/** O texto em português é a chave. Sem tradução, aparece o próprio português. */
export function t(texto, valores) {
  const base = idioma === "en" && Object.hasOwn(textos, texto) ? textos[texto] : texto;
  return valores ? base.replace(/\{(\w+)\}/g, (_, k) => valores[k]) : base;
}

const ORGAOS = [
  ["Banco Central do Brasil", "Central Bank of Brazil"], ["Banco Central Europeu", "European Central Bank"],
  ["Banco Mundial", "World Bank"], ["Departamento do Tesouro dos EUA", "U.S. Department of the Treasury"],
  ["OCDE", "OECD"], ["série ", "series "], ["conjunto ", "dataset "], ["tabela ", "table "],
  ["diferença calculada pelo painel", "spread calculated by the dashboard"],
];

export function atribuicao(texto) {
  return idioma === "en" ? ORGAOS.reduce((s, [pt, en]) => s.replace(pt, en), texto) : texto;
}

function traduzirPagina() {
  document.title = t(document.title);
  const descricao = document.querySelector('meta[name="description"]');
  descricao.content = t(descricao.content);
  for (const e of document.querySelectorAll("[aria-label], [title]")) {
    for (const a of ["aria-label", "title"]) if (e.hasAttribute(a)) e.setAttribute(a, t(e.getAttribute(a)));
  }
  const nos = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (nos.nextNode()) {
    const no = nos.currentNode;
    const limpo = no.data.replace(/\s+/g, " ").trim();
    if (limpo && !no.parentElement.closest("p[lang]")) {
      no.data = no.data.match(/^\s*/)[0] + t(limpo) + no.data.match(/\s*$/)[0];
    }
  }
}

if (idioma === "en" && raiz) {
  try {
    const r = await fetch("textos/en.json");
    if (!r.ok) throw new Error(`textos/en.json: ${r.status}`);
    usar("en", await r.json());
    traduzirPagina();
  } catch (e) {
    console.error(e);
    usar("pt");
    raiz.lang = "pt-BR";
  }
  raiz.dataset.pronto = "";
}
