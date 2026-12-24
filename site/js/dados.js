import { t } from "./idioma.js";

const guardados = new Map();

export function ler(nome) {
  if (!guardados.has(nome)) {
    guardados.set(nome, fetch(`dados/${nome}.json`).then((r) => {
      if (!r.ok) throw new Error(`dados/${nome}.json: ${r.status}`);
      return r.json();
    }));
  }
  return guardados.get(nome);
}

/** Cria um elemento. Todo texto entra como texto, nunca como HTML. */
export function el(marca, atributos = {}, ...filhos) {
  const e = document.createElement(marca);
  for (const [k, v] of Object.entries(atributos)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "classe") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...filhos.flat(Infinity).filter((f) => f !== null && f !== undefined && f !== false));
  return e;
}

export function falhou(onde, erro) {
  console.error(erro);
  onde.replaceChildren(el("p", { role: "alert" }, t("Não foi possível carregar os dados. Recarregue a página em alguns minutos.")));
}

export const TEMAS = {
  atividade: t("Atividade"), inflacao: t("Inflação"), juros: t("Juros"), credito: t("Crédito e moeda"),
  fiscal: t("Fiscal"), trabalho: t("Trabalho"), cambio: t("Câmbio e commodities"),
};
export const PERIODOS = [[1, t("1 ano")], [5, t("5 anos")], [10, t("10 anos")], [0, t("Tudo")]];
export const LADOS = { brasil: t("Brasil"), mundo: t("Mundo") };

export function tabela(cabecalho, linhas, titulo) {
  const celula = (nome, marca) => (c, i) => el(nome, { classe: cabecalho[i].n ? "n" : null, scope: marca }, c);
  return el("div", { classe: "rolagem", tabindex: "0", role: "region", "aria-label": titulo },
    el("table", {},
      el("thead", {}, el("tr", {}, cabecalho.map((c) => c.t).map(celula("th", "col")))),
      el("tbody", {}, linhas.map((l) => el("tr", {}, l.map(celula("td")))))));
}
