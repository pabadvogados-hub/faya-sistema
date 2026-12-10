"""PARCERIAS - limite de requisicoes por IP para as rotas publicas (contador no SQLite, compartilhado pelos workers).

O contador fica na tabela parc_limite: com 4 workers uvicorn, cada processo teria o seu proprio dicionario em
memoria, e o limite sairia 4 vezes maior. O incremento e um unico UPSERT (atomico no SQLite), entao os workers
nao se atropelam.
"""
from __future__ import annotations

import random
import time

from fastapi import HTTPException, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .modelos import ParcLimite

# IP confiavel de quem chamou. So e lido quando a conexao direta vem do proxy local (nginx na mesma VPS).
PROXIES_CONFIAVEIS = ('127.0.0.1', '::1', 'localhost')


def ip_do_cliente(request: Request) -> str:
    """IP do visitante, sem confiar em cabecalho forjado pelo cliente.

    - Sem proxy (conexao direta de fora): vale o IP da conexao; X-Forwarded-For e ignorado.
    - Atras do nginx (deploy/nginx/esc-sistema.conf):
        X-Real-IP = $remote_addr (o nginx sobrescreve, o cliente nao consegue forjar);
        X-Forwarded-For = $proxy_add_x_forwarded_for, que ACRESCENTA o $remote_addr no FIM da lista.
        Por isso, se X-Real-IP faltar, o IP real e o ULTIMO item do X-Forwarded-For (o primeiro e o que o
        cliente escreveu e pode ser qualquer coisa).
    """
    direto = request.client.host if request.client else 'desconhecido'
    if direto not in PROXIES_CONFIAVEIS:
        return direto
    real = (request.headers.get('x-real-ip') or '').strip()
    if real:
        return real[:64]
    xff = (request.headers.get('x-forwarded-for') or '').strip()
    if xff:
        return xff.split(',')[-1].strip()[:64]
    return direto


async def checar(db: AsyncSession, nome: str, chave: str, maximo: int, segundos: int) -> None:
    """Conta a requisicao na janela fixa de `segundos` e levanta 429 ao passar de `maximo`.

    A janela reinicia quando `janela_inicio` muda. Tudo numa unica instrucao SQL por requisicao.
    """
    agora = int(time.time())
    inicio = agora - (agora % segundos)
    chave_completa = f'{nome}|{chave}'
    res = await db.execute(text(
        "INSERT INTO parc_limite (chave, janela_inicio, contagem) VALUES (:k, :j, 1) "
        "ON CONFLICT(chave) DO UPDATE SET "
        "  contagem = CASE WHEN parc_limite.janela_inicio = :j THEN parc_limite.contagem + 1 ELSE 1 END, "
        "  janela_inicio = :j "
        "RETURNING contagem"
    ), {'k': chave_completa, 'j': inicio})
    contagem = res.scalar_one()
    # limpeza eventual: registros de janelas antigas (mais de 1 dia) saem do banco
    if random.random() < 0.01:
        await db.execute(text("DELETE FROM parc_limite WHERE janela_inicio < :c"), {'c': agora - 86400})
    await db.commit()
    if contagem > maximo:
        raise HTTPException(429, 'Muitas tentativas. Aguarde alguns minutos e tente de novo.')


class Janela:
    """Limite de uma rota publica: `await limite.checar(db, request)`."""

    def __init__(self, nome: str, maximo: int, segundos: int):
        self.nome, self.maximo, self.segundos = nome, maximo, segundos

    async def checar(self, db: AsyncSession, request: Request) -> None:
        await checar(db, self.nome, ip_do_cliente(request), self.maximo, self.segundos)


pedido_publico = Janela('pedido', maximo=10, segundos=3600)   # 10 pedidos por hora por IP
consulta_publica = Janela('consulta', maximo=60, segundos=600)  # 60 consultas por 10 min por IP
