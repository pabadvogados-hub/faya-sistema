# -*- coding: utf-8 -*-
"""Funil comercial da Faya Barreiros (previdenciário): fonte única de nomes, IDs e colunas.

Os IDs são FIXOS de propósito: o seed cria cada quadro com o id abaixo, e os robôs (SYNC/*)
e as telas filtram por esses números. Os NOMES das colunas são os que aparecem no CRM.

Operação:
- Existe UM funil comercial: quadro TRIAGEM (id 10), entrada única do WhatsApp e do telefone.
  Todo lead nasce em "Caixa de Entrada" e avança pelas colunas COLUNAS[TRIAGEM].
- Contratou: Contratação (20) -> Produção (18) -> Clientes (11): esteira pós-venda comum.
- Não há quadros por área: a área previdenciária (whatsapp/areas.py) é etiqueta do card, não quadro.

Para mudar colunas: edite COLUNAS. Os robôs leem os nomes escritos à mão: se renomear uma
coluna, rode a busca de nomes antigos (grep) em SYNC/ e em routers/ antes de publicar.
"""
import os as _os
import unicodedata as _ud

# ---------------- IDs ----------------
TRIAGEM = 10            # FUNIL COMERCIAL (entrada única: WhatsApp, telefone, presencial)
CLIENTES = 11           # cliente com benefício em andamento (pós-venda)
PRODUCAO = 18           # esteira do pedido/requerimento: documentos -> produção -> revisão -> protocolo
CONTRATACAO = 20        # contrato, boas-vindas, procuração e assinatura
EMPRESAS = 30           # legado: não é mais criado.
FAMILIA = 40            # legado: quadro de área, não criado. Ver QUADRO_DA_AREA.
IMOBILIARIO = 41        # legado
CIVEL = 42              # legado
TRABALHISTA = 43        # legado
PREVIDENCIARIO = 44     # legado (o escritório é todo previdenciário; não é mais quadro separado)

# nomes antigos (código e robôs herdados da base ainda importam estes)
RECLAMANTES = TRIAGEM
PALESTRA = 31           # quadro da base que este escritório não usa (não é criado)

# ---------------- Nomes ----------------
NOME = {
    TRIAGEM: 'Funil comercial',
    CONTRATACAO: 'Contratação',
    PRODUCAO: 'Produção',
    CLIENTES: 'Clientes',
}
PIPE_LEADS = NOME[TRIAGEM]
PIPE_CLIENTES = NOME[CLIENTES]
PIPE_PRODUCAO = NOME[PRODUCAO]
PIPE_CONTRATACAO = NOME[CONTRATACAO]
PIPE_EMPRESAS = 'Empresas (legado)'
PIPE_PALESTRA = 'Palestra'

# área previdenciária (whatsapp/areas.py) -> quadro. Todas caem no funil comercial único.
QUADRO_DA_AREA = {'incapacidade': TRIAGEM, 'aposentadoria': TRIAGEM, 'planejamento': TRIAGEM, 'bpc': TRIAGEM,
                  'pensao': TRIAGEM, 'revisao': TRIAGEM, 'descontos': TRIAGEM, 'outro': TRIAGEM}
AREA_DO_QUADRO = {}     # o funil comercial é um só: a área do card vem da etiqueta/conversa, nunca do quadro
QUADROS_AREA = ()       # nenhum quadro de área separado: um funil só

# ---------------- Colunas do funil comercial (previdenciário) ----------------
# Funil definido pela Dra. Faya (previdenciário):
#   Caixa de Entrada (lead) > Em qualificação > Análise / planejamento vendido > Documentos > Proposta
#   > Fechou! Contrato enviado > Protocolo administrativo (INSS) > Judicial > Perícia > Implantado
#   > Perdidos > Desqualificado
# Os nomes "Caixa de Entrada", "Em qualificação" e "Fechou! Contrato enviado" são genéricos de venda
# e são lidos pelos robôs (SYNC/*) e por outras telas: não renomear sem grep antes.
# Símbolos antigos (R1, parecer, consulta, follow-up) continuam definidos, apontando para a coluna
# equivalente do novo funil: quem importa o nome antigo não quebra.
# Conversa.etapa é String(60): nome curto, sem valor em reais (mudar o preço não renomeia coluna).
CAIXA = 'Caixa de Entrada'                              # lead novo (WhatsApp, telefone, presencial, formulário)
EM_TRIAGEM = 'Em qualificação'                          # qualificação: idade, tempo de contribuição, benefício, CNIS
AGUARDANDO_DRA = EM_TRIAGEM                             # símbolo legado (era "Qualificado")
QUALIFICADO = EM_TRIAGEM
AGUARDANDO_PAGAMENTO = 'Análise / planejamento vendido'  # análise previdenciária ou planejamento, vendido (pago)
PARECER_EM_ELABORACAO = AGUARDANDO_PAGAMENTO            # símbolo legado: análise em elaboração
REUNIAO_ESPECIALISTA = AGUARDANDO_PAGAMENTO             # símbolo legado
AGENDAR_R1 = AGUARDANDO_PAGAMENTO                       # símbolo legado (era "Falta agendar R1")
CONSULTA = AGUARDANDO_PAGAMENTO                         # símbolo legado (era "R1 agendada")
R1_FEITA = AGUARDANDO_PAGAMENTO                         # símbolo legado (era "R1 feita")
DOCUMENTOS = 'Documentos'                               # CNIS, carta do INSS, laudos, CTPS, PPP
PROPOSTA = 'Proposta'                                   # honorários apresentados, combinados por escrito
R2_AGENDADA = PROPOSTA                                  # símbolo legado
CONTRATO = 'Fechou! Contrato enviado'                   # contrato e procuração enviados para assinatura
CONTRATO_ASSINADO = CONTRATO                            # símbolo legado
PROTOCOLO_INSS = 'Protocolo administrativo (INSS)'      # requerimento ou recurso (CRPS) protocolado
JUDICIAL = 'Judicial'                                   # ação previdenciária ou cumprimento de sentença
EM_EXECUCAO = JUDICIAL                                  # símbolo legado
PERICIA = 'Perícia'                                     # perícia médica ou avaliação social marcada/feita
IMPLANTADO = 'Implantado'                               # benefício concedido e implantado (ganho final)
GANHO = IMPLANTADO                                      # símbolo legado (era "Contrato assinado")
FOLLOW_UP = CAIXA                                       # símbolo legado: follow-up de lead sem resposta
DESQUALIFICADO = 'Desqualificado'
PERDIDO = 'Perdidos'
# Motivos de perda: a coluna é uma só ("Perdidos"); o motivo fica na nota do card.
PERDIDO_SEM_RESPOSTA = PERDIDO
PERDIDO_NAO_AGENDOU = PERDIDO
PERDIDO_NAO_PAGOU = PERDIDO
PERDIDO_SEM_INTERESSE = PERDIDO
QUENTE = AGUARDANDO_DRA

# Origem do lead (campo Conversa.origem).
ORIGEM_WHATSAPP = 'WhatsApp'
ORIGEM_TELEFONE = 'Telefone'
ORIGEM_PRESENCIAL = 'Presencial'
ORIGENS = (ORIGEM_WHATSAPP, ORIGEM_TELEFONE, ORIGEM_PRESENCIAL)

# Valor da análise/planejamento NÃO é fixado aqui: o escritório define (variável de ambiente, opcional).
# Sem valor configurado, o robô nunca cita preço. Só referência: a cobrança é feita pela equipe.
try:
    _v = (_os.getenv('CONSULTA_ESPECIALISTA_VALOR') or '').strip()
    CONSULTA_ESPECIALISTA_VALOR = float(_v.replace(',', '.')) if _v else None
except ValueError:
    CONSULTA_ESPECIALISTA_VALOR = None

# Campanhas (anúncio de clique para o WhatsApp): origem -> área previdenciária
CAMPANHA_APOSENTADORIA = 'Campanha Aposentadoria'
CAMPANHA_INCAPACIDADE = 'Campanha Auxílio por Incapacidade'
CAMPANHA_BPC = 'Campanha BPC/LOAS'
CAMPANHA_REVISAO = 'Campanha Revisão de Benefício'
CAMPANHA_PENSAO = 'Campanha Pensão por Morte'
CAMPANHA_DESCONTOS = 'Campanha Descontos no Benefício'
CAMPANHA_GERAL = 'Campanha Geral'

# Frase exclusiva de cada anúncio (mensagem pré-preenchida). Comparação sem acento e minúscula.
FRASES_CAMPANHA = {
    CAMPANHA_APOSENTADORIA: ('quero me aposentar', 'quero saber quando me aposento'),
    CAMPANHA_INCAPACIDADE: ('estou afastado do trabalho', 'quero o auxilio doenca'),
    CAMPANHA_BPC: ('quero o bpc', 'quero o loas'),
    CAMPANHA_REVISAO: ('quero revisar meu beneficio', 'meu beneficio saiu errado'),
    CAMPANHA_PENSAO: ('faleceu e quero a pensao', 'quero a pensao por morte'),
    CAMPANHA_DESCONTOS: ('descontos no meu beneficio', 'emprestimo no meu beneficio'),
    CAMPANHA_GERAL: ('vim pelo instagram', 'quero falar com o escritorio'),
}
AREA_DA_CAMPANHA = {
    CAMPANHA_APOSENTADORIA: 'aposentadoria', CAMPANHA_INCAPACIDADE: 'incapacidade',
    CAMPANHA_BPC: 'bpc', CAMPANHA_REVISAO: 'revisao',
    CAMPANHA_PENSAO: 'pensao', CAMPANHA_DESCONTOS: 'descontos',
}

# Ordem das colunas de cada quadro (a automação só avança; nunca volta sozinha).
COLUNAS = {
    TRIAGEM: [CAIXA, EM_TRIAGEM, AGUARDANDO_PAGAMENTO, DOCUMENTOS, PROPOSTA, CONTRATO, PROTOCOLO_INSS,
              JUDICIAL, PERICIA, IMPLANTADO, PERDIDO, DESQUALIFICADO],
    # Nomes lidos pelos robôs da contratação (SYNC/contratacao_watcher.py, kit_boasvindas_config.json >
    # etapa_gatilho, vigia_assinatura.py): mudar aqui = mudar lá.
    CONTRATACAO: ['Fechou! Boas-vindas e Documentos', 'Fase de Contratação', 'Contrato para Assinatura',
                  'Assinado', 'Ligação: lembrete de documentos', PERDIDO],
    PRODUCAO: ['Aguardando Documentos', 'Produção do Requerimento', 'Revisão', 'Protocolo', 'Protocolado'],
    CLIENTES: ['Novo Cliente', 'Em Atendimento', 'Em execução', 'Aguardando INSS ou Judiciário', 'Resolvido'],
}

# Colunas em que o card ainda é lead comercial (métricas e travas de "só avança").
COLUNAS_COMERCIAIS = (CAIXA, EM_TRIAGEM, AGUARDANDO_PAGAMENTO, DOCUMENTOS, PROPOSTA)
# Coluna de perda -> motivo legível (painel comercial e relatório mensal).
MOTIVO_PERDA = {
    DESQUALIFICADO: 'Desqualificado (fora do perfil, sem tempo de contribuição, sem CNIS ou já tem advogado)',
    PERDIDO: 'Perdido (motivo na nota do card)',
}

# Coluna de entrada: todo lead nasce na Caixa de Entrada do funil comercial.
ETAPAS_ENTRADA = (CAIXA,)

# Ordem em que aparecem no CRM.
ORDEM = [TRIAGEM, CONTRATACAO, PRODUCAO, CLIENTES]

# Esteira que a automação pode AVANÇAR mesmo com o quadro fixado por gente.
ESTEIRA = [PIPE_LEADS, PIPE_CONTRATACAO, PIPE_PRODUCAO]

# Quadro padrão de cada agente (linha). Conversa nova nasce aqui.
QUADRO_DO_AGENTE = {'atendimento': TRIAGEM, 'reclamante': TRIAGEM, 'empresas': TRIAGEM}


def coluna_da_origem(origem: str):
    """Compatibilidade: campanha leva o card para o funil comercial (ver quadro_da_origem)."""
    return None


def quadro_da_origem(origem: str):
    """(quadro, coluna) de entrada para a campanha, ou None."""
    area = AREA_DA_CAMPANHA.get((origem or '').strip())
    if not area:
        return None
    return TRIAGEM, CAIXA


def origem_pela_frase(texto: str):
    """Descobre a campanha pela frase do anúncio. None se nenhuma bater."""
    t = _ud.normalize('NFKD', (texto or '').lower()).encode('ascii', 'ignore').decode()
    for origem, frases in FRASES_CAMPANHA.items():
        for f in frases:
            f2 = _ud.normalize('NFKD', f.lower()).encode('ascii', 'ignore').decode()
            if f2 in t:
                return origem
    return None
