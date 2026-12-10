"""Tabelas proprias do modulo Processos e RPVs (prefixo pp_)."""
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class PpProcesso(Base):
    """Processo protocolado (aba Processos)."""
    __tablename__ = 'pp_processos'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente: Mapped[str] = mapped_column(String(200))
    numero: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    tribunal: Mapped[str] = mapped_column(String(40), index=True)
    protocolado_em: Mapped[date | None] = mapped_column(Date, nullable=True)
    parceiro: Mapped[str] = mapped_column(String(200), default='')
    beneficio: Mapped[str] = mapped_column(String(200), default='')
    fase: Mapped[str] = mapped_column(String(120), default='')
    link_autos: Mapped[str] = mapped_column(String(600), default='')
    criado_por: Mapped[str] = mapped_column(String(200), default='')
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    alterado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PpRpv(Base):
    """RPV, precatorio, alvara ou requisitorio (aba RPVs e precatorios)."""
    __tablename__ = 'pp_rpvs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente: Mapped[str] = mapped_column(String(200))
    numero: Mapped[str] = mapped_column(String(40), default='', index=True)
    origem: Mapped[str] = mapped_column(String(120), default='')
    tipo: Mapped[str] = mapped_column(String(60))
    etapa: Mapped[str] = mapped_column(String(20), default='g3')
    valor: Mapped[float | None] = mapped_column(Float, nullable=True)
    pasta: Mapped[str] = mapped_column(String(30), default='Em andamento')
    data_doc: Mapped[date | None] = mapped_column(Date, nullable=True)
    situacao: Mapped[str] = mapped_column(String(300), default='')
    conferido_em: Mapped[date | None] = mapped_column(Date, nullable=True)
    proximo: Mapped[str] = mapped_column(String(300), default='')
    conferir: Mapped[bool] = mapped_column(Boolean, default=False)
    honorario_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    previsao_manual: Mapped[date | None] = mapped_column(Date, nullable=True)
    pago_em: Mapped[date | None] = mapped_column(Date, nullable=True)
    criado_por: Mapped[str] = mapped_column(String(200), default='')
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    alterado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PpConfig(Base):
    """Pares chave/valor do modulo (ex.: prazo medio por tipo de RPV), valor em JSON."""
    __tablename__ = 'pp_config'

    chave: Mapped[str] = mapped_column(String(60), primary_key=True)
    valor: Mapped[str] = mapped_column(Text, default='{}')
