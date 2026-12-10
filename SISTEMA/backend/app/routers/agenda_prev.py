"""Agenda do escritorio (Faya Barreiros): prazos, audiencias, pericias, tarefas, relatorio mensal
por contratante e importacao (LegalMail e CSV em lote).

  GET    /api/agenda-prev/meta                 tipos, servicos, responsaveis ativos, hoje (BA)
  GET    /api/agenda-prev/itens                lista com filtros (inicio, fim, tipo, servico, situacao, responsavel, q)
  POST   /api/agenda-prev/itens                cria
  PUT    /api/agenda-prev/itens/{id}           altera (parcial; tambem serve para remarcar)
  DELETE /api/agenda-prev/itens/{id}           exclui (admin)
  GET    /api/agenda-prev/avisos               prazos de hoje e de amanha (topo da tela)
  GET    /api/agenda-prev/responsaveis         lista configuravel (inclui inativos)
  POST   /api/agenda-prev/responsaveis         inclui (admin)
  DELETE /api/agenda-prev/responsaveis/{id}    desativa (admin)
  GET    /api/agenda-prev/relatorio            concluidos por mes e contratante (admin)
  POST   /api/agenda-prev/importar/legalmail   texto, CSV ou e-mail das intimacoes -> prazos com prazo final
  POST   /api/agenda-prev/importar/csv         planilha em lote (Notion, Excel exportado)

Permissao: admin ve e edita tudo (inclusive honorarios). Demais usuarios veem so os prazos
do responsavel João Vitor, sem honorarios, e podem apenas marcar concluido e editar observacoes.
Prazo final (importacao LegalMail): calculado por controladoria_motor.motor_prazos.calcular_prazo,
que nao e alterado aqui.
"""
import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..agenda_prev import regras as R
from ..agenda_prev.modelos import AgpBase, AgpItem, AgpResponsavel
from ..database import Usuario, engine, get_db
from ..deps import usuario_atual

router = APIRouter(prefix='/api/agenda-prev', tags=['agenda-prev'])

RESP_RESTRITO = 'João Vitor'
_TABELAS_OK = False


async def _prepara(db: AsyncSession = Depends(get_db)) -> AsyncSession:
    """Cria as tabelas agp_ na primeira chamada do processo e semeia os responsaveis padrao."""
    global _TABELAS_OK
    if not _TABELAS_OK:
        async with engine.begin() as conn:
            await conn.run_sync(AgpBase.metadata.create_all)
        n = (await db.execute(select(func.count()).select_from(AgpResponsavel))).scalar() or 0
        if n == 0:
            for i, nome in enumerate(R.RESPONSAVEIS_PADRAO):
                db.add(AgpResponsavel(nome=nome, ativo=True, ordem=i))
            await db.commit()
        _TABELAS_OK = True
    return db


def _admin(user: Usuario) -> bool:
    return user.papel == 'admin'


def _exige_admin(user: Usuario):
    if not _admin(user):
        raise HTTPException(403, 'Ação restrita ao administrador')


async def _responsaveis_ativos(db: AsyncSession) -> list[str]:
    rows = (await db.execute(select(AgpResponsavel.nome).where(AgpResponsavel.ativo == True)  # noqa: E712
                             .order_by(AgpResponsavel.ordem, AgpResponsavel.nome))).scalars().all()
    return list(rows)


def _url_segura(url: str | None) -> str:
    """Link so com esquema http(s); o resto (ex.: javascript:) nao sai na API."""
    return url if url and re.match(r'^https?://\S+$', url) else ''


def _ser(it: AgpItem, hoje, com_hon: bool) -> dict:
    vencido = (not it.concluido) and bool(it.data) and it.data < hoje.isoformat()
    d = {
        'id': it.id, 'titulo': it.titulo, 'cliente': it.cliente, 'contratante': it.contratante,
        'servico': it.servico, 'processo': it.processo, 'tribunal': it.tribunal, 'data': it.data,
        'hora': it.hora, 'tipo': it.tipo, 'tipo_rotulo': R.TIPOS.get(it.tipo, it.tipo),
        'responsavel': it.responsavel, 'obs': it.obs, 'concluido': bool(it.concluido),
        'origem': it.origem, 'url': _url_segura(it.url), 'vencido': vencido,
    }
    if com_hon:
        d['honorarios'] = round((it.honorarios or 0) / 100, 2)
    return d


class ItemIn(BaseModel):
    titulo: str = Field('', max_length=300)
    cliente: str = Field('', max_length=200)
    contratante: str = Field('', max_length=200)
    servico: str = Field('', max_length=120)
    processo: str = Field('', max_length=60)
    tribunal: str = Field('', max_length=60)
    data: str | None = None
    hora: str = Field('', max_length=5)
    tipo: str = 'Deadline'
    responsavel: str = Field('', max_length=120)
    honorarios: float = 0
    obs: str = Field('', max_length=4000)
    concluido: bool = False
    url: str = Field('', max_length=500)

    @field_validator('url')
    @classmethod
    def _url_http(cls, v: str) -> str:
        if v and not re.match(r'^https?://\S+$', v):
            raise ValueError('O link precisa começar com http:// ou https://')
        return v


class ResponsavelIn(BaseModel):
    nome: str = Field(..., min_length=2, max_length=120)


class TextoIn(BaseModel):
    texto: str = Field(..., min_length=1, max_length=400_000)
    responsavel: str = Field('', max_length=120)


def _valida(campos: dict, ativos: list[str]) -> dict:
    """Normaliza os campos recebidos. Levanta 422 com a mensagem do que esta errado."""
    out = dict(campos)
    if 'data' in out:
        dt = R.iso_valido(out['data']) if out['data'] else None
        if not dt:
            raise HTTPException(422, 'Data inválida ou ausente (use AAAA-MM-DD)')
        out['data'] = dt
    if 'hora' in out and out['hora'] and not re.match(r'^\d{1,2}:\d{2}$', out['hora']):
        raise HTTPException(422, 'Horário deve estar no formato HH:MM')
    if 'tipo' in out:
        chave = R.tipo_de(out['tipo'])
        if not chave:
            raise HTTPException(422, 'Tipo desconhecido')
        out['tipo'] = chave
    if 'servico' in out:
        out['servico'] = R.canon_servico(out['servico'])
    if 'responsavel' in out and out['responsavel'] and out['responsavel'] not in ativos:
        raise HTTPException(422, 'Responsável não está na lista configurada')
    if 'honorarios' in out:
        h = out.pop('honorarios') or 0
        if h < 0:
            raise HTTPException(422, 'Honorários não podem ser negativos')
        out['honorarios'] = round(float(h) * 100)
    if 'titulo' in out and not (out['titulo'] or '').strip():
        raise HTTPException(422, 'Título é obrigatório')
    return out


async def _todos_com_chave(db: AsyncSession, chave: str):
    return (await db.execute(select(AgpItem.id).where(AgpItem.chave == chave))).scalar()


# ------------------------------------------------------------------ meta e listas
@router.get('/meta')
async def meta(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(_prepara)):
    servicos = list(R.SERV_BASE)
    extra = (await db.execute(select(AgpItem.servico).where(AgpItem.servico != '').distinct())).scalars().all()
    for s in sorted(set(extra), key=lambda x: x.lower()):
        if s not in servicos:
            servicos.append(s)
    hoje = R.hoje_ba()
    return {
        'tipos': [{'chave': k, 'rotulo': v} for k, v in R.TIPOS.items()],
        'servicos': servicos,
        'responsaveis': await _responsaveis_ativos(db),
        'hoje': hoje.isoformat(),
        'amanha': (hoje + timedelta(days=1)).isoformat(),
        'pode_editar_tudo': _admin(user),
        'restrito_a': None if _admin(user) else RESP_RESTRITO,
    }


@router.get('/itens')
async def listar(inicio: str | None = None, fim: str | None = None, tipo: str | None = None,
                 servico: str | None = None, situacao: str | None = None, responsavel: str | None = None,
                 q: str | None = None, user: Usuario = Depends(usuario_atual),
                 db: AsyncSession = Depends(_prepara)):
    hoje = R.hoje_ba()
    cond = []
    if inicio:
        cond.append(AgpItem.data >= inicio)
    if fim:
        cond.append(AgpItem.data <= fim)
    if tipo:
        cond.append(AgpItem.tipo == tipo)
    if servico:
        cond.append(AgpItem.servico == servico)
    if situacao == 'v':
        cond += [AgpItem.concluido == False, AgpItem.data < hoje.isoformat()]  # noqa: E712
    elif situacao == 'p':
        cond.append(AgpItem.concluido == False)  # noqa: E712
    elif situacao == 'c':
        cond.append(AgpItem.concluido == True)  # noqa: E712
    if not _admin(user):
        cond.append(AgpItem.responsavel == RESP_RESTRITO)
    elif responsavel:
        cond.append(AgpItem.responsavel == responsavel)
    rows = (await db.execute(select(AgpItem).where(*cond).order_by(AgpItem.data, AgpItem.hora, AgpItem.titulo))).scalars().all()
    if q:
        termos = [R.norm(t) for t in q.split() if t.strip()]
        def texto(it):
            return R.norm(' '.join([it.titulo, it.cliente, it.contratante, it.servico, it.processo, it.obs, it.responsavel]))
        rows = [it for it in rows if all(t in texto(it) for t in termos)]
    com_hon = _admin(user)
    return {'itens': [_ser(it, hoje, com_hon) for it in rows], 'total': len(rows)}


@router.post('/itens', status_code=201)
async def criar(body: ItemIn, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(_prepara)):
    if not _admin(user):
        raise HTTPException(403, 'Ação restrita ao administrador')
    campos = _valida(body.model_dump(), await _responsaveis_ativos(db))
    it = AgpItem(origem='manual', **campos)
    db.add(it)
    await db.commit()
    await db.refresh(it)
    return _ser(it, R.hoje_ba(), True)


@router.put('/itens/{item_id}')
async def alterar(item_id: int, body: ItemIn, user: Usuario = Depends(usuario_atual),
                  db: AsyncSession = Depends(_prepara)):
    it = await db.get(AgpItem, item_id)
    if it is None:
        raise HTTPException(404, 'Prazo não encontrado')
    enviados = body.model_dump(exclude_unset=True)
    if not _admin(user):
        # Usuario restrito: so o prazo do João, so concluido e observacoes
        if it.responsavel != RESP_RESTRITO or not set(enviados) <= {'concluido', 'obs'}:
            raise HTTPException(403, 'Sem permissão para alterar este prazo')
    campos = _valida(enviados, await _responsaveis_ativos(db))
    for k, v in campos.items():
        setattr(it, k, v)
    it.atualizado_em = datetime.utcnow()
    await db.commit()
    await db.refresh(it)
    return _ser(it, R.hoje_ba(), _admin(user))


@router.delete('/itens/{item_id}')
async def excluir(item_id: int, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(_prepara)):
    _exige_admin(user)
    it = await db.get(AgpItem, item_id)
    if it is None:
        raise HTTPException(404, 'Prazo não encontrado')
    await db.delete(it)
    await db.commit()
    return {'ok': True}


@router.get('/avisos')
async def avisos(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(_prepara)):
    """Prazos (tipo Prazo, nao concluidos) de hoje e de amanha, para o aviso do topo."""
    hoje = R.hoje_ba()
    amanha = hoje + timedelta(days=1)
    cond = [AgpItem.tipo == 'Deadline', AgpItem.concluido == False,  # noqa: E712
            AgpItem.data.in_([hoje.isoformat(), amanha.isoformat()])]
    if not _admin(user):
        cond.append(AgpItem.responsavel == RESP_RESTRITO)
    rows = (await db.execute(select(AgpItem).where(*cond).order_by(AgpItem.hora, AgpItem.titulo))).scalars().all()
    com_hon = _admin(user)
    return {
        'hoje': hoje.isoformat(), 'amanha': amanha.isoformat(),
        'prazos_hoje': [_ser(i, hoje, com_hon) for i in rows if i.data == hoje.isoformat()],
        'prazos_amanha': [_ser(i, hoje, com_hon) for i in rows if i.data == amanha.isoformat()],
    }


# ------------------------------------------------------------------ responsaveis
@router.get('/responsaveis')
async def responsaveis(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(_prepara)):
    rows = (await db.execute(select(AgpResponsavel).order_by(AgpResponsavel.ordem, AgpResponsavel.nome))).scalars().all()
    return {'responsaveis': [{'id': r.id, 'nome': r.nome, 'ativo': bool(r.ativo)} for r in rows]}


@router.post('/responsaveis', status_code=201)
async def novo_responsavel(body: ResponsavelIn, user: Usuario = Depends(usuario_atual),
                           db: AsyncSession = Depends(_prepara)):
    _exige_admin(user)
    nome = ' '.join(body.nome.split())
    existe = (await db.execute(select(AgpResponsavel).where(AgpResponsavel.nome == nome))).scalar_one_or_none()
    if existe:
        if existe.ativo:
            raise HTTPException(409, 'Responsável já cadastrado')
        existe.ativo = True
    else:
        ordem = ((await db.execute(select(func.max(AgpResponsavel.ordem)))).scalar() or 0) + 1
        db.add(AgpResponsavel(nome=nome, ativo=True, ordem=ordem))
    await db.commit()
    return {'ok': True, 'nome': nome}


@router.delete('/responsaveis/{resp_id}')
async def desativar_responsavel(resp_id: int, user: Usuario = Depends(usuario_atual),
                                db: AsyncSession = Depends(_prepara)):
    _exige_admin(user)
    r = await db.get(AgpResponsavel, resp_id)
    if r is None:
        raise HTTPException(404, 'Responsável não encontrado')
    r.ativo = False   # desativa: os prazos antigos mantem o nome
    await db.commit()
    return {'ok': True}


# ------------------------------------------------------------------ relatorio
@router.get('/relatorio')
async def relatorio(meses: str = '', contratante: str = '', user: Usuario = Depends(usuario_atual),
                    db: AsyncSession = Depends(_prepara)):
    """Trabalhos concluidos nos meses (AAAA-MM separados por virgula), com honorarios e contratante."""
    _exige_admin(user)
    lista = sorted({m.strip() for m in meses.split(',') if m.strip()})
    if not lista:
        raise HTTPException(422, 'Informe ao menos um mês (AAAA-MM)')
    todos = (await db.execute(select(AgpItem).where(AgpItem.data >= lista[0] + '-01')
                              .order_by(AgpItem.data, AgpItem.titulo))).scalars().all()
    no_mes = [i for i in todos if i.data[:7] in lista]
    hoje = R.hoje_ba()
    feitos = [i for i in no_mes if i.concluido]
    contrs = {}
    for i in feitos:
        k = R.norm(i.contratante).replace('dr. ', '').replace('dra. ', '').strip()
        if k and k not in contrs:
            contrs[k] = i.contratante
    if contratante:
        feitos = [i for i in feitos if R.norm(i.contratante).replace('dr. ', '').replace('dra. ', '').strip() == contratante]
    hon = sum(i.honorarios or 0 for i in feitos)
    pendentes = [i for i in no_mes if not i.concluido]
    return {
        'meses': lista,
        'contratantes': [{'chave': k, 'nome': n} for k, n in sorted(contrs.items(), key=lambda x: x[1].lower())],
        'linhas': [{
            'id': i.id, 'data': i.data, 'cliente': i.cliente or i.titulo, 'contratante': i.contratante,
            'servico': i.servico or R.TIPOS.get(i.tipo, ''), 'responsavel': i.responsavel,
            'honorarios': round((i.honorarios or 0) / 100, 2),
        } for i in feitos],
        'total_concluidos': len(feitos),
        'honorarios_total': round(hon / 100, 2),
        'total_prazos_mes': len(no_mes),
        'pendentes': len(pendentes),
        'vencidos': sum(1 for i in pendentes if i.data < hoje.isoformat()),
        'sem_valor': sum(1 for i in feitos if not i.honorarios),
    }


# ------------------------------------------------------------------ importacao
def _prazo_final(disp, dias, contagem, tribunal):
    """Chama o motor de prazos do sistema (sem alterar). Devolve dict ou None com o motivo."""
    from ..controladoria_motor.motor_prazos import calcular_prazo
    r = calcular_prazo(disp, dias, contagem=contagem, tribunal=tribunal)
    if r.get('erro') or not r.get('vencimento'):
        return None, r.get('erro') or 'prazo final nao calculado'
    return r, None


def _br(iso):
    return '%s/%s/%s' % (iso[8:10], iso[5:7], iso[:4]) if iso else ''


@router.post('/importar/legalmail')
async def importar_legalmail(body: TextoIn, user: Usuario = Depends(usuario_atual),
                             db: AsyncSession = Depends(_prepara)):
    """Recebe o texto/CSV/e-mail das intimacoes do LegalMail e cria os prazos com o prazo final
    em dias uteis (ou corridos, se o texto disser). Intimacao sem data, dias ou numero nao e gravada:
    volta em 'pendentes' para conferencia. Repetir a mesma importacao nao duplica."""
    _exige_admin(user)
    ativos = await _responsaveis_ativos(db)
    if body.responsavel and body.responsavel not in ativos:
        raise HTTPException(422, 'Responsável não está na lista configurada')
    primeira = next((l for l in body.texto.splitlines() if l.strip()), '')
    cab = R.norm(primeira)
    e_csv = any(sep in primeira for sep in (';', '\t', ',')) and ('processo' in cab or 'numero' in cab)
    if e_csv:
        intimacoes = R.ler_legalmail_csv(body.texto)
    else:
        intimacoes = R.ler_legalmail_texto(body.texto)
    criados, duplicados, pendentes, ids = 0, 0, [], []
    for it in intimacoes:
        if it.get('faltando'):
            pendentes.append({'processo': it['numero'], 'motivo': 'faltando: ' + ', '.join(it['faltando'])})
            continue
        r, erro = _prazo_final(it['disponibilizacao'], it['dias'], it['contagem'], it['tribunal'])
        if erro:
            pendentes.append({'processo': it['numero'], 'motivo': erro})
            continue
        chave = R.chave_hash('legalmail', it['numero'], it['disponibilizacao'], str(it['dias']), it['contagem'], it['ato'])
        if await _todos_com_chave(db, chave):
            duplicados += 1
            continue
        unid = 'dias úteis' if it['contagem'] == 'uteis' else 'dias corridos'
        obs = ('Intimação LegalMail. Disponibilização %s. Prazo de %d %s. Início da contagem %s. '
               'Prazo final: %s. Prazo interno: %s.' % (
                   _br(it['disponibilizacao']), it['dias'], unid, _br(r['inicio_contagem']),
                   _br(r['vencimento']), _br(r.get('prazo_fatal_interno'))))
        if r.get('avisos'):
            obs += ' Avisos do cálculo: ' + ' | '.join(r['avisos'])
        novo = AgpItem(
            titulo=(it['ato'] or 'Intimação')[:300], cliente=(it['cliente'] or '')[:200],
            processo=it['numero'][:60], tribunal=(it['tribunal'] or '')[:60], data=r['vencimento'],
            tipo='Deadline', responsavel=body.responsavel, obs=obs[:4000], origem='legalmail', chave=chave)
        db.add(novo)
        await db.flush()
        ids.append(novo.id)
        criados += 1
    await db.commit()
    return {'criados': criados, 'duplicados': duplicados, 'pendentes': pendentes, 'ids': ids,
            'lidas': len(intimacoes)}


@router.post('/importar/csv')
async def importar_csv(body: TextoIn, user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(_prepara)):
    """Planilha em lote. Colunas: titulo, data (obrigatorias) e opcionais: hora, cliente, contratante,
    servico, tipo, responsavel, honorarios, obs, concluido, processo, tribunal, url. Separador ; , ou TAB.
    Linha repetida (mesmo titulo, data, hora, responsavel e cliente) nao e gravada de novo."""
    _exige_admin(user)
    linhas, erros = R.ler_csv_prazos(body.texto)
    ativos = await _responsaveis_ativos(db)
    criados, duplicados = 0, 0
    for ln in linhas:
        if ln['responsavel'] and ln['responsavel'] not in ativos:
            erros.append({'linha': ln['linha'], 'motivo': 'responsável %r não está na lista' % ln['responsavel']})
            continue
        chave = R.chave_hash('csv', ln['titulo'], ln['data'], ln['hora'], ln['responsavel'], ln['cliente'], ln['processo'])
        if await _todos_com_chave(db, chave):
            duplicados += 1
            continue
        campos = {k: v for k, v in ln.items() if k != 'linha'}
        if campos.get('url') and not _url_segura(campos['url']):
            campos['url'] = ''
            erros.append({'linha': ln['linha'], 'motivo': 'link ignorado: precisa começar com http:// ou https://'})
        db.add(AgpItem(origem='csv', chave=chave, **campos))
        criados += 1
    await db.commit()
    return {'criados': criados, 'duplicados': duplicados, 'erros': erros}
