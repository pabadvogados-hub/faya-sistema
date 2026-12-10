"""PARCERIAS - validacao e gravacao dos anexos enviados pelo parceiro (pasta de midia do sistema)."""
from __future__ import annotations

import os
import re
import uuid
from datetime import date
from pathlib import Path

MAX_ARQUIVOS = 10
MAX_ARQUIVO = 20 * 1024 * 1024
MAX_TOTAL = 40 * 1024 * 1024

PK = (b'PK\x03\x04',)
OLE = (b'\xd0\xcf\x11\xe0',)
# extensao -> assinaturas aceitas no inicio do arquivo (None = texto, so confere que nao e binario)
REGRAS = {
    '.pdf': (b'%PDF',),
    '.jpg': (b'\xff\xd8\xff',),
    '.jpeg': (b'\xff\xd8\xff',),
    '.png': (b'\x89PNG',),
    '.docx': PK,
    '.xlsx': PK,
    '.zip': PK,
    '.doc': OLE,
    '.xls': OLE,
    '.csv': None,
    '.txt': None,
}
MIME = {
    '.pdf': 'application/pdf', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.zip': 'application/zip', '.doc': 'application/msword', '.xls': 'application/vnd.ms-excel',
    '.csv': 'text/csv', '.txt': 'text/plain',
}


def media_dir() -> Path:
    # mesmo padrao do main_vps.py: ESC_MEDIA_DIR ou <backend>/media (servida em /media)
    padrao = Path(__file__).resolve().parents[2] / 'media'
    return Path(os.getenv('ESC_MEDIA_DIR', str(padrao)))


def nome_seguro(nome: str) -> str:
    base = Path(str(nome or 'arquivo')).name
    base = re.sub(r'[\x00-\x1f\x7f]+', ' ', base).strip()
    return (base or 'arquivo')[:120]


def validar(nome: str, dados: bytes) -> str:
    """Devolve a extensao aceita ou levanta ValueError com mensagem para o parceiro."""
    ext = Path(nome or '').suffix.lower()
    if ext not in REGRAS:
        raise ValueError(f'Tipo de arquivo não aceito: {nome}. Envie PDF, imagem, Word, Excel, CSV, TXT ou ZIP.')
    if not dados:
        raise ValueError(f'Arquivo vazio: {nome}.')
    if len(dados) > MAX_ARQUIVO:
        raise ValueError(f'{nome} passa de 20 MB. Envie em partes ou comprimido.')
    assin = REGRAS[ext]
    if assin is None:
        if b'\x00' in dados[:4096]:
            raise ValueError(f'{nome} não parece um texto. Confira o arquivo.')
    elif not any(dados.startswith(a) for a in assin):
        raise ValueError(f'O conteúdo de {nome} não bate com a extensão {ext}. Confira o arquivo.')
    return ext


def validar_lote(arquivos: list[tuple[str, bytes]]) -> list[tuple[str, bytes, str]]:
    if len(arquivos) > MAX_ARQUIVOS:
        raise ValueError(f'No máximo {MAX_ARQUIVOS} arquivos por pedido.')
    if sum(len(d) for _, d in arquivos) > MAX_TOTAL:
        raise ValueError('Os arquivos somam mais de 40 MB. Envie em dois pedidos.')
    return [(nome_seguro(n), d, validar(n, d)) for n, d in arquivos]


def gravar(lote: list[tuple[str, bytes, str]], hoje: date) -> list[dict]:
    """Grava o lote ja validado (validar_lote) na pasta de midia. Nome no disco = uuid (nao revela o original)."""
    pasta_rel = Path('parcerias') / str(hoje.year)
    (media_dir() / pasta_rel).mkdir(parents=True, exist_ok=True)
    salvos = []
    for nome, dados, ext in lote:
        rel = pasta_rel / f'{uuid.uuid4().hex}{ext}'
        (media_dir() / rel).write_bytes(dados)
        salvos.append({'nome': nome, 'mime': MIME.get(ext, 'application/octet-stream'),
                       'tamanho': len(dados), 'caminho': rel.as_posix()})
    return salvos


def url_publica(caminho: str) -> str:
    return '/media/' + caminho
