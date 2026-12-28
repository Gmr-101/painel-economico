import { enderecoDaSerie } from "./calculo.js";
import { LADOS, el, falhou, ler } from "./dados.js";
import { data, direcao, mes, valor } from "./formato.js";
import { linha, mini } from "./grafico.js";
import { t } from "./idioma.js";

const PRESSAO = { sobe: ["↑", t("mais pressão"), "d-1"], desce: ["↓", t("menos pressão"), "d1"], estavel: ["→", t("estável"), "d0"] };
const porId = (id) => document.getElementById(id);

function seta(s, texto, classe) {
  return el("span", { classe: `direcao ${classe}` }, el("span", { classe: "seta", "aria-hidden": "true" }, s), texto);
}

function doSinal(s) {
  if (!s.publicado) return seta("·", t("não publicado"), "dx");
  if (s.atrasado) return seta("·", t("atrasado"), "dx");
  const d = direcao(s.direcao);
  return seta(d.seta, d.texto, s.direcao === null ? "dx" : `d${s.direcao}`);
}

function resumo(lado, r) {
  return el("div", { classe: "lado" },
    el("h2", {}, LADOS[lado]),
    el("p", { classe: "frase" }, t(r.resumo)),
    el("p", { classe: "contagem" }, t("{n} de {v} sinais melhorando", { n: r.melhorando, v: r.validos }),
      r.parcial ? el("span", { classe: "nota" }, ` · ${t("mês parcial")}`) : null));
}

function medida(nome, link, direita, nota) {
  return el("li", { classe: "medida" },
    el("div", {}, el("a", { href: enderecoDaSerie(link) }, nome), el("div", { classe: "nota" }, nota)),
    el("div", { classe: "direita" }, direita));
}

function detalhes(lado, r) {
  const h = r.historico;
  return el("div", { classe: "lado" },
    el("h2", {}, LADOS[lado]),
    el("h3", {}, t("Agora")),
    el("ul", { classe: "lista" }, r.fatos.map((f) =>
      medida(t(f.nome), f.serie, valor(f.valor, f.unidade), mes(f.data) + (f.atrasado ? ` · ${t("atrasado")}` : "")))),
    el("h3", {}, t("Sinais")),
    el("ul", { classe: "lista" }, r.sinais.map((s) => el("li", { classe: "sinal" },
      el("div", {}, el("a", { href: enderecoDaSerie(s.series[0]) }, t(s.nome)),
        el("div", { classe: "nota" }, s.publicado ? mes(s.data) : t("aguardando autorização da fonte"))),
      mini(s.mini), doSinal(s)))),
    el("h3", {}, t("Sinais melhorando ao longo do tempo")),
    linha({ nome: t("Parcela de sinais melhorando, {lado}", { lado: LADOS[lado] }), datas: h.map((x) => `${x[0]}-01`),
      valores: h.map((x) => (x[1] / x[3]) * 100), unidade: "%", limites: [0, 100] }),
    el("h3", {}, t("Pressões")),
    el("ul", { classe: "lista" }, r.pressoes.map((p) => {
      const [s, texto, c] = p.atrasado ? ["·", t("atrasado"), "dx"] : PRESSAO[p.seta] ?? ["·", t("sem dado"), "dx"];
      return medida(t(p.nome), p.series[0], [el("div", {}, valor(p.valor, p.unidade)), seta(s, texto, c)], t("{mes} · contra {n} meses antes", { mes: mes(p.data), n: p.meses }));
    })));
}

try {
  const d = await ler("inicio");
  porId("atualizado").textContent = t("Atualizado em {data}", { data: data(d.atualizado) });
  if (d.falhas.length) {
    porId("atualizado").after(el("p", { classe: "nota", role: "status" }, t("Coleta com falha, com os últimos dados bons no lugar:"), " ",
      d.falhas.map((f) => (f.series === 1
        ? t("{fonte}, 1 indicador, última coleta {data}", { fonte: t(f.fonte), data: data(f.desde) })
        : t("{fonte}, {n} indicadores, última coleta {data}", { fonte: t(f.fonte), n: f.series, data: data(f.desde) }))).join("; "), "."));
  }
  const lados = Object.keys(LADOS);
  porId("resumos").replaceChildren(...lados.map((l) => resumo(l, d.regioes[l])));
  porId("detalhes").replaceChildren(...lados.map((l) => detalhes(l, d.regioes[l])));
  document.dispatchEvent(new Event("cor"));
  porId("canais").replaceChildren(...d.canais.map((c) => el("div", {},
    el("h3", {}, t(c.nome)), el("p", { classe: "numero" }, valor(c.valor, c.unidade)), el("p", { classe: "nota" }, mes(c.data) + (c.parcial ? ` · ${t("mês parcial")}` : "")), mini(c.mini))));
} catch (e) {
  falhou(porId("resumos"), e);
  porId("atualizado").textContent = "";
}
