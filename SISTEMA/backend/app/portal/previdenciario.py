"""Conteudo previdenciario do Portal do Segurado (Faya Barreiros Advocacia).

Textos fixos, sem dado de cliente. O que muda por pessoa (processos, datas,
documentos recebidos) vem do banco do portal e e montado pela rota.
Regra: nunca prometer resultado nem valor de beneficio.
"""
import re

LINK_MATERIAL_PERICIA = 'https://claude.ai/artifact/579apspKJG7qQAXwHWV8Ef'

# Numero CNJ (processo judicial): NNNNNNN-DD.AAAA.J.TR.OOOO
_CNJ = re.compile(r'\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}')

FASES_ADMINISTRATIVO = [
    ('Pedido feito', 'Seu pedido foi protocolado no INSS e recebeu um numero de protocolo.'),
    ('Em analise', 'O INSS esta analisando os documentos e as informacoes do pedido.'),
    ('Exigencia', 'O INSS pediu documento ou informacao a mais. O prazo costuma ser curto: '
                  'avise o escritorio assim que aparecer.'),
    ('Pericia ou avaliacao', 'O INSS marca a pericia com medico ou a avaliacao com assistente social.'),
    ('Decisao do INSS', 'O INSS decidiu. A decisao pode ser favoravel ou nao, e o escritorio explica o que significa.'),
    ('Recurso', 'Se o pedido foi negado, cabe recurso ao Conselho de Recursos da Previdencia Social (CRPS).'),
]

FASES_JUDICIAL = [
    ('Acao na Justica', 'A acao foi entregue na Justica Federal e sorteada para uma vara.'),
    ('INSS citado', 'O INSS foi chamado para responder a acao.'),
    ('Defesa do INSS', 'O INSS apresentou a defesa dele. Respondemos ponto a ponto.'),
    ('Pericia judicial', 'O juiz nomeia um perito para examinar voce. Quando houver, a data aparece aqui.'),
    ('Sentenca', 'O juiz decide o seu caso. Ainda cabe recurso, por isso a decisao pode mudar.'),
    ('Recurso no tribunal', 'Um dos lados pode recorrer ao tribunal. Esta fase demora mais.'),
    ('Cumprimento da decisao', 'Se a decisao for favoravel, o INSS e chamado a cumpri-la. Esta fase pode demorar.'),
]

DOCUMENTOS = [
    {'chave': 'cnis', 'nome': 'CNIS atualizado',
     'para': 'Mostra as contribuicoes que o INSS tem registradas em seu nome. Se algum vinculo ou salario estiver faltando, precisamos saber.',
     'onde': 'Meu INSS (aplicativo ou site), em Extratos ou CNIS. Salve o PDF.'},
    {'chave': 'ctps', 'nome': 'Carteira de trabalho (CTPS)',
     'para': 'Comprova os vinculos de emprego. Envie as paginas com foto, qualificacao e todos os contratos anotados.',
     'onde': 'Fotos ou digitalizacao de todas as paginas preenchidas.'},
    {'chave': 'ppp', 'nome': 'PPP e LTCAT',
     'para': 'Quando o trabalho tinha risco a saude (barulho, calor, produtos quimicos, eletricidade e outros), o PPP registra isso.',
     'onde': 'Pedido ao antigo empregador ou ao RH. Se nao existir, avisamos e buscamos outra prova.'},
    {'chave': 'laudos', 'nome': 'Laudos, exames e relatorios medicos',
     'para': 'Mostram a doenca, o tratamento e as limitacoes. Quanto mais recentes e completos, melhor.',
     'onde': 'Hospital, posto, clinica ou medico que acompanha voce.'},
    {'chave': 'indeferimento', 'nome': 'Carta de indeferimento ou comunicado do INSS',
     'para': 'Mostra o motivo da negativa. Sem ele, nao sabemos exatamente o que corrigir.',
     'onde': 'Meu INSS (pedidos e recursos) ou a carta que chegou pelo correio.'},
    {'chave': 'pessoais', 'nome': 'RG, CPF e comprovante de residencia',
     'para': 'Identificacao e endereco para o processo.',
     'onde': 'Copia legivel, frente e verso.'},
    {'chave': 'familia', 'nome': 'Certidoes de nascimento, casamento ou obito (se houver)',
     'para': 'Necessarias para dependentes e pensao por morte.',
     'onde': 'Cartorio.'},
    {'chave': 'contribuicoes', 'nome': 'Carnes, guias (GPS) ou comprovantes de pagamento ao INSS',
     'para': 'Ajudam a provar contribuicoes que nao aparecem no CNIS.',
     'onde': 'Arquivo pessoal, aplicativo do banco ou o site da Previdencia.'},
    {'chave': 'renda', 'nome': 'Comprovantes de renda da familia (para o BPC/LOAS)',
     'para': 'Usados na avaliacao social, quando o pedido e assistencial.',
     'onde': 'Holerite, declaracao, extrato de programas sociais ou declaracao escrita.'},
]

ORIENTACOES_PERICIA = [
    'Leve documento com foto, laudos, exames, receitas e relatorios, em ordem de data.',
    'Chegue com antecedencia e leve uma lista escrita: o que voce sente, o que deixou de fazer e o que ainda consegue fazer no dia a dia.',
    'Fale a verdade sobre os sintomas. Nao exagere e nao esconda nada.',
    'Se a pericia for judicial, o perito foi nomeado pelo juiz. O escritorio pode acompanhar, e isso sera avisado a voce.',
    'Se nao puder comparecer, avise o escritorio antes da data. Faltar sem aviso pode prejudicar o caso.',
    'Ninguem pode garantir o resultado. A decisao final cabe ao perito, ao INSS ou ao juiz.',
]


def tipo_do_processo(numero: str) -> str:
    """'judicial' para numero CNJ; qualquer outra coisa e tratada como administrativo (INSS)."""
    return 'judicial' if _CNJ.search(str(numero or '')) else 'administrativo'


def fases_do(tipo: str) -> list:
    base = FASES_JUDICIAL if tipo == 'judicial' else FASES_ADMINISTRATIVO
    return [{'nome': n, 'explicacao': e} for n, e in base]


def resumo_processos(processos: list) -> list:
    """Recebe os processos do cliente (dados.processos_do_cliente) e devolve so o que a tela mostra.
    Nao inclui valor, nome de parte contraria nem dado interno do escritorio."""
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
    """Tudo que a tela de previdenciario precisa, sem dado sensivel alem do proprio caso."""
    return {
        'processos': resumo_processos(processos),
        'documentos': [{k: d[k] for k in ('chave', 'nome', 'para', 'onde')} for d in DOCUMENTOS],
        'pericia': {'orientacoes': ORIENTACOES_PERICIA, 'material': LINK_MATERIAL_PERICIA},
        'whatsapp': whatsapp or '',
        'aviso': ('O escritorio acompanha o seu caso. Nenhum prazo ou resultado e garantido: '
                  'as datas e as decisoes dependem da Justica e do INSS.'),
    }
