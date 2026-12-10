"""Modulo Previdenciario (Faya Barreiros): calculo EC 103, analise do caso e referencia de beneficios.

  GET    /api/previdenciario/status
  GET    /api/previdenciario/referencia          -> documentos para analise + beneficios
  POST   /api/previdenciario/calculo              -> regras EC 103 (sem gravar)
  POST   /api/previdenciario/cnis/interpretar     -> linhas coladas do CNIS viram periodos + pendencias
  GET    /api/previdenciario/analises?limite=50   -> lista (sem o JSON completo)
  POST   /api/previdenciario/analises             -> cria ou atualiza (body.id)
  GET    /api/previdenciario/analises/{id}
  DELETE /api/previdenciario/analises/{id}
  GET    /api/previdenciario/analises/{id}/resumo -> HTML imprimivel (Salvar como PDF)

Exige login (Bearer). Tabela propria prev_analises (banco.py).
"""
import html
import re
import unicodedata
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Base, Usuario, engine, get_db
from ..deps import requer_admin, usuario_atual
from ..previdenciario.banco import PrevAnalise
from ..previdenciario.calculo import AVISO, calcular_caso
from ..previdenciario.referencia import BENEFICIOS, DOCUMENTOS

router = APIRouter(prefix='/api/previdenciario', tags=['previdenciario'])

_tabelas_ok = False


async def _garantir_tabelas():
    global _tabelas_ok
    if _tabelas_ok:
        return
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=[PrevAnalise.__table__])
    _tabelas_ok = True


class PeriodoIn(BaseModel):
    inicio: str
    fim: str | None = None
    tipo: str = 'comum'
    descricao: str = ''
    competencias_sem_contribuicao: list[str] = []


class CalculoIn(BaseModel):
    sexo: str
    nascimento: str
    data_base: str | None = None
    periodos: list[PeriodoIn] = []
    media_salarial: float | None = None
    projetar_contribuicao: bool = False
    metodo_pontos: str = 'amd'


class CnisIn(BaseModel):
    texto: str = Field(max_length=200000)


class AnaliseIn(BaseModel):
    id: int | None = None
    cliente: str = Field(min_length=2, max_length=200)
    cpf: str = ''
    beneficio: str = ''
    ficha: dict = {}
    periodos: list[PeriodoIn] = []
    pendencias_cnis: list[str] = []
    documentos: dict = {}          # {id_documento: 'ok' | 'pendente' | 'nao_se_aplica'}
    calculo: dict | None = None     # ultimo resultado do calculo (salvo junto)


def _norm(s: str) -> str:
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower().strip()


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat(timespec='seconds') if dt else None


def _br(s) -> str:
    """AAAA-MM-DD (ou datetime ISO) -> DD/MM/AAAA, como manda o padrao PAB."""
    if not s or not isinstance(s, str):
        return s or '-'
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', s)
    return f'{m[3]}/{m[2]}/{m[1]}' if m else s


def _dt_br(s: str) -> str:
    m = re.match(r'^(\d{2})/(\d{2})/(\d{4})$', s.strip())
    if m:
        return f'{m[3]}-{m[2]}-{m[1]}'
    return s.strip()


def _pendencias_periodos(periodos: list[dict]) -> list[str]:
    out = []
    ordenados = sorted([p for p in periodos if p.get('inicio')], key=lambda p: p['inicio'])
    for p in ordenados:
        if not p.get('fim'):
            out.append(f"Vínculo sem data final: {p.get('descricao') or p['inicio']} (confirmar fim no CNIS/CTPS)")
    for i, a in enumerate(ordenados):
        for b in ordenados[i + 1:]:
            if a.get('fim') and b['inicio'] <= a['fim']:
                out.append(f"Períodos concomitantes: {a.get('descricao') or a['inicio']} e {b.get('descricao') or b['inicio']}")
    return out


def _serializa(a: PrevAnalise, completo: bool) -> dict:
    d = {
        'id': a.id, 'cliente': a.cliente, 'cpf': a.cpf, 'beneficio': a.beneficio,
        'atualizado_em': _iso(a.atualizado_em), 'usuario_email': a.usuario_email,
    }
    if completo:
        import json
        d.update({
            'ficha': json.loads(a.ficha or '{}'), 'periodos': json.loads(a.periodos or '[]'),
            'pendencias_cnis': json.loads(a.pendencias or '[]'), 'documentos': json.loads(a.documentos or '{}'),
            'calculo': json.loads(a.calculo) if a.calculo else None,
        })
    return d


@router.get('/status')
async def status(user: Usuario = Depends(usuario_atual)):
    return {'modulo': 'previdenciario', 'aviso': AVISO, 'tabelas': ['prev_analises']}


@router.get('/referencia')
async def referencia(user: Usuario = Depends(usuario_atual)):
    return {'documentos': DOCUMENTOS, 'beneficios': BENEFICIOS}


@router.post('/calculo')
async def calculo(body: CalculoIn, user: Usuario = Depends(usuario_atual)):
    caso = body.model_dump()
    if body.metodo_pontos not in ('amd', 'decimal'):
        raise HTTPException(422, 'metodo_pontos deve ser amd ou decimal')
    caso['opcoes'] = {'metodo_pontos': body.metodo_pontos}
    try:
        return calcular_caso(caso)
    except (ValueError, KeyError) as e:
        raise HTTPException(422, str(e))


@router.post('/cnis/interpretar')
async def cnis(body: CnisIn, user: Usuario = Depends(usuario_atual)):
    """Cada linha com uma ou duas datas DD/MM/AAAA vira um periodo. Conferir antes de calcular."""
    periodos, ignoradas = [], 0
    for linha in body.texto.splitlines():
        datas = re.findall(r'\b(\d{2}/\d{2}/\d{4})\b', linha)
        if not datas:
            if linha.strip():
                ignoradas += 1
            continue
        resto = re.sub(r'\b\d{2}/\d{2}/\d{4}\b', '', linha)
        resto = re.sub(r'\s+', ' ', resto).strip(' -–\t|;')[:120]
        tipo = 'professor' if re.search(r'magist|professor', resto, re.I) else 'comum'
        periodos.append({'inicio': _dt_br(datas[0]), 'fim': _dt_br(datas[1]) if len(datas) > 1 else None,
                         'tipo': tipo, 'descricao': resto, 'competencias_sem_contribuicao': []})
    return {'periodos': periodos, 'linhas_ignoradas': ignoradas,
            'pendencias': _pendencias_periodos(periodos),
            'aviso': 'Interpretação automática de texto colado: conferir cada período com o CNIS antes de calcular.'}


@router.get('/analises')
async def listar(limite: int = 50, db: AsyncSession = Depends(get_db), user: Usuario = Depends(usuario_atual)):
    await _garantir_tabelas()
    res = await db.execute(select(PrevAnalise).order_by(PrevAnalise.atualizado_em.desc()).limit(min(limite, 200)))
    return {'itens': [_serializa(a, False) for a in res.scalars().all()]}


@router.post('/analises')
async def salvar(body: AnaliseIn, db: AsyncSession = Depends(get_db), user: Usuario = Depends(usuario_atual)):
    import json
    await _garantir_tabelas()
    if body.cpf and not re.match(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$', body.cpf):
        raise HTTPException(422, 'CPF deve estar no formato XXX.XXX.XXX-XX')
    if body.id:
        a = await db.get(PrevAnalise, body.id)
        if not a:
            raise HTTPException(404, 'Análise não encontrada')
    else:
        a = PrevAnalise(criado_em=datetime.utcnow())
        db.add(a)
    a.cliente, a.cpf, a.beneficio = body.cliente.strip(), body.cpf, body.beneficio
    a.cliente_chave = _norm(body.cliente)
    a.ficha = json.dumps(body.ficha, ensure_ascii=False)
    a.periodos = json.dumps([p.model_dump() for p in body.periodos], ensure_ascii=False)
    a.pendencias = json.dumps(body.pendencias_cnis, ensure_ascii=False)
    a.documentos = json.dumps(body.documentos, ensure_ascii=False)
    a.calculo = json.dumps(body.calculo, ensure_ascii=False) if body.calculo else None
    a.atualizado_em = datetime.utcnow()
    a.usuario_email = user.email if hasattr(user, 'email') else ''
    await db.commit()
    await db.refresh(a)
    return _serializa(a, True)


async def _pegar(id: int, db: AsyncSession) -> PrevAnalise:
    await _garantir_tabelas()
    a = await db.get(PrevAnalise, id)
    if not a:
        raise HTTPException(404, 'Análise não encontrada')
    return a


@router.get('/analises/{id}')
async def ler(id: int, db: AsyncSession = Depends(get_db), user: Usuario = Depends(usuario_atual)):
    return _serializa(await _pegar(id, db), True)


@router.delete('/analises/{id}')
async def apagar(id: int, db: AsyncSession = Depends(get_db), user: Usuario = Depends(requer_admin)):
    await _pegar(id, db)
    await db.execute(delete(PrevAnalise).where(PrevAnalise.id == id))
    await db.commit()
    return {'ok': True}


@router.get('/analises/{id}/resumo', response_class=HTMLResponse)
async def resumo(id: int, db: AsyncSession = Depends(get_db), user: Usuario = Depends(usuario_atual)):
    import json
    a = await _pegar(id, db)
    doc = json.loads(a.documentos or '{}')
    calc = json.loads(a.calculo) if a.calculo else None
    e = html.escape
    linhas_regra = ''
    melhor = ''
    if calc and calc.get('regras'):
        for r in calc['regras']:
            if not r['aplicavel']:
                linhas_regra += f"<tr><td>{e(r['nome'])}</td><td colspan=3>Não se aplica: {e(r['motivo_inaplicavel'])}</td></tr>"
                continue
            cum = 'Sim' if r['cumpre_na_data_base'] else 'Não'
            data = _br(r['data_cumprimento'])
            coef = f"{r['coeficiente_pct']}%" + (' x FP' if r['com_fator'] else '') if r['coeficiente_pct'] is not None else '-'
            linhas_regra += f"<tr><td>{e(r['nome'])}<br><small>{e(r['fundamento'])}</small></td><td>{cum}</td><td>{e(data)}</td><td>{e(coef)}</td></tr>"
        m = calc.get('melhores') or {}
        nomes = {r['codigo']: r for r in calc['regras']}
        if m.get('por_data'):
            r = nomes[m['por_data']]
            melhor += f"<li>Pela data mais próxima: {e(r['nome'])}, em {e(_br(r['data_cumprimento']))}.</li>"
        if m.get('por_coeficiente'):
            r = nomes[m['por_coeficiente']]
            melhor += f"<li>Pelo maior coeficiente (sem fator): {e(r['nome'])}, {e(str(r['coeficiente_pct']))}%.</li>"
    docs_html = ''.join(
        f"<li>[{'x' if doc.get(d['id']) == 'ok' else ' '}] {e(d['titulo'])}</li>" for d in DOCUMENTOS
        if doc.get(d['id']) != 'nao_se_aplica')
    pend = ''.join(f'<li>{e(p)}</li>' for p in json.loads(a.pendencias or '[]'))
    corpo = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Planejamento previdenciário - {e(a.cliente)}</title>
<style>
body{{font-family:"Public Sans",Inter,Arial,sans-serif;color:#2A1A1E;margin:36px;font-size:13px;line-height:1.5}}
h1,h2{{font-family:Newsreader,Spectral,Georgia,serif;color:#7A1F35}}
h1{{font-size:22px;border-bottom:2px solid #A67C1E;padding-bottom:6px}}
table{{border-collapse:collapse;width:100%;margin:8px 0}}
td,th{{border:1px solid #d9cfd2;padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#F1E3E7}}
.aviso{{font-size:11px;color:#5a4a4f;margin-top:24px;border-top:1px solid #d9cfd2;padding-top:8px}}
@media print{{body{{margin:14mm}}}}
</style></head><body>
<p><strong>Faya Barreiros Advocacia</strong> · Salvador/BA</p>
<h1>Planejamento previdenciário</h1>
<p><strong>Cliente:</strong> {e(a.cliente)} &nbsp; <strong>Benefício pretendido:</strong> {e(a.beneficio or '-')}<br>
<strong>Data-base:</strong> {e(_br((calc or {}).get('data_base', '-')))} &nbsp; <strong>Atualizado em:</strong> {e(_br(_iso(a.atualizado_em)) if a.atualizado_em else '')}</p>
<h2>Melhor cenário</h2>
<ul>{melhor or '<li>Cálculo não realizado ou sem regras apuradas.</li>'}</ul>
<h2>Regras da EC 103/2019</h2>
<table><tr><th>Regra</th><th>Cumpre na data-base</th><th>Data em que cumpre</th><th>Coeficiente</th></tr>{linhas_regra or '<tr><td colspan=4>-</td></tr>'}</table>
<h2>Pendências do CNIS e do caso</h2>
<ul>{pend or '<li>Nenhuma pendência registrada.</li>'}</ul>
<h2>Documentos para análise</h2>
<ul>{docs_html or '<li>-</li>'}</ul>
<p class="aviso">{e(AVISO)} Planejamento trata de cenários, não de garantia: a legislação pode mudar e o INSS pode divergir.
Documento de apoio para revisão da advogada responsável antes de qualquer entrega ao cliente.</p>
</body></html>"""
    return HTMLResponse(corpo)
