"""Conteúdo previdenciário do Portal do Segurado (Faya Barreiros Advocacia).

Textos fixos, sem dado de cliente. O que muda por pessoa (processos, datas,
documentos recebidos) vem do banco do portal e é montado pela rota.
Regra: nunca prometer resultado nem valor de benefício.
"""
import re

LINK_MATERIAL_PERICIA = 'https://claude.ai/artifact/579apspKJG7qQAXwHWV8Ef'

# Número CNJ (processo judicial): NNNNNNN-DD.AAAA.J.TR.OOOO
_CNJ = re.compile(r'\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}')

FASES_ADMINISTRATIVO = [
    ('Pedido feito', 'Seu pedido foi protocolado no INSS e recebeu um número de protocolo.'),
    ('Em análise', 'O INSS está analisando os documentos e as informações do pedido.'),
    ('Exigência', 'O INSS pediu documento ou informação a mais. O prazo costuma ser curto: '
                  'avise o escritório assim que aparecer.'),
    ('Perícia ou avaliação', 'O INSS marca a perícia com médico ou a avaliação com assistente social.'),
    ('Decisão do INSS', 'O INSS decidiu. A decisão pode ser favorável ou não, e o escritório explica o que significa.'),
    ('Recurso', 'Se o pedido foi negado, cabe recurso ao Conselho de Recursos da Previdência Social (CRPS).'),
]

FASES_JUDICIAL = [
    ('Ação na Justiça', 'A ação foi entregue na Justiça Federal e sorteada para uma vara.'),
    ('INSS citado', 'O INSS foi chamado para responder à ação.'),
    ('Defesa do INSS', 'O INSS apresentou a defesa dele. Respondemos ponto a ponto.'),
    ('Perícia judicial', 'O juiz nomeia um perito para examinar você. Quando houver, a data aparece aqui.'),
    ('Sentença', 'O juiz decide o seu caso. Ainda cabe recurso, por isso a decisão pode mudar.'),
    ('Recurso no tribunal', 'Um dos lados pode recorrer ao tribunal. Esta fase demora mais.'),
    ('Cumprimento da decisão', 'Se a decisão for favorável, o INSS é chamado a cumpri-la. Esta fase pode demorar.'),
]

DOCUMENTOS = [
    {'chave': 'cnis', 'nome': 'CNIS atualizado',
     'para': 'Mostra as contribuições que o INSS tem registradas em seu nome. Se algum vínculo ou salário estiver faltando, precisamos saber.',
     'onde': 'Meu INSS (aplicativo ou site), em Extratos ou CNIS. Salve o PDF.'},
    {'chave': 'ctps', 'nome': 'Carteira de trabalho (CTPS)',
     'para': 'Comprova os vínculos de emprego. Envie as páginas com foto, qualificação e todos os contratos anotados.',
     'onde': 'Fotos ou digitalização de todas as páginas preenchidas.'},
    {'chave': 'ppp', 'nome': 'PPP e LTCAT',
     'para': 'Quando o trabalho tinha risco à saúde (barulho, calor, produtos químicos, eletricidade e outros), o PPP registra isso.',
     'onde': 'Pedido ao antigo empregador ou ao RH. Se não existir, avisamos e buscamos outra prova.'},
    {'chave': 'laudos', 'nome': 'Laudos, exames e relatórios médicos',
     'para': 'Mostram a doença, o tratamento e as limitações. Quanto mais recentes e completos, melhor.',
     'onde': 'Hospital, posto, clínica ou médico que acompanha você.'},
    {'chave': 'indeferimento', 'nome': 'Carta de indeferimento ou comunicado do INSS',
     'para': 'Mostra o motivo da negativa. Sem ele, não sabemos exatamente o que corrigir.',
     'onde': 'Meu INSS (pedidos e recursos) ou a carta que chegou pelo correio.'},
    {'chave': 'pessoais', 'nome': 'RG, CPF e comprovante de residência',
     'para': 'Identificação e endereço para o processo.',
     'onde': 'Cópia legível, frente e verso.'},
    {'chave': 'familia', 'nome': 'Certidões de nascimento, casamento ou óbito (se houver)',
     'para': 'Necessárias para dependentes e pensão por morte.',
     'onde': 'Cartório.'},
    {'chave': 'contribuicoes', 'nome': 'Carnês, guias (GPS) ou comprovantes de pagamento ao INSS',
     'para': 'Ajudam a provar contribuições que não aparecem no CNIS.',
     'onde': 'Arquivo pessoal, aplicativo do banco ou o site da Previdência.'},
    {'chave': 'renda', 'nome': 'Comprovantes de renda da família (para o BPC/LOAS)',
     'para': 'Usados na avaliação social, quando o pedido é assistencial.',
     'onde': 'Holerite, declaração, extrato de programas sociais ou declaração escrita.'},
]

ORIENTACOES_PERICIA = [
    'Leve documento com foto, laudos, exames, receitas e relatórios, em ordem de data.',
    'Chegue com antecedência e leve uma lista escrita: o que você sente, o que deixou de fazer e o que ainda consegue fazer no dia a dia.',
    'Fale a verdade sobre os sintomas. Não exagere e não esconda nada.',
    'Se a perícia for judicial, o perito foi nomeado pelo juiz. O escritório pode acompanhar, e isso será avisado a você.',
    'Se não puder comparecer, avise o escritório antes da data. Faltar sem aviso pode prejudicar o caso.',
    'Ninguém pode garantir o resultado. A decisão final cabe ao perito, ao INSS ou ao juiz.',
]


def tipo_do_processo(numero: str) -> str:
    """'judicial' para número CNJ; qualquer outra coisa é tratada como administrativo (INSS)."""
    return 'judicial' if _CNJ.search(str(numero or '')) else 'administrativo'


def fases_do(tipo: str) -> list:
    base = FASES_JUDICIAL if tipo == 'judicial' else FASES_ADMINISTRATIVO
    return [{'nome': n, 'explicacao': e} for n, e in base]


def resumo_processos(processos: list) -> list:
    """Recebe os processos do cliente (dados.processos_do_cliente) e devolve só o que a tela mostra.
    Não inclui valor, nome de parte contrária nem dado interno do escritório."""
    saida = []
    for p in processos or []:
        tipo = tipo_do_processo(p.get('numero'))
        saida.append({
            'numero': p.get('numero'),
            'tipo': tipo,
            'rotulo': 'Ação na Justiça' if tipo == 'judicial' else 'Pedido no INSS',
            'andamento': not bool(p.get('baixado')),
            'ultimo_andamento': str(p.get('ultimo_andamento') or '')[:10] or None,
            'fases': fases_do(tipo),
        })
    return saida


def pacote(processos: list, whatsapp: str = '') -> dict:
    """Tudo que a tela de previdenciário precisa, sem dado sensível além do próprio caso."""
    return {
        'processos': resumo_processos(processos),
        'documentos': [{k: d[k] for k in ('chave', 'nome', 'para', 'onde')} for d in DOCUMENTOS],
        'pericia': {'orientacoes': ORIENTACOES_PERICIA, 'material': LINK_MATERIAL_PERICIA},
        'whatsapp': whatsapp or '',
        'aviso': ('O escritório acompanha o seu caso. Nenhum prazo ou resultado é garantido: '
                  'as datas e as decisões dependem da Justiça e do INSS.'),
    }
