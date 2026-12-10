"""Modelos de pecas e base de leis previdenciarias (Faya Barreiros).

Somente leitura de modelos e leis; a unica escrita e o arquivo DOCX temporario gerado na hora.

  GET  /api/modelos_prev/modelos?q=&grupo=          -> {"itens": [...], "total", "grupos"}
  GET  /api/modelos_prev/modelos/{tipo}             -> modelo (texto, campos, marcas [CONFERIR])
  POST /api/modelos_prev/modelos/{tipo}/docx        body {"dados": {CAMPO: valor}} -> DOCX no timbrado
        422 com a lista de campos faltando (trava): nao gera o arquivo se faltar campo.
  GET  /api/modelos_prev/leis/normas                -> normas do banco
  GET  /api/modelos_prev/leis/busca?q=&lei=&n=      -> busca livre (frase exata primeiro)
  GET  /api/modelos_prev/leis/artigo?lei=&art=      -> texto de um artigo

Todas exigem usuario logado (Bearer). Os modelos e o banco de leis ficam em app/modelos_prev/.
"""
import re
import shutil
import sqlite3
import tempfile
import unicodedata
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from ..database import Usuario
from ..deps import usuario_atual
from ..modelos_prev import gerador as G
from ..modelos_prev import leis as L

router = APIRouter(prefix='/api/modelos_prev', tags=['modelos_prev'])

GRUPOS = {
    'concessao': 'Concessão',
    'revisao': 'Revisão',
    'relatorio': 'Relatórios e pareceres',
    'outras': 'Outras ações',
}
LIMITE_CAMPO = 4000


class DadosBody(BaseModel):
    dados: dict[str, str] = Field(default_factory=dict)


def _sem_acento(txt: str) -> str:
    return unicodedata.normalize('NFKD', txt or '').encode('ascii', 'ignore').decode('ascii').lower()


def _modelo_ou_404(tipo: str):
    modelos = G.todos_modelos()
    if tipo not in modelos:
        raise HTTPException(404, f'Modelo "{tipo}" não existe.')
    arq, meta = modelos[tipo]
    return arq, meta, G.ler_modelo(arq)[1]


def _campos(corpo: str) -> list[str]:
    return sorted(dict.fromkeys(m.group(1) for m in G.CAMPO.finditer(corpo)))


def _resumo(tipo: str, meta: dict, corpo: str) -> dict:
    pend = G.pendencias(corpo)
    return {
        'tipo': tipo,
        'titulo': meta.get('titulo') or tipo,
        'grupo': meta.get('grupo') or 'outras',
        'grupo_nome': GRUPOS.get(meta.get('grupo') or 'outras', meta.get('grupo') or 'Outras'),
        'juizo': meta.get('juizo') or '',
        'beneficio': meta.get('beneficio') or '',
        'campos_n': len(_campos(corpo)),
        'pendencias_n': len(pend),
    }


def _sanear_nome_arquivo(txt: str) -> str:
    limpo = re.sub(r'[\\/:*?"<>|\r\n\t]+', ' ', txt or '').strip(' .')
    return re.sub(r'\s+', ' ', limpo)[:120]


@router.get('/modelos')
def listar_modelos(q: str = Query('', max_length=120), grupo: str = Query('', max_length=30),
                   _u: Usuario = Depends(usuario_atual)):
    itens = []
    termos = [t for t in _sem_acento(q).split() if t]
    for tipo, (arq, meta) in G.todos_modelos().items():
        corpo = G.ler_modelo(arq)[1]
        item = _resumo(tipo, meta, corpo)
        if grupo and item['grupo'] != grupo:
            continue
        alvo = _sem_acento(' '.join([tipo, item['titulo'], item['beneficio'], item['juizo']]))
        if termos and not all(t in alvo for t in termos):
            continue
        itens.append(item)
    itens.sort(key=lambda x: (x['grupo'], x['titulo']))
    grupos = {}
    for it in itens:
        grupos[it['grupo']] = grupos.get(it['grupo'], 0) + 1
    return {'itens': itens, 'total': len(itens), 'grupos': grupos,
            'nomes_grupos': GRUPOS}


@router.get('/modelos/{tipo}')
def detalhe_modelo(tipo: str, _u: Usuario = Depends(usuario_atual)):
    arq, meta, corpo = _modelo_ou_404(tipo)
    resumo = _resumo(tipo, meta, corpo)
    return {
        **resumo,
        'documentos_necessarios': meta.get('documentos_necessarios') or [],
        'citacoes': meta.get('citacoes') or [],
        'campos': _campos(corpo),
        'pendencias': G.pendencias(corpo),
        'texto': corpo,
    }


@router.post('/modelos/{tipo}/docx')
def gerar_docx(tipo: str, body: DadosBody, _u: Usuario = Depends(usuario_atual)):
    arq, meta, corpo = _modelo_ou_404(tipo)
    dados = {}
    for chave, valor in body.dados.items():
        if len(valor) > LIMITE_CAMPO:
            raise HTTPException(422, f'Campo {chave} passa de {LIMITE_CAMPO} caracteres.')
        dados[chave] = valor.strip()

    campos = _campos(corpo)
    faltando = [c for c in campos if not dados.get(c)]
    if faltando:
        # Trava: sem todos os campos o DOCX nao sai (a pessoa ve a lista e preenche)
        raise HTTPException(422, {
            'mensagem': f'Faltam {len(faltando)} campo(s) para gerar a peça.',
            'faltando': faltando,
        })

    texto = G.CAMPO.sub(lambda m: dados[m.group(1)], corpo)
    pend = G.pendencias(texto)
    nome_cliente = _sanear_nome_arquivo(
        dados.get('NOME_AUTOR') or dados.get('SEGURADO_NOME') or dados.get('NOME_CLIENTE') or '')
    rotulo = nome_cliente or tipo
    pasta = Path(tempfile.mkdtemp(prefix='modprev_'))
    destino = pasta / f'{rotulo} - {_sanear_nome_arquivo(meta.get("titulo") or tipo)[:60]}.docx'
    try:
        G.markdown_para_docx(texto, destino, minuta=bool(pend))
    except SystemExit as e:  # timbrado ausente
        shutil.rmtree(pasta, ignore_errors=True)
        raise HTTPException(500, str(e))
    return FileResponse(
        destino,
        media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        filename=destino.name,
        headers={'X-Pendencias': str(len(pend))},
        background=BackgroundTask(shutil.rmtree, pasta, ignore_errors=True),
    )


# ------------------------------------------------------------------ leis

def _leis_ou_503():
    try:
        L._con().close()
    except SystemExit as e:
        raise HTTPException(503, str(e))
    except sqlite3.Error as e:
        raise HTTPException(503, f'Banco de leis indisponível: {e}')


@router.get('/leis/normas')
def normas(_u: Usuario = Depends(usuario_atual)):
    _leis_ou_503()
    return {'itens': [{'sigla': s, 'nome': n, 'baixado_em': dt, 'artigos': q}
                      for s, n, dt, q in L.listar_normas()]}


@router.get('/leis/busca')
def busca_leis(q: str = Query('', max_length=200), lei: str = Query('', max_length=40),
               n: int = Query(8, ge=1, le=30), _u: Usuario = Depends(usuario_atual)):
    _leis_ou_503()
    sigla = None
    if lei.strip():
        sigla = L.resolver_lei(lei)
        if not sigla:
            raise HTTPException(404, f'Norma "{lei}" não está no banco.')
    termos = re.sub(r'[^\w\s]', ' ', q or '', flags=re.UNICODE).strip()
    if not termos:
        return {'itens': [], 'lei': sigla}
    try:
        achados = L.buscar(termos, n=n, sigla=sigla)
    except sqlite3.Error as e:
        raise HTTPException(422, f'Busca inválida: {e}')
    return {'itens': [{'sigla': s, 'art': a, 'trecho': t} for s, a, t in achados], 'lei': sigla}


@router.get('/leis/artigo')
def artigo_lei(lei: str = Query(..., max_length=40), art: str = Query(..., max_length=20),
               _u: Usuario = Depends(usuario_atual)):
    _leis_ou_503()
    sigla = L.resolver_lei(lei)
    if not sigla:
        raise HTTPException(404, f'Norma "{lei}" não está no banco.')
    linhas = L.artigo(sigla, art)
    if not linhas:
        raise HTTPException(404, f'{sigla} não tem o art. {art} no banco.')
    _, baixado, url = L.aviso(sigla)
    return {'sigla': sigla, 'art': L.norm_art(art), 'textos': [t for _, _, t in linhas],
            'baixado_em': baixado, 'url': url}
