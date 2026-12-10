"""Financeiro Faya (entradas, caixa 12%, saidas, despesas mensais privadas, implantacao, importacao CSV).

Acesso: requer_financeiro (admin ou acesso_financeiro). Despesas mensais: so o dono ve as proprias.
Tabelas ff_* (app/fin_faya/banco.py). Dinheiro: centavos no banco, reais na API.
Arquivo aditivo: nao altera fin.py nem os outros fin_*.
"""
import time
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..deps import requer_financeiro
from ..fin_faya.banco import conexao
from ..fin_faya.regras import (
    SEM_SERVICO, TIPOS_LISTA, caixa_de, data_iso, fim_mes, ler_csv, mes_mais, mes_valido,
    por_servico, resumo_mensal, sem_acento, situacao_despesa, tipo_de, totais, valor_cent,
)

router = APIRouter(prefix='/api/fin_faya', tags=['financeiro-faya'])


# ------------------------------------------------------------------ modelos de entrada
class EntradaIn(BaseModel):
    data: str
    cliente: str
    contratante: Optional[str] = None
    servico: Optional[str] = None
    tipo_servico: Optional[str] = None
    valor: float | str
    pago: bool = False
    pago_em: Optional[str] = None


class SaidaIn(BaseModel):
    data: Optional[str] = None
    descricao: str
    classificacao: Optional[str] = None
    tipo: str = 'Extra'          # Fixa | Extra
    recorrencia: str = 'Única'   # Única | Mensal
    valor: float | str
    pago: bool = False
    pago_em: Optional[str] = None
    observacao: Optional[str] = None


class StatusIn(BaseModel):
    ids: list[int]
    pago: bool


class IdsIn(BaseModel):
    ids: list[int]


class DespesaIn(BaseModel):
    mes: str
    nome: str
    valor: float | str
    dia: Optional[int] = None
    obs: Optional[str] = None
    tipo: str = 'fixa'           # fixa | extra
    levar_saida: bool = False


class DespesaPut(BaseModel):
    mes: str
    nome: Optional[str] = None
    valor: Optional[float] = None
    dia: Optional[int] = None
    obs: Optional[str] = None
    pago: Optional[bool] = None


class ImplantacaoIn(BaseModel):
    item: str
    fornecedor: Optional[str] = None
    valor: float | str
    data: Optional[str] = None
    pago: bool = False
    pago_em: Optional[str] = None
    obs: Optional[str] = None


class ImportarIn(BaseModel):
    texto: str
    tipo_padrao: str = 'Entrada'
    simular: bool = True


def _quem(user):
    return getattr(user, 'nome', None) or getattr(user, 'email', None) or 'sistema'


def _hoje():
    return date.today()


def _agora():
    return time.time()


def _erro(e):
    raise HTTPException(400, str(e))


def _dia_do_mes(mes, dia):
    if not dia:
        return None
    ult = int(fim_mes(mes)[-2:])
    return f'{mes}-{min(int(dia), ult):02d}'


# ------------------------------------------------------------------ entradas
def _ent(r):
    d = dict(r)
    c = d['valor_cent']
    d['valor'] = round(c / 100, 2)
    d['caixa'] = round(caixa_de(c) / 100, 2)
    d['liquido'] = round((c - caixa_de(c)) / 100, 2)
    d['pago'] = bool(d['pago'])
    d['status'] = 'Pago' if d['pago'] else 'Pendente'
    d['mes'] = d['data'][:7]
    return d


def _entradas(c):
    return [_ent(r) for r in c.execute('SELECT * FROM ff_entradas').fetchall()]


def _ent_campos(b: EntradaIn):
    data = data_iso(b.data, 'data', obrig=True)
    cliente = (b.cliente or '').strip()
    if not cliente:
        raise ValueError('Informe o cliente ou a descrição')
    cent = valor_cent(b.valor)
    if not cent or cent <= 0:
        raise ValueError('Informe o valor (maior que zero)')
    servico = (b.servico or '').strip() or None
    ts = (b.tipo_servico or '').strip()
    tipo_servico = ts if ts in TIPOS_LISTA else tipo_de(servico)
    pago_em = None
    if b.pago:
        pago_em = data_iso(b.pago_em, 'pago em') or _hoje().isoformat()
    return {'data': data, 'cliente': cliente, 'contratante': (b.contratante or '').strip() or None,
            'servico': servico, 'tipo_servico': tipo_servico, 'valor_cent': cent,
            'pago': 1 if b.pago else 0, 'pago_em': pago_em}


@router.get('/tipos')
def tipos(user=Depends(requer_financeiro)):
    return {'tipos': TIPOS_LISTA, 'sem_servico': SEM_SERVICO}


@router.get('/entradas')
def listar_entradas(de: Optional[str] = None, ate: Optional[str] = None, cliente: Optional[str] = None,
                    contratante: Optional[str] = None, tipo: Optional[str] = None, status: Optional[str] = None,
                    minimo: Optional[float] = None, maximo: Optional[float] = None, mes: Optional[str] = None,
                    user=Depends(requer_financeiro)):
    with conexao() as c:
        todas = _entradas(c)
    cli = sem_acento(cliente)
    mn = valor_cent(minimo) if minimo is not None else None
    mx = valor_cent(maximo) if maximo is not None else None
    out = []
    for r in todas:
        if mes and r['mes'] != mes:
            continue
        if de and r['data'] < de:
            continue
        if ate and r['data'] > ate:
            continue
        if cli and cli not in sem_acento(r['cliente']):
            continue
        if contratante:
            if contratante == '__sem' and r['contratante']:
                continue
            if contratante != '__sem' and r['contratante'] != contratante:
                continue
        if tipo and r['tipo_servico'] != tipo:
            continue
        if status and r['status'] != status:
            continue
        if mn is not None and r['valor_cent'] < mn:
            continue
        if mx is not None and r['valor_cent'] > mx:
            continue
        out.append(r)
    out.sort(key=lambda r: (r['data'], r['cliente'].lower()), reverse=True)
    contratantes = sorted({r['contratante'] for r in todas if r['contratante']})
    clientes = sorted({r['cliente'] for r in todas})
    return {'itens': out, 'totais': totais(out),
            'clientes_distintos': len({sem_acento(r['cliente']) for r in out}),
            'contratantes': contratantes, 'lista_clientes': clientes}


@router.post('/entradas')
def criar_entrada(b: EntradaIn, user=Depends(requer_financeiro)):
    try:
        v = _ent_campos(b)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        cur = c.execute(
            'INSERT INTO ff_entradas (data,cliente,contratante,servico,tipo_servico,valor_cent,pago,pago_em,criado_por,criado_em,atualizado_em) '
            'VALUES (?,?,?,?,?,?,?,?,?,?,?)',
            (v['data'], v['cliente'], v['contratante'], v['servico'], v['tipo_servico'], v['valor_cent'],
             v['pago'], v['pago_em'], _quem(user), _agora(), _agora()))
        return {'id': cur.lastrowid, 'mes': v['data'][:7]}


@router.put('/entradas/{eid}')
def editar_entrada(eid: int, b: EntradaIn, user=Depends(requer_financeiro)):
    try:
        v = _ent_campos(b)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        if not c.execute('SELECT 1 FROM ff_entradas WHERE id=?', (eid,)).fetchone():
            raise HTTPException(404, 'Lançamento não encontrado')
        c.execute(
            'UPDATE ff_entradas SET data=?,cliente=?,contratante=?,servico=?,tipo_servico=?,valor_cent=?,pago=?,pago_em=?,atualizado_em=? WHERE id=?',
            (v['data'], v['cliente'], v['contratante'], v['servico'], v['tipo_servico'], v['valor_cent'],
             v['pago'], v['pago_em'], _agora(), eid))
    return {'ok': True, 'mes': v['data'][:7]}


@router.delete('/entradas/{eid}')
def excluir_entrada(eid: int, user=Depends(requer_financeiro)):
    with conexao() as c:
        c.execute('DELETE FROM ff_entradas WHERE id=?', (eid,))
    return {'ok': True}


@router.post('/entradas/status')
def status_entradas(b: StatusIn, user=Depends(requer_financeiro)):
    hoje = _hoje().isoformat()
    with conexao() as c:
        for i in b.ids:
            if b.pago:
                c.execute('UPDATE ff_entradas SET pago=1, pago_em=COALESCE(pago_em, ?), atualizado_em=? WHERE id=?',
                          (hoje, _agora(), i))
            else:
                c.execute('UPDATE ff_entradas SET pago=0, pago_em=NULL, atualizado_em=? WHERE id=?', (_agora(), i))
    return {'ok': True, 'alterados': len(b.ids)}


@router.post('/entradas/excluir')
def excluir_entradas(b: IdsIn, user=Depends(requer_financeiro)):
    with conexao() as c:
        for i in b.ids:
            c.execute('DELETE FROM ff_entradas WHERE id=?', (i,))
    return {'ok': True, 'excluidos': len(b.ids)}


# ------------------------------------------------------------------ resumo e servicos
@router.get('/resumo')
def resumo(mes: Optional[str] = None, user=Depends(requer_financeiro)):
    m = mes_valido(mes) if mes else _hoje().strftime('%Y-%m')
    with conexao() as c:
        meses = resumo_mensal(_entradas(c))
        despesas = _despesas_resumo(c, user.id, m)
    atual = next((x for x in meses if x['mes'] == m), None)
    sobra = round(atual['liquido'] - despesas['total'], 2) if (atual and despesas) else None
    return {'mes': m, 'atual': atual, 'meses': meses, 'despesas': despesas, 'sobra': sobra,
            'hoje': _hoje().isoformat()}


@router.get('/servicos')
def servicos(mes: Optional[str] = None, user=Depends(requer_financeiro)):
    with conexao() as c:
        rows = _entradas(c)
    base = rows if (not mes or mes == 'todos') else [r for r in rows if r['mes'] == mes]
    return {'lista': por_servico(base), 'totais': totais(base), 'mes': mes or 'todos'}


# ------------------------------------------------------------------ saidas
def _said(r):
    d = dict(r)
    d['valor'] = round(d['valor_cent'] / 100, 2)
    d['pago'] = bool(d['pago'])
    d['status'] = 'Pago' if d['pago'] else 'Pendente'
    return d


@router.get('/saidas')
def listar_saidas(user=Depends(requer_financeiro)):
    with conexao() as c:
        rows = [_said(r) for r in c.execute('SELECT * FROM ff_saidas').fetchall()]
    rows.sort(key=lambda r: -r['valor_cent'])
    tot = sum(r['valor_cent'] for r in rows)
    pend = sum(r['valor_cent'] for r in rows if not r['pago'])
    return {'itens': rows, 'total': round(tot / 100, 2), 'pendente': round(pend / 100, 2),
            'quantidade': len(rows), 'sem_data': sum(1 for r in rows if not r['data']),
            'classificacoes': sorted({r['classificacao'] for r in rows if r['classificacao']})}


def _said_campos(b: SaidaIn):
    desc = (b.descricao or '').strip()
    if not desc:
        raise ValueError('Informe a descrição')
    cent = valor_cent(b.valor)
    if not cent or cent <= 0:
        raise ValueError('Informe o valor (maior que zero)')
    if b.tipo not in ('Fixa', 'Extra'):
        raise ValueError('Tipo: Fixa ou Extra')
    if b.recorrencia not in ('Única', 'Mensal'):
        raise ValueError('Recorrência: Única ou Mensal')
    pago_em = None
    if b.pago:
        pago_em = data_iso(b.pago_em, 'pago em') or _hoje().isoformat()
    return {'data': data_iso(b.data, 'data'), 'descricao': desc,
            'classificacao': (b.classificacao or '').strip() or None,
            'tipo': b.tipo, 'recorrencia': b.recorrencia, 'valor_cent': cent,
            'pago': 1 if b.pago else 0, 'pago_em': pago_em,
            'observacao': (b.observacao or '').strip() or None}


@router.post('/saidas')
def criar_saida(b: SaidaIn, user=Depends(requer_financeiro)):
    try:
        v = _said_campos(b)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        cur = c.execute(
            'INSERT INTO ff_saidas (data,descricao,classificacao,tipo,recorrencia,valor_cent,pago,pago_em,observacao,criado_por,criado_em,atualizado_em) '
            'VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
            (v['data'], v['descricao'], v['classificacao'], v['tipo'], v['recorrencia'], v['valor_cent'],
             v['pago'], v['pago_em'], v['observacao'], _quem(user), _agora(), _agora()))
    return {'id': cur.lastrowid}


@router.put('/saidas/{sid}')
def editar_saida(sid: int, b: SaidaIn, user=Depends(requer_financeiro)):
    try:
        v = _said_campos(b)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        if not c.execute('SELECT 1 FROM ff_saidas WHERE id=?', (sid,)).fetchone():
            raise HTTPException(404, 'Saída não encontrada')
        c.execute(
            'UPDATE ff_saidas SET data=?,descricao=?,classificacao=?,tipo=?,recorrencia=?,valor_cent=?,pago=?,pago_em=?,observacao=?,atualizado_em=? WHERE id=?',
            (v['data'], v['descricao'], v['classificacao'], v['tipo'], v['recorrencia'], v['valor_cent'],
             v['pago'], v['pago_em'], v['observacao'], _agora(), sid))
    return {'ok': True}


@router.delete('/saidas/{sid}')
def excluir_saida(sid: int, user=Depends(requer_financeiro)):
    with conexao() as c:
        c.execute('DELETE FROM ff_saidas WHERE id=?', (sid,))
    return {'ok': True}


@router.post('/saidas/status')
def status_saidas(b: StatusIn, user=Depends(requer_financeiro)):
    hoje = _hoje().isoformat()
    with conexao() as c:
        for i in b.ids:
            if b.pago:
                c.execute('UPDATE ff_saidas SET pago=1, pago_em=COALESCE(pago_em, ?) WHERE id=?', (hoje, i))
            else:
                c.execute('UPDATE ff_saidas SET pago=0, pago_em=NULL WHERE id=?', (i,))
    return {'ok': True, 'alterados': len(b.ids)}


# ------------------------------------------------------------------ despesas mensais (privadas do dono)
# base = fixa (repete de inicio_mes ate fim_mes); ff_despesas_mes = linhas de um mes ja aberto para edicao;
# mes nao aberto = previsao das fixas ativas (id 'b<base>'), congelado na primeira edicao.
def _bases_ativas(c, owner, mes):
    return c.execute(
        'SELECT * FROM ff_despesas_base WHERE owner_id=? AND inicio_mes<=? AND (fim_mes IS NULL OR fim_mes>=?) ORDER BY id',
        (owner, mes, mes)).fetchall()


def _aberto(c, owner, mes):
    return c.execute('SELECT 1 FROM ff_despesas_aberto WHERE owner_id=? AND mes=?', (owner, mes)).fetchone() is not None


def _materializar(c, owner, mes):
    if _aberto(c, owner, mes):
        return
    c.execute('INSERT INTO ff_despesas_aberto (owner_id, mes) VALUES (?,?)', (owner, mes))
    for b in _bases_ativas(c, owner, mes):
        c.execute('INSERT INTO ff_despesas_mes (owner_id,mes,base_id,nome,dia,valor_cent,obs,extra,pago) VALUES (?,?,?,?,?,?,?,0,0)',
                  (owner, mes, b['id'], b['nome'], b['dia'], b['valor_cent'], b['obs']))


def _itens_mes(c, owner, mes):
    """Devolve (aberto, itens)."""
    if _aberto(c, owner, mes):
        rows = c.execute('SELECT * FROM ff_despesas_mes WHERE owner_id=? AND mes=? ORDER BY id', (owner, mes)).fetchall()
        itens = [{'id': r['id'], 'base_id': r['base_id'], 'nome': r['nome'], 'dia': r['dia'], 'valor_cent': r['valor_cent'],
                  'obs': r['obs'], 'extra': bool(r['extra']), 'pago': bool(r['pago']), 'previsao': False} for r in rows]
        return True, itens
    itens = [{'id': f"b{b['id']}", 'base_id': b['id'], 'nome': b['nome'], 'dia': b['dia'], 'valor_cent': b['valor_cent'],
              'obs': b['obs'], 'extra': False, 'pago': False, 'previsao': True} for b in _bases_ativas(c, owner, mes)]
    return False, itens


def _despesas_resumo(c, owner, mes):
    aberto, itens = _itens_mes(c, owner, mes)
    if not itens and not aberto:
        return None   # mes sem despesas registradas: a tela mostra "—"
    tot = sum(i['valor_cent'] for i in itens)
    pago = sum(i['valor_cent'] for i in itens if i['pago'])
    venc = [i for i in itens if not i['pago'] and situacao_despesa(i, mes, _hoje())[1] == 'late']
    return {'total': round(tot / 100, 2), 'pago': round(pago / 100, 2), 'em_aberto': round((tot - pago) / 100, 2),
            'vencidas': len(venc), 'vencido': round(sum(i['valor_cent'] for i in venc) / 100, 2),
            'extras': round(sum(i['valor_cent'] for i in itens if i['extra']) / 100, 2),
            'previsao': not aberto}


def _resolver(c, owner, mes, item_id):
    """Id de linha em ff_despesas_mes. 'b<n>' (previsao) congela o mes antes."""
    sid = str(item_id)
    if sid.startswith('b'):
        base_id = int(sid[1:])
        _materializar(c, owner, mes)
        r = c.execute('SELECT id FROM ff_despesas_mes WHERE owner_id=? AND mes=? AND base_id=?', (owner, mes, base_id)).fetchone()
    else:
        r = c.execute('SELECT id FROM ff_despesas_mes WHERE id=? AND owner_id=? AND mes=?', (int(sid), owner, mes)).fetchone()
    if not r:
        raise HTTPException(404, 'Despesa não encontrada neste mês')
    return r['id']


@router.get('/despesas')
def listar_despesas(mes: Optional[str] = None, user=Depends(requer_financeiro)):
    m = mes_valido(mes) if mes else _hoje().strftime('%Y-%m')
    hoje = _hoje()
    with conexao() as c:
        aberto, itens = _itens_mes(c, user.id, m)
    for i in itens:
        i['valor'] = round(i['valor_cent'] / 100, 2)
        i['situacao'], i['classe'] = situacao_despesa(i, m, hoje)
    itens.sort(key=lambda i: ((i['dia'] or 99), i['nome'].lower()))
    tot = sum(i['valor_cent'] for i in itens)
    return {'mes': m, 'itens': itens, 'previsao': not aberto,
            'total': round(tot / 100, 2),
            'pago': round(sum(i['valor_cent'] for i in itens if i['pago']) / 100, 2)}


@router.post('/despesas')
def criar_despesa(b: DespesaIn, user=Depends(requer_financeiro)):
    try:
        m = mes_valido(b.mes)
        nome = (b.nome or '').strip()
        if not nome:
            raise ValueError('Informe a descrição')
        cent = valor_cent(b.valor)
        if not cent or cent <= 0:
            raise ValueError('Informe o valor (maior que zero)')
        dia = int(b.dia) if b.dia and 1 <= int(b.dia) <= 31 else None
    except ValueError as e:
        _erro(e)
    obs = (b.obs or '').strip() or None
    fixa = b.tipo == 'fixa'
    with conexao() as c:
        _materializar(c, user.id, m)
        base_id = None
        if fixa:
            base_id = c.execute('INSERT INTO ff_despesas_base (owner_id,nome,dia,valor_cent,obs,inicio_mes,fim_mes) VALUES (?,?,?,?,?,?,NULL)',
                                (user.id, nome, dia, cent, obs, m)).lastrowid
            c.execute('INSERT INTO ff_despesas_mes (owner_id,mes,base_id,nome,dia,valor_cent,obs,extra,pago) VALUES (?,?,?,?,?,?,?,0,0)',
                      (user.id, m, base_id, nome, dia, cent, obs))
            # meses ja abertos depois deste tambem recebem a fixa
            for (k,) in c.execute('SELECT mes FROM ff_despesas_aberto WHERE owner_id=? AND mes>?', (user.id, m)).fetchall():
                c.execute('INSERT INTO ff_despesas_mes (owner_id,mes,base_id,nome,dia,valor_cent,obs,extra,pago) VALUES (?,?,?,?,?,?,?,0,0)',
                          (user.id, k, base_id, nome, dia, cent, obs))
        else:
            c.execute('INSERT INTO ff_despesas_mes (owner_id,mes,base_id,nome,dia,valor_cent,obs,extra,pago) VALUES (?,?,NULL,?,?,?,?,1,0)',
                      (user.id, m, nome, dia, cent, obs))
        if b.levar_saida:
            c.execute(
                'INSERT INTO ff_saidas (data,descricao,classificacao,tipo,recorrencia,valor_cent,pago,pago_em,observacao,criado_por,criado_em,atualizado_em) '
                'VALUES (?,?,NULL,?,?,?,0,NULL,?,?,?,?)',
                (_dia_do_mes(m, dia), nome, 'Fixa' if fixa else 'Extra', 'Mensal' if fixa else 'Única',
                 cent, obs, _quem(user), _agora(), _agora()))
    return {'ok': True, 'base_id': base_id}


@router.put('/despesas/{item_id}')
def editar_despesa(item_id: str, b: DespesaPut, user=Depends(requer_financeiro)):
    campos = b.model_dump(exclude_unset=True)
    m = mes_valido(b.mes)
    sets, vals = [], []
    try:
        if 'nome' in campos:
            nome = (campos['nome'] or '').strip()
            if not nome:
                raise ValueError('Informe a descrição')
            sets.append('nome=?')
            vals.append(nome)
        if 'valor' in campos:
            cent = valor_cent(campos['valor'])
            if not cent or cent <= 0:
                raise ValueError('Informe o valor (maior que zero)')
            sets.append('valor_cent=?')
            vals.append(cent)
        if 'dia' in campos:
            d = campos['dia']
            sets.append('dia=?')
            vals.append(int(d) if d and 1 <= int(d) <= 31 else None)
        if 'obs' in campos:
            sets.append('obs=?')
            vals.append((campos['obs'] or '').strip() or None)
        if 'pago' in campos:
            sets.append('pago=?')
            vals.append(1 if campos['pago'] else 0)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        rid = _resolver(c, user.id, m, item_id)
        if sets:
            c.execute(f"UPDATE ff_despesas_mes SET {', '.join(sets)} WHERE id=?", (*vals, rid))
    return {'ok': True}


@router.delete('/despesas/{item_id}')
def excluir_despesa(item_id: str, mes: str, escopo: str = 'este', user=Depends(requer_financeiro)):
    m = mes_valido(mes)
    with conexao() as c:
        rid = _resolver(c, user.id, m, item_id)
        base_id = c.execute('SELECT base_id FROM ff_despesas_mes WHERE id=?', (rid,)).fetchone()['base_id']
        if escopo == 'futuro' and base_id:
            b = c.execute('SELECT * FROM ff_despesas_base WHERE id=? AND owner_id=?', (base_id, user.id)).fetchone()
            if b:
                if b['inicio_mes'] >= m:
                    c.execute('DELETE FROM ff_despesas_base WHERE id=?', (base_id,))
                else:
                    c.execute('UPDATE ff_despesas_base SET fim_mes=? WHERE id=?', (mes_mais(m, -1), base_id))
            c.execute('DELETE FROM ff_despesas_mes WHERE owner_id=? AND base_id=? AND mes>=?', (user.id, base_id, m))
        else:
            c.execute('DELETE FROM ff_despesas_mes WHERE id=?', (rid,))
    return {'ok': True}


# ------------------------------------------------------------------ implantacao
def _impl(r):
    d = dict(r)
    d['valor'] = round(d.pop('valor_cent') / 100, 2)
    d['pago'] = bool(d['pago'])
    return d


@router.get('/implantacao')
def listar_implantacao(user=Depends(requer_financeiro)):
    with conexao() as c:
        rows = [_impl(r) for r in c.execute("SELECT * FROM ff_implantacao ORDER BY COALESCE(data, '9999-12-31'), id").fetchall()]
    tot = sum(r['valor'] for r in rows)
    pago = sum(r['valor'] for r in rows if r['pago'])
    return {'itens': rows, 'total': round(tot, 2), 'pago': round(pago, 2), 'em_aberto': round(tot - pago, 2)}


def _impl_campos(b: ImplantacaoIn):
    item = (b.item or '').strip()
    if not item:
        raise ValueError('Informe o item')
    cent = valor_cent(b.valor)
    if not cent or cent <= 0:
        raise ValueError('Informe o valor (maior que zero)')
    pago_em = None
    if b.pago:
        pago_em = data_iso(b.pago_em, 'pago em') or _hoje().isoformat()
    return {'item': item, 'fornecedor': (b.fornecedor or '').strip() or None, 'valor_cent': cent,
            'data': data_iso(b.data, 'data'), 'pago': 1 if b.pago else 0, 'pago_em': pago_em,
            'obs': (b.obs or '').strip() or None}


@router.post('/implantacao')
def criar_implantacao(b: ImplantacaoIn, user=Depends(requer_financeiro)):
    try:
        v = _impl_campos(b)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        cur = c.execute(
            'INSERT INTO ff_implantacao (item,fornecedor,valor_cent,data,pago,pago_em,obs,criado_por,criado_em,atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?)',
            (v['item'], v['fornecedor'], v['valor_cent'], v['data'], v['pago'], v['pago_em'], v['obs'],
             _quem(user), _agora(), _agora()))
    return {'id': cur.lastrowid}


@router.put('/implantacao/{iid}')
def editar_implantacao(iid: int, b: ImplantacaoIn, user=Depends(requer_financeiro)):
    try:
        v = _impl_campos(b)
    except ValueError as e:
        _erro(e)
    with conexao() as c:
        if not c.execute('SELECT 1 FROM ff_implantacao WHERE id=?', (iid,)).fetchone():
            raise HTTPException(404, 'Gasto não encontrado')
        c.execute('UPDATE ff_implantacao SET item=?,fornecedor=?,valor_cent=?,data=?,pago=?,pago_em=?,obs=?,atualizado_em=? WHERE id=?',
                  (v['item'], v['fornecedor'], v['valor_cent'], v['data'], v['pago'], v['pago_em'], v['obs'], _agora(), iid))
    return {'ok': True}


@router.delete('/implantacao/{iid}')
def excluir_implantacao(iid: int, user=Depends(requer_financeiro)):
    with conexao() as c:
        c.execute('DELETE FROM ff_implantacao WHERE id=?', (iid,))
    return {'ok': True}


@router.post('/implantacao/status')
def status_implantacao(b: StatusIn, user=Depends(requer_financeiro)):
    hoje = _hoje().isoformat()
    with conexao() as c:
        for i in b.ids:
            if b.pago:
                c.execute('UPDATE ff_implantacao SET pago=1, pago_em=COALESCE(pago_em, ?) WHERE id=?', (hoje, i))
            else:
                c.execute('UPDATE ff_implantacao SET pago=0, pago_em=NULL WHERE id=?', (i,))
    return {'ok': True, 'alterados': len(b.ids)}


# ------------------------------------------------------------------ relatorio e importacao CSV
@router.get('/relatorio')
def relatorio(mes: Optional[str] = None, user=Depends(requer_financeiro)):
    m = mes_valido(mes) if mes else _hoje().strftime('%Y-%m')
    with conexao() as c:
        rows = [r for r in _entradas(c) if r['mes'] == m]
    rows.sort(key=lambda r: (r['data'], r['cliente'].lower()))
    return {'mes': m, 'itens': rows, 'totais': totais(rows)}


@router.post('/importar')
def importar(b: ImportarIn, user=Depends(requer_financeiro)):
    """Importa o CSV do relatorio ou de planilha. simular=true so confere e devolve a previa."""
    linhas, gerais = ler_csv(b.texto, b.tipo_padrao)
    if gerais:
        _erro(gerais[0])
    erros, validas, ja = [], [], 0
    with conexao() as c:
        ents = {(r['data'], r['cliente'].strip().lower(), r['valor_cent']) for r in c.execute('SELECT data,cliente,valor_cent FROM ff_entradas')}
        said = {(r['data'], (r['descricao'] or '').strip().lower(), r['valor_cent']) for r in c.execute('SELECT data,descricao,valor_cent FROM ff_saidas')}
        vistos = set()
        for l in linhas:
            if l['erro']:
                erros.append({'linha': l['linha'], 'erro': l['erro']})
                continue
            chave = (l['data'], l['cliente'].strip().lower(), l['valor_cent'])
            existente = ents if l['tipo'] == 'Entrada' else said
            if chave in existente or (l['tipo'], chave) in vistos:
                ja += 1
                continue
            vistos.add((l['tipo'], chave))
            validas.append(l)
        if not b.simular:
            hoje = _hoje().isoformat()
            for l in validas:
                pago = 1 if l['pago'] else 0
                pago_em = (l.get('pago_em') or hoje) if pago else None
                por = _quem(user) + ' (CSV)'
                if l['tipo'] == 'Entrada':
                    c.execute(
                        'INSERT INTO ff_entradas (data,cliente,contratante,servico,tipo_servico,valor_cent,pago,pago_em,criado_por,criado_em,atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                        (l['data'], l['cliente'], l['contratante'], l['servico'], l['tipo_servico'], l['valor_cent'],
                         pago, pago_em, por, _agora(), _agora()))
                else:
                    c.execute(
                        'INSERT INTO ff_saidas (data,descricao,classificacao,tipo,recorrencia,valor_cent,pago,pago_em,observacao,criado_por,criado_em,atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                        (l['data'], l['cliente'], l['classificacao'], l['tipo_despesa'], l['recorrencia'], l['valor_cent'],
                         pago, pago_em, l['observacao'], por, _agora(), _agora()))
    previa = [{'linha': l['linha'], 'tipo': l['tipo'], 'data': l.get('data'), 'cliente': l.get('cliente'),
               'valor': round(l['valor_cent'] / 100, 2), 'pago': l['pago']} for l in validas[:50]]
    return {'simular': b.simular, 'lidas': len(linhas), 'validas': len(validas), 'ja_existiam': ja,
            'erros': erros, 'importadas': 0 if b.simular else len(validas), 'previa': previa}
