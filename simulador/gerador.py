"""Dados sintéticos do escritório fictício.

Cada item é uma linha do tempo: lista de (hora, campos que mudaram). O estado num instante é a
soma dos eventos até ali. Tudo sai de uma semente fixa.
"""
import random
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path

import yaml

from simulador import calendario as cal

SEMENTE = 20261005
CATALOGO = Path(__file__).resolve().parent / "catalogo.yml"

DEPARTAMENTOS = [
    {"id": 1, "nome": "Fiscal"}, {"id": 2, "nome": "Contábil"}, {"id": 3, "nome": "Departamento Pessoal"},
    {"id": 4, "nome": "Financeiro"}, {"id": 5, "nome": "Relacionamento"}, {"id": 6, "nome": "Certidões", "pai": 1},
]
# A plataforma de atendimento tem os próprios códigos e nomes de departamento.
DEPARTAMENTOS_CHAT = [
    {"id": 501, "name": "Suporte", "equipe": 5, "peso": 48}, {"id": 502, "name": "Fiscal", "equipe": 1, "peso": 17},
    {"id": 503, "name": "RH e folha", "equipe": 3, "peso": 16}, {"id": 504, "name": "BPO", "equipe": 4, "peso": 11},
    {"id": 505, "name": "Contábil", "equipe": 2, "peso": 8},
]
TABULACOES = [{"id": 701, "name": "Resolvido"}, {"id": 702, "name": "Virou solicitação"}, {"id": 703, "name": "Sem retorno do cliente"}]
EQUIPES = {1: ["Alice", "Bruno", "Carla"], 2: ["Davi", "Elisa", "Fábio"], 3: ["Gabi", "Hugo"],
           4: ["Iara", "João"], 5: ["Karen", "Lucas"]}
SEGMENTOS = ["Padaria", "Oficina", "Clínica", "Mercado", "Escola", "Transportes", "Estúdio", "Farmácia", "Livraria", "Pousada"]
REGIMES = ["Simples Nacional", "Lucro Presumido", "Lucro Real"]
SENTIMENTOS = ["positivo", "neutro", "negativo", "crítico"]
PRIORIDADES = ["Muito alta", "Alta", "Média", "Baixa"]
# chance de a entrega sair depois do prazo combinado, por departamento
ATRASO = {1: .16, 2: .27, 3: .08, 4: .12, 6: .24}
# mediana de horas úteis até resolver uma solicitação
HORAS_SOLICITACAO = {1: 12, 2: 17, 3: 8, 4: 7, 5: 6, 6: 14}


@dataclass
class Item:
    id: int
    eventos: list = field(default_factory=list)

    def estado(self, instante):
        """Campos no instante, com `atualizado_em`; None se o item ainda não existia."""
        vistos = [(h, m) for h, m in self.eventos if h <= instante]
        if not vistos:
            return None
        campos = {}
        for _, mudanca in vistos:
            campos.update(mudanca)
        return {"id": self.id, **campos, "atualizado_em": vistos[-1][0]}


@dataclass
class Dados:
    empresas: list
    pessoas: list
    entregas: list
    solicitacoes: list
    atendimentos: list
    comites: list
    acoes: list
    sentimentos: list


def _digito(numeros):
    pesos = ([6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])[-len(numeros):]
    resto = sum(int(n) * p for n, p in zip(numeros, pesos)) % 11
    return 0 if resto < 2 else 11 - resto


def cnpj_valido(cnpj):
    primeiro = _digito(cnpj[:12])
    return cnpj[12:] == f"{primeiro}{_digito(cnpj[:12] + str(primeiro))}"


def _cnpj_invalido(rng):
    base = f"{rng.randrange(10**8):08d}0001"
    primeiro = (_digito(base) + 1 + rng.randrange(9)) % 10  # nunca o dígito certo
    c = f"{base}{primeiro}{rng.randrange(10)}"
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def _hora_util(rng, dia, de=8, ate=18):
    return datetime.combine(dia, time(de)) + timedelta(seconds=rng.randrange((ate - de) * 3600))


def _equipe(departamento):
    return 1 if departamento == 6 else departamento


def _empresas(rng):
    lista = []
    for n in range(1, 41):
        nome = f"{SEGMENTOS[(n - 1) % len(SEGMENTOS)]} Exemplo {n:02d}"
        lista.append({"id": n, "cnpj": _cnpj_invalido(rng), "razao": f"{nome} Ltda", "fantasia": nome,
                      "regime": rng.choices(REGIMES, [60, 28, 12])[0], "uf": rng.choice(["SP", "MG", "PR", "RJ"]),
                      "bpo": n % 3 == 0, "cadastro": date(2020 + n % 6, 1 + n % 12, 1 + n % 28),
                      # quem cuida de cada departamento nesta empresa
                      "responsaveis": {d: rng.choice(nomes) for d, nomes in EQUIPES.items()}})
    return lista


def _pessoas():
    nomes = [(n, d) for d, equipe in EQUIPES.items() for n in equipe]
    sem_acento = str.maketrans("áãô", "aao")
    return [{"id": i, "agente_id": 9000 + i, "nome": n, "departamento": d,
             "email": f"{n.lower().translate(sem_acento)}@example.com"} for i, (n, d) in enumerate(nomes, 1)]


def _data_legal(regra, competencia):
    primeiro = (competencia + timedelta(days=32)).replace(day=1)
    if "dia_util" in regra:
        return cal.somar_dias_uteis(primeiro - timedelta(days=1), regra["dia_util"])
    return cal.dia_util_anterior_ou_igual(primeiro.replace(day=regra["dia"]))


def _entrega(rng, id_, empresa, regra, tipo, competencia, criada_em, prazo, atraso):
    depto = regra["departamento"]
    dono = empresa["responsaveis"][_equipe(depto)]
    sem_dono = tipo == "T" and rng.random() < .15
    eventos = [(criada_em, {
        "empresa": empresa["id"], "nome": regra["nome"], "obrigacao": regra["id"], "tipo": tipo,
        "competencia": competencia, "departamento": depto, "prazo": prazo, "atraso": atraso,
        "responsavel": None if sem_dono else dono, "entregue_em": None, "entregue_por": None})]

    if rng.random() < ATRASO[depto]:
        dia = cal.somar_dias_uteis(prazo, rng.choices([1, 2, 3, 5, 8], [40, 25, 15, 12, 8])[0])
    else:
        dia = cal.somar_dias_uteis(prazo, -rng.choices([0, 1, 2, 3], [45, 30, 17, 8])[0])
    entrega = _hora_util(rng, dia)
    if entrega <= criada_em:
        entrega = cal.somar_horas_uteis(criada_em, 1 + rng.random() * 9)

    # parte dos prazos é renegociada no caminho
    if rng.random() < .05:
        dias = rng.choice([-4, -3, 3, 5])
        novo = cal.somar_dias_uteis(prazo, dias)
        quando = _hora_util(rng, cal.somar_dias_uteis(min(prazo, novo), -2))
        if criada_em < quando < entrega:
            eventos.append((quando, {"prazo": novo}))
    if sem_dono:
        quando = cal.somar_horas_uteis(criada_em, 2 + rng.random() * 20)
        if quando < entrega:
            eventos.append((quando, {"responsavel": dono}))
    eventos.append((entrega, {"entregue_em": entrega.date(), "entregue_por": dono, "responsavel": dono}))
    return Item(id_, sorted(eventos, key=lambda evento: evento[0]))


def _entregas(rng, catalogo, empresas):
    itens, proximo = [], iter(range(16001, 99999)).__next__
    for mes in (date(2026, 8, 1), date(2026, 9, 1), date(2026, 10, 1), date(2026, 11, 1)):
        for regra in catalogo["obrigacoes"]:
            legal = _data_legal(regra, mes)
            prazo = cal.somar_dias_uteis(legal, -1 if "dia_util" in regra else -2)
            # aberta no dia 25 da competência, antes do mês em que vence
            criada = datetime.combine(mes.replace(day=25), time(6))
            for e in empresas:
                if regra.get("so_bpo") and not e["bpo"]:
                    continue
                if "regimes" in regra and e["regime"] not in regra["regimes"]:
                    continue
                itens.append(_entrega(rng, proximo(), e, regra, "O", mes, criada, prazo, legal))
    for regra in catalogo["semanais"]:
        for s in cal.semanas():
            for e in (x for x in empresas if x["bpo"]):
                dia = cal.dia_util_anterior_ou_igual(s.inicio + timedelta(days=1 + e["id"] % 4))
                dia = max(dia, s.corte.date())
                criada = datetime.combine(s.inicio - timedelta(days=10), time(6))
                itens.append(_entrega(rng, proximo(), e, regra, "T", dia.replace(day=1), criada, dia, dia))
    dia = cal.INICIO - timedelta(days=7)
    while dia <= cal.FIM:
        if cal.dia_util(dia):
            for _ in range(rng.choice([0, 1, 1, 2, 2, 3])):
                regra = rng.choice(catalogo["avulsas"])
                prazo = cal.somar_dias_uteis(dia, rng.choice([1, 1, 2, 3, 5]))
                itens.append(_entrega(rng, proximo(), rng.choice(empresas), regra, "T", dia.replace(day=1),
                                      _hora_util(rng, dia), prazo, cal.somar_dias_uteis(prazo, 1)))
        dia += timedelta(days=1)
    return itens


def _solicitacoes(rng, catalogo, empresas):
    itens, id_, dia = [], 3000, cal.INICIO - timedelta(days=14)
    while dia <= cal.FIM:
        for _ in range(rng.randint(3, 9) if cal.dia_util(dia) else rng.choice([0, 0, 1])):
            id_ += 1
            empresa = rng.choice(empresas)
            depto = rng.choices([1, 2, 3, 4, 5, 6], [22, 14, 20, 14, 22, 8])[0]
            dono = empresa["responsaveis"][_equipe(depto)]
            externa = rng.random() < .75
            aberta = _hora_util(rng, dia, 7, 20)
            sem_dono = rng.random() < .1
            prazo = cal.somar_dias_uteis(dia, rng.choice([1, 2, 3, 5, 8])) if rng.random() < .4 else None
            eventos = [(aberta, {
                "empresa": empresa["id"], "departamento": depto, "assunto": rng.choice(catalogo["assuntos"][depto]),
                "externa": externa, "prioridade": rng.choices(PRIORIDADES, [8, 25, 47, 20])[0], "aberta_em": aberta,
                "autor": f"Contato {empresa['id']:02d}" if externa else dono, "prazo": prazo, "status": "Nova",
                "responsavel": None if sem_dono else dono, "finalizada_em": None})]
            horas = min(HORAS_SOLICITACAO[depto] * rng.lognormvariate(0, .85), 120)
            inicio = cal.somar_horas_uteis(aberta, horas * .25)
            eventos.append((inicio, {"status": "Resolvendo", "responsavel": dono}))
            if externa and rng.random() < .28:  # parada, à espera do cliente
                espera = cal.somar_horas_uteis(inicio, horas * .2 + .1)
                volta = cal.somar_horas_uteis(espera, 3 + rng.random() * 25)
                eventos += [(espera, {"status": "Cliente"}), (volta, {"status": "Resolvendo"})]
                fim = cal.somar_horas_uteis(volta, horas * .55 + .1)
            else:
                fim = cal.somar_horas_uteis(inicio, horas * .75 + .1)
            fim = fim.replace(microsecond=0)
            eventos.append((fim, {"status": "Finalizada", "finalizada_em": fim}))
            itens.append(Item(id_, eventos))
        dia += timedelta(days=1)
    return itens


def _atendimentos(rng, empresas, pessoas):
    aberturas, dia = [], cal.INICIO
    while dia <= cal.FIM:
        if cal.dia_util(dia):
            for _ in range(rng.randint(15, 27)):
                hora = rng.choices(range(7, 20), [2, 8, 14, 17, 12, 5, 7, 13, 11, 8, 5, 2, 1])[0]
                aberturas.append(datetime.combine(dia, time(hora)) + timedelta(seconds=rng.randrange(3600)))
        dia += timedelta(days=1)

    itens = []
    for n, aberto in enumerate(sorted(aberturas), 1):
        depto = rng.choices(DEPARTAMENTOS_CHAT, [d["peso"] for d in DEPARTAMENTOS_CHAT])[0]
        agente = rng.choice([p for p in pessoas if p["departamento"] == depto["equipe"]])
        empresa = rng.choice(empresas)
        fila = aberto + timedelta(seconds=40)
        eventos = [
            (aberto, {"empresa": empresa["id"], "departamento": None, "agente": None, "situacao": "auto", "aberto_em": aberto,
                      "atendido_em": None, "encerrado_em": None, "tabulacao": None}),
            (fila, {"situacao": "wait_for_chat", "departamento": depto["id"]})]
        media = 13 if aberto.hour in (10, 11, 14) else 5
        espera = rng.expovariate(1 / media)
        if rng.random() < .04:  # desistiu antes de alguém responder
            fim = cal.somar_horas_uteis(fila, (20 + espera) / 60).replace(microsecond=0)
            eventos.append((fim, {"situacao": "finishing", "encerrado_em": fim, "tabulacao": 703}))
        else:
            atendido = cal.somar_horas_uteis(fila, (.5 + espera) / 60).replace(microsecond=0)
            fim = cal.somar_horas_uteis(atendido, (4 + rng.expovariate(1 / 16)) / 60).replace(microsecond=0)
            eventos += [(atendido, {"situacao": "in_chat", "agente": agente["agente_id"], "atendido_em": atendido}),
                        (fim, {"situacao": "finishing", "encerrado_em": fim, "tabulacao": rng.choice([701, 701, 701, 702])})]
        itens.append(Item(40000 + n, eventos))
    return itens


def _esquecidas(rng, catalogo, empresas):
    """Solicitações que alguém começou e largou: param depois do primeiro movimento."""
    itens, ultimo = [], (date(2026, 11, 20) - cal.INICIO).days + 14
    for n in range(1, 47):
        dia = cal.dia_util_anterior_ou_igual(cal.INICIO + timedelta(days=rng.randrange(ultimo) - 14))
        empresa, depto = rng.choice(empresas), rng.choices([1, 2, 3, 4, 5, 6], [26, 24, 12, 8, 14, 16])[0]
        dono, aberta = empresa["responsaveis"][_equipe(depto)], _hora_util(rng, dia)
        prazo = cal.somar_dias_uteis(dia, rng.choice([3, 5, 8])) if rng.random() < .45 else None
        mexeu = cal.somar_horas_uteis(aberta, 1 + rng.random() * 20).replace(microsecond=0)
        eventos = [(aberta, {
            "empresa": empresa["id"], "departamento": depto, "assunto": rng.choice(catalogo["assuntos"][depto]),
            "externa": True, "prioridade": rng.choices(PRIORIDADES, [4, 16, 50, 30])[0], "aberta_em": aberta,
            "autor": f"Contato {empresa['id']:02d}", "prazo": prazo, "status": "Nova",
            "responsavel": dono if rng.random() < .8 else None, "finalizada_em": None}),
            (mexeu, {"status": rng.choices(["Resolvendo", "Cliente"], [60, 40])[0], "responsavel": dono})]
        if rng.random() < .6:  # alguém lembrou dela
            fim = _hora_util(rng, cal.somar_dias_uteis(mexeu.date(), rng.randint(6, 24)))
            eventos.append((fim, {"status": "Finalizada", "finalizada_em": fim}))
        itens.append(Item(6000 + n, eventos))
    return itens


def _acoes(rng, comites):
    itens, id_ = [], 100
    for comite in comites:
        for titulo in comite["acoes"]:
            id_ += 1
            prazo = cal.somar_dias_uteis(cal.INICIO, rng.randint(1, 38))
            criada = _hora_util(rng, cal.somar_dias_uteis(prazo, -rng.randint(3, 12)))
            eventos = [(criada, {"comite": comite["id"], "titulo": titulo, "responsavel": rng.choice(comite["membros"]),
                                 "prazo": prazo, "situacao": "a fazer", "criada_em": criada, "concluida_em": None})]
            inicio = cal.somar_horas_uteis(criada, 5 + rng.random() * 25).replace(microsecond=0)
            eventos.append((inicio, {"situacao": "em andamento"}))
            if rng.random() < .88:
                fim = _hora_util(rng, cal.somar_dias_uteis(prazo, rng.choices([-1, 0, 1, 3, 6], [25, 40, 15, 12, 8])[0]))
                fim = fim if fim > inicio else cal.somar_horas_uteis(inicio, 2).replace(microsecond=0)
                eventos.append((fim, {"situacao": "concluída", "concluida_em": fim}))
            itens.append(Item(id_, eventos))
    return itens


def _sentimentos(rng, atendimentos):
    """Leitura sorteada de cada conversa encerrada. Quem espera mais tende a sair menos satisfeito."""
    itens = []
    for a in atendimentos:
        fim, estado = a.eventos[-1][0], a.estado(a.eventos[-1][0])
        espera = ((estado["atendido_em"] or fim) - estado["aberto_em"]).total_seconds() / 60
        pesos = [42, 52, 5, 1] if espera < 15 else [18, 56, 21, 5]
        itens.append(Item(a.id, [(fim, {"sentimento": rng.choices(SENTIMENTOS, pesos)[0]})]))
    return itens


def gerar(semente=SEMENTE):
    rng = random.Random(semente)
    extra = random.Random(f"{semente}-hub")  # separado, para não mexer no que já era sorteado
    catalogo = yaml.safe_load(CATALOGO.read_text(encoding="utf-8"))
    empresas, pessoas = _empresas(rng), _pessoas()
    entregas, solicitacoes = _entregas(rng, catalogo, empresas), _solicitacoes(rng, catalogo, empresas)
    atendimentos, comites = _atendimentos(rng, empresas, pessoas), catalogo["comites"]
    return Dados(empresas, pessoas, entregas, solicitacoes + _esquecidas(extra, catalogo, empresas), atendimentos,
                 comites, _acoes(extra, comites), _sentimentos(extra, atendimentos))
