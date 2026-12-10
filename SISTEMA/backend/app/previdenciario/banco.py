"""Tabela do modulo Previdenciario (prefixo prev_). Usa o Base do app; criada no primeiro uso do router.

prev_analises  uma analise por caso/cliente: ficha, periodos, pendencias do CNIS, checklist e ultimo calculo (JSON)
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class PrevAnalise(Base):
    __tablename__ = 'prev_analises'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente: Mapped[str] = mapped_column(String(200))
    cliente_chave: Mapped[str] = mapped_column(String(200), index=True, default='')
    cpf: Mapped[str] = mapped_column(String(14), default='')
    beneficio: Mapped[str] = mapped_column(String(200), default='')
    ficha: Mapped[str] = mapped_column(Text, default='{}')
    periodos: Mapped[str] = mapped_column(Text, default='[]')
    pendencias: Mapped[str] = mapped_column(Text, default='[]')
    documentos: Mapped[str] = mapped_column(Text, default='{}')
    calculo: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    usuario_email: Mapped[str] = mapped_column(String(200), default='')
