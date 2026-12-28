import test from "node:test";
import assert from "node:assert/strict";
import { recortar, paraCsv, idValido, alinhar, regraEmTexto, regraDiferente, maisRecentes, enderecoDaSerie } from "../site/js/calculo.js";
import { dataDe, escala, marcas, valor } from "../site/js/formato.js";

const datas = ["2020-01-01", "2024-06-01", "2025-06-01", "2026-06-01"];

test("recortar conta os anos a partir do último dado", () => {
  assert.deepEqual(recortar(datas, [1, 2, 3, 4], 1), { datas: ["2025-06-01", "2026-06-01"], valores: [3, 4] });
  assert.deepEqual(recortar(datas, [1, 2, 3, 4], 0), { datas, valores: [1, 2, 3, 4] });
  assert.deepEqual(recortar([], [], 5), { datas: [], valores: [] });
});

test("alinhar deixa as duas séries no mesmo intervalo", () => {
  const a = { datas, valores: [1, 2, 3, 4] };
  const b = { datas: ["2024-01-01", "2025-06-01", "2027-01-01"], valores: [7, 8, 9] };
  const [x, y] = alinhar(a, b);
  assert.deepEqual(x.datas, ["2024-06-01", "2025-06-01", "2026-06-01"]);
  assert.deepEqual(y.valores, [7, 8]);
});

test("csv com fonte, ponto e vírgula e vírgula decimal", () => {
  const csv = paraCsv({ nome: "IPCA", unidade: "%", atribuicao: "Banco Central", link: "https://x", datas: ["2026-11-01"], valores: [0.36] });
  assert.equal(csv, "# IPCA (%). Fonte: Banco Central, https://x\ndata;valor\n2026-11-01;0,36\n");
});

test("id só vale se estiver na lista", () => {
  assert.equal(idValido("ibc_br", ["ibc_br"]), true);
  for (const ruim of ["../x", "", null, "__proto__", "IBC_BR"]) assert.equal(idValido(ruim, ["ibc_br"]), false);
});

test("regras em português", () => {
  assert.match(regraEmTexto("sobe"), /maior que a de seis meses antes/);
  assert.match(regraEmTexto("desce"), /menor que a de seis meses antes/);
  assert.match(regraEmTexto("positivo"), /acima de zero/);
});

test("escala transforma unidades em milhares e milhões", () => {
  assert.deepEqual(escala("R$ mil"), { fator: 1e3, unidade: "R$" });
  assert.deepEqual(escala("US$ bilhões"), { fator: 1e9, unidade: "US$" });
  assert.deepEqual(escala("mil unidades, anualizado"), { fator: 1e3, unidade: "unidades, anualizado" });
  assert.deepEqual(escala("% do PIB"), { fator: 1, unidade: "% do PIB" });
});

test("valor com unidade", () => {
  assert.equal(valor(7910949081, "R$ mil"), "R$ 7,91 tri");
  assert.equal(valor(703931, "R$ milhões"), "R$ 703,93 bi");
  assert.equal(valor(1191, "mil unidades, anualizado"), "1,19 mi unidades, anualizado");
  assert.equal(valor(13.75, "% ao ano"), "13,75% ao ano");
  assert.equal(valor(-2.37, "% do PIB"), "−2,37% do PIB");
  assert.equal(valor(181000, "pedidos"), "181.000 pedidos");
  assert.equal(valor(5.7, "R$ por US$"), "R$ 5,70 por US$");
  assert.equal(valor(2930000, "€ milhões, preços constantes"), "€ 2,93 tri, preços constantes");
  assert.equal(valor(null, "%"), "sem dado");
});

test("índice aparece só com o número", () => {
  assert.equal(valor(84.514, "índice"), "84,51");
  assert.equal(valor(120.4, "índice, 2022 = 100"), "120,4");
});

test("marcas do eixo com as mesmas casas decimais", () => {
  assert.deepEqual(marcas([0, 50, 100], "%"), ["0%", "50%", "100%"]);
  assert.deepEqual(marcas([-2.5, 0, 2.5], "% do PIB"), ["−2,5%", "0,0%", "2,5%"]);
  assert.deepEqual(marcas([0, 500000, 1000000], "R$ milhões"), ["0,0 tri", "0,5 tri", "1,0 tri"]);
  assert.deepEqual(marcas([4.95, 5, 5.05], "R$ por US$"), ["4,95", "5,00", "5,05"]);
  assert.deepEqual(marcas([], "%"), []);
});

test("séries de várias colunas ficam na página de juros", () => {
  assert.equal(enderecoDaSerie("curva_br"), "tema.html?t=juros#curvas");
  assert.equal(enderecoDaSerie("bancos_centrais"), "tema.html?t=juros#bancos");
  assert.equal(enderecoDaSerie("ibc_br"), "indicador.html?id=ibc_br");
});

test("a data mostra só o que a frequência permite dizer", () => {
  assert.equal(dataDe("2026-11-01", "mensal"), "nov/2026");
  assert.equal(dataDe("2026-07-01", "trimestral"), "3º tri/2026");
  assert.equal(dataDe("2026-12-18", "diaria"), "18/12/2026");
  assert.equal(dataDe(null, "mensal"), "sem data");
});

test("só os sinais fora da regra geral ganham explicação", () => {
  const fora = "Fora da contagem: a fonte ainda não autorizou a publicação.";
  assert.equal(regraDiferente({ regra: "sobe", publicado: true }), "");
  assert.equal(regraDiferente({ regra: "sobe", publicado: false }), fora);
  assert.equal(regraDiferente({ regra: "desce", publicado: true }), regraEmTexto("desce"));
  assert.equal(regraDiferente({ regra: "positivo", publicado: false }), `${regraEmTexto("positivo")} ${fora}`);
});

test("a visão geral traz só a carta mais recente de cada fundo", () => {
  const c = (gestora, fundo, mes) => ({ gestora, fundo, mes });
  const cartas = [c("Kinea", "Sigma", "2026-12"), c("Kinea", "Atlas", "2026-11"), c("Genoa", "", "2026-11"), c("Kinea", "Sigma", "2026-10")];
  assert.deepEqual(maisRecentes(cartas), cartas.slice(0, 3));
  assert.deepEqual(maisRecentes([]), []);
});
