"""Leitura de variaveis de ambiente das integracoes (sem nenhum segredo no codigo).

Ordem: variavel do processo > config/.env central > SISTEMA/backend/.env local.
Os valores nunca sao devolvidos pela API: so o status (configurado ou nao).
"""
import os

from dotenv import dotenv_values

from ..config import ENV_CENTRAL, ENV_LOCAL


def env(nome: str, padrao: str = '') -> str:
    v = os.environ.get(nome)
    if v is None or v == '':
        arquivos = {}
        for caminho in (ENV_CENTRAL, ENV_LOCAL):
            try:
                arquivos.update({k: x for k, x in dotenv_values(caminho).items() if x is not None})
            except Exception:
                pass
        v = arquivos.get(nome)
    return (v or padrao).strip()


def faltando(*nomes: str) -> list[str]:
    return [n for n in nomes if not env(n)]
