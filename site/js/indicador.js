import { enderecoDaSerie, idValido, paraCsv, recortar, regraEmTexto } from "./calculo.js";
import { LADOS, TEMAS, el, falhou, ler, tabela } from "./dados.js";
import { curto, data, dataDe, direcao, valor } from "./formato.js";
import { linha } from "./grafico.js";

const porId = (id) => document.getElementById(id);
const FREQUENCIAS = { diaria: "diária", semanal: "semanal", mensal: "mensal", trimestral: "trimestral" };

function baixar(s) {
  const url = URL.createObjectURL(new Blob(["\ufeff", paraCsv(s)], { type: "text/csv;charset=utf-8" }));
  const a = el("a", { href: url, download: `${s.id}.csv` });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function comPeriodos(s) {
  const area = el("div");
  const botoes = el("div", { classe: "filtros", role: "group", "aria-label": "Período" });
  const mostrar = (anos) => {
    [...botoes.children].forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.anos === String(anos))));
    area.replaceChildren(linha({ nome: s.nome, ...recortar(s.datas, s.valores, anos), unidade: s.unidade, frequencia: s.frequencia, alto: true }));
  };
  botoes.append(...[[1, "1 ano"], [5, "5 anos"], [10, "10 anos"], [0, "Tudo"]].map(([n, nome]) =>
    el("button", { type: "button", "data-anos": String(n), onclick: () => mostrar(n) }, nome)));
  mostrar(10);
  return [botoes, area];
}

function pagina(s, sinais) {
  porId("titulo").textContent = s.nome;
  document.title = `${s.nome} | Painel Econômico`;
  porId("volta").href = `tema.html?t=${s.tema}`;
  porId("volta").textContent = `${TEMAS[s.tema]}, ${LADOS[s.regiao]}`;
  const n = s.datas.length;
  const recentes = s.datas.slice(-24).map((d, i) => [dataDe(d, s.frequencia), curto(s.valores.slice(-24)[i], s.unidade)]).reverse();
  const usados = sinais.filter((x) => x.series.includes(s.id));
  porId("corpo").replaceChildren(...[
    n ? el("p", { classe: "frase" }, valor(s.valores[n - 1], s.unidade)) : null,
    el("p", { classe: "nota" }, n ? `${s.unidade} · último dado ${dataDe(s.ultima, s.frequencia)}${s.atrasado ? " · atrasado" : ""}`
      : s.publicavel ? "Sem dados no momento." : "Os valores não são publicados aqui: falta autorização da fonte. Veja no link abaixo."),
    ...(n ? comPeriodos(s) : []),
    el("section", { classe: "texto" },
      el("h2", {}, "O que é"), el("p", {}, s.explicacao),
      el("h2", {}, "Por que importa"), el("p", {}, s.por_que_importa),
      usados.length ? [el("h2", {}, "Uso nos sinais"), usados.map((x) => el("p", {},
        el("strong", {}, x.nome), `: ${regraEmTexto(x.regra)} `,
        x.publicado ? `Agora: ${x.atrasado ? "dado atrasado, fora da contagem" : direcao(x.direcao).texto}.` : "Fora da contagem: dado não publicado."))] : null,
      el("dl", { classe: "ficha" }, [
        ["Fonte", s.atribuicao],
        ["Página oficial", el("a", { href: s.link, rel: "noreferrer" }, new URL(s.link).hostname)],
        ["Frequência", FREQUENCIAS[s.frequencia] ?? s.frequencia],
        ["Última coleta", s.coletado ? data(s.coletado) + (s.falhou ? ", as tentativas seguintes falharam" : "") : "sem data"],
        ["Próximo dado esperado até", s.proxima ? data(s.proxima) : "sem data"],
      ].flatMap(([t, v]) => [el("dt", {}, t), el("dd", {}, v)])),
      n ? el("button", { type: "button", onclick: () => baixar(s) }, "Baixar CSV") : null,
      n ? el("details", {}, el("summary", {}, "Ver os últimos valores em tabela"),
        tabela([{ t: "Data" }, { t: s.unidade, n: true }], recentes, `Últimos valores de ${s.nome}`)) : null),
  ].filter(Boolean));
}

try {
  const id = new URLSearchParams(location.search).get("id");
  const [fontes, inicio] = await Promise.all([ler("fontes"), ler("inicio")]);
  if (!idValido(id, fontes.map((f) => f.id))) {
    porId("titulo").textContent = "Indicador não encontrado";
    porId("corpo").replaceChildren(el("p", {}, el("a", { href: "index.html" }, "Voltar ao início")));
  } else if (!enderecoDaSerie(id).startsWith("indicador")) {
    location.replace(enderecoDaSerie(id));
  } else {
    pagina(await ler(`series/${id}`), Object.values(inicio.regioes).flatMap((r) => r.sinais));
  }
} catch (e) {
  falhou(porId("corpo"), e);
}
