# Painel Econômico

Site público que mostra, lado a lado, para onde apontam os sinais econômicos do Brasil e do mundo: https://gmr-101.github.io/painel-economico/

Os sinais mostram direção; não preveem recessões. Conteúdo informativo: descreve dados econômicos e não é
recomendação de investimento.

## Comandos

| Comando | O que faz |
|---|---|
| `python -m pytest -q` | Roda os testes |
| `python -m painel coletar --fonte bcb` | Busca os dados de uma fonte aprovada |
| `python -m painel construir` | Calcula e gera os arquivos do site |
| `python tools/checar_saida.py` | Procura chaves, e-mails, caminhos pessoais e dados sem licença antes de um envio |
| `node --test tests/*.test.mjs` | Roda os testes das páginas |
| `python -m http.server 8765 --directory site` | Abre o site neste computador, em http://localhost:8765 |

## Rotina

O fluxo `diario` roda todo dia às 09:17 e às 18:43 de São Paulo, com possível atraso do GitHub: testa, busca os dados, calcula e publica. Uma fonte que
falha é tentada de novo e não para as outras; o site mantém o último dado bom e marca o que ficou atrasado.
O GitHub só acusa falha, e avisa por e-mail, quando uma fonte passa dois dias sem coleta boa. Uma série diária sai da contagem
dos sinais 7 dias depois do seu prazo normal de publicação.

## Idioma e moeda

O link aceita `?lang=en` e `?moeda=usd`. Os textos em inglês ficam em `site/textos/en.json`, com o texto em português como chave;
os testes impedem que um texto saia sem tradução. Em dólar, cada mês usa o dólar médio do próprio mês. Os sinais não mudam com a moeda.

## Cartas das gestoras

Cada carta é uma ficha em `cartas/`, nos dois idiomas. O texto é próprio, curto e sem citações, com link para o original. `painel/cartas.py`
recusa ficha incompleta. Quando a carta não trata do Brasil ou do mundo, o lado fica como `sem_opiniao`. O PDF da carta nunca entra no repositório, e as cartas não entram nos sinais.

## Dados e licenças

Cada série tem fonte, licença e atribuição em `config/catalogo.json`. Séries sem autorização confirmada não são
publicadas. O código usa a licença MIT; uPlot é MIT e a fonte Inter é OFL.
