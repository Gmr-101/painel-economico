import { enderecoDaSerie } from "./calculo.js";
import { LADOS, el, falhou, ler } from "./dados.js";
import { data, direcao, mes, valor } from "./formato.js";
import { linha, mini } from "./grafico.js";

const PRESSAO = { sobe: ["↑", "mais pressão", "d-1"], desce: ["↓", "menos pressão", "d1"], estavel: ["→", "estável", "d0"] };
const porId = (id) => document.getElementById(id);

function seta(s, texto, classe) {
  return el("span", { classe: `direcao ${classe}` }, el("span", { classe: "seta", "aria-hidden": "true" }, s), texto);
}

function doSinal(s) {
  if (!s.publicado) return seta("·", "não publicado", "dx");
  if (s.atrasado) return seta("·", "atrasado", "dx");
  const d = direcao(s.direcao);
  return seta(d.seta, d.texto, s.direcao === null ? "dx" : `d${s.direcao}`);
}

function resumo(lado, r) {
  return el("div", { classe: "lado" },
    el("h2", {}, LADOS[lado]),
    el("p", { classe: "frase" }, r.resumo),
    el("p", { classe: "contagem" }, `${r.melhorando} de ${r.validos} sinais melhorando`,
      r.parcial ? el("span", { classe: "nota" }, " · mês parcial") : null));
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
    el("h3", {}, "Agora"),
    el("ul", { classe: "lista" }, r.fatos.map((f) =>
      medida(f.nome, f.serie, valor(f.valor, f.unidade), mes(f.data) + (f.atrasado ? " · atrasado" : "")))),
    el("h3", {}, "Sinais"),
    el("ul", { classe: "lista" }, r.sinais.map((s) => el("li", { classe: "sinal" },
      el("div", {}, el("a", { href: enderecoDaSerie(s.series[0]) }, s.nome),
        el("div", { classe: "nota" }, s.publicado ? mes(s.data) : "aguardando autorização da fonte")),
      mini(s.mini), doSinal(s)))),
    el("h3", {}, "Sinais melhorando ao longo do tempo"),
    linha({ nome: `Parcela de sinais melhorando, ${LADOS[lado]}`, datas: h.map((x) => `${x[0]}-01`),
      valores: h.map((x) => (x[1] / x[3]) * 100), unidade: "%", limites: [0, 100] }),
    el("h3", {}, "Pressões"),
    el("ul", { classe: "lista" }, r.pressoes.map((p) => {
      const [s, t, c] = p.atrasado ? ["·", "atrasado", "dx"] : PRESSAO[p.seta] ?? ["·", "sem dado", "dx"];
      return medida(p.nome, p.series[0], [el("div", {}, valor(p.valor, p.unidade)), seta(s, t, c)], `${mes(p.data)} · contra ${p.meses} meses antes`);
    })));
}

try {
  const d = await ler("inicio");
  porId("atualizado").textContent = `Atualizado em ${data(d.atualizado)}`;
  if (d.falhas.length) {
    porId("atualizado").after(el("p", { classe: "nota", role: "status" }, "Coleta com falha, com os últimos dados bons no lugar: ",
      d.falhas.map((f) => `${f.fonte}, ${f.series} ${f.series === 1 ? "indicador" : "indicadores"}, última coleta ${data(f.desde)}`).join("; "), "."));
  }
  const lados = Object.keys(LADOS);
  porId("resumos").replaceChildren(...lados.map((l) => resumo(l, d.regioes[l])));
  porId("detalhes").replaceChildren(...lados.map((l) => detalhes(l, d.regioes[l])));
  document.dispatchEvent(new Event("cor"));
  porId("canais").replaceChildren(...d.canais.map((c) => el("div", {},
    el("h3", {}, c.nome), el("p", { classe: "numero" }, valor(c.valor, c.unidade)), el("p", { classe: "nota" }, mes(c.data)), mini(c.mini))));
} catch (e) {
  falhou(porId("resumos"), e);
  porId("atualizado").textContent = "";
}
