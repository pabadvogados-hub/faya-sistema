"""INSS administrativo: requerimentos, exigencias, pericias, recursos e importacao CSV.

Prefixo /api/inss_adm. Tabelas inss_* criadas na primeira chamada (create_all restrito a elas).
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Base, Usuario, get_db
from ..deps import requer_admin, usuario_atual
from ..inss_adm import regras as R
from ..inss_adm.modelos import TABELAS, InssExigencia, InssPericia, InssRequerimento

router = APIRouter(prefix='/api/inss_adm', tags=['inss_adm'])

_tabelas_ok = False


async def _garantir(db: AsyncSession) -> None:
    global _tabelas_ok
    if _tabelas_ok:
        return
    await db.run_sync(lambda s: Base.metadata.create_all(s.connection(), tables=TABELAS))
    _tabelas_ok = True


class ItemChecklist(BaseModel):
    item: str
    ok: bool = False


class RequerimentoIn(BaseModel):
    cliente: str
    cpf: Optional[str] = ''
    beneficio: Optional[str] = ''
    protocolo: Optional[str] = ''
    der: Optional[str] = None
    nb: Optional[str] = ''
    canal: Optional[str] = 'meu_inss'
    status: Optional[str] = 'em_analise'
    ciencia_indeferimento: Optional[str] = None
    ultima_consulta: Optional[str] = None
    responsavel: Optional[str] = ''
    observacoes: Optional[str] = ''


class ExigenciaIn(BaseModel):
    ciencia: str
    prazo_dias: Optional[int] = R.PRAZO_EXIGENCIA_DIAS
    descricao: Optional[str] = ''
    checklist: list[ItemChecklist] = []


class ExigenciaPatch(BaseModel):
    descricao: Optional[str] = None
    checklist: Optional[list[ItemChecklist]] = None
    status: Optional[str] = None


class PericiaIn(BaseModel):
    data: str
    hora: Optional[str] = ''
    local: Optional[str] = ''
    tipo: Optional[str] = 'medica'
    checklist: Optional[list[ItemChecklist]] = None
    observacoes: Optional[str] = ''


class PericiaPatch(BaseModel):
    data: Optional[str] = None
    hora: Optional[str] = None
    local: Optional[str] = None
    checklist: Optional[list[ItemChecklist]] = None
    situacao: Optional[str] = None
    observacoes: Optional[str] = None


class ImportarIn(BaseModel):
    csv: str
    confirmar: bool = False


def _data(v):
    try:
        return R.parse_data(v)
    except ValueError as e:
        raise HTTPException(422, str(e))


def _cpf(v):
    try:
        return R.cpf_digitos(v)
    except ValueError as e:
        raise HTTPException(422, str(e))


def _valida_status(v, mapa, campo):
    if v not in mapa:
        raise HTTPException(422, f'{campo} inválido: {v}')
    return v


def _lista(itens):
    return [{'item': str(i.get('item', '')).strip()[:300], 'ok': bool(i.get('ok'))}
            for i in (itens or []) if str(i.get('item', '')).strip()]


def _req_resumo(r: InssRequerimento) -> dict:
    return {
        'id': r.id, 'cliente': r.cliente, 'cpf_mascarado': R.cpf_mascarado(r.cpf),
        'beneficio': r.beneficio, 'beneficio_nome': R.nome_beneficio(r.beneficio), 'protocolo': r.protocolo, 'nb': r.nb,
        'der': R.data_iso(r.der), 'canal': r.canal, 'canal_txt': R.CANAIS.get(r.canal, r.canal),
        'status': r.status, 'status_txt': R.STATUS_REQUERIMENTO.get(r.status, r.status),
        'ultima_consulta': R.data_iso(r.ultima_consulta), 'responsavel': r.responsavel,
        'ciencia_indeferimento': R.data_iso(r.ciencia_indeferimento),
        'recurso_prazo': R.data_iso(R.prazo_recurso(r.ciencia_indeferimento)),
    }


def _exig_dict(e: InssExigencia) -> dict:
    prazo = R.prazo_exigencia(e.ciencia, e.prazo_dias)
    dias = (prazo - R.hoje()).days if prazo else None
    return {
        'id': e.id, 'ciencia': R.data_iso(e.ciencia), 'prazo_dias': e.prazo_dias,
        'prazo_fim': R.data_iso(prazo), 'dias_restantes': dias, 'descricao': e.descricao,
        'checklist': e.checklist or [], 'status': e.status,
        'status_txt': R.STATUS_EXIGENCIA.get(e.status, e.status),
        'cumprida_em': R.data_iso(e.cumprida_em),
    }


def _pericia_dict(p: InssPericia) -> dict:
    return {
        'id': p.id, 'data': R.data_iso(p.data), 'hora': p.hora, 'local': p.local, 'tipo': p.tipo,
        'tipo_txt': R.TIPOS_PERICIA.get(p.tipo, p.tipo), 'checklist': p.checklist or [],
        'situacao': p.situacao, 'situacao_txt': R.SITUACOES_PERICIA.get(p.situacao, p.situacao),
        'observacoes': p.observacoes,
    }


async def _req_ou_404(db: AsyncSession, rid: int) -> InssRequerimento:
    r = await db.get(InssRequerimento, rid)
    if r is None:
        raise HTTPException(404, 'Requerimento não encontrado')
    return r


@router.get('/catalogo')
async def catalogo(_u: Usuario = Depends(usuario_atual)):
    return {
        'status': R.STATUS_REQUERIMENTO, 'canais': R.CANAIS,
        'beneficios': [{'codigo': k, 'nome': v} for k, v in R.BENEFICIOS.items()],
        'situacoes_pericia': R.SITUACOES_PERICIA, 'tipos_pericia': R.TIPOS_PERICIA,
        'prazo_exigencia_dias': R.PRAZO_EXIGENCIA_DIAS, 'prazo_recurso_dias': R.PRAZO_RECURSO_CRPS_DIAS,
        'link_orientacoes_pericia': R.LINK_ORIENTACOES_PERICIA,
    }


@router.get('/resumo')
async def resumo(_u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    hj = R.hoje()
    fim_semana = R.soma_dias(hj, 7)
    reqs = (await db.execute(select(InssRequerimento))).scalars().all()
    contagem = {k: 0 for k in R.STATUS_REQUERIMENTO}
    recursos_abertos = 0
    for r in reqs:
        contagem[r.status] = contagem.get(r.status, 0) + 1
        fim = R.prazo_recurso(r.ciencia_indeferimento)
        if r.status == 'indeferido' and fim and fim >= hj:
            recursos_abertos += 1
    pericias_semana = (await db.execute(
        select(func.count(InssPericia.id)).where(InssPericia.data >= hj, InssPericia.data <= fim_semana,
                                                  InssPericia.situacao == 'agendada'))).scalar() or 0
    exigencias = (await db.execute(select(InssExigencia).where(InssExigencia.status == 'aberta'))).scalars().all()
    a_vencer, vencidas = [], []
    nomes = {r.id: r.cliente for r in reqs}
    for e in exigencias:
        fim = R.prazo_exigencia(e.ciencia, e.prazo_dias)
        if fim is None:
            continue
        item = {'exigencia_id': e.id, 'requerimento_id': e.requerimento_id,
                'cliente': nomes.get(e.requerimento_id, ''), 'prazo_fim': R.data_iso(fim),
                'dias_restantes': (fim - hj).days}
        if fim < hj:
            vencidas.append(item)
        elif fim <= fim_semana:
            a_vencer.append(item)
    a_vencer.sort(key=lambda x: x['prazo_fim'])
    vencidas.sort(key=lambda x: x['prazo_fim'])
    return {
        'hoje': R.data_iso(hj),
        'kpis': {
            'em_analise': contagem.get('em_analise', 0),
            'com_exigencia': contagem.get('exigencia', 0),
            'pericias_semana': pericias_semana,
            'recursos_abertos': recursos_abertos,
        },
        'contagem_status': contagem,
        'exigencias_a_vencer_7d': a_vencer,
        'exigencias_vencidas': vencidas,
    }


@router.get('/requerimentos')
async def listar(q: str = '', status: str = '', _u: Usuario = Depends(usuario_atual),
                 db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    stmt = select(InssRequerimento).order_by(InssRequerimento.atualizado_em.desc())
    if status:
        stmt = stmt.where(InssRequerimento.status == status)
    if q.strip():
        termo = f'%{q.strip()}%'
        stmt = stmt.where(or_(InssRequerimento.cliente.ilike(termo), InssRequerimento.protocolo.ilike(termo),
                              InssRequerimento.nb.ilike(termo), InssRequerimento.beneficio.ilike(termo)))
    rows = (await db.execute(stmt)).scalars().all()
    return {'itens': [_req_resumo(r) for r in rows]}


@router.post('/requerimentos')
async def criar(body: RequerimentoIn, _u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    if not body.cliente.strip():
        raise HTTPException(422, 'Informe o cliente')
    r = InssRequerimento(
        cliente=body.cliente.strip()[:200], cpf=_cpf(body.cpf), beneficio=(body.beneficio or '').upper()[:20],
        protocolo=(body.protocolo or '')[:60], der=_data(body.der), nb=(body.nb or '')[:30],
        canal=_valida_status(body.canal or 'meu_inss', R.CANAIS, 'canal'),
        status=_valida_status(body.status or 'em_analise', R.STATUS_REQUERIMENTO, 'status'),
        ciencia_indeferimento=_data(body.ciencia_indeferimento), ultima_consulta=_data(body.ultima_consulta),
        responsavel=(body.responsavel or '')[:120], observacoes=body.observacoes or '',
    )
    db.add(r)
    await db.commit()
    return _req_resumo(r)


@router.get('/requerimentos/{rid}')
async def detalhe(rid: int, _u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    r = await _req_ou_404(db, rid)
    ex = (await db.execute(select(InssExigencia).where(InssExigencia.requerimento_id == rid)
                           .order_by(InssExigencia.ciencia))).scalars().all()
    pe = (await db.execute(select(InssPericia).where(InssPericia.requerimento_id == rid)
                           .order_by(InssPericia.data))).scalars().all()
    out = _req_resumo(r)
    out['observacoes'] = r.observacoes
    out['exigencias'] = [_exig_dict(e) for e in ex]
    out['pericias'] = [_pericia_dict(p) for p in pe]
    return out


@router.patch('/requerimentos/{rid}')
async def atualizar(rid: int, body: RequerimentoIn, _u: Usuario = Depends(usuario_atual),
                    db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    r = await _req_ou_404(db, rid)
    if not body.cliente.strip():
        raise HTTPException(422, 'Informe o cliente')
    r.cliente = body.cliente.strip()[:200]
    # CPF nao vem de volta na tela (so mascarado): campo vazio mantem o que esta guardado
    if (body.cpf or '').strip():
        r.cpf = _cpf(body.cpf)
    r.beneficio = (body.beneficio or '').upper()[:20]
    r.protocolo = (body.protocolo or '')[:60]
    r.der = _data(body.der)
    r.nb = (body.nb or '')[:30]
    r.canal = _valida_status(body.canal or 'meu_inss', R.CANAIS, 'canal')
    r.status = _valida_status(body.status or 'em_analise', R.STATUS_REQUERIMENTO, 'status')
    r.ciencia_indeferimento = _data(body.ciencia_indeferimento)
    r.ultima_consulta = _data(body.ultima_consulta)
    r.responsavel = (body.responsavel or '')[:120]
    r.observacoes = body.observacoes or ''
    r.atualizado_em = datetime.utcnow()
    await db.commit()
    return _req_resumo(r)


@router.delete('/requerimentos/{rid}')
async def excluir(rid: int, _u: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    r = await _req_ou_404(db, rid)
    await db.execute(delete(InssExigencia).where(InssExigencia.requerimento_id == rid))
    await db.execute(delete(InssPericia).where(InssPericia.requerimento_id == rid))
    await db.delete(r)
    await db.commit()
    return {'ok': True}


@router.post('/requerimentos/{rid}/exigencias')
async def nova_exigencia(rid: int, body: ExigenciaIn, _u: Usuario = Depends(usuario_atual),
                         db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    await _req_ou_404(db, rid)
    ciencia = _data(body.ciencia)
    if ciencia is None:
        raise HTTPException(422, 'Informe a data da ciência')
    e = InssExigencia(requerimento_id=rid, ciencia=ciencia, prazo_dias=body.prazo_dias or R.PRAZO_EXIGENCIA_DIAS,
                      descricao=body.descricao or '', checklist=_lista([i.model_dump() for i in body.checklist]))
    db.add(e)
    await db.commit()
    return _exig_dict(e)


@router.patch('/exigencias/{eid}')
async def atualizar_exigencia(eid: int, body: ExigenciaPatch, _u: Usuario = Depends(usuario_atual),
                              db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    e = await db.get(InssExigencia, eid)
    if e is None:
        raise HTTPException(404, 'Exigência não encontrada')
    if body.descricao is not None:
        e.descricao = body.descricao
    if body.checklist is not None:
        e.checklist = _lista([i.model_dump() for i in body.checklist])
    if body.status is not None:
        _valida_status(body.status, R.STATUS_EXIGENCIA, 'status da exigência')
        e.status = body.status
        e.cumprida_em = R.hoje() if body.status == 'cumprida' else None
    await db.commit()
    return _exig_dict(e)


@router.post('/requerimentos/{rid}/pericias')
async def nova_pericia(rid: int, body: PericiaIn, _u: Usuario = Depends(usuario_atual),
                       db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    await _req_ou_404(db, rid)
    data = _data(body.data)
    if data is None:
        raise HTTPException(422, 'Informe a data')
    tipo = _valida_status(body.tipo or 'medica', R.TIPOS_PERICIA, 'tipo')
    checklist = _lista([i.model_dump() for i in body.checklist]) if body.checklist is not None \
        else R.checklist_padrao(tipo)
    p = InssPericia(requerimento_id=rid, data=data, hora=(body.hora or '')[:5], local=(body.local or '')[:200],
                    tipo=tipo, checklist=checklist, observacoes=body.observacoes or '')
    db.add(p)
    await db.commit()
    return _pericia_dict(p)


@router.patch('/pericias/{pid}')
async def atualizar_pericia(pid: int, body: PericiaPatch, _u: Usuario = Depends(usuario_atual),
                            db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    p = await db.get(InssPericia, pid)
    if p is None:
        raise HTTPException(404, 'Perícia não encontrada')
    if body.data is not None:
        p.data = _data(body.data)
    if body.hora is not None:
        p.hora = body.hora[:5]
    if body.local is not None:
        p.local = body.local[:200]
    if body.checklist is not None:
        p.checklist = _lista([i.model_dump() for i in body.checklist])
    if body.situacao is not None:
        p.situacao = _valida_status(body.situacao, R.SITUACOES_PERICIA, 'situação')
    if body.observacoes is not None:
        p.observacoes = body.observacoes
    await db.commit()
    return _pericia_dict(p)


@router.get('/pericias/{pid}/mensagem')
async def mensagem(pid: int, _u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    """Gera o texto para copiar. Nao envia nada ao cliente."""
    await _garantir(db)
    p = await db.get(InssPericia, pid)
    if p is None:
        raise HTTPException(404, 'Perícia não encontrada')
    r = await _req_ou_404(db, p.requerimento_id)
    return {'texto': R.mensagem_pericia(r.cliente, _pericia_dict(p))}


@router.get('/pericias')
async def pericias_periodo(de: str = '', ate: str = '', _u: Usuario = Depends(usuario_atual),
                           db: AsyncSession = Depends(get_db)):
    await _garantir(db)
    ini = _data(de) or R.hoje()
    fim = _data(ate) or R.soma_dias(ini, 7)
    rows = (await db.execute(select(InssPericia, InssRequerimento.cliente)
                             .join(InssRequerimento, InssRequerimento.id == InssPericia.requerimento_id)
                             .where(InssPericia.data >= ini, InssPericia.data <= fim)
                             .order_by(InssPericia.data, InssPericia.hora))).all()
    return {'itens': [dict(_pericia_dict(p), cliente=c, requerimento_id=p.requerimento_id) for p, c in rows]}


@router.post('/importar')
async def importar(body: ImportarIn, _u: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    """Sem confirmar=true, so valida e mostra o que entraria. Com confirmar=true, grava."""
    await _garantir(db)
    validas, erros = R.ler_csv(body.csv)
    if body.confirmar and validas:
        for v in validas:
            db.add(InssRequerimento(**v))
        await db.commit()
    return {'gravados': len(validas) if body.confirmar else 0, 'validas': len(validas),
            'erros': erros, 'previa': [{'cliente': v['cliente'], 'status': v['status'],
                                        'cpf_mascarado': R.cpf_mascarado(v['cpf'])} for v in validas[:20]]}
