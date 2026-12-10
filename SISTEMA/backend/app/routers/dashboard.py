""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..deps import usuario_atual
from ..database import get_db, Usuario
from ..whatsapp.models import Conversa, Fluxo, Pipeline

router = APIRouter(prefix='/api/dashboard', tags=['dashboard'])


@router.get('/resumo')
async def resumo(user: Usuario = Depends(usuario_atual), db: AsyncSession = Depends(get_db)):
    agora = datetime.utcnow()
    inicio_hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    inicio_semana = inicio_hoje - timedelta(days=6)
    inicio_serie = inicio_hoje - timedelta(days=13)

    async def _count(where=None):
        q = select(func.count(Conversa.id))
        if where is not None:
            q = q.where(where)
        return (await db.execute(q)).scalar() or 0

    total = await _count()
    nao_lidas = await _count(Conversa.nao_lidas > 0)
    novos_hoje = await _count(Conversa.criado_em >= inicio_hoje)
    novos_semana = await _count(Conversa.criado_em >= inicio_semana)

    tag_rows = (await db.execute(
        select(Conversa.tag, func.count(Conversa.id)).group_by(Conversa.tag))).all()
    por_tag = {}
    for t, c in tag_rows:
        t = (t or '').strip()
        if t:
            por_tag[t] = c

    fx = (await db.execute(
        select(Fluxo.tipo, func.count(Fluxo.id)).where(Fluxo.ativo == True).group_by(Fluxo.tipo))).all()
    fluxos_ativos = {t: c for t, c in fx}

    pipe = (await db.execute(select(Pipeline.id).where(Pipeline.nome == 'Produção'))).scalar_one_or_none()
    em_producao, producao_fases = 0, {}
    if pipe:
        em_producao = await _count(Conversa.pipeline_id == pipe)
        pf = (await db.execute(
            select(Conversa.etapa, func.count(Conversa.id))
            .where(Conversa.pipeline_id == pipe).group_by(Conversa.etapa))).all()
        producao_fases = {e: c for e, c in pf if e}

    serie_rows = (await db.execute(
        select(func.date(Conversa.criado_em), func.count(Conversa.id))
        .where(Conversa.criado_em >= inicio_serie)
        .group_by(func.date(Conversa.criado_em)))).all()
    mapa = {str(d): c for d, c in serie_rows}
    serie = []
    for i in range(14):
        dia = (inicio_serie + timedelta(days=i)).date()
        serie.append({'dia': dia.isoformat(), 'valor': mapa.get(dia.isoformat(), 0)})

    return {
        'conversas_total': total,
        'nao_lidas': nao_lidas,
        'novos_hoje': novos_hoje,
        'novos_semana': novos_semana,
        'fluxos_ativos': fluxos_ativos,
        'fluxos_total': sum(fluxos_ativos.values()),
        'em_producao': em_producao,
        'producao_fases': producao_fases,
        'por_tag': por_tag,
        'serie_novos': serie,
    }


# ---------------------------------------------------------------------------
# PAINEL DE METAS NA TV (pedido do kickoff de 09/11/2026)
# Leitura pura, sem login interativo: a TV abre /painel-metas.html?token=...
# e esta rota so responde se o token bater com PAINEL_METAS_TOKEN do .env.
# Tudo que depende de tabela inexistente devolve 0 e entra em "fonte_pendente".
# ---------------------------------------------------------------------------
import hmac
import os
import re
import sqlite3
from pathlib import Path

from fastapi import HTTPException, Query

_DB_PAINEL = Path(__file__).resolve().parents[2] / 'sistema_esc.db'


def _painel_db() -> str:
    url = os.getenv('DATABASE_URL', '')
    if url.startswith('sqlite') and ':///' in url:
        p = Path(url.split(':///', 1)[1])
        if not p.is_absolute():
            p = Path(__file__).resolve().parents[2] / p
        return str(p)
    return str(_DB_PAINEL)


def _int_env(nome, padrao):
    try:
        return int(float((os.getenv(nome) or str(padrao)).replace(',', '.')))
    except ValueError:
        return padrao


def _float_env(nome, padrao=0.0):
    try:
        return float((os.getenv(nome) or str(padrao)).replace(',', '.'))
    except ValueError:
        return padrao


def _tem_tabela(c, nome):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nome,)).fetchone())


def _colunas(c, nome):
    return {r[1] for r in c.execute(f'PRAGMA table_info({nome})')}


def _montar_painel(mes: str) -> dict:
    """Metas do mes do escritorio previdenciario: contratos, requerimentos/protocolos, leads, beneficio e canal.
    Metas vem do .env (0 = sem meta definida; a TV mostra so o numero)."""
    ini = mes + '-01'
    a, m = int(mes[:4]), int(mes[5:7])
    fim = '%04d-%02d-01' % (a + (m // 12), m % 12 + 1)
    rx_prot = re.compile(os.getenv('PAINEL_ETAPA_PROTOCOLO', 'PROTOCOL|REQUERIMENTO|DISTRIBU'), re.I)
    rx_cont = re.compile(os.getenv('PAINEL_ETAPA_CONTRATO', 'ASSINAD|FECHOU|FECHADO|CONTRATO'), re.I)
    saida = {'mes': mes, 'gerado_em': datetime.utcnow().isoformat(timespec='seconds') + 'Z',
             'metas': {'protocolos': _int_env('PAINEL_META_PROTOCOLOS', 0),
                       'contratos': _int_env('PAINEL_META_CONTRATOS', 0)}}
    vazio = {'protocolos': 0, 'contratos': 0, 'leads': 0, 'conversao_pct': 0.0,
             'leads_por_canal': [], 'leads_por_beneficio': []}
    pendente = []
    path = _painel_db()
    if not Path(path).exists():
        pendente.append('banco')
        saida.update(vazio)
        saida['fonte_pendente'] = pendente
        return saida
    c = sqlite3.connect(path, timeout=15)
    c.row_factory = sqlite3.Row
    try:
        prot_ids, cont_ids = set(), set()
        if _tem_tabela(c, 'wa_board_hist'):
            for r in c.execute("SELECT conversa_id, para_etapa FROM wa_board_hist "
                               "WHERE bloqueado=0 AND criado_em >= ? AND criado_em < ? ORDER BY id", (ini, fim)):
                etapa = r['para_etapa'] or ''
                if rx_prot.search(etapa):
                    prot_ids.add(r['conversa_id'])
                elif rx_cont.search(etapa):
                    cont_ids.add(r['conversa_id'])
        else:
            pendente.append('wa_board_hist')

        canais, beneficios = {}, {}
        if _tem_tabela(c, 'wa_conversas'):
            for r in c.execute("SELECT COALESCE(NULLIF(TRIM(origem),''),'Direto no WhatsApp') k, COUNT(*) n "
                               "FROM wa_conversas WHERE criado_em >= ? AND criado_em < ? GROUP BY 1", (ini, fim)):
                canais[r['k']] = r['n']
            for r in c.execute("SELECT COALESCE(NULLIF(TRIM(produto),''),'Benefício não informado') b, COUNT(*) n "
                               "FROM wa_conversas WHERE criado_em >= ? AND criado_em < ? GROUP BY 1", (ini, fim)):
                beneficios[r['b']] = r['n']
        else:
            pendente.append('wa_conversas')
        leads = sum(canais.values())
        contratos = len(cont_ids)

        saida.update({
            'protocolos': len(prot_ids),
            'contratos': contratos,
            'leads': leads,
            'conversao_pct': round(100.0 * contratos / leads, 1) if leads else 0.0,
            'leads_por_canal': sorted(({'canal': k, 'leads': v} for k, v in canais.items()), key=lambda x: -x['leads']),
            'leads_por_beneficio': sorted(({'beneficio': k, 'leads': v} for k, v in beneficios.items()),
                                          key=lambda x: -x['leads'])[:10],
            'fonte_pendente': pendente,
        })
        return saida
    finally:
        c.close()


@router.get('/painel-metas')
def painel_metas(token: str = Query(''), mes: str = Query('')):
    """Numeros do painel da TV. So leitura; protegido pelo token do .env."""
    esperado = os.getenv('PAINEL_METAS_TOKEN', '')
    if not esperado:
        raise HTTPException(503, 'Painel desligado: defina PAINEL_METAS_TOKEN no .env')
    if not hmac.compare_digest(token or '', esperado):
        raise HTTPException(401, 'Token invalido')
    if not re.fullmatch(r'\d{4}-\d{2}', mes or ''):
        mes = datetime.now().strftime('%Y-%m')
    return _montar_painel(mes)
