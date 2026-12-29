import io
import urllib.error
from email.message import Message

import pytest

from painel import rede
from painel.rede import FalhaDeRede, Recusado, buscar

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"


class Resposta(io.BytesIO):
    status = 200


@pytest.fixture
def servidor(monkeypatch):
    """Troca só o ponto que abre a conexão; todo o resto do módulo é o real."""
    chamadas, roteiro = [], []

    def abrir(pedido, timeout):
        chamadas.append(pedido)
        passo = roteiro.pop(0)
        if isinstance(passo, Exception):
            raise passo
        return Resposta(passo)

    monkeypatch.setattr(rede, "_abrir", abrir)
    monkeypatch.setattr(rede, "_esperar", lambda s: None)
    return chamadas, roteiro


def erro(codigo, destino=None):
    cab = Message()
    if destino:
        cab["Location"] = destino
    return urllib.error.HTTPError(URL, codigo, "x", cab, io.BytesIO(b""))


@pytest.mark.parametrize("url", [
    "https://exemplo.com/x",
    "http://api.bcb.gov.br/dados/serie/1",
    "https://api.bcb.gov.br/outro",
    "https://api.bcb.gov.br.exemplo.com/dados/serie/1",
    "https://api.bcb.gov.br" + "@" + "exemplo.com/dados/serie/1",
    "https://api.bcb.gov.br:8443/dados/serie/1",
    "https://api.bcb.gov.br/dados/serie/../../outro",
    "https://api.bcb.gov.br/dados/serie/%2e%2e/%2e%2e/outro",
])
def test_recusa_fora_da_lista(servidor, url):
    with pytest.raises(Recusado):
        buscar(url)
    assert servidor[0] == []


def test_pedido_simples(servidor):
    chamadas, roteiro = servidor
    roteiro.append(b"[]")
    assert buscar(URL, {"formato": "json"}, {"Accept": "text/csv"}) == b"[]"
    p = chamadas[0]
    assert p.get_method() == "GET"
    assert p.full_url == URL + "?formato=json"
    assert p.get_header("User-agent") == "painel-economico"
    assert p.get_header("Accept") == "text/csv"


def test_espaco_vira_porcento_20(servidor):
    chamadas, roteiro = servidor
    roteiro.append(b"[]")
    buscar(URL, {"$filter": "Indicador eq 'IPCA'"})
    assert "%20eq%20" in chamadas[0].full_url


def test_recusa_redirecionamento_para_outro_host(servidor):
    servidor[1].append(erro(302, "https://exemplo.com/x"))
    with pytest.raises(Recusado):
        buscar(URL)


def test_segue_redirecionamento_aprovado(servidor):
    chamadas, roteiro = servidor
    roteiro += [erro(301, "/dados/serie/novo"), b"ok"]
    assert buscar(URL) == b"ok"
    assert chamadas[1].full_url == "https://api.bcb.gov.br/dados/serie/novo"


def test_tenta_de_novo_e_desiste(servidor):
    chamadas, roteiro = servidor
    roteiro += [erro(503), erro(503), erro(503)]
    with pytest.raises(FalhaDeRede):
        buscar(URL)
    assert len(chamadas) == 3


def test_recupera_na_segunda(servidor):
    servidor[1].extend([TimeoutError(), b"ok"])
    assert buscar(URL) == b"ok"


def test_erro_definitivo_nao_repete(servidor):
    chamadas, roteiro = servidor
    roteiro.append(erro(404))
    with pytest.raises(FalhaDeRede):
        buscar(URL)
    assert len(chamadas) == 1


def test_resposta_304_tem_erro_proprio_e_nao_repete_o_mesmo_endereco(servidor):
    chamadas, roteiro = servidor
    roteiro.append(erro(304))
    with pytest.raises(rede.SemConteudo, match="HTTP 304"):
        buscar(URL)
    assert len(chamadas) == 1


def test_erro_nao_mostra_chave(servidor):
    servidor[1].append(erro(400))
    with pytest.raises(FalhaDeRede) as e:
        buscar("https://api.bcb.gov.br/dados/serie/1", {"chave": "segredo", "id": "X"})
    assert "segredo" not in str(e.value)
    assert e.value.__cause__ is None and e.value.__suppress_context__


def test_limite_de_tamanho(servidor, monkeypatch):
    monkeypatch.setattr(rede, "LIMITE", 10)
    servidor[1].append(b"x" * 11)
    with pytest.raises(FalhaDeRede):
        buscar(URL)


def test_redirecionamento_recusado_nao_repete_o_destino(servidor):
    servidor[1].append(erro(302, "https://exemplo.com/texto-de-fora/" + "ab12" * 8))
    with pytest.raises(Recusado) as e:
        buscar(URL)
    assert str(e.value) == "api.bcb.gov.br: redirecionamento recusado"


def test_memoria_pede_cada_endereco_uma_vez(servidor):
    """Seis séries do Tesouro dos EUA saem do mesmo arquivo; a memória evita baixá-lo seis vezes."""
    from concurrent.futures import ThreadPoolExecutor
    chamadas, roteiro = servidor
    roteiro += [b"um", b"dois"]
    b = rede.com_memoria()
    with ThreadPoolExecutor(4) as g:
        assert list(g.map(lambda _: b(URL, {"a": "1"}), range(8))) == [b"um"] * 8
    assert b(URL, {"a": "2"}) == b"dois" and len(chamadas) == 2


def test_memoria_nao_guarda_falha(servidor):
    servidor[1].extend([erro(404), b"ok"])
    b = rede.com_memoria()
    with pytest.raises(FalhaDeRede):
        b(URL)
    assert b(URL) == b"ok"


@pytest.mark.parametrize("url", ["https://api.stlouisfed.org/fred/series/observations",
                                 "https://www.census.gov/outra", "https://www.worldbank.org/en/outra"])
def test_fora_do_que_foi_aprovado(servidor, url):
    with pytest.raises(Recusado):
        buscar(url)
