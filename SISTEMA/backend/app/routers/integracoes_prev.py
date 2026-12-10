"""Integracoes da Faya com as ferramentas que ela ja usa: Notion, Tramitacao Inteligente, LegalMail.

Tela: /integracoes-prev (dist/integracoes-prev.js), so admin.
Os conectores (pacote app/integracoes_prev) devolvem listas normalizadas. Este router:
  - guarda o mapeamento de colunas do Notion e o historico de importacoes (tabelas ip_*);
  - entrega o CSV no formato dos modulos de destino (formatos.py), para download;
  - envia a importacao para a Agenda (prazos do Notion e intimacoes do LegalMail) ou para
    Processos (processos do Notion) em POST /importacoes/{id}/enviar. Sem "confirmar" so mostra
    a previa; com "confirmar": true grava pelos importadores dos proprios modulos
    (routers/agenda_prev.py e routers/processos_prev.py), sem repetir as regras aqui.
"""
import asyncio
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Integer, JSON, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, Usuario, engine, get_db
from ..deps import requer_admin
from ..agenda_prev import regras as agenda_regras
from ..integracoes_prev import formatos, legalmail, notion, tramitacao
from ..processos_prev import importacao as processos_importacao
from . import agenda_prev as agenda_rota
from . import processos_prev as processos_rota

router = APIRouter(prefix='/api/integracoes_prev', tags=['integracoes_prev'])

CONECTORES = ('notion', 'tramitacao', 'legalmail')
TIPOS_NOTION = ('prazos', 'processos')


class IpMapeamento(Base):
    __tablename__ = 'ip_mapeamento'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(40), unique=True)
    colunas: Mapped[dict] = mapped_column(JSON, default=dict)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class IpImportacao(Base):
    __tablename__ = 'ip_importacao'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conector: Mapped[str] = mapped_column(String(40))
    tipo: Mapped[str] = mapped_column(String(40), default='')
    modo: Mapped[str] = mapped_column(String(40), default='')
    total: Mapped[int] = mapped_column(Integer, default=0)
    itens: Mapped[list] = mapped_column(JSON, default=list)
    avisos: Mapped[list] = mapped_column(JSON, default=list)
    usuario: Mapped[str] = mapped_column(String(200), default='')
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


_tabelas_ok = False


async def _garantir_tabelas() -> None:
    global _tabelas_ok
    if _tabelas_ok:
        return
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: Base.metadata.create_all(
            c, tables=[IpMapeamento.__table__, IpImportacao.__table__]))
    _tabelas_ok = True


class MapeamentoIn(BaseModel):
    colunas: dict[str, str] = Field(default_factory=dict)


class ImportarNotionIn(BaseModel):
    tipo: str


class LerCaixaIn(BaseModel):
    dias: int | None = Field(default=None, ge=1, le=30)


class AndamentosIn(BaseModel):
    numero: str


class EnviarIn(BaseModel):
    destino: str = Field(..., pattern='^(agenda|processos)$')
    confirmar: bool = False


async def _mapeamento_de(db: AsyncSession, tipo: str) -> dict[str, str]:
    await _garantir_tabelas()
    row = (await db.execute(select(IpMapeamento).where(IpMapeamento.tipo == tipo))).scalar_one_or_none()
    if row and row.colunas:
        return dict(row.colunas)
    return dict(formatos.MAPEAMENTO_PADRAO[tipo])


async def _registrar(db: AsyncSession, user: Usuario, conector: str, tipo: str, resultado: dict) -> int:
    await _garantir_tabelas()
    reg = IpImportacao(
        conector=conector, tipo=tipo, modo=resultado.get('modo', ''),
        total=resultado.get('total', len(resultado.get('itens', []))),
        itens=resultado.get('itens', []), avisos=resultado.get('avisos', []),
        usuario=user.email,
    )
    db.add(reg)
    await db.commit()
    await db.refresh(reg)
    return reg.id


def _resumo_importacao(reg: IpImportacao) -> dict:
    return {'id': reg.id, 'conector': reg.conector, 'tipo': reg.tipo, 'modo': reg.modo,
            'total': reg.total, 'avisos': reg.avisos or [],
            'criado_em': reg.criado_em.isoformat() if reg.criado_em else None,
            'usuario': reg.usuario}


@router.get('/status')
async def status_conectores(user: Usuario = Depends(requer_admin)):
    return {
        'conectores': [notion.status(), tramitacao.status(), legalmail.status()],
        'tipos_notion': list(TIPOS_NOTION),
    }


@router.post('/{conector}/testar')
async def testar(conector: str, user: Usuario = Depends(requer_admin)):
    if conector not in CONECTORES:
        raise HTTPException(404, 'Conector desconhecido')
    if conector == 'notion':
        return await asyncio.to_thread(notion.testar)
    if conector == 'tramitacao':
        return tramitacao.testar()
    return await asyncio.to_thread(legalmail.testar)


@router.get('/notion/mapeamento')
async def ver_mapeamento(user: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    return {t: await _mapeamento_de(db, t) for t in TIPOS_NOTION}


@router.put('/notion/mapeamento/{tipo}')
async def salvar_mapeamento(tipo: str, body: MapeamentoIn, user: Usuario = Depends(requer_admin),
                            db: AsyncSession = Depends(get_db)):
    if tipo not in TIPOS_NOTION:
        raise HTTPException(404, 'Tipo desconhecido')
    campos = set(formatos.MAPEAMENTO_PADRAO[tipo])
    desconhecidos = [c for c in body.colunas if c not in campos]
    if desconhecidos:
        raise HTTPException(400, f'Campos desconhecidos: {", ".join(desconhecidos)}')
    await _garantir_tabelas()
    row = (await db.execute(select(IpMapeamento).where(IpMapeamento.tipo == tipo))).scalar_one_or_none()
    if row is None:
        row = IpMapeamento(tipo=tipo)
        db.add(row)
    row.colunas = {k: v.strip() for k, v in body.colunas.items() if v and v.strip()}
    row.atualizado_em = datetime.utcnow()
    await db.commit()
    return {'tipo': tipo, 'colunas': row.colunas}


@router.post('/notion/importar')
async def importar_notion(body: ImportarNotionIn, user: Usuario = Depends(requer_admin),
                          db: AsyncSession = Depends(get_db)):
    if body.tipo not in TIPOS_NOTION:
        raise HTTPException(400, 'tipo deve ser prazos ou processos')
    colunas = await _mapeamento_de(db, body.tipo)
    try:
        resultado = await asyncio.to_thread(notion.importar, body.tipo, colunas)
    except notion.NotionErro as e:
        raise HTTPException(502, str(e))
    rid = await _registrar(db, user, 'notion', body.tipo, resultado)
    return {**resultado, 'importacao_id': rid}


@router.post('/legalmail/ler-caixa')
async def ler_caixa(body: LerCaixaIn, user: Usuario = Depends(requer_admin),
                    db: AsyncSession = Depends(get_db)):
    try:
        resultado = await asyncio.to_thread(legalmail.ler_caixa, body.dias)
    except RuntimeError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f'Falha ao ler a caixa: {e.__class__.__name__}')
    rid = await _registrar(db, user, 'legalmail', 'intimacoes', resultado)
    return {**resultado, 'total': len(resultado['itens']), 'importacao_id': rid}


@router.post('/legalmail/upload')
async def upload_legalmail(arquivo: UploadFile = File(...), user: Usuario = Depends(requer_admin),
                           db: AsyncSession = Depends(get_db)):
    conteudo = await arquivo.read()
    if len(conteudo) > 20 * 1024 * 1024:
        raise HTTPException(413, 'Arquivo maior que 20 MB')
    try:
        resultado = legalmail.parse_arquivo(arquivo.filename or '', conteudo)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(400, 'Nao foi possivel ler o arquivo')
    rid = await _registrar(db, user, 'legalmail', 'intimacoes', resultado)
    return {**resultado, 'importacao_id': rid}


@router.post('/legalmail/exemplo')
async def exemplo_legalmail(user: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    """Modo simulado: le o arquivo de exemplo (dados ficticios) pelo mesmo parser do upload."""
    caminho = Path(legalmail.__file__).parent / 'exemplos' / 'legalmail_intimacoes.txt'
    conteudo = caminho.read_bytes()
    resultado = legalmail.parse_arquivo('legalmail_intimacoes.txt', conteudo)
    resultado['modo'] = 'simulado'
    rid = await _registrar(db, user, 'legalmail', 'intimacoes', resultado)
    return {**resultado, 'importacao_id': rid}


@router.post('/tramitacao/andamentos')
async def andamentos_tramitacao(body: AndamentosIn, user: Usuario = Depends(requer_admin)):
    try:
        return {'itens': tramitacao.andamentos(body.numero)}
    except tramitacao.NaoImplementado as e:
        raise HTTPException(501, str(e))


@router.get('/importacoes')
async def listar_importacoes(user: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    await _garantir_tabelas()
    rows = (await db.execute(select(IpImportacao).order_by(IpImportacao.id.desc()).limit(50))).scalars().all()
    return {'importacoes': [_resumo_importacao(r) for r in rows]}


@router.get('/importacoes/{rid}/itens')
async def itens_importacao(rid: int, user: Usuario = Depends(requer_admin), db: AsyncSession = Depends(get_db)):
    await _garantir_tabelas()
    reg = await db.get(IpImportacao, rid)
    if reg is None:
        raise HTTPException(404, 'Importacao nao encontrada')
    return {**_resumo_importacao(reg), 'itens': reg.itens or []}


@router.get('/importacoes/{rid}/csv')
async def csv_importacao(rid: int, destino: str = 'auto', user: Usuario = Depends(requer_admin),
                         db: AsyncSession = Depends(get_db)):
    """CSV para importar no modulo de destino. destino: prazos | processos | intimacoes (ou auto)."""
    await _garantir_tabelas()
    reg = await db.get(IpImportacao, rid)
    if reg is None:
        raise HTTPException(404, 'Importacao nao encontrada')
    tipo = destino
    if tipo == 'auto':
        tipo = 'intimacoes' if reg.conector == 'legalmail' else reg.tipo
    if tipo not in formatos.CAMPOS:
        raise HTTPException(400, 'destino invalido')
    nome = f'importacao_{reg.id}_{tipo}.csv'
    return Response(content=formatos.gerar_csv(tipo, reg.itens or []).encode('utf-8'),
                    media_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="{nome}"'})


# ---------------------------------------------------------------- envio aos modulos de destino
NOME_DESTINO = {'agenda': 'Agenda', 'processos': 'Processos'}


def _destino_do_registro(reg: IpImportacao) -> str | None:
    if reg.conector == 'legalmail':
        return 'agenda'
    if reg.conector == 'notion':
        return formatos.DESTINO_DO_TIPO.get(reg.tipo)
    return None


def _previa(destino: str, validas: list, erros: list, **extra) -> dict:
    return {'destino': destino, 'gravado': False, 'total_validas': len(validas),
            'validas': validas[:300], 'erros': erros, **extra}


async def _enviar_agenda_prazos(db: AsyncSession, user: Usuario, texto: str, confirmar: bool) -> dict:
    linhas, erros = agenda_regras.ler_csv_prazos(texto)
    ativos = await agenda_rota._responsaveis_ativos(db)
    validas = []
    for ln in linhas:
        if ln['responsavel'] and ln['responsavel'] not in ativos:
            erros.append({'linha': ln['linha'], 'motivo': f"responsável {ln['responsavel']!r} não está na lista da agenda"})
            continue
        validas.append({k: ln[k] for k in ('linha', 'titulo', 'data', 'cliente', 'processo', 'responsavel', 'concluido')})
    if not confirmar:
        return _previa('agenda', validas, erros)
    res = await agenda_rota.importar_csv(agenda_rota.TextoIn(texto=texto), user=user, db=db)
    return {'destino': 'agenda', 'gravado': True, 'total_validas': len(validas), 'criados': res['criados'],
            'duplicados': res['duplicados'], 'erros': res['erros']}


async def _enviar_agenda_legalmail(db: AsyncSession, user: Usuario, texto: str, confirmar: bool) -> dict:
    intimacoes = agenda_regras.ler_legalmail_csv(texto)
    validas, pendentes = [], []
    for it in intimacoes:
        if it['faltando']:
            pendentes.append({'processo': it['numero'], 'motivo': 'faltando: ' + ', '.join(it['faltando'])})
            continue
        r, erro = agenda_rota._prazo_final(it['disponibilizacao'], it['dias'], it['contagem'], it['tribunal'])
        if erro:
            pendentes.append({'processo': it['numero'], 'motivo': erro})
            continue
        validas.append({'processo': it['numero'], 'tribunal': it['tribunal'],
                        'disponibilizacao': it['disponibilizacao'], 'dias': it['dias'],
                        'contagem': it['contagem'], 'prazo_final': r['vencimento']})
    if not confirmar:
        return _previa('agenda', validas, pendentes)
    res = await agenda_rota.importar_legalmail(agenda_rota.TextoIn(texto=texto), user=user, db=db)
    return {'destino': 'agenda', 'gravado': True, 'total_validas': len(validas), 'criados': res['criados'],
            'duplicados': res['duplicados'], 'erros': res['pendentes']}


async def _enviar_processos(db: AsyncSession, user: Usuario, texto: str, confirmar: bool) -> dict:
    # a previa usa o mesmo parser do modulo; a contagem de novos/ja cadastrados vem do proprio endpoint
    lidos = processos_importacao.importar_processos(texto)
    validas = [{'cliente': v['cliente'], 'numero': v['numero'], 'tribunal': v['tribunal'],
                'beneficio': v['beneficio'], 'fase': v['fase']} for v in lidos['validas']]
    res = await processos_rota.importar_processos(
        processos_rota.ImportarIn(csv=texto, confirmar=confirmar), u=user, db=db)
    if not confirmar:
        return _previa('processos', validas, res['erros'], novas=res['novas'], ja_cadastradas=res['ja_cadastradas'])
    return {'destino': 'processos', 'gravado': res['gravado'], 'total_validas': len(validas),
            'novas': res['novas'], 'ja_cadastradas': res['ja_cadastradas'], 'erros': res['erros']}


@router.post('/importacoes/{rid}/enviar')
async def enviar_importacao(rid: int, body: EnviarIn, user: Usuario = Depends(requer_admin),
                            db: AsyncSession = Depends(get_db)):
    """Sem confirmar: so a previa (nada gravado). Com confirmar=true: grava pelo importador do destino."""
    await _garantir_tabelas()
    reg = await db.get(IpImportacao, rid)
    if reg is None:
        raise HTTPException(404, 'Importacao nao encontrada')
    esperado = _destino_do_registro(reg)
    if esperado is None:
        raise HTTPException(422, 'Esta importacao nao tem destino no sistema.')
    if body.destino != esperado:
        raise HTTPException(422, f'Esta importacao vai para {NOME_DESTINO[esperado]}.')
    if esperado == 'processos':
        texto = formatos.gerar_csv('processos', reg.itens or [])
        return await _enviar_processos(db, user, texto, body.confirmar)
    await agenda_rota._prepara(db)
    if reg.conector == 'legalmail':
        texto = formatos.gerar_csv('intimacoes', reg.itens or [])
        return await _enviar_agenda_legalmail(db, user, texto, body.confirmar)
    texto = formatos.gerar_csv('prazos', reg.itens or [])
    return await _enviar_agenda_prazos(db, user, texto, body.confirmar)
