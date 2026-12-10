"""Tabelas da Agenda do escritorio (prefixo agp_). Metadata propria: nao mexe no Base do sistema.

As tabelas sao criadas na primeira chamada do router (create_all e idempotente) e a lista de
responsaveis recebe os padroes quando estiver vazia.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class AgpBase(DeclarativeBase):
    pass


class AgpItem(AgpBase):
    """Prazo, audiencia, compromisso, tarefa... (a 'atividade' do artefato)."""
    __tablename__ = 'agp_itens'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(300), default='')
    cliente: Mapped[str] = mapped_column(String(200), default='')
    contratante: Mapped[str] = mapped_column(String(200), default='')
    servico: Mapped[str] = mapped_column(String(120), default='')
    processo: Mapped[str] = mapped_column(String(60), default='')
    tribunal: Mapped[str] = mapped_column(String(60), default='')
    data: Mapped[str] = mapped_column(String(10), default='', index=True)     # AAAA-MM-DD
    hora: Mapped[str] = mapped_column(String(5), default='')                  # HH:MM
    tipo: Mapped[str] = mapped_column(String(30), default='Deadline')         # chave de TIPOS
    responsavel: Mapped[str] = mapped_column(String(120), default='', index=True)
    honorarios: Mapped[int] = mapped_column(Integer, default=0)               # centavos
    obs: Mapped[str] = mapped_column(Text, default='')
    concluido: Mapped[bool] = mapped_column(Boolean, default=False)
    origem: Mapped[str] = mapped_column(String(30), default='manual')         # manual | legalmail | csv
    url: Mapped[str] = mapped_column(String(500), default='')
    chave: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)  # dedupe da importacao
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AgpResponsavel(AgpBase):
    """Lista configuravel de responsaveis pelos prazos."""
    __tablename__ = 'agp_responsaveis'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    ordem: Mapped[int] = mapped_column(Integer, default=0)
