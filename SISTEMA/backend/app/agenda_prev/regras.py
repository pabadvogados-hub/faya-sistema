"""Regras puras da Agenda do escritorio (sem banco, sem FastAPI).

Tipos, servicos (com normalizacao), datas, leitura de CSV em lote e leitura do texto
das intimacoes do LegalMail. O calculo do prazo final em dias uteis NAO fica aqui: quem
chama e o router, que usa controladoria_motor.motor_prazos.calcular_prazo (sem alterar).
"""
import csv
import hashlib
import io
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

# Salvador/BA: UTC-3 fixo (a Bahia nao tem horario de verao). Evita depender de tzdata no Windows.
FUSO_BA = timezone(timedelta(hours=-3))

TIPOS = {
    'Deadline': 'Prazo',
    'Hearing': 'Audiência',
    'Event': 'Compromisso',
    'Task': 'Tarefa',
    'Meeting': 'Reunião',
    'Dispatch': 'Despacho',
    'MedicalExam': 'Perícia',
    'CalculoPrev': 'Cálculo Previdenciário',
    'Protocolo': 'Protocolo',
}

# Rotulos e apelidos aceitos na importacao (chave ja normalizada, sem acento, minuscula)
_ALIAS_TIPO = {
    'prazo': 'Deadline', 'deadline': 'Deadline',
    'audiencia': 'Hearing', 'hearing': 'Hearing',
    'compromisso': 'Event', 'event': 'Event',
    'tarefa': 'Task', 'task': 'Task',
    'reuniao': 'Meeting', 'meeting': 'Meeting',
    'despacho': 'Dispatch', 'dispatch': 'Dispatch',
    'pericia': 'MedicalExam', 'medicalexam': 'MedicalExam',
    'calculo previdenciario': 'CalculoPrev', 'calculo': 'CalculoPrev', 'calculoprev': 'CalculoPrev',
    'protocolo': 'Protocolo',
}

RESPONSAVEIS_PADRAO = ['Faya Barreiros', 'João Vitor']

# Lista de servicos do escritorio. Nomes antigos (ANALISE PREV, REVISAO...) sao unificados.
SERV_BASE = [
    'Petição', 'Protocolo', 'Req. adm', 'Cálculo previdenciário', 'Análise previdenciária',
    'Planejamento previdenciário', 'Liquidação de sentença', 'Análise de revisão', 'Proc. Judicial',
]
SERV_MAP = {
    'analise prev': 'Análise previdenciária', 'analise previdenciaria': 'Análise previdenciária',
    'revisao': 'Análise de revisão', 'analise de revisao': 'Análise de revisão',
    'calculo': 'Cálculo previdenciário', 'calculo previdenciario': 'Cálculo previdenciário',
    'planejamento': 'Planejamento previdenciário', 'planejamento previdenciario': 'Planejamento previdenciário',
    'liquidacao': 'Liquidação de sentença', 'liquidacao de sentenca': 'Liquidação de sentença',
    'peticao': 'Petição', 'inicial': 'Petição',
    'protocolo/distribuicao': 'Protocolo', 'protocolo': 'Protocolo',
    'req. adm': 'Req. adm', 'req adm': 'Req. adm',
}

# Tribunal pelo segmento J.TR do numero CNJ (NNNNNNN-DD.AAAA.J.TR.OOOO)
_UF_TR = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR',
          'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SE', 'SP', 'TO']
_CNJ_RE = re.compile(r'\b(\d{7})-?(\d{2})\.?(\d{4})\.?(\d)\.?(\d{2})\.?(\d{4})\b')


def norm(s):
    """Minuscula sem acento (para comparar e casar nomes)."""
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower().strip()


def canon_servico(s):
    s = str(s or '').strip()
    if not s:
        return ''
    k = norm(s)
    if k in SERV_MAP:
        return SERV_MAP[k]
    for oficial in SERV_BASE:
        if norm(oficial) == k:
            return oficial
    return s[:1].upper() + s[1:].lower()


def hoje_ba():
    return datetime.now(FUSO_BA).date()


def iso_valido(v):
    """'2026-10-05' -> '2026-10-05'; qualquer outra coisa -> None."""
    try:
        return date.fromisoformat(str(v or '')[:10]).isoformat()
    except ValueError:
        return None


def data_br_ou_iso(v):
    """Aceita AAAA-MM-DD, DD/MM/AAAA e DD/MM/AA. Devolve AAAA-MM-DD ou None."""
    s = str(v or '').strip()
    if not s:
        return None
    if re.match(r'^\d{4}-\d{2}-\d{2}', s):
        return iso_valido(s)
    m = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$', s)
    if not m:
        return None
    ano = int(m.group(3))
    if ano < 100:
        ano += 2000
    try:
        return date(ano, int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def dinheiro_centavos(v):
    """'R$ 1.500,00' / '1500.5' / '1500' -> 150000 (centavos). Texto invalido -> 0."""
    s = re.sub(r'[^\d,.\-]', '', str(v or ''))
    if not s:
        return 0
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    elif s.count('.') > 1 or re.search(r'\.\d{3}$', s):
        s = s.replace('.', '')
    try:
        return max(0, round(float(s) * 100))
    except ValueError:
        return 0


def chave_hash(*partes):
    return hashlib.sha1('|'.join(norm(p) for p in partes).encode('utf-8')).hexdigest()


def tipo_de(rotulo_ou_chave):
    """Aceita a chave (Deadline), o rotulo (Prazo) ou apelido. Desconhecido -> None."""
    s = str(rotulo_ou_chave or '').strip()
    if s in TIPOS:
        return s
    k = norm(s)
    for chave, rot in TIPOS.items():
        if norm(rot) == k:
            return chave
    return _ALIAS_TIPO.get(k)


def _tribunal_do_cnj(numero):
    m = _CNJ_RE.search(numero or '')
    if not m:
        return ''
    j, tr = m.group(4), int(m.group(5))
    if j == '8' and 1 <= tr <= len(_UF_TR):
        return 'TJ' + _UF_TR[tr - 1]
    if j == '4' and 1 <= tr <= 6:
        return 'TRF%d' % tr
    if j == '5' and 1 <= tr <= 24:
        return 'TRT%d' % tr
    if j == '3' and tr == 0:
        return 'STJ'
    if j == '1' and tr == 0:
        return 'STF'
    return ''


def numero_cnj(s):
    m = _CNJ_RE.search(str(s or ''))
    if not m:
        return ''
    return '%s-%s.%s.%s.%s.%s' % m.groups()


# ----------------------------------------------------------------- CSV em lote
_CAMPOS_CSV = {
    'titulo': ['titulo', 'nome', 'name', 'tarefa', 'task', 'assunto', 'descricao', 'atividade'],
    'data': ['data', 'date', 'vencimento', 'prazo final', 'data do prazo', 'due', 'data prazo', 'prazo'],
    'hora': ['hora', 'horario', 'time'],
    'cliente': ['cliente', 'client', 'parte'],
    'contratante': ['contratante', 'contratante/parceiro', 'parceiro'],
    'servico': ['servico', 'serviço', 'service'],
    'tipo': ['tipo', 'type'],
    'responsavel': ['responsavel', 'responsável', 'owner', 'resp'],
    'honorarios': ['honorarios', 'honorários', 'valor', 'honorario', 'fee'],
    'obs': ['obs', 'observacoes', 'observações', 'notas', 'notes', 'observacao'],
    'concluido': ['concluido', 'concluído', 'feito', 'status', 'done'],
    'processo': ['processo', 'numero', 'número', 'cnj', 'process'],
    'tribunal': ['tribunal', 'court'],
    'url': ['url', 'link'],
}


def _sem_acento_cab(c):
    return norm(c).replace('_', ' ').strip()


def _mapa_colunas(cabecalho):
    mapa = {}
    for i, c in enumerate(cabecalho):
        k = _sem_acento_cab(c)
        for campo, aliases in _CAMPOS_CSV.items():
            if campo not in mapa and k in [norm(a) for a in aliases]:
                mapa[campo] = i
    return mapa


def _separador(linha):
    conta = {d: linha.count(d) for d in (';', '\t', ',')}
    return max(conta, key=conta.get) if any(conta.values()) else ';'


def _bool_sim(v):
    return norm(v) in ('sim', 's', 'yes', 'y', 'true', '1', 'x', 'concluido', 'concluído', 'feito', 'done')


def ler_csv_prazos(texto):
    """CSV (; , ou TAB) em lote. Devolve (linhas_validas, erros). Cada linha valida ja vem com
    os campos normalizados; erro traz o numero da linha e o motivo. Nada e gravado aqui."""
    texto = str(texto or '').lstrip('﻿')
    linhas = [l for l in texto.splitlines() if l.strip()]
    if not linhas:
        return [], [{'linha': 0, 'motivo': 'arquivo vazio'}]
    sep = _separador(linhas[0])
    leitor = list(csv.reader(linhas, delimiter=sep))
    cab = leitor[0]
    mapa = _mapa_colunas(cab)
    if 'titulo' not in mapa or 'data' not in mapa:
        return [], [{'linha': 1, 'motivo': 'o cabecalho precisa ter as colunas titulo e data '
                                             '(ex.: titulo;data;cliente;servico;responsavel;tipo)'}]
    ok, erros = [], []
    for n, row in enumerate(leitor[1:], start=2):
        def cel(campo):
            i = mapa.get(campo)
            return row[i].strip() if i is not None and i < len(row) else ''
        titulo = cel('titulo')
        data = data_br_ou_iso(cel('data'))
        if not titulo:
            erros.append({'linha': n, 'motivo': 'titulo vazio'})
            continue
        if not data:
            erros.append({'linha': n, 'motivo': 'data invalida (use AAAA-MM-DD ou DD/MM/AAAA): %r' % cel('data')})
            continue
        tipo = tipo_de(cel('tipo')) or 'Deadline'
        hora = cel('hora')
        if hora and not re.match(r'^\d{1,2}:\d{2}$', hora):
            hora = ''
        ok.append({
            'titulo': titulo[:300], 'cliente': cel('cliente')[:200], 'contratante': cel('contratante')[:200],
            'servico': canon_servico(cel('servico'))[:120], 'processo': numero_cnj(cel('processo')) or cel('processo')[:60],
            'tribunal': cel('tribunal')[:60].upper(), 'data': data, 'hora': hora, 'tipo': tipo,
            'responsavel': cel('responsavel')[:120], 'honorarios': dinheiro_centavos(cel('honorarios')),
            'obs': cel('obs')[:4000], 'concluido': _bool_sim(cel('concluido')), 'url': cel('url')[:500],
            'linha': n,
        })
    return ok, erros


# ----------------------------------------------------------------- LegalMail
_RE_DISP = re.compile(r'(?:disponibiliz\w*|publica\w*)[^\d\n]{0,40}(\d{2}/\d{2}/\d{4})', re.I)
_RE_PRAZO = re.compile(r'(\d{1,3})\s*(?:\([^)]{1,20}\)\s*)?dias?\s*(úteis|uteis|corridos?)?', re.I)
_RE_ATO = re.compile(r'(?:tipo de ato|ato|intima[cç][aã]o)\s*[:\-]\s*([^\n|]{3,120})', re.I)
_RE_PARTE = re.compile(r'(?:parte|cliente|reclamante|requerente|autor(?:a)?|exequente)\s*[:\-]\s*([^\n|]{3,120})', re.I)
_RE_TRIB_TXT = re.compile(r'\b(TJ[A-Z]{2}|TRT\s?\d{1,2}|TRF\s?\d|TST|STJ|STF)\b', re.I)


def _campos_bloco(bloco, numero):
    disp = None
    m = _RE_DISP.search(bloco)
    if m:
        disp = data_br_ou_iso(m.group(1))
    dias = contagem = None
    i = norm(bloco).find('prazo')
    trecho = bloco[i:] if i >= 0 else bloco
    m = _RE_PRAZO.search(trecho)
    if m:
        dias = int(m.group(1))
        contagem = 'corridos' if (m.group(2) or '').lower().startswith('corrid') else 'uteis'
    tribunal = _tribunal_do_cnj(numero)
    if not tribunal:
        m = _RE_TRIB_TXT.search(bloco)
        if m:
            tribunal = re.sub(r'\s', '', m.group(1)).upper()
    ato = _RE_ATO.search(bloco)
    parte = _RE_PARTE.search(bloco)
    return {
        'numero': numero, 'tribunal': tribunal, 'disponibilizacao': disp, 'dias': dias,
        'contagem': contagem or 'uteis',
        'ato': (ato.group(1).strip() if ato else 'Intimação'),
        'cliente': (parte.group(1).strip() if parte else ''),
    }


def ler_legalmail_texto(texto):
    """Texto colado do e-mail (ou varias intimacoes em sequencia). Agrupa pelo numero CNJ.
    Devolve lista de intimacoes; as que nao trazem numero, data de disponibilizacao ou
    quantidade de dias ficam com 'faltando' preenchido e NAO devem ser gravadas."""
    texto = str(texto or '').replace('\r', '')
    achados = list(_CNJ_RE.finditer(texto))
    grupos = {}
    ordem = []
    for k, m in enumerate(achados):
        numero = numero_cnj(m.group(0))
        fim = achados[k + 1].start() if k + 1 < len(achados) else len(texto)
        ini = m.start()
        if numero not in grupos:
            grupos[numero] = ''
            ordem.append(numero)
        grupos[numero] += texto[ini:fim] + '\n'
    out = []
    for numero in ordem:
        c = _campos_bloco(grupos[numero], numero)
        faltando = [n for n, v in (('disponibilizacao', c['disponibilizacao']), ('dias', c['dias'])) if not v]
        c['faltando'] = faltando
        out.append(c)
    return out


def ler_legalmail_csv(texto):
    """Mesmo conteudo em CSV (colunas processo/numero, tribunal, disponibilizacao/data, dias/prazo,
    contagem, cliente, ato)."""
    texto = str(texto or '').lstrip('﻿')
    linhas = [l for l in texto.splitlines() if l.strip()]
    if len(linhas) < 2:
        return []
    sep = _separador(linhas[0])
    leitor = list(csv.reader(linhas, delimiter=sep))
    cab = {norm(c).replace(' ', '_'): i for i, c in enumerate(leitor[0])}

    def pega(row, *nomes):
        for nm in nomes:
            i = cab.get(nm)
            if i is not None and i < len(row):
                return row[i].strip()
        return ''
    out = []
    for row in leitor[1:]:
        numero = numero_cnj(pega(row, 'processo', 'numero', 'número', 'cnj')) or pega(row, 'processo', 'numero')
        disp = data_br_ou_iso(pega(row, 'disponibilizacao', 'disponibilização', 'publicacao', 'data'))
        dias_txt = pega(row, 'dias', 'prazo_dias', 'prazo')
        dm = re.search(r'\d{1,3}', dias_txt)
        dias = int(dm.group(0)) if dm else None
        cont = norm(pega(row, 'contagem', 'tipo_contagem'))
        trib = pega(row, 'tribunal').upper().replace(' ', '')
        if not trib and numero:
            trib = _tribunal_do_cnj(numero)
        out.append({
            'numero': numero, 'tribunal': trib, 'disponibilizacao': disp, 'dias': dias,
            'contagem': 'corridos' if cont.startswith('corrid') else 'uteis',
            'ato': pega(row, 'ato', 'tipo_ato', 'tipo') or 'Intimação',
            'cliente': pega(row, 'cliente', 'parte'),
            'faltando': [n for n, v in (('disponibilizacao', disp), ('dias', dias), ('processo', numero)) if not v],
        })
    return out
