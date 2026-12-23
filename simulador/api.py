"""API simulada do Acessórias, da Huggy e de um sistema interno inventado, com biblioteca padrão.

Responde o estado dos itens no instante `agora`. O que a documentação não define está listado em
docs/decisoes/0001-fontes-simuladas.md.
"""
import json
import re
import threading
import time
from collections import deque
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from simulador.gerador import DEPARTAMENTOS, DEPARTAMENTOS_CHAT, TABULACOES

TOKEN = "token-simulado"


def _iso(momento):
    return momento.strftime("%Y-%m-%d %H:%M:%S") if momento else None


def _br(momento, formato="%d/%m/%Y %H:%M:%S"):
    return momento.strftime(formato) if momento else ""


def _momento(texto):
    return datetime.fromisoformat(texto) if texto else None


def _pagina(itens, numero, tamanho):
    return itens[numero * tamanho:(numero + 1) * tamanho]


class Erro(Exception):
    """Erro de negócio do Acessórias: HTTP 200 com {"Erro": ...}."""


class Simulador:
    def __init__(self, dados, limite_por_minuto=100, cronometro=time.monotonic):
        self.dados, self.limite, self.cronometro = dados, limite_por_minuto, cronometro
        self.agora = datetime(2026, 10, 4, 18)
        self._chamadas = deque()
        self._vistos = {}  # estados já calculados no instante atual, por lista
        self._empresas = {e["id"]: e for e in dados.empresas}
        self._pessoas = {p["nome"]: p for p in dados.pessoas}
        self._agentes = {p["agente_id"]: p for p in dados.pessoas}
        self._departamentos = {d["id"]: d["nome"] for d in DEPARTAMENTOS}

    def responder(self, metodo, caminho, query, cabecalhos):
        """Devolve (status, corpo). Corpo None significa resposta sem corpo."""
        autorizado = cabecalhos.get("Authorization") == f"Bearer {TOKEN}"
        if caminho.startswith("/acessorias/"):
            if not autorizado:
                return 401, {"Erro": "Token inválido."}
            if self._estourou():
                return 429, None
            try:
                return self._acessorias(metodo, caminho.removeprefix("/acessorias").rstrip("/"), query)
            except (Erro, ValueError) as erro:
                return 200, {"Erro": str(erro)}
        if caminho.startswith("/huggy/v3/"):
            if not autorizado:
                return 401, {"reason": "Unauthorized"}
            return self._huggy(metodo, caminho.removeprefix("/huggy/v3").rstrip("/"), query)
        if caminho.startswith("/interno/v1/"):
            if not autorizado:
                return 401, {"erro": "não autorizado"}
            return self._interno(metodo, caminho.removeprefix("/interno/v1").rstrip("/"), query)
        return 404, None

    def _estourou(self):
        if not self.limite:
            return False
        agora = self.cronometro()
        while self._chamadas and agora - self._chamadas[0] >= 60:
            self._chamadas.popleft()
        if len(self._chamadas) >= self.limite:
            return True
        self._chamadas.append(agora)
        return False

    def _estados(self, itens):
        """Todas as páginas de uma carga leem o mesmo instante: calcula uma vez por instante."""
        instante, estados = self._vistos.get(id(itens), (None, None))
        if instante != self.agora:
            instante, estados = self.agora, [e for e in (i.estado(self.agora) for i in itens) if e]
            self._vistos[id(itens)] = (instante, estados)
        return estados

    # ---------- Acessórias ----------
    def _acessorias(self, metodo, caminho, q):
        partes = caminho.strip("/").split("/")
        rotas = {"companies": self._companies, "departments": self._departments,
                 "deliveries": self._deliveries, "requests": self._requests}
        if metodo != "GET" or len(partes) != 2 or partes[0] not in rotas:
            return 404, None
        numero = int(q.get("Pagina") or 1) - 1
        return 200, rotas[partes[0]](partes[1], q, numero)

    def _companies(self, ident, _q, numero):
        return _pagina([{
            "ID": str(e["id"]), "Identificador": e["cnpj"], "Razao": e["razao"], "Fantasia": e["fantasia"],
            "Status": "Ativa", "Telefone": "", "UF": e["uf"], "ClienteDesde": e["cadastro"].isoformat(),
            "ClienteAte": "0000-00-00", "Honorario": "0.00", "DataDoCadastro": e["cadastro"].isoformat(),
            "DtLastDH": _br(datetime.combine(e["cadastro"], datetime.min.time())), "Regime": e["regime"],
            "GrupoDeEmpresas": "",
        } for e in self._por_identificador(ident)], numero, 50)

    def _por_identificador(self, ident):
        if ident == "ListAll":
            return self.dados.empresas
        achadas = [e for e in self.dados.empresas if re.sub(r"\D", "", e["cnpj"]) == re.sub(r"\D", "", ident)]
        if not achadas:
            raise Erro("Empresa não encontrada.")
        return achadas

    def _departments(self, _ident, _q, numero):
        return _pagina([{"ID": str(d["id"]), "Nome": d["nome"], **({"IDPai": str(d["pai"])} if "pai" in d else {})}
                        for d in DEPARTAMENTOS], numero, 50)

    def _deliveries(self, ident, q, numero):
        if not q.get("DtInitial") or not q.get("DtFinal"):
            raise Erro("DtInitial e DtFinal são obrigatórios.")
        de, ate = date.fromisoformat(q["DtInitial"]), date.fromisoformat(q["DtFinal"])
        desde = _momento(q.get("DtLastDH"))
        if ident == "ListAll" and (not desde or desde.date() < self.agora.date() - timedelta(days=1)):
            raise Erro("Com ListAll, DtLastDH é obrigatório e aceita somente o dia atual ou o anterior.")
        empresas = {e["id"] for e in self._por_identificador(ident)}
        situacoes = set(filter(None, q.get("situation", "").split(",")))
        deptos = set(filter(None, q.get("department_id", "").split(",")))
        achadas = [e for e in self._estados(self.dados.entregas)
                   if e["empresa"] in empresas and de <= e["prazo"] <= ate
                   and (not desde or e["atualizado_em"] >= desde)
                   and (not deptos or str(e["departamento"]) in deptos)
                   and (not situacoes or ("delivered" if e["entregue_em"] else "pending") in situacoes)]
        achadas.sort(key=lambda e: (e["empresa"], e["id"]))
        saida = {}
        for e in _pagina(achadas, numero, 50):
            empresa = self._empresas[e["empresa"]]
            bloco = saida.setdefault(empresa["id"], {
                "ID": str(empresa["id"]), "Identificador": empresa["cnpj"], "Razao": empresa["razao"],
                "Fantasia": empresa["fantasia"], "Entregas": []})
            bloco["Entregas"].append(self._entrega(e, "config" in q))
        return list(saida.values())

    def _entrega(self, e, com_config):
        if e["entregue_em"]:
            status = "Ent. antecipada" if e["entregue_em"] <= e["prazo"] else "Ent. atrasada"
        else:
            status = "Pendente" if self.agora.date() <= e["prazo"] else "Atrasada!"
        corpo = {
            "Nome": e["nome"], "EntCompetencia": e["competencia"].isoformat(), "EntDtPrazo": e["prazo"].isoformat(),
            "EntDtAtraso": e["atraso"].isoformat(),
            "EntDtEntrega": e["entregue_em"].isoformat() if e["entregue_em"] else "0000-00-00",
            "EntMulta": "S" if e["tipo"] == "O" else "N", "Status": status, "EntGuiaLida": "",
            "EntLastDH": _iso(e["atualizado_em"]), "RespEntrega": e["entregue_por"] or ""}
        if com_config:
            dono, fez = self._pessoas.get(e["responsavel"]), self._pessoas.get(e["entregue_por"])
            corpo["Config"] = {
                "EntID": str(e["id"]), "Tipo": e["tipo"], "ID": str(e["obrigacao"]),
                "DptoID": str(e["departamento"]), "DptoNome": self._departamentos[e["departamento"]],
                "RespPrazo": dono["nome"] if dono else "", "RespPrazoID": str(dono["id"]) if dono else "",
                "RespEntrega": fez["nome"] if fez else "", "RespEntregaID": str(fez["id"]) if fez else "",
                "RespPrazoEmail": dono["email"] if dono else None, "RespEntregaEmail": fez["email"] if fez else None}
        return corpo

    def _requests(self, ident, q, numero):
        letras = {"A": "Nova", "P": "Resolvendo", "F": "Finalizada", "C": "Cliente"}

        def dentro(valor, prefixo):
            de, ate = q.get(f"{prefixo}Ini"), q.get(f"{prefixo}Fim")
            return ((not de or (valor and valor >= date.fromisoformat(de)))
                    and (not ate or (valor and valor <= date.fromisoformat(ate))))

        achadas = [s for s in self._estados(self.dados.solicitacoes)
                   if (ident == "ListAll" or str(s["id"]) == ident)
                   and dentro(s["aberta_em"].date(), "SolAbertura") and dentro(s["prazo"], "SolPrazo")
                   and dentro(s["atualizado_em"].date(), "SolUltAt")
                   and (not q.get("SolStatus") or s["status"] == letras.get(q["SolStatus"]))
                   and (not q.get("SolTipo") or s["externa"] == (q["SolTipo"] == "E"))]
        return [self._solicitacao(s) for s in _pagina(achadas, numero, 20)]

    def _solicitacao(self, s):
        empresa, dono = self._empresas[s["empresa"]], self._pessoas.get(s["responsavel"])
        autor = self._pessoas.get(s["autor"])
        fim = dono if s["finalizada_em"] else None
        return {
            "SolID": str(s["id"]), "SolTipo": "Externa" if s["externa"] else "Interna", "SolAssunto": s["assunto"],
            "SolPrioridade": s["prioridade"], "SolTipoUsuario": "Externo" if s["externa"] else "Interno",
            "SolUsuario": s["autor"], "SolUsuarioID": str(autor["id"]) if autor else str(800 + empresa["id"]),
            "SolUsuarioEmail": autor["email"] if autor else None, "SolStatus": s["status"],
            "SolEncerrada": "Sim" if s["finalizada_em"] else "Não", "SolAvaliacao": "", "SolJust": "",
            "SolDHAbertura": _br(s["aberta_em"]), "SolDTPrazo": _br(s["prazo"], "%d/%m/%Y"),
            "SolDHUAt": _br(s["atualizado_em"]), "SolDHFinalizacao": _br(s["finalizada_em"]),
            "SolUsuarioFinalizador": fim["nome"] if fim else "", "SolUsuarioFinalizadorID": str(fim["id"]) if fim else "",
            "SolUsuarioFinalizadorEmail": fim["email"] if fim else None,
            "SolOfficeResp": [dono["nome"]] if dono else [], "SolOfficeRespID": [str(dono["id"])] if dono else [],
            "SolEmpResp": [], "SolEmpRespID": [], "DptoID": str(s["departamento"]),
            "DptoNome": self._departamentos[s["departamento"]], "EmpID": str(empresa["id"]),
            "EmpNome": empresa["razao"], "EmpCNPJ": empresa["cnpj"],
            "SolInteracoes": [[{"CmtUsuario": s["autor"], "CmtDH": _br(s["aberta_em"]), "CmtTipo": "Público",
                                "CmtText": s["assunto"], "CmtAnx": []}]]}

    # ---------- Huggy ----------
    def _huggy(self, metodo, recurso, q):
        listas = {
            "/chats": self._chats,
            "/agents": lambda _q: [{"id": p["agente_id"], "name": p["nome"], "email": p["email"], "photo_url": None,
                                    "phone": None} for p in self.dados.pessoas],
            "/departments": lambda _q: [{"id": d["id"], "name": d["name"], "parentId": None} for d in DEPARTAMENTOS_CHAT],
            "/tabulations": lambda _q: [dict(t) for t in TABULACOES]}
        if metodo != "GET" or recurso not in listas:
            return 404, {"reason": "Not found"}
        itens = listas[recurso](q)
        if recurso == "/chats":
            return 200, [self._chat(c) for c in _pagina(itens, int(q.get("page") or 0), 20)]
        if q.get("allPages") == "true":
            return 200, itens
        return 200, _pagina(itens, int(q.get("page") or 0), 20)

    def _chats(self, q):
        estados = sorted(self._estados(self.dados.atendimentos), key=lambda c: -c["id"])
        filtros = {"agent": "agente", "department": "departamento", "situation": "situacao"}
        for nome, campo in filtros.items():
            if q.get(nome):
                estados = [c for c in estados if str(c[campo]) == q[nome]]
        return estados

    def _chat(self, c):
        depto = next((d for d in DEPARTAMENTOS_CHAT if d["id"] == c["departamento"]), None)
        tab = next((t for t in TABULACOES if t["id"] == c["tabulacao"]), None)
        agente = self._agentes.get(c["agente"])
        contato = 6000 + c["empresa"]
        return {
            "id": c["id"], "agentId": c["agente"], "secondAgentId": None, "contactId": contato,
            "departmentId": c["departamento"], "tabulationId": c["tabulacao"],
            "chatTabulation": {"id": str(tab["id"]), "name": tab["name"]} if tab else None, "lastMessage": None,
            "chatDepartment": {"id": depto["id"], "name": depto["name"]} if depto else None, "unread": 0,
            "channels": [], "chatCustomer": {
                "id": contato, "name": f"Contato {c['empresa']:02d}", "mobile": None, "phone": None, "email": None,
                "photo": None, "custom_fields": {}},
            "queueNumber": None, "situation": c["situacao"], "createdAt": _iso(c["aberto_em"]),
            "updatedAt": _iso(c["atualizado_em"]), "attendedAt": _iso(c["atendido_em"]),
            "closedAt": _iso(c["encerrado_em"]), "state": "without_answer" if not agente else None,
            "channel": "whatsapp-enterprise",
            "agents": [{"id": agente["agente_id"], "name": agente["nome"], "email": agente["email"]}] if agente else []}

    # ---------- Sistema interno (contrato deste projeto, decisão 0005) ----------
    def _interno(self, metodo, recurso, q):
        """Páginas de 100 a partir de 0. `desde` traz só o que mudou a partir daquele instante."""
        desde, numero = _momento(q.get("desde")), int(q.get("pagina") or 0)

        def mudaram(itens):
            return [e for e in self._estados(itens) if not desde or e["atualizado_em"] >= desde]

        listas = {
            "/comites": lambda: [{c: v for c, v in x.items() if c != "acoes"} for x in self.dados.comites],
            "/acoes": lambda: [{
                "id": a["id"], "comite": a["comite"], "titulo": a["titulo"], "responsavel": a["responsavel"],
                "departamento_id": self._pessoas[a["responsavel"]]["departamento"],
                "prazo": a["prazo"].isoformat(), "situacao": a["situacao"], "criada_em": _iso(a["criada_em"]),
                "concluida_em": _iso(a["concluida_em"])} for a in mudaram(self.dados.acoes)],
            "/sentimentos": lambda: [{"atendimento_id": s["id"], "sentimento": s["sentimento"]}
                                     for s in mudaram(self.dados.sentimentos)],
            "/processos": lambda: [{
                **{c: p[c] for c in ("id", "tipo", "responsavel", "passos", "passo")}, "departamento_id": p["departamento"],
                "empresa_id": p["empresa"], "iniciado_em": _iso(p["iniciado_em"]), "concluido_em": _iso(p["concluido_em"]),
                "atualizado_em": _iso(p["atualizado_em"])} for p in mudaram(self.dados.processos)],
            "/atas": lambda: [{**{c: v for c, v in a.items() if c != "atualizado_em"}, "inicio": _iso(a["inicio"])}
                              for a in mudaram(self.dados.atas)],
            "/comentarios": lambda: [{"id": c["id"], "item": c["item"], "autor": c["autor"], "texto": c["texto"], "em": _iso(c["em"])}
                                     for c in mudaram(self.dados.comentarios)]}
        if metodo != "GET" or recurso not in listas:
            return 404, {"erro": "não encontrado"}
        return 200, _pagina(listas[recurso](), numero, 100)


def servir(simulador, porta=0):
    """Sobe o servidor numa thread e devolve (servidor, url_base). Só aceita conexões locais."""

    class Rotas(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        disable_nagle_algorithm = True

        def _enviar(self, status, corpo):
            dados = b"" if corpo is None else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            url = urlsplit(self.path)
            query = dict(parse_qsl(url.query, keep_blank_values=True))
            self._enviar(*simulador.responder("GET", url.path, query, self.headers))

        def do_POST(self):
            corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path != "/_simulador/agora":  # rota de controle, fora do contrato
                return self._enviar(404, None)
            simulador.agora = datetime.fromisoformat(json.loads(corpo)["agora"])
            self._enviar(200, {"agora": _iso(simulador.agora)})

        def log_message(self, *_):
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Rotas)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor, f"http://127.0.0.1:{servidor.server_address[1]}"
