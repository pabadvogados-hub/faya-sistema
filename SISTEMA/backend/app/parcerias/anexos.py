"""PARCERIAS - validacao, gravacao privada e migracao dos anexos de parceiro (nunca na pasta publica /media)."""
from __future__ import annotations

import os
import re
import shutil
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
    # pasta PUBLICA do sistema (servida em /media): ESC_MEDIA_DIR ou <backend>/media. NAO guarda anexos de parceiro.
    padrao = Path(__file__).resolve().parents[2] / 'media'
    return Path(os.getenv('ESC_MEDIA_DIR', str(padrao)))


def raiz_privada() -> Path:
    """Pasta PRIVADA dos anexos de parceiro. Nunca e montada como estatica: so sai pela rota autenticada.
    Padrao: <pasta-pai da midia>/privado (ex.: .../faya_teste/privado/parcerias/AAAA/uuid.ext)."""
    env = os.getenv('PARCERIAS_PRIVADO_DIR', '').strip()
    return Path(env) if env else media_dir().parent / 'privado'


def caminho_absoluto(caminho: str) -> Path:
    """Caminho do disco a partir do relativo guardado no banco. ValueError se sair da pasta privada."""
    raiz = raiz_privada().resolve()
    alvo = (raiz / caminho).resolve()
    if raiz not in alvo.parents or not alvo.is_file():
        raise ValueError('anexo indisponível')
    return alvo


def migrar_midia_publica() -> int:
    """Move os anexos que ja foram gravados na midia publica (media/parcerias) para a pasta privada,
    mantendo o caminho relativo (parcerias/AAAA/uuid.ext), entao o banco continua valendo. Devolve quantos moveu."""
    antigo = media_dir() / 'parcerias'
    if not antigo.is_dir():
        return 0
    movidos = 0
    for origem in [p for p in antigo.rglob('*') if p.is_file()]:
        destino = raiz_privada() / origem.relative_to(media_dir())
        if destino.exists():
            continue  # nunca sobrescreve: se houver duplicata, o arquivo antigo fica para conferencia
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origem), str(destino))
        movidos += 1
    if not any(p.is_file() for p in antigo.rglob('*')):
        shutil.rmtree(antigo, ignore_errors=True)
    return movidos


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


BLOCO = 64 * 1024


async def ler_lote(arquivos) -> list[tuple[str, bytes]]:
    """Le os UploadFile em blocos, sem nunca passar do limite: confere a quantidade antes de ler qualquer coisa,
    para o arquivo acima do limite e para a soma acima de MAX_TOTAL (aborta na hora, sem ler o resto).
    Devolve [(nome, bytes)] so dos arquivos que vieram com nome. Levanta ValueError com mensagem para o parceiro."""
    com_nome = [a for a in arquivos if a.filename]
    if len(com_nome) > MAX_ARQUIVOS:
        raise ValueError(f'No máximo {MAX_ARQUIVOS} arquivos por pedido.')
    pares: list[tuple[str, bytes]] = []
    total = 0
    for a in com_nome:
        partes: list[bytes] = []
        tamanho = 0
        while True:
            bloco = await a.read(BLOCO)
            if not bloco:
                break
            tamanho += len(bloco)
            total += len(bloco)
            if tamanho > MAX_ARQUIVO:
                raise ValueError(f'{a.filename} passa de 20 MB. Envie em partes ou comprimido.')
            if total > MAX_TOTAL:
                raise ValueError('Os arquivos somam mais de 40 MB. Envie em dois pedidos.')
            partes.append(bloco)
        pares.append((a.filename, b''.join(partes)))
    return pares


def validar_lote(arquivos: list[tuple[str, bytes]]) -> list[tuple[str, bytes, str]]:
    if len(arquivos) > MAX_ARQUIVOS:
        raise ValueError(f'No máximo {MAX_ARQUIVOS} arquivos por pedido.')
    if sum(len(d) for _, d in arquivos) > MAX_TOTAL:
        raise ValueError('Os arquivos somam mais de 40 MB. Envie em dois pedidos.')
    return [(nome_seguro(n), d, validar(n, d)) for n, d in arquivos]


def gravar(lote: list[tuple[str, bytes, str]], hoje: date) -> list[dict]:
    """Grava o lote ja validado (validar_lote) na pasta PRIVADA. Nome no disco = uuid (nao revela o original)."""
    pasta_rel = Path('parcerias') / str(hoje.year)
    (raiz_privada() / pasta_rel).mkdir(parents=True, exist_ok=True)
    salvos = []
    for nome, dados, ext in lote:
        rel = pasta_rel / f'{uuid.uuid4().hex}{ext}'
        (raiz_privada() / rel).write_bytes(dados)
        salvos.append({'nome': nome, 'mime': MIME.get(ext, 'application/octet-stream'),
                       'tamanho': len(dados), 'caminho': rel.as_posix()})
    return salvos


