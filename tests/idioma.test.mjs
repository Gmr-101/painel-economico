import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { t, atribuicao, usar } from "../site/js/idioma.js";
import { data, dataDe, direcao, marcas, mes, numero, valor } from "../site/js/formato.js";
import { naMoeda, paraCsv, regraEmTexto } from "../site/js/calculo.js";

const en = JSON.parse(readFileSync("site/textos/en.json", "utf8"));
const emIngles = (nome, f) => test(nome, () => { usar("en", en); try { f(); } finally { usar("pt"); } });

test("em português o texto fica como está e recebe os valores", () => {
  assert.equal(t("{n} de {v} sinais melhorando", { n: 5, v: 8 }), "5 de 8 sinais melhorando");
});

emIngles("textos em inglês, e o que faltar aparece em português", () => {
  assert.equal(t("{n} de {v} sinais melhorando", { n: 5, v: 8 }), "5 of 8 signals improving");
  assert.equal(t("texto sem tradução"), "texto sem tradução");
  assert.equal(t("constructor"), "constructor");
  assert.equal(direcao(1).texto, "improving");
  assert.match(regraEmTexto("desce"), /lower than six months earlier/);
});

emIngles("números e datas em inglês, sem data ambígua", () => {
  assert.equal(numero(-1234.5, 1), "−1,234.5");
  assert.equal(numero(null), "no data");
  assert.equal(data("2026-12-01"), "Dec 1, 2026");
  assert.equal(data(null), "no date");
  assert.equal(mes("2026-10"), "Oct 2026");
  assert.equal(dataDe("2026-07-01", "trimestral"), "Q3 2026");
});

emIngles("valores com unidade em inglês", () => {
  assert.equal(valor(7910949081, "R$ mil"), "R$ 7.91T");
  assert.equal(valor(1455561.08, "US$ milhões"), "US$ 1.46T");
  assert.equal(valor(1191, "mil unidades, anualizado"), "1.19M units, annualized");
  assert.equal(valor(13.75, "% ao ano"), "13.75% a year");
  assert.equal(valor(2930000, "€ milhões, preços constantes"), "€ 2.93T, constant prices");
  assert.equal(valor(5.7, "R$ por US$"), "R$ 5.70 per US$");
  assert.equal(valor(84.514, "índice em US$"), "84.51");
  assert.deepEqual(marcas([0, 500000], "US$ milhões"), ["0B", "500B"]);
});

const reais = { id: "credito_total", nome: "Saldo de crédito", unidade: "R$ milhões", atribuicao: "Banco Central do Brasil, SGS 20539",
  link: "https://x", datas: ["2026-09-01", "2026-10-01"], valores: [10, 12.5], ultima: "2026-10-01",
  usd: { unidade: "US$ milhões", datas: ["2026-09-01"], valores: [2.5], ultima: "2026-09-01" } };

test("a moeda troca valores, unidade e última data, e só onde há dólar", () => {
  const s = naMoeda(reais, "usd");
  assert.deepEqual([s.unidade, s.datas, s.valores, s.ultima, s.convertida], ["US$ milhões", ["2026-09-01"], [2.5], "2026-09-01", true]);
  assert.equal(naMoeda(reais, "brl"), reais);
  const selic = { id: "cdi", unidade: "% ao ano" };
  assert.equal(naMoeda(selic, "usd"), selic);
});

emIngles("csv em inglês usa vírgula entre colunas e ponto decimal", () => {
  assert.equal(paraCsv(naMoeda(reais, "usd")),
    "# Outstanding credit (US$ million). Source: Central Bank of Brazil, SGS 20539, https://x\ndate,value\n2026-09-01,2.5\n");
});

emIngles("toda atribuição fica em inglês", () => {
  const nomes = JSON.parse(readFileSync("config/catalogo.json", "utf8")).map((s) => atribuicao(s.atribuicao));
  for (const n of nomes) assert.doesNotMatch(n, /Banco|série|conjunto|tabela|Departamento|diferença|OCDE/, n);
  assert.ok(nomes.includes("Eurostat, dataset namq_10_gdp"));
});
