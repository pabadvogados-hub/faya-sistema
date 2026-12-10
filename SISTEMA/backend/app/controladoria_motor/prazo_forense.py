"""Funcao publica de prazo para as frentes de Agenda e Parcerias.

    from app.controladoria_motor.prazo_forense import calcular_prazo

    calcular_prazo('2026-06-30', 5, 'TJBA')      -> date(2026, 7, 10)
    calcular_prazo('2026-03-02', 30, 'CRPS')     -> date(2026, 4, 1)

data_inicio: data da disponibilizacao no DJEN (judicial) ou data da ciencia (CRPS/INSS).
Retorna o TERMO FINAL (vencimento) como date, ou None se a data for invalida / sem dias.
Para o detalhe (publicacao, inicio da contagem, vencimento interno, avisos, feriados),
use calcular_prazo_detalhado().
"""
from __future__ import annotations

from datetime import date

from . import prazos_tribunal as PT


def calcular_prazo_detalhado(data_inicio, dias: int | None, tribunal: str, orgao: str = '',
                             contagem: str = 'uteis', hoje=None) -> dict:
    return PT.calcular(data_inicio, dias, tribunal, orgao, contagem=contagem, hoje=hoje)


def calcular_prazo(data_inicio, dias: int | None, tribunal: str, orgao: str = '',
                   contagem: str = 'uteis') -> date | None:
    r = calcular_prazo_detalhado(data_inicio, dias, tribunal, orgao, contagem=contagem)
    t = r.get('termo_final')
    return date.fromisoformat(t) if t else None
