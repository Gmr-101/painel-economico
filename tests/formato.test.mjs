import test from "node:test";
import assert from "node:assert/strict";
import { numero, data, mes, direcao, rotuloDaUnidade } from "../site/js/formato.js";

test("número em português, com sinal de menos verdadeiro", () => {
  assert.equal(numero(-0.84, 1), "−0,8");
  assert.equal(numero(1234567.5, 0), "1.234.568");
  assert.equal(numero(-0.04, 1), "0,0");
  assert.equal(numero(null, 1), "sem dado");
});

test("datas", () => {
  assert.equal(data("2026-12-21"), "21/12/2026");
  assert.equal(mes("2026-10"), "out/2026");
  assert.equal(mes(null), "sem data");
});

test("direção tem seta e palavra", () => {
  assert.deepEqual(direcao(1), { seta: "↑", texto: "melhorando" });
  assert.deepEqual(direcao(0), { seta: "→", texto: "estável" });
  assert.deepEqual(direcao(-1), { seta: "↓", texto: "piorando" });
  assert.deepEqual(direcao(null), { seta: "·", texto: "sem dado" });
});

test("a unidade escrita combina com o valor já encurtado", () => {
  assert.equal(rotuloDaUnidade("R$ mil"), "R$");
  assert.equal(rotuloDaUnidade("US$ milhões"), "US$");
  assert.equal(rotuloDaUnidade("mil unidades, anualizado"), "unidades, anualizado");
  assert.equal(rotuloDaUnidade("€ milhões, preços constantes"), "€, preços constantes");
  assert.equal(rotuloDaUnidade("índice, 2022 = 100"), "índice, 2022 = 100");
});
