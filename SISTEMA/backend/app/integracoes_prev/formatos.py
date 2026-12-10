"""Campos normalizados e formato CSV de cada tipo de importacao.

PROVISORIO: os modulos de destino (agenda_prev, processos_prev) ainda nao estao no disco.
Quando existirem, confirmar as colunas aqui com os routers deles.
CSV: separador ';' e BOM UTF-8, para abrir direto no Excel.
"""
import csv
import io

CAMPOS = {
    # Prazos vindos do Notion (base de prazos) -> agenda do escritorio
    'prazos': ['processo', 'cliente', 'ato', 'vencimento', 'responsavel', 'status', 'observacoes', 'origem_id'],
    # Processos vindos do Notion (base de processos) -> processos_prev
    'processos': ['processo', 'cliente', 'tribunal', 'tipo', 'fase', 'responsavel', 'situacao',
                  'proximo_passo', 'observacoes', 'origem_id'],
    # Intimacoes do LegalMail -> agenda (prazos a computar)
    'intimacoes': ['processo', 'tribunal', 'data_disponibilizacao', 'teor', 'prazo', 'origem'],
}

# Campos que o Notion mapeia por padrao (nomes de coluna a confirmar com a base da Faya)
MAPEAMENTO_PADRAO = {
    'prazos': {
        'processo': 'Processo', 'cliente': 'Cliente', 'ato': 'Ato', 'vencimento': 'Vencimento',
        'responsavel': 'Responsável', 'status': 'Status', 'observacoes': 'Observações',
    },
    'processos': {
        'processo': 'Processo', 'cliente': 'Cliente', 'tribunal': 'Tribunal', 'tipo': 'Tipo de ação',
        'fase': 'Fase', 'responsavel': 'Responsável', 'situacao': 'Situação',
        'proximo_passo': 'Próximo passo', 'observacoes': 'Observações',
    },
}


def gerar_csv(tipo: str, itens: list[dict]) -> str:
    cols = CAMPOS[tipo]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=';', lineterminator='\r\n')
    w.writerow(cols)
    for it in itens:
        w.writerow([_texto(it.get(c)) for c in cols])
    return '﻿' + buf.getvalue()


def _texto(v) -> str:
    if v is None:
        return ''
    return str(v).replace('\r', ' ').replace('\n', ' ')
