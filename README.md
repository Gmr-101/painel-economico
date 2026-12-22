# Painel Econômico

Site público que mostra, lado a lado, para onde apontam os sinais econômicos do Brasil e do mundo.

Os sinais mostram direção; não preveem recessões. Conteúdo informativo: descreve dados econômicos e não é
recomendação de investimento.

## Comandos

| Comando | O que faz |
|---|---|
| `python -m pytest -q` | Roda os testes |
| `python -m painel coletar --fonte bcb` | Busca os dados de uma fonte aprovada |
| `python -m painel construir` | Calcula e gera os arquivos do site |
| `python tools/checar_saida.py` | Procura chaves, e-mails e caminhos pessoais antes de um envio |
