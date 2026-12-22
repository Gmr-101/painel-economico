import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const codigo = readFileSync("site/js/topo.js", "utf8");

/** Abre uma página de mentira e devolve os botões para clicar. */
function abrir({ busca = "", guardado = {}, escuro = false, bloqueado = false } = {}) {
  const ouvintes = {};
  const botao = (dados = {}) => ({ dataset: dados, atributos: {}, setAttribute(k, v) { this.atributos[k] = v; }, addEventListener(_, f) { this.clicar = f; } });
  const raiz = { dataset: {}, lang: "pt-BR" };
  const cor = botao();
  const grupos = { idioma: ["pt", "en"].map((v) => botao({ valor: v })), moeda: ["brl", "usd"].map((v) => botao({ valor: v })) };
  const p = { raiz, cor, ...grupos, guardado, recarregou: 0, endereco: null, eventos: [] };
  const sistema = { matches: escuro, addEventListener: (_, f) => { p.mudarSistema = (v) => { sistema.matches = v; f(); }; } };
  vm.runInNewContext(codigo, {
    URLSearchParams, setTimeout() {}, Event: class { constructor(n) { this.type = n; } },
    localStorage: { getItem: (k) => { if (bloqueado) throw new Error(); return guardado[k] ?? null; }, setItem: (k, v) => { if (bloqueado) throw new Error(); guardado[k] = v; }, removeItem: (k) => { delete guardado[k]; } },
    matchMedia: () => sistema, history: { replaceState: (a, b, u) => { p.endereco = u; } },
    location: { search: busca, pathname: "/tema.html", hash: "#curvas", reload: () => { p.recarregou += 1; } },
    document: { documentElement: raiz, addEventListener: (n, f) => { ouvintes[n] = f; }, dispatchEvent: (e) => p.eventos.push(e.type),
      getElementById: () => cor, querySelectorAll: (s) => grupos[s.match(/data-opcao="(\w+)"/)[1]] },
  });
  ouvintes.DOMContentLoaded();
  return p;
}

test("começa em português e em reais", () => {
  const p = abrir();
  assert.deepEqual([p.raiz.dataset.idioma, p.raiz.dataset.moeda, p.raiz.lang], ["pt", "brl", "pt-BR"]);
  assert.equal(p.idioma[0].atributos["aria-pressed"], "true");
  assert.equal(p.moeda[1].atributos["aria-pressed"], "false");
});

test("o link escolhe idioma e moeda e a escolha fica guardada", () => {
  const p = abrir({ busca: "?t=juros&lang=en&moeda=usd" });
  assert.deepEqual([p.raiz.dataset.idioma, p.raiz.dataset.moeda, p.raiz.lang], ["en", "usd", "en"]);
  assert.deepEqual([p.guardado.idioma, p.guardado.moeda], ["en", "usd"]);
});

test("valor desconhecido no link ou guardado não muda nada", () => {
  const p = abrir({ busca: "?lang=<b>&moeda=eur", guardado: { idioma: "xx" } });
  assert.deepEqual([p.raiz.dataset.idioma, p.raiz.dataset.moeda], ["pt", "brl"]);
});

test("o clique guarda, atualiza o link sem perder o tema e recarrega", () => {
  const p = abrir({ busca: "?t=juros" });
  p.moeda[1].clicar();
  assert.equal(p.guardado.moeda, "usd");
  assert.equal(p.endereco, "/tema.html?t=juros&lang=pt&moeda=usd#curvas");
  assert.equal(p.recarregou, 1);
  p.idioma[0].clicar();
  assert.equal(p.recarregou, 1, "clicar na opção já ativa não recarrega");
});

test("sem armazenamento o link ainda funciona", () => {
  const p = abrir({ busca: "?lang=en", bloqueado: true });
  assert.equal(p.raiz.dataset.idioma, "en");
});

test("o ícone troca claro e escuro e diz o que faz", () => {
  const p = abrir({ escuro: true });
  assert.equal(p.raiz.dataset.cor, "escuro");
  assert.equal(p.cor.atributos["aria-label"], "Mudar para o modo claro");
  p.cor.clicar();
  assert.equal(p.raiz.dataset.cor, "claro");
  assert.equal(p.guardado.cor, "claro");
  assert.equal(p.cor.atributos["aria-label"], "Mudar para o modo escuro");
  assert.deepEqual(p.eventos, ["cor"]);
  p.cor.clicar();
  assert.equal(p.guardado.cor, undefined, "igual ao sistema: volta a seguir o sistema");
  p.mudarSistema(false);
  assert.equal(p.raiz.dataset.cor, "claro");
});

test("a escolha antiga do leitor continua valendo e o ícone fala inglês", () => {
  const p = abrir({ guardado: { cor: "escuro", idioma: "en" } });
  assert.equal(p.raiz.dataset.cor, "escuro");
  assert.equal(p.cor.atributos["aria-label"], "Switch to light mode");
  p.mudarSistema(false);
  assert.equal(p.raiz.dataset.cor, "escuro");
});
