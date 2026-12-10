"""Campos de cada tipo de importacao e o CSV no formato que o modulo de destino le.

Duas camadas:
  - CAMPOS: campos normalizados que o conector guarda (o que vem do Notion / LegalMail).
  - Colunas de destino (CSV_DESTINO): cabecalho exato que o parser do modulo de destino aceita:
      agenda  -> agenda_prev/regras.py (ler_csv_prazos) e routers/agenda_prev.py (importar/csv)
      intimacoes (LegalMail) -> agenda_prev/regras.py (ler_legalmail_csv) e importar/legalmail
      processos -> processos_prev/importacao.py (importar_processos) e POST /processos/importar
CSV: separador ';' e BOM UTF-8, para abrir direto no Excel.
"""
import csv
import io

CAMPOS = {
    # Prazos da base do Notion
    'prazos': ['processo', 'cliente', 'ato', 'vencimento', 'responsavel', 'status', 'observacoes', 'origem_id'],
    # Processos da base do Notion
    'processos': ['processo', 'cliente', 'tribunal', 'beneficio', 'protocolado_em', 'parceiro', 'fase',
                  'link_autos', 'responsavel', 'situacao', 'proximo_passo', 'observacoes', 'origem_id'],
    # Intimacoes do LegalMail
    'intimacoes': ['processo', 'tribunal', 'data_disponibilizacao', 'teor', 'prazo', 'origem'],
}

# Nome da coluna em cada base do Notion (editavel na tela). Vazio = campo nao importado.
MAPEAMENTO_PADRAO = {
    'prazos': {
        'processo': 'Processo', 'cliente': 'Cliente', 'ato': 'Ato', 'vencimento': 'Vencimento',
        'responsavel': 'Responsável', 'status': 'Status', 'observacoes': 'Observações',
    },
    'processos': {
        'processo': 'Processo', 'cliente': 'Cliente', 'tribunal': 'Tribunal', 'beneficio': 'Tipo de ação',
        'protocolado_em': 'Protocolado em', 'parceiro': 'Parceiro', 'fase': 'Fase',
        'link_autos': 'Link dos autos', 'responsavel': 'Responsável', 'situacao': 'Situação',
        'proximo_passo': 'Próximo passo', 'observacoes': 'Observações',
    },
}

# Cabecalhos aceitos pelos modulos de destino (confirmados nos routers e parsers deles)
CSV_DESTINO = {
    'prazos': ['titulo', 'data', 'cliente', 'processo', 'responsavel', 'concluido', 'obs'],
    'processos': ['Cliente', 'Número do processo', 'Tribunal', 'Protocolado em', 'Parceiro',
                  'Benefício/assunto', 'Fase', 'Link dos autos'],
    'intimacoes': ['processo', 'tribunal', 'disponibilizacao', 'dias', 'contagem', 'cliente', 'ato'],
}

# Destino de cada tipo: 'agenda' (routers/agenda_prev) ou 'processos' (routers/processos_prev)
DESTINO_DO_TIPO = {'prazos': 'agenda', 'intimacoes': 'agenda', 'processos': 'processos'}


def linha_destino(tipo: str, it: dict) -> dict:
    """Converte um item normalizado na linha do CSV do modulo de destino."""
    if tipo == 'prazos':
        return {
            'titulo': it.get('ato') or 'Prazo (Notion)',
            'data': it.get('vencimento', ''),
            'cliente': it.get('cliente', ''),
            'processo': it.get('processo', ''),
            'responsavel': it.get('responsavel', ''),
            # o parser da agenda entende 'Feito', 'Concluido', 'Sim' etc.; o resto fica em aberto
            'concluido': it.get('status', ''),
            'obs': it.get('observacoes', ''),
        }
    if tipo == 'processos':
        return {
            'Cliente': it.get('cliente', ''),
            'Número do processo': it.get('processo', ''),
            'Tribunal': it.get('tribunal', ''),
            'Protocolado em': it.get('protocolado_em', ''),
            'Parceiro': it.get('parceiro', ''),
            'Benefício/assunto': it.get('beneficio', ''),
            'Fase': it.get('fase', ''),
            'Link dos autos': it.get('link_autos', ''),
        }
    # intimacoes (LegalMail): a contagem vem do texto do teor; o padrao da agenda e dias uteis
    teor = (it.get('teor') or '').lower()
    return {
        'processo': it.get('processo', ''),
        'tribunal': it.get('tribunal', ''),
        'disponibilizacao': it.get('data_disponibilizacao', ''),
        'dias': '' if it.get('prazo') is None else it.get('prazo'),
        'contagem': 'corridos' if 'corrid' in teor else 'uteis',
        'cliente': '',
        'ato': 'Intimação',
    }


def gerar_csv(tipo: str, itens: list[dict]) -> str:
    cols = CSV_DESTINO[tipo]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=';', lineterminator='\r\n')
    w.writerow(cols)
    for it in itens:
        d = linha_destino(tipo, it)
        w.writerow([_texto(d.get(c)) for c in cols])
    return '﻿' + buf.getvalue()


def _texto(v) -> str:
    """Texto seguro para planilha: '=', '+', '-', '@' e TAB no inicio viram formula no Excel; prefixa apostrofo."""
    if v is None:
        return ''
    s = str(v).replace('\r', ' ').replace('\n', ' ')
    return "'" + s if s[:1] in ('=', '+', '-', '@', '\t') else s
