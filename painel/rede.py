"""O único lugar do projeto que abre uma conexão. Recusa tudo o que não está em config/permitidos.json."""

import http.client
import json
import posixpath
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, unquote, urlencode, urljoin, urlsplit

LIMITE = 40 * 1024 * 1024
TEMPO = 60
ESPERAS = (2, 6)
PERMITIDOS = json.loads((Path(__file__).parent.parent / "config" / "permitidos.json").read_text(encoding="utf-8"))
_vez_do_bcb = threading.BoundedSemaphore(2)  # o BCB falha com muitos pedidos ao mesmo tempo


class Recusado(Exception):
    """Endereço fora da lista aprovada pelo titular."""


class FalhaDeRede(Exception):
    """A fonte não respondeu como deveria. A mensagem nunca traz os parâmetros do pedido."""


class SemConteudo(FalhaDeRede):
    """HTTP 304: "nada mudou", sem os dados. Repetir o mesmo endereço traz o mesmo vazio."""


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_abridor = urllib.request.build_opener(_SemRedirecionar)


def _abrir(pedido, timeout):
    return _abridor.open(pedido, timeout=timeout)


_esperar = time.sleep


def _conferir(url: str) -> str:
    """Devolve o host quando o endereço está aprovado."""
    p = urlsplit(url)
    caminho = unquote(p.path)
    if p.scheme == "https" and p.netloc == p.hostname and posixpath.normpath(caminho) == caminho.rstrip("/"):
        for ok in PERMITIDOS:
            if p.hostname == ok["host"] and caminho.startswith(ok["caminho"]):
                return p.hostname
    raise Recusado(f"endereço não aprovado: {p.scheme}://{p.hostname}{p.path}")


def buscar(url: str, params: dict[str, str] | None = None, cabecalhos: dict[str, str] | None = None) -> bytes:
    host = _conferir(url)
    completo = url + ("?" + urlencode(params, quote_via=quote) if params else "")
    if host.endswith("bcb.gov.br"):
        with _vez_do_bcb:
            return _tentar(completo, cabecalhos or {})
    return _tentar(completo, cabecalhos or {})


def com_memoria():
    """Um `buscar` que pede cada endereço uma vez só, para séries que saem do mesmo arquivo."""
    respostas, travas, geral = {}, {}, threading.Lock()

    def uma_vez(url: str, params: dict[str, str] | None = None, cabecalhos: dict[str, str] | None = None) -> bytes:
        pedido = (url, tuple((params or {}).items()), tuple((cabecalhos or {}).items()))
        with geral:
            trava = travas.setdefault(pedido, threading.Lock())
        with trava:
            if pedido not in respostas:
                respostas[pedido] = buscar(url, params, cabecalhos)
            return respostas[pedido]

    return uma_vez


def _tentar(url: str, cabecalhos: dict[str, str]) -> bytes:
    motivo = ""
    saltos = tentativa = 0
    while tentativa <= len(ESPERAS):
        host = _conferir(url)
        pedido = urllib.request.Request(url, headers={"User-Agent": "painel-economico", **cabecalhos}, method="GET")
        try:
            with _abrir(pedido, TEMPO) as resposta:
                corpo = resposta.read(LIMITE + 1)
            if len(corpo) > LIMITE:
                raise FalhaDeRede(f"{host}: resposta maior que o limite")
            return corpo
        except urllib.error.HTTPError as e:
            destino = e.headers.get("Location") if e.code in (301, 302, 303, 307, 308) else None
            if destino:
                saltos += 1
                if saltos > 3:
                    raise FalhaDeRede(f"{host}: redirecionamentos demais") from None
                novo = urljoin(url, destino)
                try:
                    _conferir(novo)
                except Recusado:  # o destino é texto de fora: não vai para a mensagem
                    raise Recusado(f"{host}: redirecionamento recusado") from None
                url = novo
                continue
            motivo = f"HTTP {e.code}"
            if e.code == 304:
                raise SemConteudo(f"{host}: {motivo}") from None
            if e.code != 429 and e.code < 500:
                raise FalhaDeRede(f"{host}: {motivo}") from None
        except (OSError, http.client.HTTPException) as e:
            motivo = type(e).__name__
        if tentativa < len(ESPERAS):
            _esperar(ESPERAS[tentativa])
        tentativa += 1
    raise FalhaDeRede(f"{host}: {motivo} após {tentativa} tentativas") from None
