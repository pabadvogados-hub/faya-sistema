# -*- coding: utf-8 -*-
"""Áreas previdenciárias da Faya Barreiros: fonte única para o robô de atendimento, o CRM e os fluxos.

Atuação SÓ previdenciária (segurado e dependente), em todo o Brasil, com atendimento presencial em Salvador
e online. Cada área tem:
  - rotulo / tag (texto que aparece no CRM e na ficha);
  - palavras que denunciam a área na fala da pessoa (sem acento, minúsculas);
  - perguntas de qualificação (o robô faz UMA por vez, no fio da conversa);
  - checklist ENXUTO de documentos para pedir pelo WhatsApp. O checklist completo sai na análise
    (checklists/diagnostico do pacote previdenciário, CK-DIAG-PREV-01 a 06).

Para ajustar perguntas ou documentos, edite AREAS abaixo: nada mais precisa mudar.
"""
import re
import unicodedata

# ---------------- chaves das áreas ----------------
INCAPACIDADE = 'incapacidade'          # auxílio por incapacidade, aposentadoria por incapacidade, auxílio-acidente
APOSENTADORIA = 'aposentadoria'        # aposentadorias programadas: tempo, idade, pontos, especial, PcD, professor
PLANEJAMENTO = 'planejamento'          # análise/planejamento previdenciário (quando e como se aposentar)
BPC = 'bpc'                            # BPC/LOAS (idoso e pessoa com deficiência de baixa renda)
PENSAO = 'pensao'                      # pensão por morte
REVISAO = 'revisao'                    # revisão de benefício já concedido
DESCONTOS = 'descontos'                # descontos indevidos, RMC, restituição de IR e de contribuição acima do teto
OUTRO = 'outro'                        # tema previdenciário ainda não identificado (a triagem pergunta)

# símbolo legado: o router de atendimento (atendimento.py) ainda importa EMPRESA para o "tema a identificar"
EMPRESA = OUTRO

AREAS = {
    INCAPACIDADE: {
        'rotulo': 'Incapacidade (auxílio ou aposentadoria por incapacidade)',
        'tag': 'INCAPACIDADE',
        'palavras': (
            'auxilio doenca', 'auxilio por incapacidade', 'incapacidade', 'incapacitado', 'incapacitada',
            'aposentadoria por invalidez', 'aposentadoria por incapacidade', 'alta programada', 'cessou o beneficio',
            'cessaram o beneficio', 'cessado', 'laudo', 'pericia medica', 'afastado', 'afastada', 'nao consigo trabalhar',
            'auxilio acidente', 'acidente de trabalho', 'cirurgia', 'fibromialgia', 'cancer', 'doenca',
        ),
        'assuntos': {
            'auxilio': 'Auxílio por incapacidade temporária (auxílio-doença)',
            'aposentadoria': 'Aposentadoria por incapacidade permanente',
            'acidente': 'Auxílio-acidente',
            'outro': 'Outro tema de incapacidade',
        },
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Você já pediu o benefício no INSS? Se sim, qual a data e o número, se tiver?',
                'O pedido foi negado, o benefício foi cessado ou ainda está em análise?',
                'Você tem o CNIS ou acesso ao Meu INSS?',
            ],
            'auxilio': [
                'Qual é a doença e desde quando a pessoa não consegue trabalhar?',
                'Você tem laudo ou relatório do médico com data e CID?',
                'Qual é a sua profissão ou atividade habitual?',
            ],
        },
        'documentos': [
            'RG, CPF e comprovante de residência',
            'CNIS e CTPS (todas as páginas com registro)',
            'Laudos, exames e receitas, com data',
            'Carta do INSS ou comunicado de cessação, se tiver',
        ],
    },
    APOSENTADORIA: {
        'rotulo': 'Aposentadoria (tempo, idade, pontos, especial, PcD ou professor)',
        'tag': 'APOSENTADORIA',
        'palavras': (
            'aposentadoria', 'aposentar', 'aposentado', 'aposentada', 'tempo de contribuicao', 'aposentadoria especial',
            'tempo especial', 'insalubre', 'periculosidade', 'pontos', 'pessoa com deficiencia', 'professor',
            'magisterio', 'conversao de tempo', 'indeferiu a aposentadoria', 'negaram a aposentadoria',
        ),
        'assuntos': {
            'tempo': 'Aposentadoria por tempo de contribuição',
            'especial': 'Aposentadoria especial (agente nocivo)',
            'idade': 'Aposentadoria por idade',
            'outro': 'Outro tema de aposentadoria',
        },
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Você já pediu a aposentadoria no INSS? Se sim, qual a data e o número, se tiver?',
                'O pedido foi negado ou ainda está em análise? Qual o motivo na carta, se houver?',
                'Você tem o CNIS ou acesso ao Meu INSS?',
            ],
            'especial': [
                'Você trabalhou exposto a barulho, produtos químicos, eletricidade ou outro agente perigoso? Em que empresa e por quanto tempo?',
                'A empresa deu um documento chamado PPP (ou LTCAT)?',
            ],
        },
        'documentos': [
            'RG, CPF e comprovante de residência',
            'CNIS completo (com remunerações) e todas as CTPS',
            'PPP de cada empresa com atividade especial, se houver',
            'Carta de indeferimento do INSS, se já pediu',
        ],
    },
    PLANEJAMENTO: {
        'rotulo': 'Análise e planejamento previdenciário',
        'tag': 'PLANEJAMENTO',
        'palavras': (
            'planejamento previdenciario', 'planejar a aposentadoria', 'quando posso me aposentar', 'quando me aposento',
            'quanto falta para aposentar', 'simulacao', 'simular aposentadoria', 'regra de transicao', 'reforma da previdencia',
            'ec 103', 'pontos da reforma', 'direito adquirido',
        ),
        'assuntos': {
            'quando': 'Quando e de que forma a pessoa pode se aposentar',
            'regra': 'Regra de transição ou direito adquirido',
            'outro': 'Outro planejamento previdenciário',
        },
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Você tem o CNIS ou acesso ao Meu INSS?',
                'Mais ou menos, quanto tempo de contribuição você tem e desde qual ano começou a trabalhar?',
                'Você já pediu a aposentadoria no INSS ou ainda não pediu?',
            ],
        },
        'documentos': [
            'CNIS completo (com remunerações)',
            'Todas as CTPS',
            'Carnês ou guias de contribuinte individual, se houver',
        ],
    },
    BPC: {
        'rotulo': 'BPC/LOAS (idoso ou pessoa com deficiência)',
        'tag': 'BPC',
        'palavras': (
            'bpc', 'loas', 'beneficio assistencial', 'beneficio de prestacao continuada', 'cadunico', 'baixa renda',
            'idoso', 'deficiencia', 'deficiente',
        ),
        'assuntos': {
            'idoso': 'BPC ao idoso',
            'deficiencia': 'BPC à pessoa com deficiência',
            'outro': 'Outro tema de assistência social',
        },
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Quem mora com você e, mais ou menos, qual a renda da casa?',
                'Já pediu o BPC no INSS? Se foi negado, qual o motivo na carta?',
                'Você tem o número do CadÚnico?',
            ],
        },
        'documentos': [
            'RG, CPF e comprovante de residência',
            'Comprovantes de renda de quem mora na casa (ou declaração de que não tem)',
            'Laudos médicos, se for pedido por deficiência, e a carta do INSS, se houver',
        ],
    },
    PENSAO: {
        'rotulo': 'Pensão por morte',
        'tag': 'PENSAO',
        'palavras': (
            'pensao por morte', 'pensao', 'faleceu', 'falecimento', 'obito', 'morreu', 'viuva', 'viuvo',
            'companheiro falecido', 'marido faleceu', 'esposa faleceu',
        ),
        'assuntos': {
            'pensao': 'Pensão por morte',
            'outro': 'Outro tema de pensão',
        },
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Quem faleceu e em que data?',
                'A pessoa que faleceu era aposentada ou estava contribuindo para o INSS?',
                'Você era casada(o) ou vivia em união estável com ela(e)? Tinham filhos em comum?',
                'Você já pediu a pensão no INSS? Se foi negada, qual o motivo na carta?',
            ],
        },
        'documentos': [
            'Certidão de óbito',
            'RG e CPF de quem pede e do falecido',
            'Provas de união ou dependência (certidão de casamento, comprovante de residência conjunta)',
            'Carta do INSS de negativa, se houver',
        ],
    },
    REVISAO: {
        'rotulo': 'Revisão de benefício',
        'tag': 'REVISAO',
        'palavras': (
            'revisao', 'revisar', 'revisão', 'renda mensal inicial', 'rmi', 'atrasados', 'valor errado', 'valor menor',
            'pagaram errado', 'ajuste do beneficio', 'teto', 'reajuste',
        ),
        'assuntos': {
            'rmi': 'Revisão da renda mensal inicial',
            'teto': 'Revisão do teto ou do fator previdenciário',
            'outro': 'Outro tema de revisão',
        },
        'perguntas': {
            '_todas': [
                'Qual é o benefício que você recebe e desde quando?',
                'Você tem a carta de concessão ou o extrato de pagamento?',
                'Já houve alguma revisão antes ou um pedido de revisão negado?',
                'Você sabe a data do primeiro pagamento do benefício?',
            ],
        },
        'documentos': [
            'Carta de concessão e extrato de pagamento do benefício',
            'CNIS completo (com remunerações)',
            'Carta do INSS de revisão negada, se houver',
        ],
    },
    DESCONTOS: {
        'rotulo': 'Descontos indevidos no benefício (empréstimo, RMC, IR ou teto)',
        'tag': 'DESCONTOS',
        'palavras': (
            'desconto', 'descontos', 'consignado', 'emprestimo', 'rmc', 'cartao consignado', 'reserva de margem',
            'imposto de renda sobre o beneficio', 'isencao', 'isenção', 'contribuicao acima do teto', 'descontado',
        ),
        'assuntos': {
            'emprestimo': 'Empréstimo consignado ou RMC que a pessoa não reconhece',
            'ir': 'Isenção ou restituição de imposto de renda sobre o benefício',
            'teto': 'Contribuição acima do teto',
            'outro': 'Outro desconto no benefício',
        },
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Qual o benefício que você recebe e de que banco ou empresa vêm os descontos?',
                'Você reconhece esses contratos? Quanto está sendo descontado por mês?',
                'Você já reclamou no INSS ou no banco?',
            ],
        },
        'documentos': [
            'RG, CPF e comprovante de residência',
            'Extrato de empréstimos e descontos (Meu INSS)',
            'Contratos de empréstimo ou cartão, se tiver',
            'Carta de concessão ou extrato do benefício',
        ],
    },
    OUTRO: {
        'rotulo': 'Tema previdenciário a identificar',
        'tag': 'OUTRO',
        'palavras': (),
        'assuntos': {'outro': 'Tema previdenciário ainda não identificado'},
        'perguntas': {
            '_todas': [
                'Qual a sua idade e em que cidade você mora?',
                'Qual é a situação com o INSS, em poucas palavras?',
                'Você já pediu algum benefício no INSS? Se foi negado ou cessado, qual o motivo na carta?',
            ],
        },
        'documentos': [
            'RG, CPF e comprovante de residência',
            'CNIS, se tiver',
            'Carta ou notificação do INSS, se houver',
        ],
    },
}

ORDEM = (INCAPACIDADE, APOSENTADORIA, PLANEJAMENTO, BPC, PENSAO, REVISAO, DESCONTOS)


def sa(s) -> str:
    """minúscula e sem acento."""
    return ''.join(c for c in unicodedata.normalize('NFD', str(s or '').lower())
                   if unicodedata.category(c) != 'Mn')


def pontuar(texto) -> dict:
    """Quantas palavras de cada área aparecem no texto (palavra inteira, sem acento)."""
    t = ' '.join(sa(texto).split())
    return {a: sum(1 for p in AREAS[a]['palavras'] if re.search(r'(?<![a-z0-9])%s(?![a-z0-9])' % re.escape(sa(p)), t))
            for a in ORDEM}


def detectar_area(texto):
    """Área previdenciária mais provável pelo texto, ou None quando nada bate.

    Palavra solta ('cirurgia', 'desconto') não basta para decidir: empate sem sinal forte fica None
    e a triagem pergunta."""
    pts = pontuar(texto)
    melhor = max(ORDEM, key=lambda a: pts[a])
    return melhor if pts[melhor] > 0 else None


def detectar_area_historico(historico):
    """Área pelo que a PESSOA falou na conversa inteira."""
    txt = ' '.join(h.get('content', '') for h in (historico or []) if h.get('role') == 'user')
    return detectar_area(txt)


def rotulo(area) -> str:
    return (AREAS.get(area) or {}).get('rotulo', 'Área a definir')


def tag(area) -> str:
    return (AREAS.get(area) or {}).get('tag', '')


def area_da_tag(t):
    t = (t or '').strip().upper()
    for a, cfg in AREAS.items():
        if cfg['tag'] == t:
            return a
    return None


def documentos_enxutos(area) -> list:
    """Checklist curto para a pessoa (WhatsApp). Sem área: o básico de qualquer caso previdenciário."""
    cfg = AREAS.get(area)
    if not cfg:
        return ['RG, CPF e comprovante de residência', 'CNIS, se tiver', 'Carta ou notificação do INSS, se houver']
    return list(cfg['documentos'])


def texto_documentos(area) -> str:
    return '\n'.join('%d) %s' % (i, d) for i, d in enumerate(documentos_enxutos(area), 1))


# assunto da triagem -> tipo do checklist (o checklist de peças da base não se aplica a este escritório)
TIPO_CHECKLIST = {}


def checklist_completo(area, assunto=None) -> list:
    """Checklist para a equipe. Hoje: o enxuto daqui (o completo do pacote previdenciário sai na análise)."""
    return documentos_enxutos(area)


def roteiro_qualificacao() -> str:
    """As perguntas de todas as áreas, no formato que entra no prompt do robô."""
    blocos = []
    for a in ORDEM:
        cfg = AREAS[a]
        linhas = ['%s:' % cfg['rotulo'].upper()]
        for chave, perguntas in cfg['perguntas'].items():
            nome = 'em todos os casos' if chave == '_todas' else cfg['assuntos'].get(chave, chave)
            linhas.append('  %s:' % nome)
            linhas += ['    - %s' % p for p in perguntas]
        linhas.append('  Documentos para pedir (só depois da triagem, lista curta): ' + '; '.join(cfg['documentos']))
        blocos.append('\n'.join(linhas))
    return '\n\n'.join(blocos)
