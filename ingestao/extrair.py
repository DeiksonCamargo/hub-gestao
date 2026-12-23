"""Ingestão crua do Acessórias, da Huggy e do sistema interno para bronze.respostas.

Uma linha por requisição, sem transformar o corpo. Uma falha é gravada, conta no resultado e faz a
próxima carga do recurso partir do mesmo ponto.
"""
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from ingestao.cliente import paginar, para_jsonb

ABERTURA_INICIAL = 60  # dias para trás na primeira carga de solicitações
JANELA_PRAZO = (45, 60)  # dias antes e depois de hoje no filtro de prazo das entregas


@dataclass(frozen=True)
class Config:
    acessorias_url: str
    acessorias_token: str
    huggy_url: str
    huggy_token: str
    interno_url: str
    interno_token: str


class _Carga:
    def __init__(self, bronze, agora):
        self.bronze, self.agora = bronze, agora
        self.id_execucao, self.falhas = uuid.uuid4(), 0

    def baixar(self, sessao, fonte, recurso, url, params, nome, primeira):
        """Grava todas as páginas. Devolve os corpos, ou None se alguma falhou."""
        corpos = []
        for p in paginar(sessao, url, params, nome, primeira):
            self.bronze.gravar(id_execucao=self.id_execucao, fonte=fonte, recurso=recurso, pagina=p.numero,
                               url_requisicao=p.url, status_http=p.status, payload=para_jsonb(p.corpo),
                               referencia_em=self.agora)
            if not p.ok:
                self.falhas += 1
                print(f"FALHA {fonte}/{recurso} página {p.numero}: status {p.status}")
                return None
            corpos.extend(json.loads(p.corpo))
        return corpos

    def concluir(self, fonte, recurso):
        self.bronze.concluir(self.id_execucao, fonte, recurso, self.agora)


def _acessorias(carga, sessao, base):
    def baixar(recurso, alvo, params):
        return carga.baixar(sessao, "acessorias", recurso, f"{base}/{recurso}/{alvo}", params, "Pagina", 1)

    agora, bronze = carga.agora, carga.bronze
    if baixar("departments", "ListAll", {}) is not None:
        carga.concluir("acessorias", "departments")
    empresas = baixar("companies", "ListAll", {})
    if empresas is not None:
        carga.concluir("acessorias", "companies")

    # ListAll só aceita DtLastDH de hoje ou de ontem. Na primeira carga, ou depois de um dia
    # perdido, é preciso passar empresa por empresa.
    ontem = datetime.combine(agora.date() - timedelta(days=1), time())
    ultima = bronze.ultima_carga("acessorias", "deliveries")
    antes, depois = JANELA_PRAZO
    periodo = {"DtInitial": (agora - timedelta(days=antes)).date().isoformat(),
               "DtFinal": (agora + timedelta(days=depois)).date().isoformat(), "config": ""}
    if ultima and ultima >= ontem:
        resultados = [baixar("deliveries", "ListAll/", {**periodo, "DtLastDH": f"{ontem:%Y-%m-%d %H:%M:%S}"})]
    else:
        resultados = [baixar("deliveries", re.sub(r"\D", "", e["Identificador"]) + "/", periodo)
                      for e in empresas or []] or [None]
    if None not in resultados:
        carga.concluir("acessorias", "deliveries")

    ultima = bronze.ultima_carga("acessorias", "requests")
    if ultima:
        filtro = {"SolUltAtIni": ultima.date().isoformat(), "SolUltAtFim": agora.date().isoformat()}
    else:
        filtro = {"SolAberturaIni": (agora - timedelta(days=ABERTURA_INICIAL)).date().isoformat()}
    if baixar("requests", "ListAll", filtro) is not None:
        carga.concluir("acessorias", "requests")


def _huggy(carga, sessao, base):
    # /chats não tem filtro por data na documentação: a varredura é completa.
    for recurso, params in (("departments", {}), ("agents", {}), ("tabulations", {}), ("chats", {})):
        if carga.baixar(sessao, "huggy", recurso, f"{base}/{recurso}", params, "page", 0) is not None:
            carga.concluir("huggy", recurso)


def _interno(carga, sessao, base):
    for recurso, incremental in (("comites", False), ("acoes", True), ("sentimentos", True),
                                 ("processos", True), ("atas", True), ("comentarios", True)):
        ultima = carga.bronze.ultima_carga("interno", recurso) if incremental else None
        params = {"desde": ultima.isoformat()} if ultima else {}
        if carga.baixar(sessao, "interno", recurso, f"{base}/{recurso}", params, "pagina", 0) is not None:
            carga.concluir("interno", recurso)


def executar(bronze, nova_sessao, agora, config):
    """Roda uma carga completa das três fontes. Devolve o número de falhas."""
    carga = _Carga(bronze, agora)
    for funcao, base, token in ((_acessorias, config.acessorias_url, config.acessorias_token),
                                (_huggy, config.huggy_url, config.huggy_token),
                                (_interno, config.interno_url, config.interno_token)):
        with nova_sessao() as sessao:
            sessao.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
            funcao(carga, sessao, base)
    return carga.falhas
