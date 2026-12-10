"""Tabelas do modulo INSS administrativo. Prefixo inss_ em todas."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class InssRequerimento(Base):
    __tablename__ = 'inss_requerimentos'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente: Mapped[str] = mapped_column(String(200))
    # CPF guardado so com digitos (11). Vazio quando nao informado.
    cpf: Mapped[str] = mapped_column(String(11), default='')
    # Especie com codigo, ex.: B41. Texto livre para aceitar outras especies.
    beneficio: Mapped[str] = mapped_column(String(20), default='')
    protocolo: Mapped[str] = mapped_column(String(60), default='')
    der: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    nb: Mapped[str] = mapped_column(String(30), default='')
    # meu_inss | 135 | aps
    canal: Mapped[str] = mapped_column(String(20), default='meu_inss')
    # em_analise | exigencia | pericia_agendada | deferido | indeferido | recurso_crps
    status: Mapped[str] = mapped_column(String(30), default='em_analise')
    # data da ciencia do indeferimento: a partir dela corre o prazo de recurso ao CRPS
    ciencia_indeferimento: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    ultima_consulta: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    responsavel: Mapped[str] = mapped_column(String(120), default='')
    observacoes: Mapped[str] = mapped_column(Text, default='')
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class InssExigencia(Base):
    __tablename__ = 'inss_exigencias'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requerimento_id: Mapped[int] = mapped_column(ForeignKey('inss_requerimentos.id', ondelete='CASCADE'), index=True)
    # data da ciencia da exigencia (quando o segurado/procurador tomou conhecimento)
    ciencia: Mapped[date] = mapped_column(Date)
    prazo_dias: Mapped[int] = mapped_column(Integer, default=30)
    descricao: Mapped[str] = mapped_column(Text, default='')
    # lista de {"item": str, "ok": bool}
    checklist: Mapped[list] = mapped_column(JSON, default=list)
    # aberta | cumprida | encerrada
    status: Mapped[str] = mapped_column(String(20), default='aberta')
    cumprida_em: Mapped[Optional[date]] = mapped_column(Date, nullable=True)


class InssPericia(Base):
    __tablename__ = 'inss_pericias'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requerimento_id: Mapped[int] = mapped_column(ForeignKey('inss_requerimentos.id', ondelete='CASCADE'), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    hora: Mapped[str] = mapped_column(String(5), default='')
    local: Mapped[str] = mapped_column(String(200), default='')
    # medica | social
    tipo: Mapped[str] = mapped_column(String(10), default='medica')
    # lista de {"item": str, "ok": bool}
    checklist: Mapped[list] = mapped_column(JSON, default=list)
    # agendada | realizada | remarcada | nao_compareceu
    situacao: Mapped[str] = mapped_column(String(20), default='agendada')
    observacoes: Mapped[str] = mapped_column(Text, default='')


TABELAS = [InssRequerimento.__table__, InssExigencia.__table__, InssPericia.__table__]
