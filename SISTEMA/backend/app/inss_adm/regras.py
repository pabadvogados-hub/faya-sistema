"""Regras do INSS administrativo: prazos, validacoes, mensagem ao cliente e importacao CSV.

Prazos (conferir no DOU antes de citar em peca). Calculados por controladoria_motor.prazo_forense.calcular_prazo,
que aplica o processo administrativo (tribunal 'INSS' ou 'CRPS'):
- Exigencia: prazo minimo de 30 dias da ciencia. Base: IN PRES/INSS 128/2022, art. 566 (carta de exigencia).
  Texto do art. 566 conferido em fonte secundaria (LegJur); a IN PRES/INSS 212/2026 (06/08/2026) alterou o art. 566
  (acrescentou par. 9o: prazos suspensos durante a exigencia; e trata da desistencia por falta de manifestacao apos
  30 dias da ciencia, art. 574, par. 4o, II). [CONFERIR] texto integral no DOU. Se a carta trouxer prazo diferente, vale a carta.
- Recurso ao CRPS: 30 dias contados da ciencia da decisao. Base: Decreto 3.048/99, art. 305, par. 1o (redacao dada
  pelo Decreto 10.410/2020; conferida em fonte secundaria). [CONFERIR] texto integral no Planalto.
Regra aplicada (Lei 9.784/1999, art. 66): exclui o dia da ciencia, conta dias corridos, e se o vencimento cair em
sabado, domingo ou feriado nacional, prorroga para o 1o dia util seguinte. Feriados locais do CRPS nao cadastrados.
"""
import csv
import io
import re
import unicodedata
from datetime import date, datetime, timedelta
from typing import Optional

from ..controladoria_motor.prazo_forense import calcular_prazo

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

# Especies (codigo -> nome oficial). Fontes conferidas em 2026-12-10:
# - AEPS 2023, Secao I Beneficios (Ministerio da Previdencia Social, gov.br, publicado 10/10/2024):
#   https://www.gov.br/previdencia/pt-br/assuntos/previdencia-social/arquivos/aeps-2023/secao-i-beneficios/apresentacao-beneficios
#   cobre 21, 31, 32, 36, 41, 42, 87, 88, 91, 92, 94.
# - Boletins Estatisticos da Previdencia Social 2026 (gov.br), tabela de especies: 46, 57 e 80, ex.:
#   https://www.gov.br/previdencia/pt-br/assuntos/previdencia-social/Dados-estatisticos-previdencia-social-e-inss/boletins-da-previdencia-social/2026/beps012026_final.pdf
# B87/B88: a AEPS chama de "amparos assistenciais" (portador de deficiencia e idoso); o nome LOAS vem da Lei 8.742/1993.
BENEFICIOS = {
    'B21': 'Pensão por morte previdenciária',
    'B31': 'Auxílio por incapacidade temporária',
    'B32': 'Aposentadoria por incapacidade permanente',
    'B36': 'Auxílio-acidente previdenciário',
    'B41': 'Aposentadoria por idade',
    'B42': 'Aposentadoria por tempo de contribuição',
    'B46': 'Aposentadoria especial',
    'B57': 'Aposentadoria por tempo de contribuição de professor',
    'B80': 'Salário-maternidade',
    'B87': 'Amparo assistencial ao portador de deficiência (LOAS)',
    'B88': 'Amparo assistencial ao idoso (LOAS)',
    'B91': 'Auxílio por incapacidade temporária acidentário',
    'B92': 'Aposentadoria por incapacidade permanente acidentária',
    'B94': 'Auxílio-acidente acidentário',
}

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


def nome_beneficio(codigo: str) -> str:
    return BENEFICIOS.get((codigo or '').upper().strip(), '')


def prazo_exigencia(ciencia: Optional[date], dias: int = PRAZO_EXIGENCIA_DIAS) -> Optional[date]:
    """Termo final do prazo da exigencia (processo administrativo INSS). None se sem ciencia."""
    if not ciencia:
        return None
    return calcular_prazo(ciencia, dias or PRAZO_EXIGENCIA_DIAS, 'INSS')


def prazo_recurso(ciencia: Optional[date]) -> Optional[date]:
    """Termo final do recurso ao CRPS (30 dias da ciencia da decisao). None se sem ciencia."""
    if not ciencia:
        return None
    return calcular_prazo(ciencia, PRAZO_RECURSO_CRPS_DIAS, 'CRPS')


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
