import test from "node:test";
import assert from "node:assert/strict";

class No {
  constructor(marca) { this.marca = marca; this.filhos = []; this.atributos = {}; }
  append(...f) { this.filhos.push(...f); }
  setAttribute(k, v) { this.atributos[k] = v; }
  addEventListener() {}
}
globalThis.document = { createElement: (m) => new No(m) };
const { el } = await import("../site/js/dados.js");

test("listas dentro de listas viram elementos, não texto", () => {
  const p = el("p", {}, "a");
  const e = el("div", {}, [el("h2"), [p, [null, "b"]]], false);
  assert.equal(e.filhos.length, 3);
  assert.equal(e.filhos[1], p);
  assert.equal(e.filhos[2], "b");
});

test("texto vindo dos dados nunca vira HTML", () => {
  assert.deepEqual(el("p", {}, "<img src=x onerror=alert(1)>").filhos, ["<img src=x onerror=alert(1)>"]);
});
