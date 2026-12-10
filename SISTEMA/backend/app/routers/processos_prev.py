"""Processos e RPVs/precatorios da Faya Barreiros (tela /processos-prev).

Duas abas, tabelas proprias pp_* (nao usa o modulo Processos do sistema):
  Processos: GET/POST /processos, PUT/DELETE /processos/{id}, POST /processos/importar
  RPVs:      GET/POST /rpvs, PUT/DELETE /rpvs/{id}, POST /rpvs/{id}/pagar, POST /rpvs/importar
  Auxiliares: GET /opcoes (listas fixas), GET/PUT /previsao-dias (prazo medio por tipo)

Importar: {"csv": "...", "confirmar": false} devolve o relatorio (linhas validas, erros, ja cadastradas);
com "confirmar": true grava as validas. Todas as rotas exigem login (Bearer).
"""
import json
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Usuario, get_db
from ..deps import requer_admin, usuario_atual
from ..processos_prev import importacao as imp
from ..processos_prev import regras as R
from ..processos_prev.modelos import PpConfig, PpProcesso, PpRpv

router = APIRouter(prefix='/api/processos-prev', tags=['processos-prev'])

CHAVE_DIAS = 'previsao_dias'
ORDEM_ETAPA = {k: i for i, (k, _) in enumerate(R.ETAPAS)}


class ProcessoIn(BaseModel):
    cliente: str = Field(min_length=1, max_length=200)
    numero: str = Field(min_length=1, max_length=60)
    tribunal: str = Field(min_length=1, max_length=40)
    protocolado_em: date | None = None
    parceiro: str = Field('', max_length=200)
    beneficio: str = Field('', max_length=200)
    fase: str = Field('', max_length=120)
    link_autos: str = Field('', max_length=600)


class RpvIn(BaseModel):
    cliente: str = Field(min_length=1, max_length=200)
    numero: str = Field('', max_length=60)
    origem: str = Field('', max_length=120)
    tipo: str = Field(min_length=1, max_length=60)
    etapa: str = 'g3'
    valor: float | None = Field(None, ge=0)
    pasta: str = 'Em andamento'
    data_doc: date | None = None
    situacao: str = Field('', max_length=300)
    conferido_em: date | None = None
    proximo: str = Field('', max_length=300)
    conferir: bool = False
    honorario_pct: float | None = Field(None, ge=0, le=100)
    previsao_manual: date | None = None


class PagarIn(BaseModel):
    data: date | None = None


class ImportarIn(BaseModel):
    csv: str = Field(min_length=1, max_length=2_000_000)
    confirmar: bool = False


class PrevisaoIn(BaseModel):
    dias: dict[str, int]


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _agora() -> datetime:
    return datetime.utcnow()


# Campos de valor: so para quem tem acesso financeiro (admin ou acesso_financeiro), como na Agenda.
CAMPOS_FIN_RPV = ('valor', 'honorario_pct', 'honorario')
KPIS_FIN_RPV = ('valor_abertos', 'valor_pago', 'honorario_previsto')


def _tem_financeiro(u: Usuario) -> bool:
    return u.papel == 'admin' or bool(u.acesso_financeiro)


def _sem_financeiro(d: dict) -> dict:
    """Copia do dict de RPV sem os campos de valor (usuario sem acesso financeiro)."""
    return {k: v for k, v in d.items() if k not in CAMPOS_FIN_RPV}


# ---------------------------------------------------------------- serializacao

def _processo_dict(p: PpProcesso) -> dict:
    return {
        'id': p.id, 'cliente': p.cliente, 'numero': p.numero, 'tribunal': p.tribunal,
        'protocolado_em': _iso(p.protocolado_em), 'parceiro': p.parceiro or '',
        'beneficio': p.beneficio or '', 'fase': p.fase or '', 'link_autos': p.link_autos or '',
    }


def _rpv_dict(r: PpRpv, dias: dict) -> dict:
    base = r.conferido_em or r.data_doc
    if r.etapa == 'pago':
        previsao, automatica = None, False
    elif r.previsao_manual:
        previsao, automatica = r.previsao_manual, False
    else:
        previsao, automatica = R.previsao(r.tipo, base, dias), True
    honorario = None
    if r.valor is not None and r.honorario_pct is not None:
        honorario = round(r.valor * r.honorario_pct / 100, 2)
    return {
        'id': r.id, 'cliente': r.cliente, 'numero': r.numero, 'origem': r.origem or '',
        'tipo': r.tipo, 'etapa': r.etapa, 'etapa_nome': R.NOME_ETAPA.get(r.etapa, r.etapa),
        'valor': r.valor, 'pasta': r.pasta, 'data_doc': _iso(r.data_doc),
        'situacao': r.situacao or '', 'conferido_em': _iso(r.conferido_em),
        'proximo': r.proximo or '', 'conferir': bool(r.conferir),
        'honorario_pct': r.honorario_pct, 'honorario': honorario,
        'previsao': _iso(previsao), 'previsao_automatica': automatica,
        'previsao_manual': _iso(r.previsao_manual), 'pago_em': _iso(r.pago_em),
    }


async def _dias(db: AsyncSession) -> dict:
    row = await db.get(PpConfig, CHAVE_DIAS)
    cfg = json.loads(row.valor) if row else {}
    return R.dias_previsao(cfg)


# ---------------------------------------------------------------- validacoes

def _campos_processo(body: ProcessoIn) -> dict:
    numero = R.formatar_cnj(body.numero)
    erro = R.checar_numero(numero)
    if erro:
        raise HTTPException(422, erro)
    if not R.link_valido(body.link_autos.strip()):
        raise HTTPException(422, 'O link dos autos precisa começar com http:// ou https://.')
    return {
        'cliente': body.cliente.strip(), 'numero': numero,
        'tribunal': body.tribunal.strip().upper(), 'protocolado_em': body.protocolado_em,
        'parceiro': body.parceiro.strip(), 'beneficio': body.beneficio.strip(),
        'fase': body.fase.strip(), 'link_autos': body.link_autos.strip(),
    }


async def _numero_livre(db: AsyncSession, numero: str, ignorar_id: int | None):
    outro = (await db.execute(select(PpProcesso).where(PpProcesso.numero == numero))).scalar_one_or_none()
    if outro and outro.id != ignorar_id:
        raise HTTPException(409, f'Esse número já está cadastrado ({outro.cliente}).')


def _campos_rpv(body: RpvIn) -> dict:
    if body.tipo not in R.TIPOS:
        raise HTTPException(422, 'Tipo inválido.')
    if body.etapa not in ORDEM_ETAPA:
        raise HTTPException(422, 'Etapa inválida.')
    if body.pasta not in R.PASTAS:
        raise HTTPException(422, 'Pasta deve ser "Em andamento" ou "Arquivado".')
    numero = R.formatar_cnj(body.numero) or '[CONFERIR]'
    erro = R.checar_numero(numero)
    if erro:
        raise HTTPException(422, erro)
    return {
        'cliente': body.cliente.strip(), 'numero': numero, 'origem': body.origem.strip(),
        'tipo': body.tipo, 'etapa': body.etapa, 'valor': body.valor, 'pasta': body.pasta,
        'data_doc': body.data_doc, 'situacao': body.situacao.strip(),
        'conferido_em': body.conferido_em, 'proximo': body.proximo.strip(),
        'conferir': body.conferir or numero == '[CONFERIR]',
        'honorario_pct': body.honorario_pct, 'previsao_manual': body.previsao_manual,
    }


async def _resumo_importacao(db: AsyncSession, res: dict, numeros_banco: set, gravar: bool,
                             usuario: Usuario, criar) -> dict:
    novas, ja = [], []
    for v in res['validas']:
        if v['numero'] in numeros_banco:
            ja.append({'numero': v['numero'], 'cliente': v['cliente'], 'motivo': 'Já cadastrado'})
        else:
            novas.append(v)
    rel = {'lidas': len(res['validas']) + len(res['erros']), 'novas': len(novas),
           'ja_cadastradas': ja, 'erros': res['erros'], 'gravado': False}
    if gravar and novas:
        for v in novas:
            db.add(criar(v, usuario))
        await db.commit()
        rel['gravado'] = True
    return rel


# ---------------------------------------------------------------- auxiliares

@router.get('/opcoes')
async def opcoes(_u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    return {
        'tribunais': R.TRIBUNAIS, 'outro': R.OUTRO, 'tipos': R.TIPOS,
        'etapas': [{'id': k, 'nome': n} for k, n in R.ETAPAS], 'pastas': R.PASTAS,
        'previsao_dias': await _dias(db), 'previsao_padrao': R.PREVISAO_PADRAO,
        'modelo_processos': imp.MODELO_PROCESSOS, 'modelo_rpvs': imp.MODELO_RPVS,
    }


@router.get('/previsao-dias')
async def ler_previsao(_u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    return {'dias': await _dias(db), 'padrao': R.PREVISAO_PADRAO}


@router.put('/previsao-dias')
async def salvar_previsao(body: PrevisaoIn, _u: Usuario = Depends(usuario_atual),
                          db: AsyncSession = Depends(get_db)):
    for tipo, n in body.dias.items():
        if tipo not in R.TIPOS:
            raise HTTPException(422, f'Tipo desconhecido: {tipo}')
        if not 0 <= n <= 3650:
            raise HTTPException(422, f'Prazo de {tipo} fora da faixa (0 a 3650 dias).')
    row = await db.get(PpConfig, CHAVE_DIAS)
    if row is None:
        row = PpConfig(chave=CHAVE_DIAS, valor='{}')
        db.add(row)
    row.valor = json.dumps(body.dias, ensure_ascii=False)
    await db.commit()
    return {'dias': await _dias(db), 'padrao': R.PREVISAO_PADRAO}


# ---------------------------------------------------------------- processos

@router.get('/processos')
async def listar_processos(q: str = '', tribunal: str = '', parceiro: str = '',
                           _u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    todos = (await db.execute(select(PpProcesso).order_by(PpProcesso.id.desc()))).scalars().all()
    termo = q.strip().lower()
    itens = []
    for p in todos:
        if termo and not any(termo in (x or '').lower() for x in
                             (p.cliente, p.numero, p.parceiro, p.beneficio, p.fase)):
            continue
        if tribunal and p.tribunal != tribunal:
            continue
        if parceiro == '__sem' and p.parceiro:
            continue
        if parceiro and parceiro != '__sem' and p.parceiro != parceiro:
            continue
        itens.append(_processo_dict(p))
    return {
        'itens': itens, 'total': len(todos),
        'com_parceiro': sum(1 for p in todos if p.parceiro),
        'tribunais': sorted({p.tribunal for p in todos if p.tribunal}),
        'parceiros': sorted({p.parceiro for p in todos if p.parceiro}, key=str.lower),
    }


@router.post('/processos', status_code=201)
async def criar_processo(body: ProcessoIn, u: Usuario = Depends(usuario_atual),
                         db: AsyncSession = Depends(get_db)):
    dados = _campos_processo(body)
    await _numero_livre(db, dados['numero'], None)
    p = PpProcesso(**dados, criado_por=u.email, criado_em=_agora(), alterado_em=_agora())
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return _processo_dict(p)


@router.put('/processos/{pid}')
async def editar_processo(pid: int, body: ProcessoIn, _u: Usuario = Depends(usuario_atual),
                          db: AsyncSession = Depends(get_db)):
    p = await db.get(PpProcesso, pid)
    if p is None:
        raise HTTPException(404, 'Processo não encontrado.')
    dados = _campos_processo(body)
    await _numero_livre(db, dados['numero'], pid)
    for k, v in dados.items():
        setattr(p, k, v)
    p.alterado_em = _agora()
    await db.commit()
    return _processo_dict(p)


@router.delete('/processos/{pid}')
async def excluir_processo(pid: int, _u: Usuario = Depends(requer_admin),
                           db: AsyncSession = Depends(get_db)):
    p = await db.get(PpProcesso, pid)
    if p is None:
        raise HTTPException(404, 'Processo não encontrado.')
    await db.delete(p)
    await db.commit()
    return {'ok': True}


@router.post('/processos/importar')
async def importar_processos(body: ImportarIn, u: Usuario = Depends(usuario_atual),
                             db: AsyncSession = Depends(get_db)):
    try:
        res = imp.importar_processos(body.csv)
    except ValueError as e:
        raise HTTPException(422, str(e))
    numeros = set((await db.execute(select(PpProcesso.numero))).scalars().all())
    criar = lambda v, usr: PpProcesso(**v, criado_por=usr.email, criado_em=_agora(), alterado_em=_agora())
    return await _resumo_importacao(db, res, numeros, body.confirmar, u, criar)


# ---------------------------------------------------------------- RPVs e precatorios

@router.get('/rpvs')
async def listar_rpvs(q: str = '', filtro: str = 'aberto', u: Usuario = Depends(usuario_atual),
                      db: AsyncSession = Depends(get_db)):
    com_fin = _tem_financeiro(u)
    rows = (await db.execute(select(PpRpv).order_by(PpRpv.id))).scalars().all()
    dias = await _dias(db)
    todos = [_rpv_dict(r, dias) for r in rows]
    abertos = [x for x in todos if x['etapa'] != 'pago']
    pagos = [x for x in todos if x['etapa'] == 'pago']
    kpis = {
        'abertos': len(abertos),
        'valor_abertos': round(sum(x['valor'] or 0 for x in abertos), 2),
        'sem_valor_abertos': sum(1 for x in abertos if x['valor'] is None),
        'a_conferir': sum(1 for x in abertos if x['conferir']),
        'pagos': len(pagos),
        'valor_pago': round(sum(x['valor'] or 0 for x in pagos), 2),
        'honorario_previsto': round(sum(x['honorario'] or 0 for x in abertos), 2),
    }
    termo = q.strip().lower()
    itens = []
    for x in todos:
        if filtro == 'aberto' and x['etapa'] == 'pago':
            continue
        if filtro not in ('aberto', 'todos') and x['etapa'] != filtro:
            continue
        if termo and not any(termo in (x[c] or '').lower() for c in
                             ('cliente', 'numero', 'origem', 'situacao', 'tipo', 'proximo')):
            continue
        itens.append(x)
    itens.sort(key=lambda x: (ORDEM_ETAPA.get(x['etapa'], 9), x['cliente'].lower()))
    if not com_fin:
        kpis = {k: v for k, v in kpis.items() if k not in KPIS_FIN_RPV}
        itens = [_sem_financeiro(x) for x in itens]
    return {'itens': itens, 'kpis': kpis, 'total': len(todos),
            'origens': sorted({x['origem'] for x in todos if x['origem']}, key=str.lower)}


@router.post('/rpvs', status_code=201)
async def criar_rpv(body: RpvIn, u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    dados = _campos_rpv(body)
    com_fin = _tem_financeiro(u)
    if not com_fin:
        for k in ('valor', 'honorario_pct'):
            dados.pop(k, None)
    r = PpRpv(**dados, criado_por=u.email, criado_em=_agora(), alterado_em=_agora())
    db.add(r)
    await db.commit()
    await db.refresh(r)
    d = _rpv_dict(r, await _dias(db))
    return d if com_fin else _sem_financeiro(d)


@router.put('/rpvs/{rid}')
async def editar_rpv(rid: int, body: RpvIn, u: Usuario = Depends(usuario_atual),
                     db: AsyncSession = Depends(get_db)):
    r = await db.get(PpRpv, rid)
    if r is None:
        raise HTTPException(404, 'Caso não encontrado.')
    dados = _campos_rpv(body)
    com_fin = _tem_financeiro(u)
    if not com_fin:
        # Sem acesso financeiro, valor e honorario ficam como estao no banco
        for k in ('valor', 'honorario_pct'):
            dados.pop(k, None)
    for k, v in dados.items():
        setattr(r, k, v)
    if r.etapa != 'pago':
        r.pago_em = None
    r.alterado_em = _agora()
    await db.commit()
    d = _rpv_dict(r, await _dias(db))
    return d if com_fin else _sem_financeiro(d)


@router.post('/rpvs/{rid}/pagar')
async def marcar_pago(rid: int, body: PagarIn | None = None, _u: Usuario = Depends(requer_admin),
                      db: AsyncSession = Depends(get_db)):
    r = await db.get(PpRpv, rid)
    if r is None:
        raise HTTPException(404, 'Caso não encontrado.')
    if r.etapa == 'pago':
        raise HTTPException(409, 'Este caso já está marcado como pago.')
    r.etapa = 'pago'
    r.pago_em = (body.data if body and body.data else date.today())
    r.alterado_em = _agora()
    await db.commit()
    return _rpv_dict(r, await _dias(db))


@router.delete('/rpvs/{rid}')
async def excluir_rpv(rid: int, _u: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    r = await db.get(PpRpv, rid)
    if r is None:
        raise HTTPException(404, 'Caso não encontrado.')
    await db.delete(r)
    await db.commit()
    return {'ok': True}


@router.post('/rpvs/importar')
async def importar_rpvs(body: ImportarIn, u: Usuario = Depends(usuario_atual),
                        db: AsyncSession = Depends(get_db)):
    try:
        res = imp.importar_rpvs(body.csv)
    except ValueError as e:
        raise HTTPException(422, str(e))
    numeros = set((await db.execute(select(PpRpv.numero))).scalars().all()) - {'', '[CONFERIR]'}
    com_fin = _tem_financeiro(u)
    criar = lambda v, usr: PpRpv(**(v if com_fin else _sem_financeiro(v)),
                                 criado_por=usr.email, criado_em=_agora(), alterado_em=_agora())
    return await _resumo_importacao(db, res, numeros, body.confirmar, u, criar)
