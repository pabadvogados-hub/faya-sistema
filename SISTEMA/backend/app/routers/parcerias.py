"""PARCERIAS - demandas externas de calculo de advogados parceiros (POP-PREV-06).

Interno (login):
  GET    /api/parcerias/resumo                    KPIs + ranking de parceiros
  GET    /api/parcerias/demandas                  fila por prazo interno (?status=)
  POST   /api/parcerias/demandas                  lancamento manual
  GET    /api/parcerias/demandas/{id}             detalhe (+ anexos)
  PATCH  /api/parcerias/demandas/{id}             status, valor, prazo, observacoes...
  POST   /api/parcerias/demandas/{id}/cobrar      cobranca Asaas (simulada sem chave)
  GET    /api/parcerias/parceiros                 parceiros e link de pedido
  POST   /api/parcerias/parceiros                 cadastra parceiro (gera token)
  POST   /api/parcerias/parceiros/{id}/novo-token troca o link do parceiro

Publico (sem login, token do parceiro na rota):
  GET    /api/parcerias/publico/pedido/{token}          pagina HTML do pedido
  GET    /api/parcerias/publico/{token}/info            nome do parceiro e tipos
  POST   /api/parcerias/publico/{token}/pedido          multipart: campos + arquivos[]
"""
from __future__ import annotations

import json
import secrets
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Usuario, get_db
from ..deps import usuario_atual
from ..parcerias import anexos as anx
from ..parcerias import cobranca as cob
from ..parcerias import regras as rg
from ..parcerias.limite import consulta_publica, ip_do_cliente, pedido_publico
from ..parcerias.modelos import ParcAnexo, ParcDemanda, ParcParceiro

router = APIRouter(prefix='/api/parcerias', tags=['parcerias'])

PEDIDO_HTML = Path(__file__).resolve().parents[1] / 'parcerias' / 'pedido.html'


# ------------------------------------------------------------------ schemas
class ParceiroIn(BaseModel):
    nome: str = Field(min_length=2, max_length=200)
    oab: str = Field(default='', max_length=60)
    email: str = Field(default='', max_length=200)
    whatsapp: str = Field(default='', max_length=40)
    documento: str = Field(default='', max_length=20)


class DemandaIn(BaseModel):
    parceiro_id: int
    caso: str = Field(min_length=2, max_length=300)
    tipo: str = Field(min_length=2, max_length=120)
    processo: str = Field(default='', max_length=60)
    prazo_parceiro: Optional[date] = None
    valor: Optional[float] = None
    observacoes: str = Field(default='', max_length=2000)


class DemandaPatch(BaseModel):
    status: Optional[str] = None
    valor: Optional[float] = None
    prazo_parceiro: Optional[date] = None
    processo: Optional[str] = Field(default=None, max_length=60)
    caso: Optional[str] = Field(default=None, max_length=300)
    tipo: Optional[str] = Field(default=None, max_length=120)
    observacoes: Optional[str] = Field(default=None, max_length=2000)


# ------------------------------------------------------------------ helpers
def _historico(d: ParcDemanda, o_que: str) -> None:
    hist = json.loads(d.historico or '[]')
    hist.append({'em': datetime.now().isoformat(timespec='seconds'), 'o_que': o_que})
    d.historico = json.dumps(hist, ensure_ascii=False)


async def _proximo_protocolo(db: AsyncSession) -> str:
    ano = rg.hoje().year
    n = (await db.execute(select(func.count(ParcDemanda.id))
                          .where(ParcDemanda.protocolo.like(f'CE-{ano}-%')))).scalar_one()
    return rg.protocolo(ano, n + 1)


async def _parceiros_por_id(db: AsyncSession) -> dict[int, ParcParceiro]:
    return {p.id: p for p in (await db.execute(select(ParcParceiro))).scalars().all()}


def _dict_demanda(d: ParcDemanda, parceiro_nome: str, n_anexos: int = 0) -> dict:
    cod, txt = rg.situacao(d.status, d.prazo_parceiro, d.prazo_interno)
    return {
        'id': d.id, 'protocolo': d.protocolo, 'parceiro_id': d.parceiro_id, 'parceiro_nome': parceiro_nome,
        'origem': d.origem, 'processo': d.processo, 'caso': d.caso, 'tipo': d.tipo,
        'prazo_parceiro': d.prazo_parceiro.isoformat() if d.prazo_parceiro else None,
        'prazo_interno': d.prazo_interno.isoformat() if d.prazo_interno else None,
        'status': d.status, 'status_rotulo': rg.STATUS_ROTULO.get(d.status, d.status),
        'situacao': cod, 'situacao_texto': txt, 'valor': d.valor, 'observacoes': d.observacoes,
        'cobranca': json.loads(d.cobranca) if d.cobranca else None,
        'historico': json.loads(d.historico or '[]'), 'anexos': n_anexos,
        'criado_em': d.criado_em.isoformat(timespec='seconds') if d.criado_em else None,
        'entregue_em': d.entregue_em.isoformat(timespec='seconds') if d.entregue_em else None,
        'faturado_em': d.faturado_em.isoformat(timespec='seconds') if d.faturado_em else None,
        'pago_em': d.pago_em.isoformat(timespec='seconds') if d.pago_em else None,
    }


def _dict_parceiro(p: ParcParceiro, n_demandas: int = 0) -> dict:
    return {
        'id': p.id, 'nome': p.nome, 'oab': p.oab, 'email': p.email, 'whatsapp': p.whatsapp,
        'documento': p.documento, 'ativo': p.ativo, 'demandas': n_demandas,
        'link': f'/api/parcerias/publico/pedido/{p.token}',
    }


def _ordem_fila(item: dict):
    return (item['prazo_interno'] is None, item['prazo_interno'] or '', item['id'])


# ------------------------------------------------------------------ interno
@router.get('/resumo')
async def resumo(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    parceiros = await _parceiros_por_id(db)
    demandas = (await db.execute(select(ParcDemanda))).scalars().all()
    h = rg.hoje()
    mes = h.strftime('%Y-%m')
    abertas = [d for d in demandas if d.status in rg.ABERTOS]
    sit = {d.id: rg.situacao(d.status, d.prazo_parceiro, d.prazo_interno)[0] for d in abertas}
    entregues = [d for d in demandas if d.status in rg.ENTREGUES]
    ent_mes = [d for d in entregues if d.entregue_em and d.entregue_em.strftime('%Y-%m') == mes]
    pontuais = [d for d in entregues if d.prazo_parceiro and d.entregue_em
                and d.entregue_em.date() <= d.prazo_parceiro]
    rank: dict[int, dict] = {}
    for d in demandas:
        p = parceiros.get(d.parceiro_id)
        r = rank.setdefault(d.parceiro_id, {'parceiro_id': d.parceiro_id,
                                             'nome': p.nome if p else '-', 'qtd': 0, 'valor': 0.0,
                                             'a_receber': 0.0, 'ativos': 0})
        r['qtd'] += 1
        r['valor'] += float(d.valor or 0)
        if d.status == 'faturada':
            r['a_receber'] += float(d.valor or 0)
        if d.status in rg.ABERTOS:
            r['ativos'] += 1
    return {
        'hoje': h.isoformat(),
        'em_andamento': len(abertas),
        'atencao': sum(1 for i in sit.values() if i in ('atencao', 'sem_prazo')),
        'atrasadas': sum(1 for i in sit.values() if i in ('critica', 'atrasada')),
        'entregues_mes': len(ent_mes),
        'faturado_mes': round(sum(float(d.valor or 0) for d in demandas
                                  if d.faturado_em and d.faturado_em.strftime('%Y-%m') == mes), 2),
        'recebido_mes': round(sum(float(d.valor or 0) for d in demandas
                                  if d.pago_em and d.pago_em.strftime('%Y-%m') == mes), 2),
        'a_receber': round(sum(float(d.valor or 0) for d in demandas if d.status == 'faturada'), 2),
        'pontualidade': round(100 * len(pontuais) / len(entregues)) if entregues else None,
        'parceiros': sorted([{**r, 'valor': round(r['valor'], 2), 'a_receber': round(r['a_receber'], 2)}
                             for r in rank.values()], key=lambda x: (-x['valor'], -x['qtd'])),
        'status_opcoes': [[s, rg.STATUS_ROTULO[s]] for s in rg.STATUS],
        'tipos': rg.TIPOS,
        'cobranca_modo': cob.modo(),
    }


@router.get('/demandas')
async def listar_demandas(status: Optional[str] = None, user: Usuario = Depends(usuario_atual),
                          db: AsyncSession = Depends(get_db)):
    parceiros = await _parceiros_por_id(db)
    q = select(ParcDemanda)
    if status:
        q = q.where(ParcDemanda.status == status)
    demandas = (await db.execute(q)).scalars().all()
    itens = [_dict_demanda(d, parceiros[d.parceiro_id].nome if d.parceiro_id in parceiros else '-')
             for d in demandas]
    itens.sort(key=_ordem_fila)
    return {'demandas': itens}


@router.post('/demandas', status_code=201)
async def criar_demanda(body: DemandaIn, user: Usuario = Depends(usuario_atual),
                        db: AsyncSession = Depends(get_db)):
    p = await db.get(ParcParceiro, body.parceiro_id)
    if not p:
        raise HTTPException(404, 'Parceiro não encontrado')
    d = ParcDemanda(
        protocolo=await _proximo_protocolo(db), parceiro_id=p.id, origem='manual',
        processo=body.processo.strip(), caso=body.caso.strip(), tipo=body.tipo.strip(),
        prazo_parceiro=body.prazo_parceiro, prazo_interno=rg.calcular_prazo_interno(body.prazo_parceiro),
        status='recebida', valor=body.valor, observacoes=body.observacoes.strip(), historico='[]',
        criado_em=datetime.now(),
    )
    _historico(d, 'Recebida (lançamento manual)')
    db.add(d)
    await db.commit()
    await db.refresh(d)
    return _dict_demanda(d, p.nome)


async def _anexos_de(db: AsyncSession, demanda_id: int) -> list[dict]:
    rows = (await db.execute(select(ParcAnexo).where(ParcAnexo.demanda_id == demanda_id)
                             .order_by(ParcAnexo.id))).scalars().all()
    return [{'id': a.id, 'nome': a.nome, 'mime': a.mime, 'tamanho': a.tamanho,
             'url': anx.url_publica(a.caminho)} for a in rows]


@router.get('/demandas/{did}')
async def detalhe_demanda(did: int, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    p = await db.get(ParcParceiro, d.parceiro_id)
    out = _dict_demanda(d, p.nome if p else '-')
    out['anexos_lista'] = await _anexos_de(db, d.id)
    return out


@router.patch('/demandas/{did}')
async def editar_demanda(did: int, body: DemandaPatch, user: Usuario = Depends(usuario_atual),
                         db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    campos = body.model_dump(exclude_unset=True)
    partes = []
    if 'status' in campos and campos['status'] is not None:
        novo = campos['status']
        if novo not in rg.STATUS:
            raise HTTPException(400, 'Status inválido')
        if novo != d.status:
            partes.append(f'status: {d.status} -> {novo}')
            agora = datetime.now()
            if novo == 'entregue' and not d.entregue_em:
                d.entregue_em = agora
            if novo in ('faturada', 'paga') and not d.faturado_em:
                d.faturado_em = agora
            if novo == 'paga':
                d.pago_em = agora
            d.status = novo
    if 'valor' in campos and campos['valor'] != d.valor:
        partes.append('valor alterado')
        d.valor = campos['valor']
    if 'prazo_parceiro' in campos and campos['prazo_parceiro'] != d.prazo_parceiro:
        partes.append('prazo do parceiro alterado')
        d.prazo_parceiro = campos['prazo_parceiro']
        d.prazo_interno = rg.calcular_prazo_interno(d.prazo_parceiro)
    for k in ('processo', 'caso', 'tipo', 'observacoes'):
        if k in campos and campos[k] is not None and campos[k] != getattr(d, k):
            setattr(d, k, campos[k].strip())
            partes.append(f'{k} alterado')
    if partes:
        _historico(d, '; '.join(partes))
    await db.commit()
    p = await db.get(ParcParceiro, d.parceiro_id)
    return _dict_demanda(d, p.nome if p else '-')


@router.post('/demandas/{did}/cobrar')
async def cobrar_demanda(did: int, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    p = await db.get(ParcParceiro, d.parceiro_id)
    if not d.valor or d.valor <= 0:
        raise HTTPException(400, 'Informe o valor da demanda antes de cobrar.')
    if not p or not (p.documento or '').strip():
        raise HTTPException(400, 'Cadastre o CPF/CNPJ do parceiro para emitir a cobrança.')
    res = cob.emitir(d.protocolo, d.tipo, d.valor, {'nome': p.nome, 'documento': p.documento,
                                                     'email': p.email, 'whatsapp': p.whatsapp}, rg.hoje())
    if res.get('modo') == 'real' and res.get('cobranca'):
        d.cobranca = json.dumps(res['cobranca'], ensure_ascii=False)[:2000]
        if d.status in ('entregue', 'revisao', 'em_calculo', 'recebida'):
            d.status = 'faturada'
            d.faturado_em = datetime.now()
        _historico(d, 'Cobrança emitida no Asaas')
        await db.commit()
    return res


@router.get('/parceiros')
async def listar_parceiros(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    parceiros = (await db.execute(select(ParcParceiro).order_by(ParcParceiro.nome))).scalars().all()
    contagem = dict((await db.execute(select(ParcDemanda.parceiro_id, func.count(ParcDemanda.id))
                                      .group_by(ParcDemanda.parceiro_id))).all())
    return {'parceiros': [_dict_parceiro(p, contagem.get(p.id, 0)) for p in parceiros]}


@router.post('/parceiros', status_code=201)
async def criar_parceiro(body: ParceiroIn, user: Usuario = Depends(usuario_atual),
                         db: AsyncSession = Depends(get_db)):
    p = ParcParceiro(nome=body.nome.strip(), oab=body.oab.strip(), email=body.email.strip(),
                     whatsapp=body.whatsapp.strip(), documento=''.join(c for c in body.documento if c.isalnum()),
                     token=secrets.token_urlsafe(24), ativo=True, criado_em=datetime.now())
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return _dict_parceiro(p)


@router.post('/parceiros/{pid}/novo-token')
async def novo_token(pid: int, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    p = await db.get(ParcParceiro, pid)
    if not p:
        raise HTTPException(404, 'Parceiro não encontrado')
    p.token = secrets.token_urlsafe(24)
    await db.commit()
    return _dict_parceiro(p)


# ------------------------------------------------------------------ publico
def _parceiro_do_token_ou_404(p: Optional[ParcParceiro]) -> ParcParceiro:
    if not p or not p.ativo:
        raise HTTPException(404, 'Link inválido. Peça o link atualizado ao escritório.')
    return p


@router.get('/publico/pedido/{token}', response_class=HTMLResponse)
async def pagina_pedido(token: str, request: Request, db: AsyncSession = Depends(get_db)):
    consulta_publica.checar(ip_do_cliente(request))
    _parceiro_do_token_ou_404(await _por_token(db, token))
    return HTMLResponse(PEDIDO_HTML.read_text(encoding='utf-8'), headers={'X-Frame-Options': 'DENY',
                                                                          'Cache-Control': 'no-store',
                                                                          'X-Robots-Tag': 'noindex'})


async def _por_token(db: AsyncSession, token: str) -> Optional[ParcParceiro]:
    if not token or len(token) < 20 or len(token) > 80:
        return None
    return (await db.execute(select(ParcParceiro).where(ParcParceiro.token == token))).scalar_one_or_none()


@router.get('/publico/{token}/info')
async def info_publica(token: str, request: Request, db: AsyncSession = Depends(get_db)):
    consulta_publica.checar(ip_do_cliente(request))
    p = _parceiro_do_token_ou_404(await _por_token(db, token))
    return {'parceiro': p.nome, 'tipos': rg.TIPOS, 'limite_arquivos': anx.MAX_ARQUIVOS,
            'limite_mb': anx.MAX_ARQUIVO // (1024 * 1024)}


@router.post('/publico/{token}/pedido', status_code=201)
async def receber_pedido(token: str, request: Request,
                         processo: str = Form(default=''), caso: str = Form(...), tipo: str = Form(...),
                         prazo_parceiro: str = Form(default=''), observacoes: str = Form(default=''),
                         site: str = Form(default=''),
                         arquivos: list[UploadFile] = File(default=[]),
                         db: AsyncSession = Depends(get_db)):
    pedido_publico.checar(ip_do_cliente(request))
    if site:  # armadilha para robo: finge sucesso sem gravar
        return {'ok': True}
    p = _parceiro_do_token_ou_404(await _por_token(db, token))
    caso, tipo = caso.strip()[:300], tipo.strip()[:120]
    if len(caso) < 2 or tipo not in rg.TIPOS:
        raise HTTPException(400, 'Informe o caso e escolha o tipo de cálculo.')
    prazo = None
    if prazo_parceiro.strip():
        try:
            prazo = date.fromisoformat(prazo_parceiro.strip()[:10])
        except ValueError:
            raise HTTPException(400, 'Prazo inválido. Use a data no formato AAAA-MM-DD.')
    lote_pronto = []
    if arquivos:
        pares = []
        for a in arquivos:
            if not a.filename:
                continue
            pares.append((a.filename, await a.read(anx.MAX_ARQUIVO + 1)))
        try:
            lote_pronto = anx.validar_lote(pares)
        except ValueError as e:
            raise HTTPException(400, str(e))
    d = ParcDemanda(
        protocolo=await _proximo_protocolo(db), parceiro_id=p.id, origem='link',
        processo=processo.strip()[:60], caso=caso, tipo=tipo, prazo_parceiro=prazo,
        prazo_interno=rg.calcular_prazo_interno(prazo), status='recebida', valor=None,
        observacoes=observacoes.strip()[:2000], historico='[]', criado_em=datetime.now(),
    )
    _historico(d, f'Recebida pelo link do parceiro ({len(lote_pronto)} arquivo(s))')
    db.add(d)
    await db.flush()
    for salvo in anx.gravar(lote_pronto, rg.hoje()):
        db.add(ParcAnexo(demanda_id=d.id, nome=salvo['nome'], mime=salvo['mime'], tamanho=salvo['tamanho'],
                         caminho=salvo['caminho'], criado_em=datetime.now()))
    await db.commit()
    return {'ok': True, 'protocolo': d.protocolo, 'prazo_parceiro': prazo.isoformat() if prazo else None,
            'arquivos': len(lote_pronto)}
