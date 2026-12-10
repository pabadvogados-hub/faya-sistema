"""PARCERIAS - regras de prazo, status e semaforo das demandas externas de calculo (POP-PREV-06).

Prazo interno = prazo do parceiro (fatal dele) recuado 2 dias uteis.
O calendario e o MESMO do motor de prazos do sistema (app.controladoria_motor): feriados nacionais, do tribunal
escolhido na demanda (TJBA por padrao) e do municipio do escritorio. Nao existe calendario proprio aqui.

Por que nao e calcular_prazo() direto: essa funcao conta PARA FRENTE a partir da disponibilizacao (com o dia de
publicacao antes da contagem). O recuo de 2 dias uteis usa o calendario de expediente que ela tambem usa
(prazos_tribunal.dia_de_expediente), sem a suspensao de 20/12 a 20/01, que nao se aplica ao escritorio.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from ..controladoria_motor import prazos_tribunal as PT

DIAS_UTEIS_ANTES = 2
TRIBUNAL_PADRAO = 'TJBA'
TRIBUNAIS = ['TJBA', 'TRF1', 'TRF3', 'TRT5', 'TJRJ', 'TJSP', 'STJ', 'STF', 'TNU', 'CRPS']

STATUS = ['recebida', 'em_calculo', 'revisao', 'entregue', 'faturada', 'paga', 'cancelada']
STATUS_ROTULO = {
    'recebida': 'Recebida', 'em_calculo': 'Em cálculo', 'revisao': 'Revisão',
    'entregue': 'Entregue', 'faturada': 'Faturada', 'paga': 'Paga', 'cancelada': 'Cancelada',
}
ABERTOS = {'recebida', 'em_calculo', 'revisao'}
ENTREGUES = {'entregue', 'faturada', 'paga'}
ENCERRADOS = ENTREGUES | {'cancelada'}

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


def hoje() -> date:
    return date.today()


def tribunal_valido(t: str | None) -> str:
    """Normaliza o tribunal da demanda; ValueError se nao for um dos tribunais do painel."""
    sigla = (t or TRIBUNAL_PADRAO).strip().upper()
    if sigla not in TRIBUNAIS:
        raise ValueError('Tribunal inválido. Escolha: ' + ', '.join(TRIBUNAIS) + '.')
    return sigla


def dia_util(d: date, tribunal: str = TRIBUNAL_PADRAO) -> bool:
    return PT.dia_de_expediente(d, tribunal or TRIBUNAL_PADRAO)


def calcular_prazo_interno(prazo_parceiro: date | None, tribunal: str = TRIBUNAL_PADRAO) -> date | None:
    if not prazo_parceiro:
        return None
    d, n = prazo_parceiro, DIAS_UTEIS_ANTES
    while n > 0:
        d -= timedelta(days=1)
        if dia_util(d, tribunal):
            n -= 1
    return d


def dias_uteis_ate(alvo: date, ref: date, tribunal: str = TRIBUNAL_PADRAO) -> int:
    """Dias uteis depois de `ref` (exclusive) ate `alvo` (inclusive). Negativo se alvo ja passou."""
    if alvo == ref:
        return 0
    passo = 1 if alvo > ref else -1
    n, d = 0, ref
    while d != alvo:
        d += timedelta(days=passo)
        if passo < 0 or dia_util(d, tribunal):
            n += passo
    return n


def situacao(status: str, prazo_parceiro: date | None, prazo_interno: date | None,
              ref: date | None = None, tribunal: str = TRIBUNAL_PADRAO) -> tuple[str, str]:
    """(codigo, texto) do semaforo da fila."""
    if status == 'cancelada':
        return 'cancelada', 'Cancelada'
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
    faltam = dias_uteis_ate(interno, ref, tribunal)
    if faltam <= 2:
        return 'atencao', f'{faltam} dia(s) útil(eis) para o prazo interno'
    return 'ok', f'{faltam} dias úteis para o prazo interno'


def protocolo(ano: int, sequencia: int) -> str:
    return f'CE-{ano}-{sequencia:04d}'


def agora() -> datetime:
    return datetime.now()
