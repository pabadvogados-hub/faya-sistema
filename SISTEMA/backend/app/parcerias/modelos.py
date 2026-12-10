"""PARCERIAS - tabelas (prefixo parc_). Criadas pelo init_db() do sistema (Base.metadata.create_all)."""
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class ParcParceiro(Base):
    __tablename__ = 'parc_parceiros'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(200))
    oab: Mapped[str] = mapped_column(String(60), default='')
    email: Mapped[str] = mapped_column(String(200), default='')
    whatsapp: Mapped[str] = mapped_column(String(40), default='')
    documento: Mapped[str] = mapped_column(String(20), default='')      # CPF/CNPJ (so digitos), para cobranca
    token: Mapped[str] = mapped_column(String(80), unique=True, index=True)  # link de pedido do parceiro
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ParcDemanda(Base):
    __tablename__ = 'parc_demandas'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    protocolo: Mapped[str] = mapped_column(String(20), unique=True, index=True)   # CE-AAAA-NNNN
    parceiro_id: Mapped[int] = mapped_column(Integer, ForeignKey('parc_parceiros.id'), index=True)
    origem: Mapped[str] = mapped_column(String(10), default='manual')            # link | manual
    processo: Mapped[str] = mapped_column(String(60), default='')
    caso: Mapped[str] = mapped_column(String(300), default='')                   # descricao curta, sem dado sensivel
    tipo: Mapped[str] = mapped_column(String(120), default='')
    prazo_parceiro: Mapped[date | None] = mapped_column(Date, nullable=True)     # fatal do parceiro
    prazo_interno: Mapped[date | None] = mapped_column(Date, nullable=True)      # fatal - 2 dias uteis
    tribunal: Mapped[str] = mapped_column(String(20), default='TJBA')            # calendario do prazo (TJBA padrao)
    status: Mapped[str] = mapped_column(String(20), default='recebida', index=True)
    valor: Mapped[float | None] = mapped_column(Float, nullable=True)
    observacoes: Mapped[str] = mapped_column(Text, default='')
    cobranca: Mapped[str] = mapped_column(Text, default='')                      # JSON da ultima cobranca
    historico: Mapped[str] = mapped_column(Text, default='[]')                   # JSON [{em, o_que}]
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    entregue_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    faturado_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pago_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ParcAnexo(Base):
    __tablename__ = 'parc_anexos'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    demanda_id: Mapped[int] = mapped_column(Integer, ForeignKey('parc_demandas.id'), index=True)
    nome: Mapped[str] = mapped_column(String(200))          # nome original (so exibicao)
    mime: Mapped[str] = mapped_column(String(120), default='')
    tamanho: Mapped[int] = mapped_column(Integer, default=0)
    caminho: Mapped[str] = mapped_column(String(300))       # relativo a pasta de midia (parcerias/AAAA/uuid.ext)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ParcLimite(Base):
    """Contador do limite de requisicoes das rotas publicas (parcerias/limite.py). Uma linha por (rota, IP)."""
    __tablename__ = 'parc_limite'

    chave: Mapped[str] = mapped_column(String(200), primary_key=True)   # "<rota>|<ip>"
    janela_inicio: Mapped[int] = mapped_column(Integer, default=0)      # inicio da janela (epoch, segundos)
    contagem: Mapped[int] = mapped_column(Integer, default=0)
