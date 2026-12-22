import { alinhar, enderecoDaSerie, idValido, recortar } from "./calculo.js";
import { LADOS, TEMAS, el, falhou, ler, tabela } from "./dados.js";
import { data, dataDe, mes, numero, valor } from "./formato.js";
import { curva, legendaDaCurva, linha } from "./grafico.js";

const porId = (id) => document.getElementById(id);
const PERIODOS = [[1, "1 ano"], [5, "5 anos"], [10, "10 anos"], [0, "Tudo"]];
let anos = 5;

function quadro(s) {
  const r = recortar(s.datas, s.valores, anos);
  return el("article", { classe: "quadro" },
    el("div", { classe: "cabeca" },
      el("h3", {}, el("a", { href: enderecoDaSerie(s.id) }, s.nome)),
      s.valores.length ? el("span", { classe: "atual" }, valor(s.valores.at(-1), s.unidade)) : null),
    el("p", { classe: "nota" }, s.publicavel
      ? `${s.unidade} · último dado ${dataDe(s.ultima, s.frequencia)}${s.atrasado ? " · atrasado" : ""}`
      : "Dados não publicados aqui: aguardando autorização da fonte."),
    s.publicavel ? linha({ nome: s.nome, ...r, unidade: s.unidade, frequencia: s.frequencia }) : null);
}

function periodos(aoMudar) {
  porId("periodos").replaceChildren(...PERIODOS.map(([n, nome]) => el("button", {
    type: "button", "aria-pressed": String(n === anos),
    onclick: () => { anos = n; periodos(aoMudar); aoMudar(); porId("periodos").querySelector("[aria-pressed=true]").focus(); },
  }, nome)));
}

const TIPOS = { oficial: "taxa oficial do prazo", interpolado: "calculado entre dois títulos", proximo: "título mais próximo" };

const dataDaCurva = (c) => c.pontos.map((p) => p.hoje?.data).filter(Boolean).sort().at(-1);

async function juros() {
  const [curvas, bancos] = await Promise.all([ler("curvas"), ler("bancos_centrais")]);
  const taxa = (p) => (p ? `${numero(p.taxa, 2)}%` : "sem dado");
  const linhas = curvas.flatMap((c) => c.pontos.map((p) => [
    c.nome, `${p.prazo} anos`, taxa(p.hoje), taxa(p.mes), taxa(p.ano),
    !p.hoje ? "sem dado" : p.hoje.tipo === "proximo" ? `título de ${numero(p.hoje.prazo_real, 1)} anos` : TIPOS[p.hoje.tipo],
  ]));
  return [
    el("section", { id: "curvas" }, el("h2", {}, "Curvas de juros"), el("p", { classe: "nota" }, "Taxa ao ano para cada prazo, em anos."), legendaDaCurva(),
      el("div", { classe: "curvas" }, curvas.map((c) => el("article", { classe: "quadro" }, el("h3", {}, c.nome), el("p", { classe: "nota" }, `“Hoje”: ${data(dataDaCurva(c))}`), curva(c)))),
      el("details", {}, el("summary", {}, "Ver em tabela"), tabela(
        [{ t: "Curva" }, { t: "Prazo" }, { t: "Hoje", n: true }, { t: "Há 1 mês", n: true }, { t: "Há 1 ano", n: true }, { t: "Como foi obtida" }],
        linhas, "Curvas de juros"))),
    el("section", { id: "bancos" }, el("h2", {}, "Juros dos bancos centrais"),
      bancos.length ? tabela(
        [{ t: "País" }, { t: "Taxa ao ano", n: true }, { t: "Última mudança, em pontos", n: true }, { t: "Mês da mudança" }, { t: "Dados até" }],
        bancos.map((b) => [b.pais, `${numero(b.taxa, 2)}%`,
          b.mudanca === null ? "sem dado" : (b.mudanca > 0 ? "+" : "") + numero(b.mudanca, 2), mes(b.data_mudanca), mes(b.data)]),
        "Juros dos bancos centrais") : el("p", {}, "Sem dados."),
      bancos.length ? el("p", { classe: "nota" }, "Fonte: BIS.") : null,
      el("h2", {}, "Indicadores")),
  ];
}

function comparar(series) {
  const [a, b] = [porId("a"), porId("b")];
  for (const caixa of [a, b]) {
    caixa.replaceChildren(...Object.entries(LADOS).map(([lado, nome]) => el("optgroup", { label: nome },
      series.filter((s) => s.regiao === lado).map((s) => el("option", { value: s.id }, s.nome)))));
  }
  const desenhar = async () => {
    try {
      const pares = await Promise.all([a, b].map((c) => ler(`series/${c.value}`)));
      const cortes = alinhar(...pares);
      const ultima = [cortes[0].datas.at(-1), cortes[1].datas.at(-1)].filter(Boolean).sort().at(-1);
      const inicio = anos && ultima ? `${ultima.slice(0, 4) - anos}${ultima.slice(4)}` : "";
      porId("comparacao").replaceChildren(...pares.map((s, i) => {
        const k = cortes[i].datas.findIndex((d) => d >= inicio);
        const r = { datas: cortes[i].datas.slice(Math.max(k, 0)), valores: cortes[i].valores.slice(Math.max(k, 0)) };
        return el("article", { classe: "quadro" }, el("h3", {}, s.nome), el("p", { classe: "nota" }, s.unidade),
          linha({ nome: s.nome, ...r, unidade: s.unidade, frequencia: s.frequencia, grupo: "comparacao" }));
      }));
    } catch (e) { falhou(porId("comparacao"), e); }
  };
  a.addEventListener("change", desenhar);
  b.addEventListener("change", desenhar);
  return desenhar;
}

try {
  const [temas, fontes] = await Promise.all([ler("temas"), ler("fontes")]);
  const pedido = new URLSearchParams(location.search).get("t") ?? "atividade";
  porId("temas").replaceChildren(...Object.entries(TEMAS).map(([t, nome]) =>
    el("a", { href: `tema.html?t=${t}`, "aria-current": t === pedido ? "page" : null }, nome)));
  if (!idValido(pedido, Object.keys(TEMAS))) {
    porId("titulo").textContent = "Tema não encontrado";
    porId("lados").replaceChildren(el("p", {}, "Escolha um dos temas acima ou ", el("a", { href: "index.html" }, "volte ao início"), "."));
    document.querySelector('[aria-labelledby="t-comparar"]').hidden = true;
  } else {
    porId("titulo").textContent = TEMAS[pedido];
    document.title = `${TEMAS[pedido]} | Painel Econômico`;
    if (pedido === "juros") {
      porId("extras").replaceChildren(...await juros());
      porId("lados").before(porId("periodos"));
      if (location.hash) document.querySelector(["#curvas", "#bancos"].find((h) => h === location.hash) ?? "main").scrollIntoView();
    }
    const doTema = temas[pedido];
    const lados = Object.keys(LADOS);
    const series = await Promise.all(lados.map((l) => Promise.all(doTema[l].map((id) => ler(`series/${id}`)))));
    const listar = () => porId("lados").replaceChildren(...lados.map((l, i) =>
      el("div", { classe: "lado" }, el("h2", {}, LADOS[l]),
        series[i].length ? series[i].map(quadro) : el("p", { classe: "nota" }, "Sem indicadores deste lado neste tema."))));
    const comparaveis = fontes.filter((f) => f.publicavel && enderecoDaSerie(f.id).startsWith("indicador"));
    const desenharComparacao = comparar(comparaveis);
    const primeiro = (l) => doTema[l].find((id) => comparaveis.some((c) => c.id === id));
    porId("a").value = primeiro("brasil") ?? "ibc_br";
    porId("b").value = primeiro("mundo") ?? "industria_eua";
    const tudo = () => { listar(); desenharComparacao(); };
    periodos(tudo);
    tudo();
  }
} catch (e) {
  falhou(porId("lados"), e);
}
