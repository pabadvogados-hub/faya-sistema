"""Banco do Financeiro Faya: mesmo arquivo SQLite do sistema (DATABASE_URL), tabelas ff_*.

Despesas mensais sao PRIVADAS: a tabela guarda o owner_id e a API so devolve as do usuario logado.
Modelo das despesas: 'base' = despesa fixa (repete de inicio_mes ate fim_mes);
'ff_despesas_mes' = linhas de um mes ja editado (extras e fixas do mes); um mes sem linhas
e mostrado como previsao a partir das fixas ativas, ate ser editado (aí vira 'aberto').
"""
import sqlite3
import threading
from contextlib import contextmanager

from ..config import settings

DDL = [
    """CREATE TABLE IF NOT EXISTS ff_entradas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT NOT NULL, cliente TEXT NOT NULL, contratante TEXT, servico TEXT,
        tipo_servico TEXT NOT NULL, valor_cent INTEGER NOT NULL,
        pago INTEGER NOT NULL DEFAULT 0, pago_em TEXT,
        criado_por TEXT, criado_em REAL, atualizado_em REAL)""",
    "CREATE INDEX IF NOT EXISTS ix_ff_ent_data ON ff_entradas (data)",
    """CREATE TABLE IF NOT EXISTS ff_saidas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT, descricao TEXT NOT NULL, classificacao TEXT,
        tipo TEXT NOT NULL DEFAULT 'Extra',          -- Fixa | Extra
        recorrencia TEXT NOT NULL DEFAULT 'Única',   -- Única | Mensal
        valor_cent INTEGER NOT NULL, pago INTEGER NOT NULL DEFAULT 0, pago_em TEXT,
        observacao TEXT, criado_por TEXT, criado_em REAL, atualizado_em REAL)""",
    """CREATE TABLE IF NOT EXISTS ff_implantacao (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item TEXT NOT NULL, fornecedor TEXT, valor_cent INTEGER NOT NULL, data TEXT,
        pago INTEGER NOT NULL DEFAULT 0, pago_em TEXT, obs TEXT,
        criado_por TEXT, criado_em REAL, atualizado_em REAL)""",
    """CREATE TABLE IF NOT EXISTS ff_despesas_base (
        id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL,
        nome TEXT NOT NULL, dia INTEGER, valor_cent INTEGER NOT NULL, obs TEXT,
        inicio_mes TEXT NOT NULL, fim_mes TEXT)""",
    """CREATE TABLE IF NOT EXISTS ff_despesas_mes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, mes TEXT NOT NULL,
        base_id INTEGER, nome TEXT NOT NULL, dia INTEGER, valor_cent INTEGER NOT NULL,
        obs TEXT, extra INTEGER NOT NULL DEFAULT 0, pago INTEGER NOT NULL DEFAULT 0)""",
    "CREATE INDEX IF NOT EXISTS ix_ff_dm ON ff_despesas_mes (owner_id, mes)",
    """CREATE TABLE IF NOT EXISTS ff_despesas_aberto (
        owner_id INTEGER NOT NULL, mes TEXT NOT NULL, PRIMARY KEY (owner_id, mes))""",
]

_pronto = False
_lock = threading.Lock()


def caminho_banco():
    url = settings.DATABASE_URL
    if not url.startswith('sqlite'):
        raise RuntimeError('Financeiro Faya exige SQLite (DATABASE_URL)')
    return url.split(':///', 1)[1]


@contextmanager
def conexao():
    """Conexao curta por requisicao. Cria as tabelas ff_ uma vez por processo (IF NOT EXISTS)."""
    global _pronto
    c = sqlite3.connect(caminho_banco(), timeout=30)
    c.row_factory = sqlite3.Row
    try:
        c.execute('PRAGMA busy_timeout=30000')
        if not _pronto:
            with _lock:
                if not _pronto:
                    for d in DDL:
                        c.execute(d)
                    c.commit()
                    _pronto = True
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()
