"""Regras do INSS administrativo: prazos, validacoes, mensagem ao cliente e importacao CSV.

Prazos (conferir no DOU antes de citar em peca):
- Exigencia: 30 dias contados da ciencia. Base: IN PRES/INSS 128/2022 (art. 566, carta de exigencia
  com prazo minimo de 30 dias da ciencia). Prorrogacao so por pedido formal e justificado do interessado.
  Desistencia por falta de cumprimento: a IN PRES/INSS 212/2026 alterou esse prazo; NAO automatizado aqui.
- Recurso ao CRPS: 30 dias contados da ciencia da decisao. Base: Decreto 3.048/99, art. 305, par. 1o.
Os prazos sao contados em dias corridos (ciencia + N), sem ajuste de fim de semana/feriado.
"""
import csv
import io
import re
import unicodedata
from datetime import date, datetime, timedelta
from typing import Optional

PRAZO_EXIGENCIA_DIAS = 30
PRAZO_RECURSO_CRPS_DIAS = 30

STATUS_REQUERIMENTO = {
    'em_analise': 'Em análise',
    'exigencia': 'Com exigência',
    'pericia_agendada': 'Perícia agendada',
    'deferido': 'Deferido',
    'indeferido': 'Indeferido',
    'recurso_crps': 'Recurso ao CRPS',
}
CANAIS = {'meu_inss': 'Meu INSS', '135': '135', 'aps': 'APS'}
STATUS_EXIGENCIA = {'aberta': 'Aberta', 'cumprida': 'Cumprida', 'encerrada': 'Encerrada'}
SITUACOES_PERICIA = {'agendada': 'Agendada', 'realizada': 'Realizada', 'remarcada': 'Remarcada',
                     'nao_compareceu': 'Não compareceu'}
TIPOS_PERICIA = {'medica': 'Perícia médica', 'social': 'Avaliação social'}

# Especies citadas pelo escritorio. Codigo apenas; o nome nao e inventado aqui.
BENEFICIOS_SUGERIDOS = ['B21', 'B31', 'B41', 'B42', 'B80', 'B87', 'B94']

CHECKLIST_PERICIA_MEDICA = [
    'Documento de identidade com foto (RG ou CNH)',
    'Laudos, exames e relatórios médicos recentes',
    'Receitas e lista dos medicamentos em uso',
    'Carteira de trabalho e documentos de vínculos',
    'Comprovante de endereço',
    'Acompanhante, se o cliente precisar de ajuda para o trajeto',
]
CHECKLIST_AVALIACAO_SOCIAL = [
    'Documento de identidade com foto (RG ou CNH)',
    'Comprovante de residência atualizado',
    'Declaração de composição familiar e de renda',
    'Documentos dos dependentes (certidões e identidades)',
    'Contas de água e luz para comprovar a moradia',
]

LINK_ORIENTACOES_PERICIA = 'https://claude.ai/artifact/579apspKJG7qQAXwHWV8Ef'


def hoje() -> date:
    return date.today()


def soma_dias(base: date, dias: int) -> date:
    return base + timedelta(days=dias)


def prazo_exigencia(ciencia: date, dias: int = PRAZO_EXIGENCIA_DIAS) -> date:
    return soma_dias(ciencia, dias or PRAZO_EXIGENCIA_DIAS)


def prazo_recurso(ciencia: Optional[date]) -> Optional[date]:
    return soma_dias(ciencia, PRAZO_RECURSO_CRPS_DIAS) if ciencia else None


def data_iso(v) -> Optional[str]:
    return v.isoformat() if isinstance(v, date) else None


def parse_data(v) -> Optional[date]:
    """Aceita date, DD/MM/AAAA ou AAAA-MM-DD. Vazio vira None. Lanca ValueError se invalida."""
    if v is None or v == '':
        return None
    if isinstance(v, date):
        return v
    s = str(v).strip()
    if not s:
        return None
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d/%m/%y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f'data inválida: {s} (use DD/MM/AAAA)')


def cpf_digitos(v) -> str:
    """Devolve 11 digitos ou '' (vazio). Lanca ValueError se tiver outro tamanho."""
    d = re.sub(r'\D', '', str(v or ''))
    if not d:
        return ''
    if len(d) != 11:
        raise ValueError('CPF deve ter 11 dígitos')
    return d


def cpf_mascarado(d: str) -> str:
    """Lista: mostra so os dois ultimos digitos."""
    if not d:
        return '–'
    return f'***.***.***-{d[-2:]}'


def _sem_acento(v) -> str:
    return unicodedata.normalize('NFKD', str(v or '')).encode('ascii', 'ignore').decode('ascii').lower()


def norm_canal(v: str) -> str:
    s = re.sub(r'[^a-z0-9]', '', _sem_acento(v))
    if s in ('meuinss', 'meu', 'app', 'site'):
        return 'meu_inss'
    if s in ('135',):
        return '135'
    if s in ('aps', 'agencia', 'agenciaaps'):
        return 'aps'
    if not s:
        return 'meu_inss'
    raise ValueError(f'canal inválido: {v} (use Meu INSS, 135 ou APS)')


def norm_status(v: str) -> str:
    s = re.sub(r'[^a-z]', '', _sem_acento(v))
    mapa = {
        'emanalise': 'em_analise', 'analise': 'em_analise',
        'exigencia': 'exigencia', 'comexigencia': 'exigencia',
        'pericia': 'pericia_agendada', 'periciaagendada': 'pericia_agendada',
        'deferido': 'deferido', 'indeferido': 'indeferido',
        'recursocrps': 'recurso_crps', 'recurso': 'recurso_crps',
    }
    if not s:
        return 'em_analise'
    if s in mapa:
        return mapa[s]
    raise ValueError(f'status inválido: {v}')


CAMPOS_CSV = ['cliente', 'cpf', 'beneficio', 'protocolo', 'der', 'nb', 'canal', 'status',
              'ciencia_indeferimento', 'responsavel', 'observacoes']


def ler_csv(texto: str) -> tuple[list[dict], list[dict]]:
    """Le o CSV (separador ; ou ,). Devolve (linhas_validas, erros).
    Cabecalho obrigatorio: cliente. As demais colunas sao opcionais."""
    if texto and texto.startswith('﻿'):
        texto = texto[1:]
    amostra = (texto or '')[:2000]
    sep = ';' if amostra.count(';') >= amostra.count(',') else ','
    leitor = csv.DictReader(io.StringIO(texto or ''), delimiter=sep)
    cabec = [(c or '').strip().lower() for c in (leitor.fieldnames or [])]
    if 'cliente' not in cabec:
        return [], [{'linha': 1, 'erro': 'cabeçalho precisa ter a coluna "cliente"'}]
    leitor.fieldnames = cabec
    validas, erros = [], []
    for n, row in enumerate(leitor, start=2):
        row = {k: (v or '').strip() for k, v in row.items() if k}
        if not any(row.values()):
            continue
        try:
            nome = row.get('cliente', '')
            if not nome:
                raise ValueError('cliente vazio')
            validas.append({
                'cliente': nome[:200],
                'cpf': cpf_digitos(row.get('cpf')),
                'beneficio': row.get('beneficio', '').upper()[:20],
                'protocolo': row.get('protocolo', '')[:60],
                'der': parse_data(row.get('der')),
                'nb': row.get('nb', '')[:30],
                'canal': norm_canal(row.get('canal')),
                'status': norm_status(row.get('status')),
                'ciencia_indeferimento': parse_data(row.get('ciencia_indeferimento')),
                'responsavel': row.get('responsavel', '')[:120],
                'observacoes': row.get('observacoes', ''),
            })
        except ValueError as e:
            erros.append({'linha': n, 'erro': str(e)})
    return validas, erros


def checklist_padrao(tipo: str) -> list[dict]:
    itens = CHECKLIST_PERICIA_MEDICA if tipo == 'medica' else CHECKLIST_AVALIACAO_SOCIAL
    return [{'item': i, 'ok': False} for i in itens]


def mensagem_pericia(cliente: str, pericia: dict) -> str:
    """Texto para o cliente copiar. Nao envia nada: quem envia e a equipe."""
    tipo = TIPOS_PERICIA.get(pericia.get('tipo'), 'Perícia')
    data_txt = parse_data(pericia.get('data')).strftime('%d/%m/%Y') if pericia.get('data') else '[data]'
    linhas = [
        f'Olá, {cliente.split()[0] if cliente else ""}! Tudo bem?',
        '',
        f'Segue a orientação para a sua {tipo.lower()} no INSS.',
        '',
        f'Data: {data_txt}',
        f'Horário: {pericia.get("hora") or "[horário]"}',
        f'Local: {pericia.get("local") or "[local da APS]"}',
        '',
        'Leve estes documentos:',
    ]
    for it in pericia.get('checklist') or []:
        linhas.append(f'- {it.get("item")}')
    linhas += [
        '',
        'Material de orientação completo (leia antes da perícia):',
        LINK_ORIENTACOES_PERICIA,
        '',
        'Chegue com antecedência. Qualquer dúvida, fale com a nossa equipe.',
        '',
        'Faya Barreiros Advocacia',
    ]
    return '\n'.join(linhas)
