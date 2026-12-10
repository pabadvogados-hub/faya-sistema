"""PARCERIAS - regras de prazo, status e semaforo das demandas externas de calculo (POP-PREV-06).

Prazo interno = prazo do parceiro (fatal dele) MENOS 2 dias uteis. Na duvida, o calendario conta MAIS feriado:
o prazo interno fica mais cedo (lado seguro). Calendario usado: nacionais, Pascoa (Sexta-feira Santa, Carnaval,
Corpus Christi como nao-util), Bahia (2 de julho) e Salvador (29 de marco e 8 de dezembro, conferir).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from functools import lru_cache

DIAS_UTEIS_ANTES = 2

STATUS = ['recebida', 'em_calculo', 'revisao', 'entregue', 'faturada', 'paga']
STATUS_ROTULO = {
    'recebida': 'Recebida', 'em_calculo': 'Em cálculo', 'revisao': 'Revisão',
    'entregue': 'Entregue', 'faturada': 'Faturada', 'paga': 'Paga',
}
ABERTOS = {'recebida', 'em_calculo', 'revisao'}
ENTREGUES = {'entregue', 'faturada', 'paga'}

TIPOS = [
    'Liquidação de sentença',
    'Conferência / impugnação de cálculo do INSS ou da contadoria',
    'Cálculo de RMI / revisão',
    'Contagem de tempo de contribuição',
    'Valor da causa',
    'Planejamento previdenciário',
    'Parecer técnico',
    'Outro',
]

# NOTA: o prazo de demanda externa usa o calendario do painel de calculos (nacionais + BA/Salvador).


def hoje() -> date:
    return date.today()


def pascoa(ano: int) -> date:
    """Domingo de Pascoa (algoritmo anonimo gregoriano)."""
    a = ano % 19
    b, c = divmod(ano, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


_FIXOS_NACIONAIS = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)]
_FIXOS_BA_SALVADOR = [(7, 2), (3, 29), (12, 8)]  # 2/7 Bahia; 29/3 e 8/12 Salvador (conferir)


@lru_cache(maxsize=16)
def feriados_do_ano(ano: int) -> frozenset:
    p = pascoa(ano)
    datas = {date(ano, m, d) for m, d in _FIXOS_NACIONAIS + _FIXOS_BA_SALVADOR}
    datas.add(p - timedelta(days=2))    # Sexta-feira Santa
    datas.add(p - timedelta(days=48))   # Carnaval (segunda)
    datas.add(p - timedelta(days=47))   # Carnaval (terca)
    datas.add(p + timedelta(days=60))   # Corpus Christi
    return frozenset(datas)


def feriados_para(d: date) -> frozenset:
    return feriados_do_ano(d.year)


def util(d: date) -> bool:
    return d.weekday() < 5 and d not in feriados_para(d)


def menos_dias_uteis(d: date, n: int) -> date:
    while n > 0:
        d -= timedelta(days=1)
        if util(d):
            n -= 1
    return d


def calcular_prazo_interno(prazo_parceiro: date | None) -> date | None:
    if not prazo_parceiro:
        return None
    return menos_dias_uteis(prazo_parceiro, DIAS_UTEIS_ANTES)


def dias_uteis_ate(alvo: date, ref: date) -> int:
    """Dias uteis depois de `ref` (exclusive) ate `alvo` (inclusive). Negativo se alvo ja passou."""
    if alvo == ref:
        return 0
    passo = 1 if alvo > ref else -1
    n, d = 0, ref
    while d != alvo:
        d += timedelta(days=passo)
        if passo < 0 or util(d):
            n += passo
    return n


def situacao(status: str, prazo_parceiro: date | None, prazo_interno: date | None,
             ref: date | None = None) -> tuple[str, str]:
    """(codigo, texto) do semaforo da fila."""
    if status in ENTREGUES:
        return 'entregue', STATUS_ROTULO.get(status, 'Entregue')
    ref = ref or hoje()
    if not prazo_parceiro:
        return 'sem_prazo', 'Sem prazo: combinar hoje'
    interno = prazo_interno or prazo_parceiro
    if ref > prazo_parceiro:
        return 'atrasada', 'Prazo do parceiro vencido'
    if ref > interno:
        return 'critica', 'Passou do prazo interno'
    faltam = dias_uteis_ate(interno, ref)
    if faltam <= 2:
        return 'atencao', f'{faltam} dia(s) útil(eis) para o prazo interno'
    return 'ok', f'{faltam} dias úteis para o prazo interno'


def protocolo(ano: int, sequencia: int) -> str:
    return f'CE-{ano}-{sequencia:04d}'


def agora() -> datetime:
    return datetime.now()
