"""Dias úteis, semanas e a agenda de cargas da simulação."""
import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
INICIO, FIM = date(2026, 10, 5), date(2026, 11, 27)
ABRE, FECHA = 8, 18
HORA_CORTE, HORA_FECHAMENTO, HORA_CARGA = 9, 16, 18

with (RAIZ / "seeds" / "feriados.csv").open(encoding="utf-8") as _arquivo:
    FERIADOS = {date.fromisoformat(linha["data"]) for linha in csv.DictReader(_arquivo)}


@dataclass(frozen=True)
class Semana:
    inicio: date
    corte: datetime
    fechamento: datetime

    @property
    def fim(self):
        return self.inicio + timedelta(days=4)


def dia_util(dia):
    return dia.weekday() < 5 and dia not in FERIADOS


def somar_dias_uteis(dia, quantos):
    passo = 1 if quantos >= 0 else -1
    while quantos:
        dia += timedelta(days=passo)
        if dia_util(dia):
            quantos -= passo
    return dia


def dia_util_anterior_ou_igual(dia):
    while not dia_util(dia):
        dia -= timedelta(days=1)
    return dia


def somar_horas_uteis(momento, horas):
    resta = timedelta(hours=horas)
    while True:
        abre = datetime.combine(momento.date(), time(ABRE))
        fecha = datetime.combine(momento.date(), time(FECHA))
        if dia_util(momento.date()) and momento < fecha:
            momento = max(momento, abre)
            if momento + resta <= fecha:
                return momento + resta
            resta -= fecha - momento
        momento = datetime.combine(momento.date() + timedelta(days=1), time(ABRE))


def semana(segunda):
    uteis = [d for d in (segunda + timedelta(days=n) for n in range(5)) if dia_util(d)]
    return Semana(segunda, datetime.combine(uteis[0], time(HORA_CORTE)),
                  datetime.combine(uteis[-1], time(HORA_FECHAMENTO)))


def semanas():
    return [semana(INICIO + timedelta(weeks=n)) for n in range(((FIM - INICIO).days + 7) // 7)]


def agenda():
    """Véspera do início, depois todo dia às 18h, mais o corte e o fechamento de cada semana."""
    dias = ((FIM - INICIO).days + 2)
    diarias = {datetime.combine(INICIO + timedelta(days=n - 1), time(HORA_CARGA)) for n in range(dias)}
    return sorted(diarias | {s.corte for s in semanas()} | {s.fechamento for s in semanas()})
