"""Conector Notion (API oficial, https://developers.notion.com).

Modo real: token de integracao interna (NOTION_TOKEN) + id da base (NOTION_BASE_PRAZOS_ID /
NOTION_BASE_PROCESSOS_ID). A base precisa estar compartilhada com a integracao no Notion.
Sem token: modo simulado, le o arquivo de exemplo exemplos/notion_<tipo>.json (formato de
resposta do /query, dados ficticios).

Usa a versao de API 2022-06-28 (o endpoint /databases/{id}/query ainda existe nela).
"""
import json
import re
from datetime import datetime
from pathlib import Path

import requests

from . import formatos
from .env import env

API = 'https://api.notion.com/v1'
VERSAO_PADRAO = '2022-06-28'
PAGINA_MAX = 100          # limite do Notion por pagina
PAGINAS_MAX = 50          # trava de seguranca (5.000 registros)
EXEMPLOS = Path(__file__).parent / 'exemplos'
BASE_VAR = {'prazos': 'NOTION_BASE_PRAZOS_ID', 'processos': 'NOTION_BASE_PROCESSOS_ID'}


class NotionErro(Exception):
    pass


def configurado() -> bool:
    return bool(env('NOTION_TOKEN'))


def _cabecalhos() -> dict:
    return {
        'Authorization': f"Bearer {env('NOTION_TOKEN')}",
        'Notion-Version': env('NOTION_VERSAO', VERSAO_PADRAO),
        'Content-Type': 'application/json',
    }


def _chamar(metodo: str, caminho: str, corpo: dict | None = None) -> dict:
    try:
        r = requests.request(metodo, f'{API}{caminho}', headers=_cabecalhos(), json=corpo, timeout=30)
    except requests.RequestException as e:
        raise NotionErro(f'Falha de rede ao falar com o Notion: {e.__class__.__name__}')
    try:
        dados = r.json()
    except ValueError:
        dados = {}
    if r.status_code >= 400:
        msg = dados.get('message') or f'HTTP {r.status_code}'
        raise NotionErro(f'Notion recusou a chamada: {msg}')
    return dados


def status() -> dict:
    faltam = [n for n in ('NOTION_TOKEN',) if not env(n)]
    bases = {t: bool(env(v)) for t, v in BASE_VAR.items()}
    return {
        'conector': 'notion',
        'nome': 'Notion',
        'modo': 'real' if not faltam else 'simulado',
        'configurado': not faltam,
        'faltando': faltam + [BASE_VAR[t] for t, ok in bases.items() if not ok],
        'bases_configuradas': bases,
        'observacao': 'Sem token, as importacoes usam o arquivo de exemplo (modo simulado).',
    }


def testar() -> dict:
    st = status()
    if st['modo'] == 'simulado':
        n = {t: len(_ler_exemplo(t)) for t in BASE_VAR}
        return {'ok': True, 'modo': 'simulado',
                'mensagem': 'Modo simulado: lendo o arquivo de exemplo. Nenhuma chamada ao Notion.',
                'registros_exemplo': n}
    try:
        usuario = _chamar('GET', '/users/me')
        bases = {}
        for tipo, var in BASE_VAR.items():
            bid = env(var)
            if not bid:
                bases[tipo] = 'sem id configurado'
                continue
            meta = _chamar('GET', f'/databases/{bid}')
            titulo = ''.join(t.get('plain_text', '') for t in meta.get('title', []))
            bases[tipo] = f'acesso ok ({titulo or "base sem titulo"})'
        return {'ok': True, 'modo': 'real',
                'mensagem': f"Token valido ({usuario.get('name') or 'integracao'}).",
                'bases': bases}
    except NotionErro as e:
        return {'ok': False, 'modo': 'real', 'mensagem': str(e)}


def _ler_exemplo(tipo: str) -> list[dict]:
    caminho = EXEMPLOS / f'notion_{tipo}.json'
    return json.loads(caminho.read_text(encoding='utf-8')).get('results', [])


def _buscar_paginas(tipo: str) -> list[dict]:
    bid = env(BASE_VAR[tipo])
    if not bid:
        raise NotionErro(f'Id da base de {tipo} nao configurado ({BASE_VAR[tipo]}).')
    paginas, cursor = [], None
    for _ in range(PAGINAS_MAX):
        corpo = {'page_size': PAGINA_MAX}
        if cursor:
            corpo['start_cursor'] = cursor
        dados = _chamar('POST', f'/databases/{bid}/query', corpo)
        paginas.extend(dados.get('results', []))
        if not dados.get('has_more') or not dados.get('next_cursor'):
            break
        cursor = dados['next_cursor']
    return paginas


def valor_propriedade(prop: dict | None) -> str:
    """Converte uma propriedade do Notion em texto simples."""
    if not prop:
        return ''
    t = prop.get('type')
    v = prop.get(t)
    if t in ('title', 'rich_text'):
        return ''.join(x.get('plain_text', '') for x in (v or []))
    if t in ('select', 'status'):
        return (v or {}).get('name', '') or ''
    if t == 'multi_select':
        return ', '.join(x.get('name', '') for x in (v or []))
    if t == 'date':
        return _data_br((v or {}).get('start'))
    if t == 'number':
        return '' if v is None else str(v)
    if t == 'checkbox':
        return 'Sim' if v else 'Não'
    if t in ('url', 'email', 'phone_number'):
        return v or ''
    if t == 'people':
        return ', '.join(p.get('name', '') for p in (v or []))
    if t == 'relation':
        return ', '.join(r.get('id', '') for r in (v or []))
    if t == 'formula':
        f = v or {}
        x = f.get(f.get('type', ''))
        if isinstance(x, dict):
            x = x.get('start', '')
        return '' if x is None else str(x)
    return ''


def _data_br(iso: str | None) -> str:
    """'2026-12-10' ou '2026-12-10T09:00:00.000-03:00' -> '10/12/2026' (formato brasileiro)."""
    if not iso:
        return ''
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', iso)
    if not m:
        return iso
    return f'{m.group(3)}/{m.group(2)}/{m.group(1)}'


def importar(tipo: str, colunas: dict[str, str]) -> dict:
    """Le a base do tipo ('prazos' ou 'processos') e devolve itens normalizados.

    colunas: campo normalizado -> nome da coluna no Notion (ver formatos.MAPEAMENTO_PADRAO).
    """
    if tipo not in BASE_VAR:
        raise NotionErro(f'Tipo desconhecido: {tipo}')
    modo = 'real' if configurado() else 'simulado'
    paginas = _buscar_paginas(tipo) if modo == 'real' else _ler_exemplo(tipo)

    # colunas pedidas no mapeamento que nao existem na base (aviso para conferir o nome)
    avisos = []
    if paginas:
        existentes = set(paginas[0].get('properties', {}).keys())
        for campo, nome_col in colunas.items():
            if nome_col and nome_col not in existentes:
                avisos.append(f'Coluna "{nome_col}" (campo {campo}) nao existe na base.')

    itens = []
    for p in paginas:
        props = p.get('properties', {})
        item = {campo: '' for campo in formatos.CAMPOS[tipo]}
        for campo, nome_col in colunas.items():
            if campo in item and nome_col:
                item[campo] = valor_propriedade(props.get(nome_col))
        item['origem_id'] = p.get('id', '')
        itens.append(item)
    return {'modo': modo, 'tipo': tipo, 'itens': itens, 'avisos': avisos, 'total': len(itens),
            'lido_em': datetime.now().isoformat(timespec='seconds')}
