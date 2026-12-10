"""Regras puras do Financeiro Faya: tipos de servico, valores, datas, CSV e agregacoes.

Dinheiro sempre em centavos (int) dentro do calculo; a API devolve reais (float, 2 casas).
Caixa = 12% de cada entrada; total liquido = 88%.
"""
import calendar
import csv
import io
import re
import unicodedata
from datetime import date

CAIXA_PCT = 12

# Ordem importa: a primeira regra que bater vence (mesma regra da tela original).
TIPOS = [
    (r'planejamento', 'Planejamento'),
    (r'liquida', 'Liquidação'),
    (r'implanta', 'Implantação'),
    (r'revis', 'Análise de revisão'),
    (r'analise|analize', 'Análise previdenciária'),
    (r'inicial', 'Petição inicial'),
    (r'peti|recurso|replica|impugna|manifesta|quesito|mandado|subsidio|requeriment|pedido|interdi', 'Petições e recursos'),
    (r'rpv|sucumb|honorar', 'RPV e honorários'),
    (r'consult', 'Consultoria'),
    (r'calc|atualiza|rmi|causa|apura|restitui|conferencia|proposta|parcelamento|desmembr|acordo', 'Cálculos e atualizações'),
]
TIPOS_LISTA = [nome for _, nome in TIPOS] + ['Outros']
SEM_SERVICO = 'Sem serviço'


def sem_acento(s):
    t = unicodedata.normalize('NFD', str(s or ''))
    return t.encode('ascii', 'ignore').decode().lower().strip()


def tipo_de(servico):
    if not servico or not str(servico).strip():
        return SEM_SERVICO
    t = sem_acento(servico)
    for rx, nome in TIPOS:
        if re.search(rx, t):
            return nome
    return 'Outros'


def valor_cent(v):
    """Aceita numero (JSON) ou texto pt-BR ('1.250,00'). Devolve centavos ou None se vazio."""
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        return int(round(float(v) * 100))
    s = re.sub(r'[^\d,.\-]', '', str(v))
    if not s:
        return None
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    elif len(re.findall(r'\.', s)) > 1 or re.search(r'\.\d{3}$', s):
        s = s.replace('.', '')
    try:
        return int(round(float(s) * 100))
    except ValueError:
        raise ValueError('valor invalido: escreva so o numero, ex.: 1.250,00')


def caixa_de(cent):
    """12% de um valor em centavos, arredondado (meio para cima)."""
    return (cent * CAIXA_PCT + 50) // 100


def data_iso(s, campo='data', obrig=False):
    if s is None or str(s).strip() == '':
        if obrig:
            raise ValueError(f'{campo}: informe a data')
        return None
    t = str(s).strip()[:10]
    m = re.match(r'^(\d{2})/(\d{2})/(\d{4})$', t)
    if m:
        t = f'{m[3]}-{m[2]}-{m[1]}'
    try:
        return date.fromisoformat(t[:10]).isoformat()
    except ValueError:
        raise ValueError(f'{campo}: data invalida (use AAAA-MM-DD ou DD/MM/AAAA)')


def mes_valido(m):
    if not re.match(r'^\d{4}-(0[1-9]|1[0-2])$', str(m or '')):
        raise ValueError('mes invalido (use AAAA-MM)')
    return m


def mes_mais(m, n):
    y, mo = map(int, m.split('-'))
    idx = y * 12 + (mo - 1) + n
    return f'{idx // 12}-{idx % 12 + 1:02d}'


def fim_mes(m):
    y, mo = map(int, m.split('-'))
    return f'{m}-{calendar.monthrange(y, mo)[1]:02d}'


def _r(c):
    return round(c / 100, 2)


def totais(itens):
    """itens: dicts com valor_cent (int) e pago (bool). Valores em reais."""
    n = len(itens)
    tot = sum(i['valor_cent'] for i in itens)
    cx = sum(caixa_de(i['valor_cent']) for i in itens)
    pago = sum(i['valor_cent'] for i in itens if i['pago'])
    return {
        'n': n, 'total': _r(tot), 'caixa': _r(cx), 'liquido': _r(tot - cx),
        'pago': _r(pago), 'a_receber': _r(tot - pago),
        'ticket': _r(round(tot / n)) if n else 0.0,
    }


def resumo_mensal(itens):
    """Uma linha por mes com entradas. 'ant' = total do mes anterior com entradas."""
    por = {}
    for i in itens:
        por.setdefault(i['mes'], []).append(i)
    out, ant = [], None
    for mes in sorted(por):
        t = totais(por[mes])
        t['mes'] = mes
        t['ant'] = ant
        ant = t['total']
        out.append(t)
    return out


def por_servico(itens):
    por = {}
    for i in itens:
        por.setdefault(i['tipo_servico'], []).append(i)
    tot = sum(i['valor_cent'] for i in itens) or 0
    lista = []
    for tipo, grupo in por.items():
        t = totais(grupo)
        cent = sum(i['valor_cent'] for i in grupo)
        t['tipo'] = tipo
        t['part'] = round(cent / tot, 4) if tot else 0.0
        lista.append(t)
    lista.sort(key=lambda x: -x['total'])
    return lista


def situacao_despesa(item, mes, hoje):
    """hoje: date. Devolve (rotulo, classe)."""
    if item.get('pago'):
        return 'Pago', 'ok'
    hm = f'{hoje.year}-{hoje.month:02d}'
    dia = hoje.day
    if mes < hm:
        return 'Vencida', 'late'
    if mes > hm or item.get('dia') is None:
        return 'Em aberto', 'pend'
    if item['dia'] < dia:
        return 'Vencida', 'late'
    if item['dia'] == dia:
        return 'Vence hoje', 'pend'
    return 'Em aberto', 'pend'


# ------------------------------------------------------------------ CSV
_CAB = {
    'data': 'data', 'cliente': 'cliente', 'descricao': 'cliente', 'contratante': 'contratante',
    'servico': 'servico', 'valor': 'valor', 'status': 'status', 'pago_em': 'pago_em',
    'tipo': 'tipo', 'tipo_servico': 'tipo_servico', 'tipo_de_servico': 'tipo_servico',
    'classificacao': 'classificacao', 'tipo_despesa': 'tipo_despesa', 'recorrencia': 'recorrencia',
    'observacao': 'observacao',
}


def ler_csv(texto, tipo_padrao='Entrada'):
    """Le o CSV (';' ou ','; cabecalho com data, cliente, valor... ou o mesmo do relatorio).

    Devolve (linhas, erros_gerais). Cada linha: dict pronto para gravar, ou com 'erro'.
    Linha sem coluna 'tipo' usa tipo_padrao ('Entrada' ou 'Saída').
    """
    texto = (texto or '').lstrip('\ufeff')
    primeira = texto.splitlines()[0] if texto.strip() else ''
    delim = ';' if primeira.count(';') >= primeira.count(',') else ','
    rows = [r for r in csv.reader(io.StringIO(texto), delimiter=delim) if any(c.strip() for c in r)]
    if not rows:
        return [], ['Arquivo vazio.']
    cab = [_CAB.get(sem_acento(h).replace(' ', '_').replace('ç', 'c'), None) for h in rows[0]]
    if 'valor' not in cab or ('cliente' not in cab and 'descricao' not in cab):
        return [], ['Cabeçalho precisa ter pelo menos as colunas "Valor" e "Cliente" (ou "Descrição").']
    saida = []
    for n, r in enumerate(rows[1:], start=2):
        # linhas de total do relatorio ("Total do mes", "Caixa 12%") nao sao lancamentos
        if not r or not r[0].strip() or sem_acento(r[0]).startswith(('total', 'caixa', 'liquido', 'recebido', 'a receber')):
            continue
        d = {c: (r[i].strip() if i < len(r) else '') for i, c in enumerate(cab) if c}
        item = {'linha': n, 'erro': None}
        try:
            t = sem_acento(d.get('tipo') or tipo_padrao)
            tipo = 'Saída' if t.startswith('said') or t.startswith('desp') else 'Entrada'
            item['tipo'] = tipo
            item['valor_cent'] = valor_cent(d.get('valor'))
            if not item['valor_cent'] or item['valor_cent'] <= 0:
                raise ValueError('valor invalido ou zero')
            pago_txt = sem_acento(d.get('status'))
            item['pago'] = pago_txt.startswith('pago') or pago_txt in ('sim', 'x', '1')
            item['pago_em'] = data_iso(d.get('pago_em'), 'pago em') if d.get('pago_em') else None
            item['data'] = data_iso(d.get('data'), 'data', obrig=(tipo == 'Entrada'))
            item['cliente'] = d.get('cliente') or d.get('descricao') or ''
            if not item['cliente']:
                raise ValueError('cliente/descrição vazio')
            if tipo == 'Entrada':
                item['contratante'] = d.get('contratante') or None
                item['servico'] = d.get('servico') or None
                ts = d.get('tipo_servico') or ''
                item['tipo_servico'] = ts if ts in TIPOS_LISTA else tipo_de(item['servico'])
            else:
                item['classificacao'] = d.get('classificacao') or None
                item['tipo_despesa'] = d.get('tipo_despesa') or 'Extra'
                item['recorrencia'] = d.get('recorrencia') or 'Única'
                item['observacao'] = d.get('observacao') or None
        except ValueError as e:
            item['erro'] = str(e)
        saida.append(item)
    return saida, []
