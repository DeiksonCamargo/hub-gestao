"""Chamadas HTTP com novas tentativas e paginação até a lista vazia."""
import json
import time
from dataclasses import dataclass
from urllib.parse import urlencode

ESPERA_LIMITE = 20  # segundos após um 429; 4 esperas cobrem a janela de um minuto


@dataclass(frozen=True)
class Pagina:
    numero: int
    url: str
    status: int | None
    corpo: str | None
    ok: bool


def _json(texto):
    try:
        return True, json.loads(texto)
    except (TypeError, ValueError):
        return False, None


def buscar(sessao, url, tentativas=5, esperar=time.sleep):
    """Devolve (status, corpo) da última tentativa; (None, None) se não houve resposta.

    Repete em falha de rede, 429, 5xx e 200 cujo corpo não é JSON.
    """
    status, corpo = None, None
    for n in range(tentativas):
        try:
            resposta = sessao.get(url, timeout=60)
            status, corpo = resposta.status_code, resposta.text
        except OSError:  # requests.RequestException herda de OSError
            status, corpo = None, None
        else:
            if not (status == 429 or status >= 500 or (status == 200 and not _json(corpo)[0])):
                break
        if n < tentativas - 1:
            esperar(ESPERA_LIMITE if status == 429 else 2 ** (n + 1))
    return status, corpo


def sucesso(status, corpo):
    """O Acessórias responde erro de negócio com HTTP 200 e {"Erro": ...}."""
    valido, dados = _json(corpo)
    return status == 200 and valido and not (isinstance(dados, dict) and "Erro" in dados)


def paginar(sessao, url, params, nome, primeira):
    """Gera uma Pagina por requisição, até a lista vazia ou a primeira falha."""
    numero = primeira
    while True:
        completa = f"{url}?{urlencode({**params, nome: numero})}"
        status, corpo = buscar(sessao, completa)
        ok = sucesso(status, corpo)
        yield Pagina(numero, completa, status, corpo, ok)
        if not ok or _json(corpo)[1] == []:
            return
        numero += 1


def para_jsonb(corpo):
    """JSON segue como veio; qualquer outro texto é guardado como string JSON."""
    if not corpo:
        return None
    return corpo if _json(corpo)[0] else json.dumps(corpo)
