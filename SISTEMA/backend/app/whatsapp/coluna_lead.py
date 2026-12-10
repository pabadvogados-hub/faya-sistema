# -*- coding: utf-8 -*-
"""Onde o robô de atendimento larga o card do lead (funil comercial previdenciário, quadro TRIAGEM).

  - lead novo, robô ainda conversando            -> "Em qualificação";
  - triagem terminada (robô encaminhou)          -> "Em qualificação" (a equipe segue a partir daí);
  - assunto fora do perfil                       -> "Desqualificado" (feito pela equipe).

Depois disso quem move é a equipe (POP comercial): Análise / planejamento vendido -> Documentos ->
Proposta -> Fechou! Contrato enviado -> Protocolo administrativo (INSS) -> Judicial -> Perícia ->
Implantado. O robô nunca move para trás (`so_avanca`) e nunca cobra pagamento: o valor da análise
e do contrato é combinado pela equipe, por escrito.
"""
from . import funis

QUALIFICADO = funis.AGUARDANDO_DRA


def destino(area, pronto):
    """(quadro, coluna) para o card, ou None quando a área ainda não é conhecida."""
    pid = funis.QUADRO_DA_AREA.get(area or '')
    if not pid:
        return None
    return pid, (funis.AGUARDANDO_DRA if pronto else funis.EM_TRIAGEM)


def coluna_da_consulta(tipo):
    """Coluna para onde o botão "Marcar reunião" leva o card.
    'inicial' = R1, diagnóstico gratuito (R1 agendada);
    'especialista' = R2, reunião de proposta depois do parecer (R2 agendada)."""
    return funis.R2_AGENDADA if (tipo or '') == 'especialista' else funis.CONSULTA


def so_avanca(pid, etapa_atual, etapa_nova) -> bool:
    """True se mover de etapa_atual para etapa_nova é avanço no funil do quadro (ou se não dá para saber).
    Usado pela automação para nunca devolver um card que já avançou (ex.: R2 agendada não volta para R1)."""
    ordem = funis.COLUNAS.get(pid, [])
    if etapa_atual not in ordem or etapa_nova not in ordem:
        return True
    return ordem.index(etapa_nova) > ordem.index(etapa_atual)


def e_perda(etapa) -> bool:
    """Coluna de perda (Perdidos ou Desqualificado)."""
    return (etapa or '') in (funis.DESQUALIFICADO, funis.PERDIDO)


async def escolher(db, conv, historico=None):
    """Compatibilidade com o router antigo: coluna de quem foi encaminhado."""
    return QUALIFICADO
