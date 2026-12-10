"""Carregador de DEMONSTRACAO do Sistema Faya Barreiros: dados ficticios, tudo marcado "[DEMO]".

Uso:
  python demo_faya.py --url http://127.0.0.1:8089 --token <TOKEN>     cria a carga
  python demo_faya.py --url http://127.0.0.1:8089 --token <TOKEN> --limpar   apaga o que foi criado

So usa a API HTTP (nenhum SQL direto). Os ids criados ficam em demo_faya_ids.json, ao lado deste arquivo.
Nomes, processos, protocolos, NB e telefones sao fictícios. CPFs sao gerados com digitos verificadores
validos, so para teste. Parceiros e demandas nao tem exclusao na API: o --limpar desativa o parceiro e
cancela a demanda.
"""
import argparse
import json
import os
import random
import sys
import urllib.error
import urllib.request
from datetime import date

ARQ_IDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'demo_faya_ids.json')
MARCA = '[DEMO]'
SEED = 20261210


# ------------------------------------------------------------------ utilitarios
class Api:
    def __init__(self, url: str, token: str):
        self.base = url.rstrip('/')
        self.token = token

    def __call__(self, metodo: str, caminho: str, corpo=None):
        dados = None if corpo is None else json.dumps(corpo, ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(self.base + caminho, data=dados, method=metodo)
        req.add_header('Authorization', f'Bearer {self.token}')
        req.add_header('User-Agent', 'demo-faya/1.0')
        if dados is not None:
            req.add_header('Content-Type', 'application/json')
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode('utf-8', 'replace')[:300]
            raise RuntimeError(f'{metodo} {caminho} -> HTTP {e.code}: {detalhe}') from None


def cpf_valido(rng: random.Random) -> str:
    """CPF de teste: 9 digitos sorteados + 2 verificadores corretos (nao todos iguais)."""
    while True:
        d = [rng.randrange(10) for _ in range(9)]
        if len(set(d)) > 1:
            break
    d1 = (sum(v * (10 - i) for i, v in enumerate(d)) * 10 % 11) % 10
    d.append(d1)
    d2 = (sum(v * (11 - i) for i, v in enumerate(d)) * 10 % 11) % 10
    d.append(d2)
    s = ''.join(map(str, d))
    return f'{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}'


def cnj_valido(seq: int, ano: int, j: str, tr: str, origem: str = '0001') -> str:
    """Numero CNJ com digito verificador (Res. CNJ 65/2008), para o sistema aceitar."""
    s = f'{seq:07d}'
    a = f'{ano:04d}'
    base = f'{s}{a}{j}{tr}{origem}00'
    dv = f'{98 - int(base) % 97:02d}'
    return f'{s}-{dv}.{a}.{j}.{tr}.{origem}'


def meses_rel(base: date, delta: int) -> date:
    m = base.month - 1 + delta
    return date(base.year + m // 12, m % 12 + 1, 1)


def data_no_mes(primeiro: date, dia: int) -> str:
    return date(primeiro.year, primeiro.month, dia).isoformat()


def mes_str(primeiro: date) -> str:
    return f'{primeiro.year:04d}-{primeiro.month:02d}'


# ------------------------------------------------------------------ dados ficticios
SEGURADOS = [
    # nome, sexo, nascimento, beneficio, periodos (inicio, fim, tipo, descricao), pendencias
    ('Ana Exemplo Teste', 'F', '1971-03-14', 'Aposentadoria por idade (EC 103/2019)',
     [('1989-02-01', '1992-06-30', 'comum', 'Confecção Exemplo Ltda (fictícia)'),
      ('1992-08-01', '2001-12-31', 'comum', 'Escola Modelo Teste (fictícia)'),
      ('2002-01-15', '2014-09-30', 'comum', 'Clínica Imaginária (fictícia)'),
      ('2014-10-01', '2026-06-30', 'comum', 'Contribuinte individual (fictícia)')], []),
    ('Bruno Fictício Modelo', 'M', '1968-11-02', 'Aposentadoria por tempo de contribuição (EC 103/2019)',
     [('1986-05-01', '1990-04-30', 'comum', 'Transportes Exemplo S.A. (fictícia)'),
      ('1990-06-01', '2004-07-31', 'especial25', 'Frigorífico Fictício (fictício) - agente físico'),
      ('2004-08-01', '2019-11-13', 'comum', 'Indústria Teste Ltda (fictícia)'),
      ('2019-11-14', '2025-12-31', 'comum', 'Empresa Simulada (fictícia)')], ['Confirmar data de saída do vínculo 1990-2004 no CNIS']),
    ('Carla Exemplo Demo', 'F', '1976-07-22', 'Aposentadoria por idade (EC 103/2019)',
     [('1995-01-10', '1999-12-20', 'comum', 'Loja Exemplo (fictícia)'),
      ('2000-02-01', '2011-05-31', 'comum', 'Hospital Teste (fictício)'),
      ('2011-06-01', '2025-10-31', 'especial25', 'Hospital Teste (fictício) - agentes biológicos')], []),
    ('Diego Teste Fictício', 'M', '1965-04-09', 'Aposentadoria por tempo de contribuição (EC 103/2019)',
     [('1984-03-01', '1988-02-28', 'comum', 'Metalúrgica Exemplo (fictícia)'),
      ('1988-03-01', '1996-08-31', 'especial15', 'Mineração Modelo (fictícia) - ruído'),
      ('1996-09-01', '2011-01-31', 'comum', 'Construtora Teste (fictícia)'),
      ('2011-02-01', '2024-12-31', 'comum', 'Logística Fictícia Ltda')], ['Períodos de 1996 a 2011: confirmar se há recolhimentos em atraso']),
    ('Elisa Modelo Exemplo', 'F', '1980-09-30', 'Aposentadoria por idade (EC 103/2019)',
     [('2001-04-01', '2007-03-31', 'comum', 'Escritório Exemplo (fictício)'),
      ('2007-04-01', '2025-11-30', 'comum', 'Rede Fictícia de Farmácias')], []),
    ('Fábio Fictício Teste', 'M', '1959-12-05', 'Revisão de benefício (RMI)',
     [('1977-01-01', '1981-12-31', 'comum', 'Usina Exemplo (fictícia)'),
      ('1982-01-01', '1994-06-30', 'especial25', 'Usina Exemplo (fictícia) - ruído e calor'),
      ('1994-07-01', '2003-04-30', 'comum', 'Comércio Teste (fictício)')], []),
    ('Gabriela Demo Exemplo', 'F', '1973-05-18', 'Aposentadoria por tempo de contribuição (EC 103/2019)',
     [('1992-02-01', '1996-01-31', 'professor', 'Colégio Modelo (fictício) - magistério'),
      ('1996-02-01', '2008-12-31', 'professor', 'Colégio Modelo (fictício) - magistério'),
      ('2009-01-01', '2024-08-31', 'comum', 'Rede de Ensino Teste (fictícia)')], ['Atestado de tempo de magistério: solicitar à escola']),
    ('Hugo Exemplo Fictício', 'M', '1962-08-27', 'Aposentadoria por idade (EC 103/2019)',
     [('1980-06-01', '1985-05-31', 'comum', 'Padaria Exemplo (fictícia)'),
      ('1985-06-01', '1999-12-31', 'rural', 'Fazenda Modelo (fictícia) - trabalho rural'),
      ('2000-01-01', '2016-03-31', 'comum', 'Cooperativa Teste (fictícia)')], ['Declaração do sindicato rural (período 1985-1999)']),
    ('Isabela Teste Modelo', 'F', '1983-02-11', 'Aposentadoria por tempo de contribuição (EC 103/2019)',
     [('2003-01-01', '2009-12-31', 'comum', 'Agência Exemplo (fictícia)'),
      ('2010-01-01', '2026-03-31', 'comum', 'Serviço Fictício S.A.')], []),
    ('João Exemplo Demo', 'M', '1970-06-30', 'Aposentadoria por tempo de contribuição (EC 103/2019)',
     [('1990-01-01', '1994-12-31', 'comum', 'Oficina Teste (fictícia)'),
      ('1995-01-01', '2012-06-30', 'especial25', 'Posto Modelo (fictício) - inflamáveis'),
      ('2012-07-01', '2025-09-30', 'comum', 'Transportadora Exemplo (fictícia)')], []),
    ('Karina Fictícia Exemplo', 'F', '1977-10-08', 'Aposentadoria por idade (EC 103/2019)',
     [('1996-03-01', '2000-02-29', 'comum', 'Lanchonete Teste (fictícia)'),
      ('2000-03-01', '2019-12-31', 'comum', 'Supermercado Modelo (fictício)')], ['Contribuições como MEI entre 2020 e 2021: juntar carnês']),
    ('Luiz Teste Exemplo', 'M', '1966-01-19', 'Aposentadoria por tempo de contribuição (EC 103/2019)',
     [('1985-09-01', '1989-08-31', 'comum', 'Ferrovia Exemplo (fictícia)'),
      ('1989-09-01', '2006-02-28', 'especial25', 'Ferrovia Exemplo (fictícia) - eletricidade'),
      ('2006-03-01', '2024-11-30', 'comum', 'Transportes Teste (fictícia)')], []),
    ('Marta Modelo Demo', 'F', '1978-04-25', 'Aposentadoria por idade (EC 103/2019)',
     [('1998-01-01', '2004-12-31', 'comum', 'Consultório Exemplo (fictício)'),
      ('2005-01-01', '2026-02-28', 'comum', 'Clínica Modelo (fictícia)')], []),
]

DOCS_IDS = ['cnis', 'ctps', 'docs_pessoais', 'carta_concessao', 'indeferimento', 'ppp_ltcat', 'carnes', 'ctc',
            'laudos', 'cadunico', 'renda_grupo', 'obito', 'dependencia', 'trabalhista', 'hiscre', 'ir', 'holerites']

PARCEIROS = [
    ('Dr. Parceiro Exemplo Um', 'OAB/XX 00001 (fictício)', 'parceiro.demo1@exemplo.com', '(00) 90000-0001'),
    ('Dra. Parceira Modelo Dois', 'OAB/XX 00002 (fictício)', 'parceiro.demo2@exemplo.com', '(00) 90000-0002'),
    ('Dr. Parceiro Teste Três', 'OAB/XX 00003 (fictício)', 'parceiro.demo3@exemplo.com', '(00) 90000-0003'),
]

TIPOS_DEMANDA = [
    'Liquidação de sentença', 'Cálculo de RMI / revisão', 'Contagem de tempo de contribuição',
    'Conferência / impugnação de cálculo do INSS ou da contadoria', 'Valor da causa', 'Parecer técnico',
]

# (cliente, numero CNJ, tribunal, protocolado, parceiro, beneficio, fase, link)
PROCESSOS = [
    ('Ana Exemplo Teste', cnj_valido(1001, 2024, '4', '01'), 'TRF1', '2024-03-12', '',
     'Aposentadoria por idade', 'Aguardando perícia contábil'),
    ('Bruno Fictício Modelo', cnj_valido(1002, 2023, '8', '05'), 'TJBA', '2023-08-02', PARCEIROS[0][0],
     'Aposentadoria por tempo', 'Cálculo homologado, aguarda RPV'),
    ('Carla Exemplo Demo', cnj_valido(1003, 2025, '4', '03'), 'TRF3', '2025-02-20', '',
     'Aposentadoria especial', 'Contestação do INSS apresentada'),
    ('Diego Teste Fictício', cnj_valido(1004, 2022, '8', '05'), 'TJBA', '2022-11-09', PARCEIROS[1][0],
     'Revisão de benefício', 'Sentença favorável, em liquidação'),
    ('Fábio Fictício Teste', cnj_valido(1005, 2024, '4', '01'), 'TRF1', '2024-06-18', PARCEIROS[2][0],
     'Revisão de benefício (RMI)', 'Cumprimento de sentença'),
    ('Gabriela Demo Exemplo', cnj_valido(1006, 2025, '4', '03'), 'TRF3', '2025-09-01', '',
     'Aposentadoria por tempo', 'Recurso do INSS em trâmite'),
    ('Hugo Exemplo Fictício', cnj_valido(1007, 2023, '8', '05'), 'TJBA', '2023-04-27', PARCEIROS[0][0],
     'Aposentadoria rural', 'Audiência de instrução realizada'),
    ('Luiz Teste Exemplo', cnj_valido(1008, 2026, '4', '01'), 'TRF1', '2026-01-15', '',
     'Aposentadoria especial', 'Petição inicial protocolada'),
]

# (cliente, numero, origem, tipo, etapa, valor, pasta, data_doc, situacao, proximo, honorario, pagar_em)
RPVS = [
    ('Diego Teste Fictício', cnj_valido(2001, 2022, '8', '05'), 'TJBA - 2ª Vara da Fazenda Pública (fictícia)',
     'RPV', 'g1', 38450.00, 'Em andamento', '2026-09-14', 'Requisição expedida ao TJBA', 'Aguardar depósito', 30, None),
    ('Fábio Fictício Teste', cnj_valido(2002, 2024, '4', '01'), 'TRF1 - 4ª Vara Federal (fictícia)',
     'RPV', 'g2', 27900.00, 'Em andamento', '2026-07-30', 'Depositado, falta expedir alvará', 'Expedir alvará', 30, None),
    ('Bruno Fictício Modelo', cnj_valido(2003, 2023, '8', '05'), 'TJBA - 5ª Vara da Fazenda Pública (fictícia)',
     'Precatório', 'g3', 112300.00, 'Em andamento', '2026-05-18', 'Cálculos aceitos, falta expedir', 'Expedir precatório', 25, None),
    ('Hugo Exemplo Fictício', cnj_valido(2004, 2023, '8', '05'), 'TJBA - 1ª Vara de Feitos (fictícia)',
     'RPV + Alvará', 'g4', 19600.00, 'Em andamento', '2026-10-02', 'Fase anterior: aguardando decisão de homologação', 'Acompanhar', 30, None),
    ('Carla Exemplo Demo', cnj_valido(2005, 2025, '4', '03'), 'TRF3 - 1ª Vara Previdenciária (fictícia)',
     'RPV', 'g1', 22150.00, 'Em andamento', '2026-11-03', 'Requisição expedida ao TRF3', 'Acompanhar depósito', 30, None),
    ('Luiz Teste Exemplo', cnj_valido(2006, 2021, '4', '01'), 'TRF1 - 2ª Vara Federal (fictícia)',
     'Alvará', 'pago', 8700.00, 'Arquivado', '2025-12-01', 'Pago e encerrado', 'Arquivar autos', 30, '2026-08-21'),
    ('Gabriela Demo Exemplo', cnj_valido(2007, 2019, '8', '05'), 'TJBA - 3ª Vara (fictícia)',
     'RPV', 'pago', 15400.00, 'Em andamento', '2026-02-10', 'Pago: honorário recebido', '', 30, '2026-04-08'),
    ('Marta Modelo Demo', cnj_valido(2008, 2024, '4', '01'), 'TRF1 - 9ª Vara Federal (fictícia)',
     'Requisitório', 'g3', 31250.00, 'Em andamento', '2026-12-01', 'Cálculos aceitos pelo juízo', 'Expedir requisitório', 20, None),
]

# (cliente, cpf 11 digitos, beneficio, protocolo, der, nb, canal, status, responsavel, extra)
REQUERIMENTOS = [
    ('Ana Exemplo Teste', 'ANA', 'B41', 'DEMO-PROT-0001', '2026-01-20', 'DEMO-0000000001', 'meu_inss', 'exigencia'),
    ('Bruno Fictício Modelo', 'BRU', 'B42', 'DEMO-PROT-0002', '2025-11-03', 'DEMO-0000000002', 'meu_inss', 'pericia_agendada'),
    ('Carla Exemplo Demo', 'CAR', 'B46', 'DEMO-PROT-0003', '2026-03-09', 'DEMO-0000000003', 'aps', 'exigencia'),
    ('Diego Teste Fictício', 'DIE', 'B42', 'DEMO-PROT-0004', '2025-08-27', 'DEMO-0000000004', '135', 'indeferido'),
    ('Elisa Modelo Exemplo', 'ELI', 'B41', 'DEMO-PROT-0005', '2026-05-12', 'DEMO-0000000005', 'meu_inss', 'em_analise'),
    ('Hugo Exemplo Fictício', 'HUG', 'B41', 'DEMO-PROT-0006', '2026-02-25', 'DEMO-0000000006', 'meu_inss', 'deferido'),
    ('Isabela Teste Modelo', 'ISA', 'B21', 'DEMO-PROT-0007', '2026-06-30', 'DEMO-0000000007', 'aps', 'pericia_agendada'),
    ('Karina Fictícia Exemplo', 'KAR', 'B42', 'DEMO-PROT-0008', '2026-04-14', 'DEMO-0000000008', 'meu_inss', 'exigencia'),
]

# (titulo, cliente, contratante, servico, processo_ou_vazio, tribunal, tipo, responsavel, mes_rel, dia, hora, concluido, honorarios, obs)
AGENDA = [
    ('Prazo: contrarrazões ao recurso do INSS', 'Carla Exemplo Demo', 'Parceiro Exemplo Um', 'Proc. Judicial',
     cnj_valido(1003, 2025, '4', '03'), 'TRF3', 'Deadline', 'Faya Barreiros', 0, 3, '', True, 0, 'Protocolado no prazo.'),
    ('Prazo: manifestação sobre cálculos da contadoria', 'Bruno Fictício Modelo', 'Parceiro Exemplo Um', 'Liquidação de sentença',
     cnj_valido(1002, 2023, '8', '05'), 'TJBA', 'Deadline', 'João Vitor', 0, 9, '', True, 0, ''),
    ('Prazo: impugnação ao cálculo de RPV', 'Diego Teste Fictício', 'Dra. Parceira Modelo Dois', 'Liquidação de sentença',
     cnj_valido(1004, 2022, '8', '05'), 'TJBA', 'Deadline', 'Faya Barreiros', 0, 16, '', False, 0, 'Conferir valores atualizados.'),
    ('Prazo: réplica à contestação', 'Gabriela Demo Exemplo', '', 'Proc. Judicial',
     cnj_valido(1006, 2025, '4', '03'), 'TRF3', 'Deadline', 'João Vitor', 0, 22, '', False, 0, ''),
    ('Perícia médica judicial', 'Luiz Teste Exemplo', '', 'Proc. Judicial',
     cnj_valido(1008, 2026, '4', '01'), 'TRF1', 'MedicalExam', 'João Vitor', 0, 15, '09:30', False, 0, 'Levar laudos e exames recentes.'),
    ('Audiência de instrução (videoconferência)', 'Hugo Exemplo Fictício', 'Dr. Parceiro Teste Três', 'Proc. Judicial',
     cnj_valido(1007, 2023, '8', '05'), 'TJBA', 'Hearing', 'Faya Barreiros', 0, 18, '14:00', False, 0, 'Link enviado ao cliente.'),
    ('Reunião de planejamento previdenciário', 'Isabela Teste Modelo', '', 'Planejamento previdenciário',
     '', '', 'Meeting', 'Faya Barreiros', 0, 11, '10:00', True, 0, ''),
    ('Cálculo de RMI para revisão', 'Fábio Fictício Teste', 'Dr. Parceiro Teste Três', 'Cálculo previdenciário',
     '', '', 'CalculoPrev', 'Faya Barreiros', 0, 19, '', False, 1800, 'Demanda de parceiro.'),
    ('Protocolo de requerimento no Meu INSS', 'Elisa Modelo Exemplo', '', 'Req. adm',
     '', '', 'Protocolo', 'João Vitor', 0, 12, '', False, 0, ''),
    ('Conferir CNIS e juntar carnês', 'Karina Fictícia Exemplo', '', 'Análise previdenciária',
     '', '', 'Task', 'João Vitor', 0, 26, '', False, 0, 'Faltam carnês de 2020 e 2021.'),
    ('Prazo: quesitos da perícia', 'Ana Exemplo Teste', '', 'Proc. Judicial',
     cnj_valido(1001, 2024, '4', '01'), 'TRF1', 'Deadline', 'Faya Barreiros', 1, 5, '', False, 0, ''),
    ('Perícia avaliação social (TRF1)', 'Marta Modelo Demo', '', 'Proc. Judicial',
     cnj_valido(2008, 2024, '4', '01'), 'TRF1', 'MedicalExam', 'João Vitor', 1, 13, '08:30', False, 0, ''),
    ('Audiência de conciliação', 'Carla Exemplo Demo', 'Parceiro Exemplo Um', 'Proc. Judicial',
     cnj_valido(1003, 2025, '4', '03'), 'TRF3', 'Hearing', 'Faya Barreiros', 1, 20, '11:00', False, 0, ''),
    ('Prazo: recurso ordinário (CRPS)', 'Diego Teste Fictício', '', 'Proc. Judicial',
     '', 'CRPS', 'Deadline', 'Faya Barreiros', 1, 27, '', False, 0, 'Prazo a confirmar com a intimação.'),
    ('Entrega de cálculo ao parceiro', 'Bruno Fictício Modelo', 'Dr. Parceiro Exemplo Um', 'Cálculo previdenciário',
     '', '', 'CalculoPrev', 'João Vitor', 1, 9, '', False, 950, ''),
    ('Reunião com cliente sobre honorários', 'Hugo Exemplo Fictício', '', 'Planejamento previdenciário',
     '', '', 'Meeting', 'Faya Barreiros', 1, 14, '16:00', False, 0, ''),
]

# (cliente, caso, tipo, processo, parceiro_idx, prazo_mes_rel, prazo_dia, status, valor, obs)
DEMANDAS = [
    ('Dr. Parceiro Exemplo Um', 'Caso fictício A: liquidação de sentença', TIPOS_DEMANDA[0],
     cnj_valido(3001, 2024, '4', '01'), 0, 0, 20, 'entregue', 1200.00, 'Entregue ao parceiro.'),
    ('Dra. Parceira Modelo Dois', 'Caso fictício B: revisão de RMI', TIPOS_DEMANDA[1],
     cnj_valido(3002, 2023, '8', '05'), 1, 0, 27, 'revisao', 1650.00, 'Conferindo índices.'),
    ('Dr. Parceiro Teste Três', 'Caso fictício C: contagem de tempo', TIPOS_DEMANDA[2],
     cnj_valido(3003, 2025, '4', '03'), 2, 1, 8, 'em_calculo', 900.00, ''),
    ('Dr. Parceiro Exemplo Um', 'Caso fictício D: impugnação da contadoria', TIPOS_DEMANDA[3],
     cnj_valido(3004, 2024, '8', '05'), 0, 1, 15, 'recebida', None, 'Aguardando documentos do parceiro.'),
    ('Dra. Parceira Modelo Dois', 'Caso fictício E: parecer técnico', TIPOS_DEMANDA[5],
     cnj_valido(3005, 2022, '4', '01'), 1, 0, 14, 'faturada', 2400.00, 'Faturada no Asaas (simulado).'),
    ('Dr. Parceiro Teste Três', 'Caso fictício F: valor da causa', TIPOS_DEMANDA[4],
     cnj_valido(3006, 2025, '8', '05'), 2, 0, 5, 'paga', 780.00, 'Pago.'),
]

# Financeiro: 6 meses (5 anteriores + mes atual). Entradas: (dia, cliente, contratante, servico, valor, pago)
SERVICOS_FIN = [
    'Cálculo previdenciário', 'Análise previdenciária', 'Petição inicial de aposentadoria',
    'Requerimento administrativo', 'Revisão de benefício', 'Liquidação de sentença', 'Honorários de RPV',
]
SAIDAS_FIXAS = [
    ('Aluguel da sala (Edif. Ômega) [DEMO]', 'Fixa', 'Mensal', 3850.00),
    ('Software jurídico [DEMO]', 'Fixa', 'Mensal', 489.90),
    ('Contabilidade [DEMO]', 'Fixa', 'Mensal', 690.00),
    ('Energia e internet [DEMO]', 'Fixa', 'Mensal', 412.35),
]
SAIDAS_EXTRAS = [
    ('Certidões e diligências [DEMO]', 'Extra', 'Única', 186.40),
    ('Cópias de autos e postagem [DEMO]', 'Extra', 'Única', 142.00),
    ('Taxa de perícia (reembolso) [DEMO]', 'Extra', 'Única', 600.00),
]


# ------------------------------------------------------------------ criacao
def criar(api: Api, ids: dict):
    rng = random.Random(SEED)
    hoje = date.today()
    mes0 = date(hoje.year, hoje.month, 1)
    mes1 = meses_rel(mes0, 1)

    # 1) Analises EC 103 (previdenciario)
    print('Analises EC 103...')
    ids.setdefault('previdenciario', [])
    for i, (nome, sexo, nasc, beneficio, periodos, pend) in enumerate(SEGURADOS):
        cpf = cpf_valido(rng)
        per = [{'inicio': a, 'fim': b, 'tipo': t, 'descricao': f'{MARCA} {d}', 'competencias_sem_contribuicao': []}
               for a, b, t, d in periodos]
        calc = None
        try:
            calc = api('POST', '/api/previdenciario/calculo',
                       {'sexo': sexo, 'nascimento': nasc, 'data_base': hoje.isoformat(), 'periodos': per,
                        'media_salarial': 2800.0 + 350.0 * i, 'projetar_contribuicao': True, 'metodo_pontos': 'amd'})
        except RuntimeError as e:
            print(f'  (sem calculo para {nome}: {e})')
        documentos = {d: ('ok' if (j + i) % 3 == 0 else 'pendente' if (j + i) % 3 == 1 else 'nao_se_aplica')
                      for j, d in enumerate(DOCS_IDS)}
        corpo = {'cliente': f'{MARCA} {nome}', 'cpf': cpf, 'beneficio': beneficio,
                 'ficha': {'obs': f'{MARCA} Caso fictício para demonstração do sistema. Dados e vínculos inventados.'},
                 'periodos': per, 'pendencias_cnis': pend, 'documentos': documentos, 'calculo': calc}
        r = api('POST', '/api/previdenciario/analises', corpo)
        ids['previdenciario'].append(r['id'])
        salvar(ids)

    # 2) Parceiros
    print('Parceiros...')
    ids.setdefault('parceiros', [])
    parceiro_ids = []
    for nome, oab, email, zap in PARCEIROS:
        r = api('POST', '/api/parcerias/parceiros', {
            'nome': f'{MARCA} {nome}', 'oab': oab, 'email': email, 'whatsapp': zap,
            'documento': cpf_valido(rng)})
        parceiro_ids.append(r['id'])
        ids['parceiros'].append(r['id'])
        salvar(ids)

    # 3) Demandas de calculo (parcerias)
    print('Demandas de cálculo...')
    ids.setdefault('demandas', [])
    for cli, caso, tipo, proc, pidx, dmes, ddia, status, valor, obs in DEMANDAS:
        prazo = data_no_mes(meses_rel(mes0, dmes), ddia)
        r = api('POST', '/api/parcerias/demandas', {
            'parceiro_id': parceiro_ids[pidx], 'caso': f'{MARCA} {caso}', 'tipo': tipo, 'processo': proc,
            'prazo_parceiro': prazo, 'valor': valor, 'observacoes': f'{MARCA} {obs}'.strip()})
        did = r['id']
        ids['demandas'].append(did)
        salvar(ids)
        if status != 'recebida':
            api('PATCH', f'/api/parcerias/demandas/{did}', {'status': status, 'valor': valor})
    print(f'  {len(DEMANDAS)} demandas')

    # 4) Agenda do escritorio (mes atual e proximo)
    print('Agenda...')
    ids.setdefault('agenda', [])
    for (titulo, cli, contr, servico, proc, trib, tipo, resp, dmes, dia, hora, feito, hon, obs) in AGENDA:
        base = mes0 if dmes == 0 else mes1
        data = data_no_mes(base, dia)
        corpo = {'titulo': f'{MARCA} {titulo}', 'cliente': f'{MARCA} {cli}', 'contratante': contr,
                 'servico': servico, 'processo': proc, 'tribunal': trib, 'data': data, 'hora': hora,
                 'tipo': tipo, 'responsavel': resp, 'honorarios': hon, 'obs': f'{MARCA} {obs}'.strip(),
                 'concluido': feito, 'url': ''}
        r = api('POST', '/api/agenda-prev/itens', corpo)
        ids['agenda'].append(r['id'])
        salvar(ids)
    print(f'  {len(AGENDA)} itens')

    # 5) Processos (TJBA / TRF1 / TRF3)
    print('Processos...')
    ids.setdefault('processos', [])
    for k, (cli, numero, trib, prot, parceiro, ben, fase) in enumerate(PROCESSOS):
        corpo = {'cliente': f'{MARCA} {cli}', 'numero': numero, 'tribunal': trib, 'protocolado_em': prot,
                 'parceiro': parceiro, 'beneficio': ben, 'fase': f'{MARCA} {fase}',
                 'link_autos': f'https://exemplo.com/autos-demo-{k + 1:02d}'}
        r = api('POST', '/api/processos-prev/processos', corpo)
        ids['processos'].append(r['id'])
        salvar(ids)

    # 6) RPVs e precatorios em varias etapas
    print('RPVs e precatórios...')
    ids.setdefault('rpvs', [])
    for (cli, numero, origem, tipo, etapa, valor, pasta, doc, situ, prox, hon, pagar_em) in RPVS:
        corpo = {'cliente': f'{MARCA} {cli}', 'numero': numero, 'origem': origem, 'tipo': tipo,
                 'etapa': 'g1' if etapa == 'pago' else etapa, 'valor': valor, 'pasta': pasta,
                 'data_doc': doc, 'situacao': f'{MARCA} {situ}', 'conferido_em': doc,
                 'proximo': prox, 'conferir': False, 'honorario_pct': hon}
        r = api('POST', '/api/processos-prev/rpvs', corpo)
        ids['rpvs'].append(r['id'])
        salvar(ids)
        if etapa == 'pago':
            api('POST', f"/api/processos-prev/rpvs/{r['id']}/pagar", {'data': pagar_em})

    # 7) INSS administrativo
    print('INSS administrativo...')
    ids.setdefault('inss', [])
    for k, (cli, sigla, ben, prot, der, nb, canal, status) in enumerate(REQUERIMENTOS):
        cpf = cpf_valido(rng).replace('.', '').replace('-', '')
        corpo = {'cliente': f'{MARCA} {cli}', 'cpf': cpf, 'beneficio': ben, 'protocolo': prot, 'der': der,
                 'nb': nb, 'canal': canal, 'status': status, 'responsavel': 'Faya Barreiros',
                 'ultima_consulta': hoje.isoformat(), 'observacoes': f'{MARCA} Requerimento fictício.'}
        if status == 'indeferido':
            corpo['ciencia_indeferimento'] = data_no_mes(mes0, 2)
        r = api('POST', '/api/inss_adm/requerimentos', corpo)
        rid = r['id']
        ids['inss'].append(rid)
        salvar(ids)
        if status == 'exigencia':
            api('POST', f'/api/inss_adm/requerimentos/{rid}/exigencias', {
                'ciencia': data_no_mes(mes0, 1), 'prazo_dias': 30,
                'descricao': f'{MARCA} Exigência fictícia: apresentar documentos de tempo rural e carnês.',
                'checklist': [{'item': 'Declaração do sindicato rural', 'ok': False},
                              {'item': 'Carnês de contribuição 2020 e 2021', 'ok': True}]})
        if status == 'pericia_agendada':
            api('POST', f'/api/inss_adm/requerimentos/{rid}/pericias', {
                'data': data_no_mes(mes1, 8), 'hora': '08:30', 'local': 'APS fictícia - Salvador/BA (demo)',
                'tipo': 'medica', 'observacoes': f'{MARCA} Perícia médica fictícia.'})

    # 8) Financeiro: 6 meses de entradas e saidas
    print('Financeiro (6 meses)...')
    ids.setdefault('fin_entradas', [])
    ids.setdefault('fin_saidas', [])
    nomes = [n for n, *_ in SEGURADOS]
    for rel in range(-5, 1):
        mes = meses_rel(mes0, rel)
        ref = mes_str(mes)
        for k in range(5 + (rel % 2)):
            dia = 3 + (k * 4 + rel) % 24
            cli = nomes[(k + rel + 12) % len(nomes)]
            valor = round(900 + rng.randrange(0, 3600) + rng.randrange(0, 100) / 100, 2)
            pago = rel < 0 or (rel == 0 and dia <= hoje.day)
            corpo = {'data': f'{ref}-{dia:02d}', 'cliente': f'{MARCA} {cli}',
                     'contratante': (PARCEIROS[k % 3][0] if k % 3 == 0 else None),
                     'servico': f'{MARCA} {SERVICOS_FIN[(k + rel) % len(SERVICOS_FIN)]}',
                     'valor': valor, 'pago': pago, 'pago_em': f'{ref}-{dia:02d}' if pago else None}
            r = api('POST', '/api/fin_faya/entradas', corpo)
            ids['fin_entradas'].append(r['id'])
        for nome, tipo, rec, valor in SAIDAS_FIXAS:
            r = api('POST', '/api/fin_faya/saidas', {
                'data': f'{ref}-10', 'descricao': nome, 'classificacao': 'Despesa fixa',
                'tipo': tipo, 'recorrencia': rec, 'valor': valor, 'pago': rel < 0,
                'pago_em': f'{ref}-10' if rel < 0 else None, 'observacao': MARCA})
            ids['fin_saidas'].append(r['id'])
        for nome, tipo, rec, valor in SAIDAS_EXTRAS[: 2 + (rel % 2)]:
            r = api('POST', '/api/fin_faya/saidas', {
                'data': f'{ref}-{17 + rel % 4:02d}', 'descricao': nome, 'classificacao': 'Despesa operacional',
                'tipo': tipo, 'recorrencia': rec, 'valor': valor, 'pago': rel < 0,
                'pago_em': f'{ref}-17' if rel < 0 else None, 'observacao': MARCA})
            ids['fin_saidas'].append(r['id'])
        salvar(ids)
    print(f'  {len(ids["fin_entradas"])} entradas, {len(ids["fin_saidas"])} saídas')


def salvar(ids: dict):
    with open(ARQ_IDS, 'w', encoding='utf-8') as f:
        json.dump(ids, f, ensure_ascii=False, indent=1)


def limpar(api: Api, ids: dict):
    """Apaga o que foi criado (usa ids guardados). Parceiros e demandas: desativa/cancela."""
    erros = 0

    def tenta(desc, fn):
        nonlocal erros
        try:
            fn()
        except RuntimeError as e:
            erros += 1
            print(f'  falhou {desc}: {e}')

    for pid in ids.get('parceiros', []):
        tenta(f'parceiro {pid}', lambda: api('PATCH', f'/api/parcerias/parceiros/{pid}', {'ativo': False}))
    for did in ids.get('demandas', []):
        tenta(f'demanda {did}', lambda: api('PATCH', f'/api/parcerias/demandas/{did}', {'status': 'cancelada'}))
    for rid in ids.get('rpvs', []):
        tenta(f'rpv {rid}', lambda: api('DELETE', f'/api/processos-prev/rpvs/{rid}'))
    for pid in ids.get('processos', []):
        tenta(f'processo {pid}', lambda: api('DELETE', f'/api/processos-prev/processos/{pid}'))
    for rid in ids.get('inss', []):
        tenta(f'inss {rid}', lambda: api('DELETE', f'/api/inss_adm/requerimentos/{rid}'))
    for iid in ids.get('agenda', []):
        tenta(f'agenda {iid}', lambda: api('DELETE', f'/api/agenda-prev/itens/{iid}'))
    for aid in ids.get('previdenciario', []):
        tenta(f'analise {aid}', lambda: api('DELETE', f'/api/previdenciario/analises/{aid}'))
    for eid in ids.get('fin_entradas', []):
        tenta(f'entrada {eid}', lambda: api('DELETE', f'/api/fin_faya/entradas/{eid}'))
    for sid in ids.get('fin_saidas', []):
        tenta(f'saida {sid}', lambda: api('DELETE', f'/api/fin_faya/saidas/{sid}'))
    if erros:
        print(f'Limpeza com {erros} falha(s). O arquivo de ids foi mantido para nova tentativa.')
        return False
    os.remove(ARQ_IDS)
    print('Limpeza concluída. Arquivo de ids removido.')
    return True


def main():
    ap = argparse.ArgumentParser(description='Carga de demonstração (dados fictícios) do Sistema Faya Barreiros')
    ap.add_argument('--url', required=True, help='ex.: http://127.0.0.1:8089')
    ap.add_argument('--token', required=True, help='Bearer token de um admin')
    ap.add_argument('--limpar', action='store_true', help='apaga o que esta carga criou')
    args = ap.parse_args()

    if ':8077' in args.url:
        sys.exit('Recusado: a porta 8077 e o servidor compartilhado de teste. Use um servidor proprio.')
    api = Api(args.url, args.token)

    if args.limpar:
        if not os.path.exists(ARQ_IDS):
            sys.exit('Nada para limpar: arquivo demo_faya_ids.json nao existe.')
        with open(ARQ_IDS, encoding='utf-8') as f:
            ids = json.load(f)
        limpar(api, ids)
        return

    if os.path.exists(ARQ_IDS):
        sys.exit('Ja existe uma carga de demonstracao (demo_faya_ids.json). Rode com --limpar antes.')
    ids = {'criado_em': date.today().isoformat(), 'url': args.url}
    try:
        criar(api, ids)
    except RuntimeError as e:
        salvar(ids)
        sys.exit(f'Falhou no meio da carga (o que foi criado ficou salvo para --limpar): {e}')
    salvar(ids)
    total = sum(len(v) for k, v in ids.items() if isinstance(v, list))
    print(f'Carga criada: {total} registros. Ids em {ARQ_IDS}')


if __name__ == '__main__':
    main()
