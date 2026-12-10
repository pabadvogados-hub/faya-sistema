"""PARCERIAS - limite simples de requisicoes por IP (memoria do processo) para as rotas publicas."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class Janela:
    def __init__(self, maximo: int, segundos: int):
        self.maximo, self.segundos = maximo, segundos
        self._reg: dict[str, deque] = defaultdict(deque)
        self._trava = threading.Lock()

    def checar(self, chave: str) -> None:
        agora = time.monotonic()
        with self._trava:
            if len(self._reg) > 5000:       # evita crescer sem limite
                self._reg.clear()
            fila = self._reg[chave]
            while fila and agora - fila[0] > self.segundos:
                fila.popleft()
            if len(fila) >= self.maximo:
                raise HTTPException(429, 'Muitas tentativas. Aguarde alguns minutos e tente de novo.')
            fila.append(agora)


def ip_do_cliente(request: Request) -> str:
    """Atras de proxy (Caddy/Nginx) o IP vem no X-Forwarded-For; sem proxy, usa o IP da conexao."""
    direto = request.client.host if request.client else 'desconhecido'
    if direto in ('127.0.0.1', '::1', 'localhost'):
        xff = request.headers.get('x-forwarded-for', '')
        if xff:
            return xff.split(',')[0].strip()[:64]
    return direto


pedido_publico = Janela(maximo=10, segundos=3600)   # 10 pedidos por hora por IP
consulta_publica = Janela(maximo=60, segundos=600)  # 60 consultas por 10 min por IP
