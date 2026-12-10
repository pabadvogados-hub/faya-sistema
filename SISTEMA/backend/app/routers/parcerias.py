"""PARCERIAS - demandas externas de calculo de advogados parceiros (POP-PREV-06).

Interno (login):
  GET    /api/parcerias/resumo                          KPIs + ranking de parceiros
  GET    /api/parcerias/demandas                        fila por prazo interno (?status=)
  GET    /api/parcerias/demandas/exportar.csv           CSV das demandas (?status=)
  POST   /api/parcerias/demandas                        lancamento manual
  GET    /api/parcerias/demandas/{id}                   detalhe (+ anexos)
  PATCH  /api/parcerias/demandas/{id}                   status, valor, prazo, tribunal, observacoes...
  POST   /api/parcerias/demandas/{id}/anexos            upload de anexos pelo escritorio (multipart)
  GET    /api/parcerias/demandas/{id}/anexos/{aid}      download do anexo (so com login)
  POST   /api/parcerias/demandas/{id}/cobrar            cobranca Asaas (simulada sem chave)
  GET    /api/parcerias/parceiros                       parceiros e link de pedido
  POST   /api/parcerias/parceiros                       cadastra parceiro (gera token)
  PATCH  /api/parcerias/parceiros/{id}                  edita dados do parceiro (ativo, contato, CPF/CNPJ)
  POST   /api/parcerias/parceiros/{id}/novo-token       troca o link do parceiro

Publico (sem login, token do parceiro na rota):
  GET    /api/parcerias/publico/pedido/{token}          pagina HTML do pedido
  GET    /api/parcerias/publico/{token}/info            nome do parceiro, tipos e tribunais
  POST   /api/parcerias/publico/{token}/pedido          multipart: campos + arquivos[]

Anexos de parceiro ficam na pasta PRIVADA (anexos.raiz_privada), fora da /media publica.
"""
from __future__ import annotations

import csv
import io
import json
import secrets
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Usuario, get_db
from ..deps import requer_admin, usuario_atual
from ..parcerias import anexos as anx
from ..parcerias import cobranca as cob
from ..parcerias import regras as rg
from ..parcerias.limite import consulta_publica, pedido_publico
from ..parcerias.modelos import ParcAnexo, ParcDemanda, ParcLimite, ParcParceiro

_SCHEMA_OK = {'feito': False}


async def _garantir_schema(db: AsyncSession = Depends(get_db)) -> None:
    """Uma vez por processo: acrescenta a coluna `tribunal` em tabela ja existente (create_all nao altera
    tabela) e move os anexos que estavam na midia publica para a pasta privada."""
    if _SCHEMA_OK['feito']:
        return

    def _ajustar(sessao):
        colunas = {c['name'] for c in inspect(sessao.connection()).get_columns('parc_demandas')}
        if colunas and 'tribunal' not in colunas:
            sessao.execute(text("ALTER TABLE parc_demandas ADD COLUMN tribunal VARCHAR(20) NOT NULL DEFAULT 'TJBA'"))

    await db.run_sync(_ajustar)
    await db.run_sync(lambda sessao: ParcLimite.__table__.create(bind=sessao.connection(), checkfirst=True))
    await db.commit()
    anx.migrar_midia_publica()
    _SCHEMA_OK['feito'] = True


router = APIRouter(prefix='/api/parcerias', tags=['parcerias'], dependencies=[Depends(_garantir_schema)])

PEDIDO_HTML = Path(__file__).resolve().parents[1] / 'parcerias' / 'pedido.html'
CSV_COLUNAS = ['protocolo', 'parceiro', 'processo', 'caso', 'tipo', 'tribunal', 'prazo_parceiro',
               'prazo_interno', 'status', 'situacao', 'valor', 'criado_em', 'entregue_em', 'faturado_em', 'pago_em']


# ------------------------------------------------------------------ schemas
class ParceiroIn(BaseModel):
    nome: str = Field(min_length=2, max_length=200)
    oab: str = Field(default='', max_length=60)
    email: str = Field(default='', max_length=200)
    whatsapp: str = Field(default='', max_length=40)
    documento: str = Field(default='', max_length=20)


class ParceiroPatch(BaseModel):
    nome: Optional[str] = Field(default=None, min_length=2, max_length=200)
    oab: Optional[str] = Field(default=None, max_length=60)
    email: Optional[str] = Field(default=None, max_length=200)
    whatsapp: Optional[str] = Field(default=None, max_length=40)
    documento: Optional[str] = Field(default=None, max_length=20)
    ativo: Optional[bool] = None


class DemandaIn(BaseModel):
    parceiro_id: int
    caso: str = Field(min_length=2, max_length=300)
    tipo: str = Field(min_length=2, max_length=120)
    tribunal: str = Field(default=rg.TRIBUNAL_PADRAO, max_length=20)
    processo: str = Field(default='', max_length=60)
    prazo_parceiro: Optional[date] = None
    valor: Optional[float] = None
    observacoes: str = Field(default='', max_length=2000)


class DemandaPatch(BaseModel):
    status: Optional[str] = None
    valor: Optional[float] = None
    prazo_parceiro: Optional[date] = None
    tribunal: Optional[str] = Field(default=None, max_length=20)
    processo: Optional[str] = Field(default=None, max_length=60)
    caso: Optional[str] = Field(default=None, max_length=300)
    tipo: Optional[str] = Field(default=None, max_length=120)
    observacoes: Optional[str] = Field(default=None, max_length=2000)


# ------------------------------------------------------------------ helpers
def _historico(d: ParcDemanda, o_que: str) -> None:
    hist = json.loads(d.historico or '[]')
    hist.append({'em': datetime.now().isoformat(timespec='seconds'), 'o_que': o_que})
    d.historico = json.dumps(hist, ensure_ascii=False)


def _situacao(d: ParcDemanda) -> tuple[str, str]:
    return rg.situacao(d.status, d.prazo_parceiro, d.prazo_interno, tribunal=d.tribunal or rg.TRIBUNAL_PADRAO)


async def _proximo_protocolo(db: AsyncSession) -> str:
    ano = rg.hoje().year
    n = (await db.execute(select(func.count(ParcDemanda.id))
                          .where(ParcDemanda.protocolo.like(f'CE-{ano}-%')))).scalar_one()
    return rg.protocolo(ano, n + 1)


async def _parceiros_por_id(db: AsyncSession) -> dict[int, ParcParceiro]:
    return {p.id: p for p in (await db.execute(select(ParcParceiro))).scalars().all()}


async def _contagem_anexos(db: AsyncSession) -> dict[int, int]:
    return dict((await db.execute(select(ParcAnexo.demanda_id, func.count(ParcAnexo.id))
                                  .group_by(ParcAnexo.demanda_id))).all())


def _dict_demanda(d: ParcDemanda, parceiro_nome: str, n_anexos: int = 0, fin: bool = False) -> dict:
    cod, txt = _situacao(d)
    out = {
        'id': d.id, 'protocolo': d.protocolo, 'parceiro_id': d.parceiro_id, 'parceiro_nome': parceiro_nome,
        'origem': d.origem, 'processo': d.processo, 'caso': d.caso, 'tipo': d.tipo,
        'tribunal': d.tribunal or rg.TRIBUNAL_PADRAO,
        'prazo_parceiro': d.prazo_parceiro.isoformat() if d.prazo_parceiro else None,
        'prazo_interno': d.prazo_interno.isoformat() if d.prazo_interno else None,
        'status': d.status, 'status_rotulo': rg.STATUS_ROTULO.get(d.status, d.status),
        'situacao': cod, 'situacao_texto': txt, 'observacoes': d.observacoes,
        'historico': json.loads(d.historico or '[]'), 'anexos': n_anexos,
        'criado_em': d.criado_em.isoformat(timespec='seconds') if d.criado_em else None,
        'entregue_em': d.entregue_em.isoformat(timespec='seconds') if d.entregue_em else None,
        'faturado_em': d.faturado_em.isoformat(timespec='seconds') if d.faturado_em else None,
        'pago_em': d.pago_em.isoformat(timespec='seconds') if d.pago_em else None,
    }
    if fin:
        out['valor'] = d.valor
        out['cobranca'] = json.loads(d.cobranca) if d.cobranca else None
    return out


def _dict_parceiro(p: ParcParceiro, n_demandas: int = 0, fin: bool = False) -> dict:
    return {
        'id': p.id, 'nome': p.nome, 'oab': p.oab, 'email': p.email, 'whatsapp': p.whatsapp,
        'documento': p.documento if fin else _mascarar_documento(p.documento),
        'ativo': p.ativo, 'demandas': n_demandas,
        'link': f'/api/parcerias/publico/pedido/{p.token}',
    }


def _ordem_fila(item: dict):
    return (item['prazo_interno'] is None, item['prazo_interno'] or '', item['id'])


def _celula_csv(v) -> str:
    """Texto seguro para planilha: quem digita '=' ou '+' no caso nao vira formula no Excel."""
    s = '' if v is None else str(v)
    return "'" + s if s[:1] in ('=', '+', '-', '@', '\t', '\r') else s


def _so_digitos(s: str) -> str:
    return ''.join(c for c in (s or '') if c.isdigit())


def _ve_financeiro(user: Usuario) -> bool:
    """Mesma regra do requer_financeiro (deps.py / fin_faya.py): admin ou acesso_financeiro."""
    return user.papel == 'admin' or bool(user.acesso_financeiro)


def _mascarar_documento(doc: str) -> str:
    d = _so_digitos(doc)
    if not d:
        return ''
    if len(d) == 11:
        return f'***.***.***-{d[-2:]}'
    if len(d) == 14:
        return f'**.***.***/****-{d[-2:]}'
    return '*' * max(len(d) - 2, 0) + d[-2:]


# ------------------------------------------------------------------ interno
@router.get('/resumo')
async def resumo(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    fin = _ve_financeiro(user)
    parceiros = await _parceiros_por_id(db)
    demandas = (await db.execute(select(ParcDemanda))).scalars().all()
    h = rg.hoje()
    mes = h.strftime('%Y-%m')
    abertas = [d for d in demandas if d.status in rg.ABERTOS]
    sit = {d.id: _situacao(d)[0] for d in abertas}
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
        if fin and d.status != 'cancelada':
            r['valor'] += float(d.valor or 0)
        if fin and d.status == 'faturada':
            r['a_receber'] += float(d.valor or 0)
        if d.status in rg.ABERTOS:
            r['ativos'] += 1
    out = {
        'hoje': h.isoformat(),
        'em_andamento': len(abertas),
        'atencao': sum(1 for i in sit.values() if i in ('atencao', 'sem_prazo')),
        'atrasadas': sum(1 for i in sit.values() if i in ('critica', 'atrasada')),
        'entregues_mes': len(ent_mes),
        'pontualidade': round(100 * len(pontuais) / len(entregues)) if entregues else None,
        'parceiros': [],
        'status_opcoes': [[s, rg.STATUS_ROTULO[s]] for s in rg.STATUS],
        'tipos': rg.TIPOS,
        'tribunais': rg.TRIBUNAIS,
    }
    if fin:
        out['faturado_mes'] = round(sum(float(d.valor or 0) for d in demandas
                                        if d.faturado_em and d.faturado_em.strftime('%Y-%m') == mes), 2)
        out['recebido_mes'] = round(sum(float(d.valor or 0) for d in demandas
                                        if d.pago_em and d.pago_em.strftime('%Y-%m') == mes), 2)
        out['a_receber'] = round(sum(float(d.valor or 0) for d in demandas if d.status == 'faturada'), 2)
        out['parceiros'] = sorted([{**r, 'valor': round(r['valor'], 2), 'a_receber': round(r['a_receber'], 2)}
                                   for r in rank.values()], key=lambda x: (-x['valor'], -x['qtd']))
        out['cobranca_modo'] = cob.modo()
    else:
        out['parceiros'] = sorted([{'parceiro_id': r['parceiro_id'], 'nome': r['nome'], 'qtd': r['qtd'],
                                    'ativos': r['ativos']} for r in rank.values()],
                                  key=lambda x: (-x['qtd'], x['nome']))
    return out


@router.get('/demandas')
async def listar_demandas(status: Optional[str] = None, user: Usuario = Depends(usuario_atual),
                          db: AsyncSession = Depends(get_db)):
    fin = _ve_financeiro(user)
    parceiros = await _parceiros_por_id(db)
    anexos = await _contagem_anexos(db)
    q = select(ParcDemanda)
    if status:
        q = q.where(ParcDemanda.status == status)
    demandas = (await db.execute(q)).scalars().all()
    itens = [_dict_demanda(d, parceiros[d.parceiro_id].nome if d.parceiro_id in parceiros else '-',
                           anexos.get(d.id, 0), fin=fin) for d in demandas]
    itens.sort(key=_ordem_fila)
    return {'demandas': itens}


@router.get('/demandas/exportar.csv')
async def exportar_demandas_csv(status: Optional[str] = None, user: Usuario = Depends(usuario_atual),
                                db: AsyncSession = Depends(get_db)):
    lista = (await listar_demandas(status, user, db))['demandas']
    colunas = CSV_COLUNAS if _ve_financeiro(user) else [c for c in CSV_COLUNAS if c != 'valor']
    buf = io.StringIO()
    escritor = csv.writer(buf, delimiter=';', lineterminator='\r\n')
    escritor.writerow(colunas)
    for item in lista:
        linha = []
        for col in colunas:
            v = item.get(col)
            if col == 'valor' and v is not None:
                v = f'{float(v):.2f}'.replace('.', ',')
            linha.append(_celula_csv(v))
        escritor.writerow(linha)
    dados = '﻿' + buf.getvalue()  # BOM: o Excel abre com acento certo
    nome = f'demandas_parcerias_{rg.hoje().isoformat()}.csv'
    return Response(dados.encode('utf-8'), media_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="{nome}"',
                             'Cache-Control': 'no-store'})


@router.post('/demandas', status_code=201)
async def criar_demanda(body: DemandaIn, user: Usuario = Depends(usuario_atual),
                        db: AsyncSession = Depends(get_db)):
    if body.valor is not None and user.papel != 'admin':
        raise HTTPException(403, 'Só o administrador define o valor da demanda.')
    p = await db.get(ParcParceiro, body.parceiro_id)
    if not p:
        raise HTTPException(404, 'Parceiro não encontrado')
    try:
        tribunal = rg.tribunal_valido(body.tribunal)
    except ValueError as e:
        raise HTTPException(400, str(e))
    d = ParcDemanda(
        protocolo=await _proximo_protocolo(db), parceiro_id=p.id, origem='manual',
        processo=body.processo.strip(), caso=body.caso.strip(), tipo=body.tipo.strip(), tribunal=tribunal,
        prazo_parceiro=body.prazo_parceiro, prazo_interno=rg.calcular_prazo_interno(body.prazo_parceiro, tribunal),
        status='recebida', valor=body.valor, observacoes=body.observacoes.strip(), historico='[]',
        criado_em=datetime.now(),
    )
    _historico(d, 'Recebida (lançamento manual)')
    db.add(d)
    await db.commit()
    await db.refresh(d)
    return _dict_demanda(d, p.nome, fin=_ve_financeiro(user))


async def _anexos_de(db: AsyncSession, demanda_id: int) -> list[dict]:
    rows = (await db.execute(select(ParcAnexo).where(ParcAnexo.demanda_id == demanda_id)
                             .order_by(ParcAnexo.id))).scalars().all()
    return [{'id': a.id, 'nome': a.nome, 'mime': a.mime, 'tamanho': a.tamanho,
             'url': f'/api/parcerias/demandas/{demanda_id}/anexos/{a.id}'} for a in rows]


@router.get('/demandas/{did}')
async def detalhe_demanda(did: int, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    p = await db.get(ParcParceiro, d.parceiro_id)
    anexos = await _anexos_de(db, d.id)
    out = _dict_demanda(d, p.nome if p else '-', len(anexos), fin=_ve_financeiro(user))
    out['anexos_lista'] = anexos
    return out


@router.patch('/demandas/{did}')
async def editar_demanda(did: int, body: DemandaPatch, user: Usuario = Depends(usuario_atual),
                         db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    campos = body.model_dump(exclude_unset=True)
    if 'valor' in campos and campos['valor'] != d.valor and user.papel != 'admin':
        raise HTTPException(403, 'Só o administrador altera o valor da demanda.')
    FIN_STATUS = ('faturada', 'paga')
    novo_status = campos.get('status')
    if novo_status is not None and novo_status != d.status \
            and (novo_status in FIN_STATUS or d.status in FIN_STATUS) and not _ve_financeiro(user):
        raise HTTPException(403, 'Sem acesso financeiro para faturar, marcar como paga ou desfazer esses status.')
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
    if 'tribunal' in campos and campos['tribunal'] is not None:
        try:
            novo_trib = rg.tribunal_valido(campos['tribunal'])
        except ValueError as e:
            raise HTTPException(400, str(e))
        if novo_trib != (d.tribunal or rg.TRIBUNAL_PADRAO):
            partes.append(f'tribunal: {novo_trib}')
            d.tribunal = novo_trib
            d.prazo_interno = rg.calcular_prazo_interno(d.prazo_parceiro, novo_trib)
    if 'prazo_parceiro' in campos and campos['prazo_parceiro'] != d.prazo_parceiro:
        partes.append('prazo do parceiro alterado')
        d.prazo_parceiro = campos['prazo_parceiro']
        d.prazo_interno = rg.calcular_prazo_interno(d.prazo_parceiro, d.tribunal or rg.TRIBUNAL_PADRAO)
    for k in ('processo', 'caso', 'tipo', 'observacoes'):
        if k in campos and campos[k] is not None and campos[k] != getattr(d, k):
            setattr(d, k, campos[k].strip())
            partes.append(f'{k} alterado')
    if partes:
        _historico(d, '; '.join(partes))
    await db.commit()
    p = await db.get(ParcParceiro, d.parceiro_id)
    return _dict_demanda(d, p.nome if p else '-', fin=_ve_financeiro(user))


@router.post('/demandas/{did}/anexos', status_code=201)
async def anexar_pelo_escritorio(did: int, arquivos: list[UploadFile] = File(default=[]),
                                 user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    try:
        pares = await anx.ler_lote(arquivos)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not pares:
        raise HTTPException(400, 'Escolha pelo menos um arquivo.')
    existentes = (await db.execute(select(func.count(ParcAnexo.id))
                                   .where(ParcAnexo.demanda_id == d.id))).scalar_one()
    if existentes + len(pares) > anx.MAX_ARQUIVOS:
        raise HTTPException(400, f'Esta demanda já tem {existentes} anexo(s). O limite é {anx.MAX_ARQUIVOS}.')
    try:
        lote = anx.validar_lote(pares)
    except ValueError as e:
        raise HTTPException(400, str(e))
    for salvo in anx.gravar(lote, rg.hoje()):
        db.add(ParcAnexo(demanda_id=d.id, nome=salvo['nome'], mime=salvo['mime'], tamanho=salvo['tamanho'],
                         caminho=salvo['caminho'], criado_em=datetime.now()))
    _historico(d, f'{len(lote)} anexo(s) incluído(s) pelo escritório')
    await db.commit()
    return {'ok': True, 'arquivos': len(lote), 'anexos': await _anexos_de(db, d.id)}


@router.get('/demandas/{did}/anexos/{aid}')
async def baixar_anexo(did: int, aid: int, user: Usuario = Depends(usuario_atual),
                       db: AsyncSession = Depends(get_db)):
    a = await db.get(ParcAnexo, aid)
    if not a or a.demanda_id != did:
        raise HTTPException(404, 'Anexo não encontrado')
    try:
        caminho = anx.caminho_absoluto(a.caminho)
    except ValueError:
        raise HTTPException(404, 'Arquivo não encontrado no disco.')
    return FileResponse(caminho, media_type=a.mime or 'application/octet-stream', filename=a.nome,
                        headers={'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff'})


@router.post('/demandas/{did}/cobrar')
async def cobrar_demanda(did: int, user: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    d = await db.get(ParcDemanda, did)
    if not d:
        raise HTTPException(404, 'Demanda não encontrada')
    if d.status == 'cancelada':
        raise HTTPException(400, 'Demanda cancelada não pode ser cobrada.')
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
    fin = _ve_financeiro(user)
    parceiros = (await db.execute(select(ParcParceiro).order_by(ParcParceiro.nome))).scalars().all()
    contagem = dict((await db.execute(select(ParcDemanda.parceiro_id, func.count(ParcDemanda.id))
                                      .group_by(ParcDemanda.parceiro_id))).all())
    return {'parceiros': [_dict_parceiro(p, contagem.get(p.id, 0), fin=fin) for p in parceiros]}


@router.post('/parceiros', status_code=201)
async def criar_parceiro(body: ParceiroIn, user: Usuario = Depends(usuario_atual),
                         db: AsyncSession = Depends(get_db)):
    p = ParcParceiro(nome=body.nome.strip(), oab=body.oab.strip(), email=body.email.strip(),
                     whatsapp=body.whatsapp.strip(), documento=_so_digitos(body.documento),
                     token=secrets.token_urlsafe(24), ativo=True, criado_em=datetime.now())
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return _dict_parceiro(p, fin=_ve_financeiro(user))


@router.patch('/parceiros/{pid}')
async def editar_parceiro(pid: int, body: ParceiroPatch, user: Usuario = Depends(requer_admin),
                          db: AsyncSession = Depends(get_db)):
    p = await db.get(ParcParceiro, pid)
    if not p:
        raise HTTPException(404, 'Parceiro não encontrado')
    campos = body.model_dump(exclude_unset=True)
    if campos.get('nome') is not None:
        p.nome = campos['nome'].strip()
    for k in ('oab', 'email', 'whatsapp'):
        if campos.get(k) is not None:
            setattr(p, k, campos[k].strip())
    if campos.get('documento') is not None:
        p.documento = _so_digitos(campos['documento'])
    if campos.get('ativo') is not None:
        p.ativo = bool(campos['ativo'])
    await db.commit()
    n = (await db.execute(select(func.count(ParcDemanda.id)).where(ParcDemanda.parceiro_id == p.id))).scalar_one()
    return _dict_parceiro(p, n)


@router.post('/parceiros/{pid}/novo-token')
async def novo_token(pid: int, user: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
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
    await consulta_publica.checar(db, request)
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
    await consulta_publica.checar(db, request)
    p = _parceiro_do_token_ou_404(await _por_token(db, token))
    return {'parceiro': p.nome, 'tipos': rg.TIPOS, 'tribunais': rg.TRIBUNAIS,
            'tribunal_padrao': rg.TRIBUNAL_PADRAO, 'limite_arquivos': anx.MAX_ARQUIVOS,
            'limite_mb': anx.MAX_ARQUIVO // (1024 * 1024)}


@router.post('/publico/{token}/pedido', status_code=201)
async def receber_pedido(token: str, request: Request,
                         processo: str = Form(default=''), caso: str = Form(...), tipo: str = Form(...),
                         tribunal: str = Form(default=rg.TRIBUNAL_PADRAO),
                         prazo_parceiro: str = Form(default=''), observacoes: str = Form(default=''),
                         site: str = Form(default=''),
                         arquivos: list[UploadFile] = File(default=[]),
                         db: AsyncSession = Depends(get_db)):
    await pedido_publico.checar(db, request)
    if site:  # armadilha para robo: finge sucesso sem gravar
        return {'ok': True}
    p = _parceiro_do_token_ou_404(await _por_token(db, token))
    caso, tipo = caso.strip()[:300], tipo.strip()[:120]
    if len(caso) < 2 or tipo not in rg.TIPOS:
        raise HTTPException(400, 'Informe o caso e escolha o tipo de cálculo.')
    try:
        trib = rg.tribunal_valido(tribunal)
    except ValueError as e:
        raise HTTPException(400, str(e))
    prazo = None
    if prazo_parceiro.strip():
        try:
            prazo = date.fromisoformat(prazo_parceiro.strip()[:10])
        except ValueError:
            raise HTTPException(400, 'Prazo inválido. Use a data no formato AAAA-MM-DD.')
    lote_pronto = []
    try:
        pares = await anx.ler_lote(arquivos)
        lote_pronto = anx.validar_lote(pares) if pares else []
    except ValueError as e:
        raise HTTPException(400, str(e))
    d = ParcDemanda(
        protocolo=await _proximo_protocolo(db), parceiro_id=p.id, origem='link',
        processo=processo.strip()[:60], caso=caso, tipo=tipo, tribunal=trib, prazo_parceiro=prazo,
        prazo_interno=rg.calcular_prazo_interno(prazo, trib), status='recebida', valor=None,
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
