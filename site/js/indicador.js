import { enderecoDaSerie, idValido, naMoeda, paraCsv, recortar, regraEmTexto } from "./calculo.js";
import { LADOS, TEMAS, el, falhou, ler, tabela } from "./dados.js";
import { curto, data, dataDe, direcao, valor } from "./formato.js";
import { linha } from "./grafico.js";
import { atribuicao, moeda, t } from "./idioma.js";

const porId = (id) => document.getElementById(id);
const FREQUENCIAS = { diaria: t("diária"), semanal: t("semanal"), mensal: t("mensal"), trimestral: t("trimestral") };

function baixar(s) {
  const url = URL.createObjectURL(new Blob(["\ufeff", paraCsv(s)], { type: "text/csv;charset=utf-8" }));
  const a = el("a", { href: url, download: `${s.id}${s.usd ? `_${s.convertida ? "usd" : "brl"}` : ""}.csv` });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function comPeriodos(s) {
  const area = el("div");
  const botoes = el("div", { classe: "filtros", role: "group", "aria-label": t("Período") });
  const mostrar = (anos) => {
    [...botoes.children].forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.anos === String(anos))));
    area.replaceChildren(linha({ nome: t(s.nome), ...recortar(s.datas, s.valores, anos), unidade: s.unidade, frequencia: s.frequencia, alto: true }));
  };
  botoes.append(...[[1, t("1 ano")], [5, t("5 anos")], [10, t("10 anos")], [0, t("Tudo")]].map(([n, nome]) =>
    el("button", { type: "button", "data-anos": String(n), onclick: () => mostrar(n) }, nome)));
  mostrar(10);
  return [botoes, area];
}

function pagina(s, sinais) {
  porId("titulo").textContent = t(s.nome);
  document.title = `${t(s.nome)} | ${t("Painel Econômico")}`;
  porId("volta").href = `tema.html?t=${s.tema}`;
  porId("volta").textContent = `${TEMAS[s.tema]}, ${LADOS[s.regiao]}`;
  const n = s.datas.length;
  const recentes = s.datas.slice(-24).map((d, i) => [dataDe(d, s.frequencia), curto(s.valores.slice(-24)[i], s.unidade)]).reverse();
  const usados = sinais.filter((x) => x.series.includes(s.id));
  porId("corpo").replaceChildren(...[
    n ? el("p", { classe: "frase" }, valor(s.valores[n - 1], s.unidade)) : null,
    el("p", { classe: "nota" }, n ? t("{unidade} · último dado {data}", { unidade: t(s.unidade), data: dataDe(s.ultima, s.frequencia) }) + (s.atrasado ? ` · ${t("atrasado")}` : "")
      : s.publicavel ? t("Sem dados no momento.") : t("Os valores não são publicados aqui: falta autorização da fonte. Veja no link abaixo.")),
    s.convertida ? el("p", { classe: "nota" }, t("Convertido para dólares pelo dólar médio de cada mês. Cálculo do painel, com câmbio do Banco Central.")) : null,
    moeda === "usd" && s.unidade === "R$" ? el("p", { classe: "nota" }, t("Fica em reais: este valor já vem sem a inflação, e convertê-lo pelo câmbio misturaria duas contas.")) : null,
    ...(n ? comPeriodos(s) : []),
    el("section", { classe: "texto" },
      el("h2", {}, t("O que é")), el("p", {}, t(s.explicacao)),
      el("h2", {}, t("Por que importa")), el("p", {}, t(s.por_que_importa)),
      usados.length ? [el("h2", {}, t("Uso nos sinais")), usados.map((x) => el("p", {},
        el("strong", {}, t(x.nome)), `: ${regraEmTexto(x.regra)} `,
        !x.publicado ? t("Fora da contagem: dado não publicado.")
          : x.atrasado ? t("Agora: dado atrasado, fora da contagem.") : t("Agora: {estado}.", { estado: direcao(x.direcao).texto })))] : null,
      el("dl", { classe: "ficha" }, [
        [t("Fonte"), atribuicao(s.atribuicao)],
        [t("Página oficial"), el("a", { href: s.link, rel: "noreferrer" }, new URL(s.link).hostname)],
        [t("Frequência"), FREQUENCIAS[s.frequencia] ?? s.frequencia],
        [t("Última coleta"), s.coletado ? (s.falhou ? t("{data}, as tentativas seguintes falharam", { data: data(s.coletado) }) : data(s.coletado)) : t("sem data")],
        [t("Próximo dado esperado até"), s.proxima ? data(s.proxima) : t("sem data")],
      ].flatMap(([termo, v]) => [el("dt", {}, termo), el("dd", {}, v)])),
      n ? el("button", { type: "button", onclick: () => baixar(s) }, t("Baixar CSV")) : null,
      n ? el("details", {}, el("summary", {}, t("Ver os últimos valores em tabela")),
        tabela([{ t: t("Data") }, { t: t(s.unidade), n: true }], recentes, t("Últimos valores de {nome}", { nome: t(s.nome) }))) : null),
  ].filter(Boolean));
}

try {
  const id = new URLSearchParams(location.search).get("id");
  const [fontes, inicio] = await Promise.all([ler("fontes"), ler("inicio")]);
  if (!idValido(id, fontes.map((f) => f.id))) {
    porId("titulo").textContent = t("Indicador não encontrado");
    porId("corpo").replaceChildren(el("p", {}, el("a", { href: "index.html" }, t("Voltar ao início"))));
  } else if (!enderecoDaSerie(id).startsWith("indicador")) {
    location.replace(enderecoDaSerie(id));
  } else {
    pagina(naMoeda(await ler(`series/${id}`), moeda), Object.values(inicio.regioes).flatMap((r) => r.sinais));
  }
} catch (e) {
  falhou(porId("corpo"), e);
}
