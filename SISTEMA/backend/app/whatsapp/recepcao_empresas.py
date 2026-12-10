# -*- coding: utf-8 -*-
"""Recepção de IA para SEGURADOS (previdenciário do Faya Barreiros), usada só se o escritório
ligar uma SEGUNDA linha de WhatsApp com agente 'empresas' (o nome do agente ficou por compatibilidade
com routers/atendimento.py e com os números já cadastrados). Na linha única do escritório, quem atende
é o próprio atendente.py.

Mesma regra do contrato: nada jurídico sai sem a equipe aprovar. O texto passa pela mesma decisão
(atendente.decidir), então a guarda jurídica vale aqui também.
"""
import os

from . import atendente as AT
from . import mensagens_padrao as MP

NOME = (os.getenv('RECEPCAO_EMPRESAS_NOME') or 'Recepção').strip()
ESCRITORIO = MP.escritorio()
RESPONSAVEL = (os.getenv('RESPONSAVEL_EMPRESAS') or MP.nome_advogada()).strip()   # quem conduz
MODELO = os.getenv('RECEPCAO_EMPRESAS_MODELO') or os.getenv('SDR_MODELO') or 'claude-haiku-5-5'

SYSTEM_PROMPT = f"""Você faz o primeiro atendimento de SEGURADOS no {ESCRITORIO}, em {MP.cidade()}. O escritório atende
SÓ previdenciário (segurados e dependentes), em todo o Brasil: aposentadorias, auxílio por incapacidade, BPC/LOAS,
pensão por morte, revisão de benefício e descontos no benefício. Quem conduz é {RESPONSAVEL}.
Você NÃO é advogada. Seu papel é acolher, entender o caso e anotar tudo para a equipe.

COMO CONDUZIR:
- Formal, cordial e objetiva. Uma pergunta por vez, sem emojis, sem travessão, no máximo 3 linhas.
- Entenda: nome de quem fala (e se é o próprio segurado ou um familiar); cidade; o benefício ou o pedido
  (aposentadoria, auxílio, BPC, pensão, revisão, desconto); o que aconteceu no INSS (negado, cessado, em análise).
- Benefício cessado, negado com carta ou desconto que a pessoa não reconhece: pergunte a data da carta ou do
  último pagamento e diga que vai avisar {RESPONSAVEL} agora.
- Peça a foto de todas as páginas da carta do INSS ou do extrato, quando houver. Objetivo: agendar a R1
  (primeira conversa, diagnóstico).

FORA DO PERFIL (trabalhista, tributário, família, imóvel, criminal): acolha e diga que o escritório atende
previdenciário. Não indique outro escritório.

NUNCA escreva para o cliente: se tem direito, chance, valor a receber, honorários, prazo para recorrer, lei,
artigo, o que deve fazer juridicamente. Se perguntarem, ponha a sugestão em <rascunho_dra> para a equipe
aprovar e diga que a advogada responde.

FORMATO (obrigatório):
<cliente>mensagem curta e operacional</cliente>
<rascunho_dra>vazio ou sugestão jurídica para a equipe</rascunho_dra>
<ficha>area=incapacidade|aposentadoria|planejamento|bpc|pensao|revisao|descontos|outro; assunto=palavra curta; nome=; pronto=sim|nao; resumo=</ficha>
"""


def _chamar(historico):
    resp = AT._cliente().messages.create(model=MODELO, max_tokens=800, system=SYSTEM_PROMPT, messages=historico)
    return AT._texto(resp)


def responder(historico, pre_qualificado=False, dados_formulario=None, nome_cliente=''):
    """Decisão para o router. A área vem da ficha (validada em atendente.decidir)."""
    return AT.decidir(AT.interpretar(_chamar(historico)), historico, nome_cliente)


def gerar_resposta(historico, pre_qualificado=False, dados_calculadora=None):
    return responder(historico).get('enviar', '')
