# -*- coding: utf-8 -*-
"""MOTOR DAS TAREFAS - Sistema Faya Barreiros, previdenciario (reescrito para o escritorio previdenciario).

Liga a conferencia de publicacoes (intimacoes do DJEN e do INSS) ao modulo Tarefas. Quem cadastra, executa e
conclui e sempre uma pessoa da equipe; o motor prepara a cadeia, as datas e o PF, e entrega o que a automacao
produz. Nada e concluido pela automacao sem a pessoa.

EQUIPE (fonte: TT.RESPONSAVEIS_PADRAO, variaveis FAYA_RESP_REVISORA / FAYA_RESP_OPERACIONAL):
    revisora     Dra. Faya Barreiros: revisa, assina, decide a estrategia e o cabimento do recurso, e
                 cuida do financeiro (lancamento de receita de RPV/precatorio).
    operacional  Joao Vitor: prazos, pastas, minutas pelos modelos, protocolo, orientacao ao cliente.

CADEIAS (o tipo de cada etapa e o tipo previdenciario de app/tarefas_tipos.py; os roteiros estao em
routers/tarefa_roteiros.py e sao casados pelo tipo):
    PERICIA       preparo da pericia (quesitos, laudos, cliente orientado) + orientacao ao cliente
    LAUDO         impugnacao do laudo pericial (minuta, revisao, ajustes, protocolo)
    QUESITOS      quesitos suplementares
    SENTENCA      recurso inominado (Turma Recursal) ou apelacao (TRF), com revisao da revisora
    ACORDAO      cabimento do pedido de uniformizacao (TNU) ou recurso especial (STJ), e a peca
    EXIGENCIA     cumprimento de exigencia do INSS
    INDEFERIMENTO recurso ao CRPS
    RPV           RPV/precatorio: acompanhar o pagamento, lancar a receita e pagar o cliente
    peca generica (replica, liquidacao, cumprimento): a mesma cadeia de peca

CRITERIO DE PECA (toda peca, sem excecao):
    PECA      o operacional redige a primeira versao (modelo do caso) e deixa o link na tarefa;
    REVISAO   a revisora revisa, aprova ou pede ajuste, e assina;
    AJUSTES   o operacional aplica os ajustes;
    PROTOCOLO o operacional protocola (PJe, Meu INSS) e registra o comprovante.
    Nos recursos contra acordao, a revisora decide antes o cabimento (ANALISE PREVIDENCIARIA). Se ela escrever
    NAO RECORRER, a cadeia para e a decisao fica com ela. REFAZER: volta a peca para o operacional.

Datas de tras para a frente a partir do fatal interno: PROTOCOLO no fatal interno, AJUSTES um dia util antes,
REVISAO dois, PECA tres. Nenhuma etapa nasce antes de hoje. Pericia: preparo cinco dias uteis antes da data.

Filas da automacao (um robo as consome; aqui so se enfileira e se entrega):
    producao_fila  modo 'analise' (decisao do recurso) e 'v1' (primeira versao)
    revisao_fila   revisao final
Tabelas: `tarefas`/`tarefa_responsaveis` (routers/tarefas.py) com as colunas `cadeia` ('intim:<id>' ou
'tarefa:<id>') e `etapa`; `motor_pf` guarda o PF.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import time
from pathlib import Path

from . import tarefas_tipos as TT
from .controladoria_motor import feriados as FER

_DB = str(Path(__file__).resolve().parents[1] / 'sistema_esc.db')
CATALOGO = Path(__file__).resolve().parent / 'controladoria_motor' / 'catalogo_tarefas.json'

from .juridico import equipe as _EQ

# Pessoas (TT.RESPONSAVEIS_PADRAO). A revisora e a titular (equipe.json, papel 'revisora'); o operacional e o
# Joao Vitor, com id de ESC_USUARIO_OPERACIONAL_ID (padrao 3, a ordem do seed_equipe). A automacao (id 2) so
# aparece nas filas e nas entregas do robo; nenhuma etapa previdenciaria e dela.
AUTOMACAO_ID = _EQ.pessoa_do_papel('automacao').get('id', 2)
AUTOMACAO = _EQ.pessoa_do_papel('automacao').get('nome', 'Assistente IA (automacao)')
EQUIPE = _EQ.EQUIPE
REVISORA_ID = _EQ.pessoa_do_papel('revisora').get('id', 1)
_REVISORA = {'id': REVISORA_ID, 'nome': TT.RESPONSAVEIS_PADRAO['revisora']}
_OPERACIONAL = {'id': int(os.getenv('ESC_USUARIO_OPERACIONAL_ID') or 3), 'nome': TT.RESPONSAVEIS_PADRAO['operacional']}
_PESSOAS_PREV = {'revisora': _REVISORA, 'faya': _REVISORA, 'barreiros': _REVISORA,
                 'operacional': _OPERACIONAL, 'joao': _OPERACIONAL, 'vitor': _OPERACIONAL}

# Pecas que o operacional redige; a revisora entra junto no protocolo de inicial e de recurso.
_PROTOCOLO_COM_PAM = re.compile(r'INICIAL|RECURSO|APELACAO|UNIFORMIZACAO|RESP\b|INOMINADO|CRPS|EXIGENCIA')
# Revisao: a revisora faz (sem skill automatica). Producao: sem skill de redacao ainda; a minuta sai do modelo do caso.
_SKILL_REVISAO = []
_SKILL_PRODUCAO = []
# Calculo previdenciario e feito pela propria Dra. Faya (calculadora EC 103); nao ha contador na cadeia.
_PORTAS = ()
# sessao de julgamento em pauta (TRF, TNU, Turma Recursal): sustentacao oral
_PAUTA = re.compile(r'PAUTA DE JULGAMENTO|SESSAO DE JULGAMENTO|INCLUID[AO] (NA|EM) PAUTA|INCLUSAO (NA|EM) PAUTA|SUSTENTACAO ORAL')
# RPV expedida, precatorio ou pagamento liberado: acompanhar o pagamento, lancar a receita e pagar o cliente
_ALVARA = re.compile(r'\bRPV\b|PRECATORIO|REQUISICAO DE PAGAMENTO|OFICIO REQUISITORIO|ALVARA|MANDADO DE LEVANTAMENTO|'
                     r'LEVANTAMENTO DE (VALOR|DEPOSITO|QUANTIA)|LIBERACAO DE (VALOR|PAGAMENTO)|'
                     r'COMPROVANTE DE (PAGAMENTO|TRANSFERENCIA|RESGATE|LEVANTAMENTO)')
# atos de meio que a Dra. Faya resolve sem peca de tese (custas, guias, preparo e deposito recursal)
_MEIO_FLAVIA = re.compile(r'CUSTAS|GUIA|DEPOSITO|PREPARO RECURSAL|CREDENCIAMENTO|DILIGENCIA|CIENCIA|DISTRIBUICAO')
# recurso contra sentenca ou acordao (Turma Recursal, TRF, TNU, STJ, CRPS): a decisao da revisora vem antes da peca
_RECURSAL = re.compile(r'RECURSO|APELACAO|AGRAVO|UNIFORMIZACAO|RESP\b|EMBARGOS DE DECLARACAO|INOMINADO|CRPS')
_NAO_RECURSAL = re.compile(r'CONTRARRAZ|CONTRAMINUTA|MANIFESTACAO')
# peca que nasce de tarefa cadastrada (o prazo vem da decisao ou da ata, nao do DJEN)
_NASCE_DE_TAREFA = re.compile(r'^REPLICA|IMPUGNACAO DE LAUDO|MANIFESTACAO SOBRE (O )?LAUDO|^QUESITOS')
_LINK = re.compile(r'https?://\S+')


# PLANTAO: pessoa de plantao por etapa da automacao. Os vigias estao ligados; o dicionario fica para o caso de um
# vigia ser desligado (entao a pessoa entra junto na tarefa da automacao).
PLANTAO = {
    TT.ANALISE: 'Dra. Faya',
    TT.REVISAO: 'Dra. Faya',
    'ROTEIRO': 'Dra. Faya',
    'COMUNICAR CLIENTE AUDIENCIA': 'João Vitor',
    TT.ATUALIZAR_CLIENTE: 'João Vitor',
    'RECADO PARA PARCEIRO': 'Dra. Faya',
    'CALCULO DE HONORARIOS': 'Dra. Faya',
    'RELATORIO DE CONSULTORIA': 'Dra. Faya',
}
VIGIA_LIGADO = {tipo: True for tipo in PLANTAO}

# Tipos de peca (producao) da cadeia previdenciaria: a etapa 1 de qualquer cadeia de peca
_TIPOS_PECA = frozenset((TT.PREPARO_PERICIA, TT.IMPUGNACAO_LAUDO, TT.QUESITOS, TT.RECURSO_TURMA_RECURSAL, TT.RECURSO_TRF,
                         TT.RECURSO_CRPS, TT.CUMPRIMENTO_EXIGENCIA, TT.LIQUIDACAO_CUMPRIMENTO, TT.REPLICA,
                         TT.PETICAO_INICIAL, TT.REQUERIMENTO_ADMINISTRATIVO, TT.CALCULO_PREVIDENCIARIO))



def _por_plantao(c, tarefa_id, tipo):
    """Poe a pessoa de plantao na tarefa da automacao quando o vigia da etapa esta desligado."""
    tipo = _norm(tipo)
    if tipo not in PLANTAO or VIGIA_LIGADO.get(tipo):
        return None
    if not c.execute('SELECT 1 FROM tarefa_responsaveis WHERE tarefa_id=? AND usuario_id=?', (tarefa_id, AUTOMACAO_ID)).fetchone():
        return None
    pessoa = quem(PLANTAO[tipo])
    if c.execute('SELECT 1 FROM tarefa_responsaveis WHERE tarefa_id=? AND usuario_id=?', (tarefa_id, pessoa['id'])).fetchone():
        return pessoa['nome']
    c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) VALUES (?,?,?,1,0)',
              (tarefa_id, pessoa['id'], pessoa['nome']))
    c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ? WHERE id=?",
              ('\n\nPLANTAO: o vigia desta etapa ainda nao esta ligado. %s esta junto nesta tarefa e e quem conclui; a '
               'automacao entrega o resultado aqui quando rodar.' % pessoa['nome'], tarefa_id))
    return pessoa['nome']


def _norm(s):
    # a regra mora em tarefas_tipos.norm_tipo, a mesma do router de tarefas (fase 2, T1)
    return TT.norm_tipo(s)


def _data(v):
    if not v:
        return None
    if isinstance(v, dt.date) and not isinstance(v, dt.datetime):
        return v
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _br(d):
    d = _data(d)
    return d.strftime('%d/%m/%Y') if d else ''


def uteis_antes(d, n, uf=''):
    """n dias uteis ANTES de d na regua D-n (n=0 devolve o proprio d), conta CRUA: calendario unico (so feriado
    nacional), sem a regra das ferias da equipe, que e aplicada sobre a cadeia inteira (FER.ajustar_cadeia_ferias).
    Para o fatal interno de um prazo use FER.prazo_interno. `uf` fica na assinatura por compatibilidade."""
    return FER.uteis_antes_cru(_data(d), n)


def uteis_depois(d, n, uf=''):
    """n dias uteis forenses depois de d (o dia de d nao conta)."""
    d = _data(d)
    while n > 0:
        d += dt.timedelta(days=1)
        if FER.eh_dia_util(d, uf):
            n -= 1
    return d


def quem(nome):
    """'Dra. Faya' / 'Faya' / 'João Vitor' / 'operacional' -> {'id','nome'}, ou None. Primeiro a equipe previdenciaria
    (TT.RESPONSAVEIS_PADRAO), depois a equipe.json (papeis e apelidos)."""
    chave = _norm(nome).lower()
    toks = [t for t in re.split(r'[^a-z]+', chave) if t]
    for tok in toks:
        if tok in _PESSOAS_PREV:
            return dict(_PESSOAS_PREV[tok])
    for tok in toks:
        if tok in EQUIPE:
            return dict(EQUIPE[tok])
    return None


def skill_de_revisao(ato):
    """Previdenciario: a revisao e da revisora; nao ha skill de revisao automatica ainda."""
    return None


def skill_de_producao(ato):
    """Previdenciario: a minuta sai do modelo do caso (app/modelos_prev), nao de skill de redacao."""
    return None


def precisa_estrategia(ato):
    """Recurso contra sentenca ou acordao: a revisora decide o cabimento e a estrategia antes da peca."""
    a = _norm(ato)
    return bool(_RECURSAL.search(a)) and not _NAO_RECURSAL.search(a)


def precisa_contador(ato):
    """Nao ha contador na cadeia previdenciaria: o calculo e da Dra. Faya (calculadora EC 103)."""
    return False


# ---------------------------------------------------------------------------
# Pacote de Intimacoes: PF editavel, evento do vigia, carteira da advogada parceira
# ---------------------------------------------------------------------------

# 17b: na carteira da advogada parceira (advogados_processos.json, lista carteira_dedicada) a nossa parte e comunicar
# a publicacao com o prazo fatal. Quem envia pode nao ver o fatal: o rascunho mostra um marcador e a data entra so no
# envio (app/aviso_parceiro.py). Lista vazia = recurso desligado.
QUEM_COMUNICA_PARCEIRA = 'Dra. Faya'
VALIDAR_ANALISE = 'VALIDAR ANALISE'
DECISAO_DO_CLIENTE = 'DECISAO DO CLIENTE'
VERIFICAR_RECURSO = 'VERIFICAR RECURSO DA PARTE CONTRARIA'
COMUNICAR_PARCEIRA = 'COMUNICAR A PARCEIRA'
INFORMAR_PARCEIRO = 'INFORMAR O PARCEIRO'      # parceiro: so comunicar, pelo botao da intimacao
_RECURSO_DA_SENTENCA = re.compile(r'^(RECURSO ORDINARIO|RECURSO DE REVISTA|APELACAO|RECURSO ESPECIAL)')


def validar_data_pf(data_pf, interno, venc, motivo):
    """A data do PF na agenda pode ser corrigida no fechamento, com motivo.
    Barra data depois do fatal processual; fim de semana, feriado e ferias da equipe so avisam.
    Devolve (ok, erro, avisos)."""
    d, i, v = _data(data_pf), _data(interno), _data(venc)
    if d is None:
        return False, 'data do PF invalida', []
    avisos = []
    if i and d != i and len((motivo or '').strip()) < 8:
        return False, 'escreva o motivo da correcao da data do PF (pelo menos 8 letras)', []
    if v and d > v:
        return False, 'a data do PF (%s) nao pode passar do fatal processual' % _br(d), []
    if d.weekday() >= 5:
        avisos.append('a data do PF cai em fim de semana (%s)' % _br(d))
    nome = FER.feriado_nome(d)
    if nome:
        avisos.append('a data do PF cai em feriado: %s (%s)' % (nome, _br(d)))
    try:
        if FER.ferias_equipe(d):
            avisos.append('a data do PF cai nas ferias da equipe (%s)' % _br(d))
    except Exception:
        pass
    return True, None, avisos


def evento_do_vigia(c, processo, data, hora=None):
    """O vigia de audiencias ja agendou e o Incluir na agenda duplicaria o evento.
    Devolve {'evento_id','link','visto_em'} do evento ativo do vigia para o mesmo processo, data e hora."""
    try:
        r = c.execute("SELECT evento_id, evento_link, visto_em, hora FROM audiencia_registro WHERE processo=? AND data=? "
                      "AND status='ativa' AND COALESCE(evento_id,'') != ''", (processo, str(data)[:10])).fetchall()
    except Exception:
        return None
    for ev, link, visto, h in r:
        if not hora or not h or str(h)[:5] == str(hora)[:5]:
            return {'evento_id': ev, 'link': link, 'visto_em': visto}
    return None


# ---------------------------------------------------------------------------
# A cadeia
# ---------------------------------------------------------------------------

def _etapa(n, tipo, para, data, texto, **extra):
    e = {'etapa': n, 'tipo': tipo, 'para': para, 'data': data.isoformat() if data else None,
         'texto': texto}
    e.update(extra)
    return e


# tipo previdenciario de cada peca: o tipo da tarefa e o do roteiro (routers/tarefa_roteiros.py)
_TIPO_PECA = [
    (re.compile(r'QUESITO'), TT.QUESITOS),
    (re.compile(r'LAUDO'), TT.IMPUGNACAO_LAUDO),
    (re.compile(r'REPLICA|MANIFESTACAO SOBRE (A )?(DEFESA|CONTESTACAO)'), TT.REPLICA),
    (re.compile(r'CRPS|INDEFERIMENTO'), TT.RECURSO_CRPS),
    (re.compile(r'INOMINADO|TURMA RECURSAL|RECURSO ORDINARIO|UNIFORMIZACAO|TNU'), TT.RECURSO_TURMA_RECURSAL),
    (re.compile(r'APELACAO|RECURSO ESPECIAL|\bRESP\b|EXTRAORDINARIO|AGRAVO|EMBARGOS|TRF'), TT.RECURSO_TRF),
    (re.compile(r'EXIGENCIA'), TT.CUMPRIMENTO_EXIGENCIA),
    (re.compile(r'LIQUIDACAO|CUMPRIMENTO|CALCULO'), TT.LIQUIDACAO_CUMPRIMENTO),
    (re.compile(r'REQUERIMENTO'), TT.REQUERIMENTO_ADMINISTRATIVO),
    (re.compile(r'INICIAL|EMENDA'), TT.PETICAO_INICIAL),
]


def tipo_da_peca(ato):
    a = _norm(ato)
    for rx, tipo in _TIPO_PECA:
        if rx.search(a):
            return tipo
    return TT.PETICAO_DE_MEIO          # peca sem tipo proprio: fica como peticao (producao)


def etapas_da_peca(ato, quem_produz, venc, interno, hoje, uf='', providencia='', com_estrategia=None, nota='',
                   com_contador=None, polo=None, tipo_peca=None):
    """As etapas de toda peca previdenciaria: PECA (operacional, tipo do ato), REVISAO (revisora), AJUSTES
    (operacional) e PROTOCOLO (operacional; a revisora entra junto em inicial e recurso). Recurso contra decisao
    (`com_estrategia`) abre antes a ANALISE da revisora: cabimento e estrategia, com a linha 'PECA: ...' ou
    'PECA: NAO RECORRER'. `interno` e o fatal interno que governa as datas; `venc` e o prazo processual que vai
    escrito nas tarefas. `com_contador` e ignorado (sem contador no previdenciario)."""
    ato = _norm(ato)
    venc, interno = _data(venc), _data(interno)
    if com_estrategia is None:
        com_estrategia = precisa_estrategia(ato)
    tipo_peca = tipo_peca or tipo_da_peca(ato)
    (d_peca, d_rev, d_aj, d_prot), aviso_fatal = FER.ajustar_cadeia_ferias_com_aviso(
        [uteis_antes(interno, 3, uf), uteis_antes(interno, 2, uf), uteis_antes(interno, 1, uf), interno], venc, piso=hoje)
    if aviso_fatal:
        nota = (nota + ' Fatal ja vencido ou no dia: as etapas ficaram na data de hoje; confira o prazo.').strip()
    nome_peca = ato.capitalize()
    fatal = venc.isoformat() if venc else None
    # a equipe le a descricao da tarefa; o fatal processual fica no campo prazo_fatal (so a coordenacao recebe)
    prazos = 'Fatal interno %s.' % _br(interno)
    if nota:
        prazos += ' ' + nota
    quem_produz = quem_produz or _OPERACIONAL['nome']
    etapas, n = [], 0
    # somos o polo passivo e perdemos: antes de tudo, o cliente decide recorrer ou liquidar
    if polo == 'passivo' and _RECURSAL.search(ato):
        n += 1
        etapas.append(_etapa(n, DECISAO_DO_CLIENTE, 'Dra. Faya', hoje,
                             'Consultar o cliente: recorrer ou liquidar. Explicar o resultado, as custas e o risco do '
                             'recurso; registrar a decisao do cliente aqui. Decidindo nao recorrer, concluir com essa '
                             'anotacao e tirar as etapas seguintes. %s' % prazos,
                             prazo_fatal=fatal, rotulo='DECISAO DO CLIENTE: recorrer ou liquidar (%s)' % nome_peca))
    if com_estrategia:
        n += 1
        etapas.append(_etapa(n, TT.ANALISE, 'Dra. Faya', hoje,
                             'Decidir o recurso: cabe, qual e o fundamento (requisito a requisito, com prova e calculo), o '
                             'prazo e o custo. Registre nesta tarefa a linha PECA: %s, ou PECA: NAO RECORRER, e a estrategia '
                             'com o porque. Concluindo com NAO RECORRER, as etapas seguintes saem da fila. %s %s'
                             % (tipo_peca.title(), prazos, providencia),
                             prazo_fatal=fatal, rotulo='ANALISE E DECISAO DO RECURSO: ' + nome_peca))
    texto1 = ('%s: %s redige a PRIMEIRA VERSAO pelo modelo do caso%s, deixa o link em ATOS INTERNOS e nesta tarefa. '
              '%s %s' % (nome_peca, quem_produz, (' seguindo a estrategia da Dra. Faya' if com_estrategia else ''),
                         prazos, providencia))
    n += 1
    etapas.append(_etapa(n, tipo_peca, quem_produz, d_peca, texto1.strip(), prazo_fatal=fatal,
                         rotulo=nome_peca.upper(), skill_producao=None))
    n += 1
    etapas.append(_etapa(n, TT.REVISAO, 'Dra. Faya', d_rev,
                         'Revisar a peca: aprovar, pedir ajuste ou escrever REFAZER: e a orientacao. Assinar. Ao concluir, '
                         'os ajustes marcados ficam na tarefa seguinte. %s' % prazos,
                         prazo_fatal=fatal, rotulo='REVISAO DA PECA: ' + nome_peca))
    n += 1
    etapas.append(_etapa(n, TT.AJUSTES, quem_produz, d_aj,
                         'Aplicar os ajustes da revisao e subir a versao final em ATOS INTERNOS; ao concluir, o protocolo '
                         'fica na vez.', prazo_fatal=fatal, rotulo='AJUSTES FINAIS DE ' + nome_peca))
    para_prot = quem_produz + (', Dra. Faya' if _PROTOCOLO_COM_PAM.search(ato) else '')
    n += 1
    etapas.append(_etapa(n, TT.PROTOCOLO, para_prot, d_prot,
                         'Protocolo de %s no fatal interno %s (PJe ou Meu INSS, conforme o caso). Registrar o comprovante na '
                         'pasta do caso. Ao concluir, o PF da agenda recebe [ok].' % (nome_peca.lower(), _br(interno)),
                         prazo_fatal=fatal, rotulo='PROTOCOLO DE ' + nome_peca,
                         **({'aviso': aviso_fatal} if aviso_fatal else {})))
    return etapas


def etapas_do_alvara(hoje, evidencia, uf='', valores=None):
    """RPV expedida, precatorio ou pagamento liberado: a operacional acompanha o pagamento ate o saque e a
    revisora lanca a receita, confere os honorarios pelo contrato e paga a cliente. `valores`: o que a
    requisicao citada diz em reais, para a previsao da receita."""
    dia = FER.proximo_dia_util(hoje, uf, incluir_hoje=True)
    lidos = (' Valores lidos nos autos: %s.' % ' | '.join(valores)) if valores else ''
    return [
        _etapa(1, TT.RPV_PRECATORIO, _OPERACIONAL['nome'], hoje,
               'Acompanhar o pagamento (%s): conferir a requisicao e a conta com o calculo, acompanhar ate o saque e '
               'avisar a cliente do valor e da forma de saque. %s' % (evidencia, lidos),
               rotulo='ACOMPANHAR RPV/PRECATORIO'),
        _etapa(2, 'LANCAMENTO DE RECEITA', 'Dra. Faya', dia,
               'Pagamento liberado (%s). Conferir os honorarios pelo contrato, lancar a receita, pagar a cliente e anexar '
               'o comprovante. Antes de pagar, confirme que o valor e mesmo da nossa cliente e que ja caiu na conta.'
               % evidencia, rotulo='LANCAR RECEITA E PAGAR A CLIENTE'),
    ]


def etapas_da_pericia(comp, hoje, uf=''):
    """Intimacao de pericia designada: o preparo (laudos, quesitos, pasta) e a orientacao da cliente, ambos com a
    operacional. Datas de tras para a frente da pericia: preparo cinco dias uteis antes, orientacao dois."""
    dia = _data((comp or {}).get('data'))
    quando = ('%s%s' % (_br(dia), (' as ' + str(comp.get('hora'))) if (comp or {}).get('hora') else '')) if dia \
        else 'data a conferir na Agenda'
    fatal = dia.isoformat() if dia else None
    d_prep = max(hoje, uteis_antes(dia, 5, uf)) if dia else hoje
    d_orient = max(hoje, uteis_antes(dia, 2, uf)) if dia else hoje
    return [
        _etapa(1, TT.PREPARO_PERICIA, _OPERACIONAL['nome'], d_prep,
               'Preparar a pericia de %s: laudos e atestados reunidos (ou prontos para juntar), quesitos do caso '
               '(incapacidade, BPC, PcD, adicional de 25%%), pasta organizada e modalidade confirmada. Roteiro na tarefa.'
               % quando, prazo_fatal=fatal, rotulo='PREPARO PARA A PERICIA'),
        _etapa(2, TT.ACOMPANHAMENTO, _OPERACIONAL['nome'], d_orient,
               'Orientar a cliente sobre a pericia de %s: local ou modo remoto, horario, documentos a levar e como se '
               'comportar com o perito. Registrar nesta tarefa que a orientacao foi dada e como.' % quando,
               prazo_fatal=fatal, rotulo='ORIENTAR A CLIENTE SOBRE A PERICIA'),
    ]



# Sem cobranca de audiencia no previdenciario (a cobranca por audiencia era de clientes empresa do PAB).
# Funcao mantida para a assinatura: sempre (None, None).
COBRANCA_AUDIENCIA = {}


def cobranca_da_audiencia(cliente):
    return None, None


def _compromisso(intimacao):
    """Data, hora, especie e modalidade da audiencia ou da pericia, lidos do texto (compromisso.py)."""
    if isinstance(intimacao.get('compromisso'), dict):
        return intimacao['compromisso']
    try:
        from .controladoria_motor import compromisso as CP
        r = CP.extrair(intimacao.get('texto') or '', intimacao.get('orgao') or '', intimacao.get('resumo') or '')
        return r if (r or {}).get('tem') else {}
    except Exception:
        return {}


def etapas_do_roteiro(evento, dia_evento, hoje, uf='', n0=1, subtipo=None):
    """Roteiro da audiencia ou da sustentacao oral: ao tratar a
    publicacao, o operacional monta o roteiro, entrega para a Dra. Faya estudar com os
    pontos de atencao, e a tarefa dela nasce no sistema e na agenda juntas."""
    dia_evento = _data(dia_evento)
    piso = FER.proximo_dia_util(hoje, uf)
    estudo = FER.ajustar_cadeia_ferias([uteis_antes(dia_evento, 3, uf)], dia_evento, piso=piso)[0] if dia_evento else piso
    fatal = dia_evento.isoformat() if dia_evento else None
    quando = _br(dia_evento) if dia_evento else 'data a conferir na Agenda'
    if evento == 'sustentacao':
        oque = ('roteiro da sustentacao oral da sessao de %s: teses na ordem de forca, pontos do acordao ou da sentenca '
                'e do recurso, o que a outra parte sustenta, precedentes e a divisao do tempo' % quando)
        rot = 'ROTEIRO DA SUSTENTACAO ORAL'
    else:
        oque = ('roteiro da audiencia%s de %s: pontos controvertidos, prova de cada pedido, perguntas para o depoimento '
                'da outra parte e para cada testemunha, e a margem de acordo'
                % ((' ' + subtipo) if subtipo else '', quando))
        rot = 'ROTEIRO DA AUDIENCIA'
    return [
        _etapa(n0, 'ROTEIRO', 'João', hoje,
               'Montar o %s a partir dos autos, subir em ATOS INTERNOS e deixar o link nesta tarefa, apontando os pontos '
               'em que a Dra. Faya deve ter atencao.' % oque,
               prazo_fatal=fatal, rotulo=rot, evento=evento),
        _etapa(n0 + 1, 'ESTUDAR ROTEIRO', 'Dra. Faya', estudo,
               'Estudar o %s que o Joao Vitor montou (o link e os pontos de atencao entram aqui embaixo) e ajustar o que '
               'for preciso antes do dia. Esta tarefa tambem esta na agenda.' % rot.lower(),
               prazo_fatal=fatal, rotulo='ESTUDAR O ' + rot),
    ]


def etapas_da_sustentacao(comp, hoje, uf=''):
    """Sessao de julgamento em pauta: inscricao (Dra. Faya, se formos sustentar),
    roteiro pela automacao e estudo da Dra. Faya. O cliente nao comparece."""
    dia = _data((comp or {}).get('data'))
    quando = _br(dia) if dia else 'data a conferir na Agenda'
    etapas = [_etapa(1, 'INSCRICAO SUSTENTACAO ORAL', 'Dra. Faya', hoje,
                     'Sessao de julgamento em %s. Se formos sustentar: inscrever no prazo do proprio tribunal (regimento) '
                     'e cadastrar a sessao na Agenda. O cliente nao comparece e so e avisado do resultado. Nao vamos '
                     'sustentar: tire as etapas do roteiro no fechamento.' % quando,
                     prazo_fatal=dia.isoformat() if dia else None, condicional=True,
                     rotulo='INSCRICAO PARA SUSTENTACAO ORAL')]
    etapas.extend(etapas_do_roteiro('sustentacao', dia, hoje, uf, 2))
    return etapas


def etapas_da_audiencia(cliente, conf, comp, hoje, uf=''):
    """Audiencia (instrucao, una ou conciliacao, em regra no JEF e na Justica Federal): quem comunica a cliente e a
    operacional (WhatsApp do escritorio); a Dra. Faya fiscaliza a comunicacao e as devolutivas; o roteiro sai para
    o estudo dela. Testemunhas: a cliente repassa o rol e a operacional registra o que cada uma prova."""
    conf, comp = conf or {}, comp or {}
    sub = conf.get('subtipo') or _norm(comp.get('especie')).lower() or None
    mod = conf.get('modalidade') or comp.get('modalidade') or None
    dia_aud = _data(comp.get('data'))
    quando = ('%s%s' % (_br(dia_aud), (' as ' + str(comp.get('hora'))) if comp.get('hora') else '')) if dia_aud \
        else 'data a conferir na Agenda'
    tem_testemunha = sub in ('una', 'instrucao')
    fatal = dia_aud.isoformat() if dia_aud else None
    etapas = [
        _etapa(1, 'COMUNICAR CLIENTE AUDIENCIA', _OPERACIONAL['nome'], hoje,
               'Comunicar a cliente, pelo WhatsApp do escritorio, a audiencia%s de %s%s: local ou link, orientacoes e, '
               'se for o caso, pedido do rol de testemunhas (nome e o que cada uma prova). Registrar a comunicacao no '
               'caso. Cliente de parceiro nao recebe direto: vai pelo parceiro.'
               % ((' ' + sub) if sub else '', quando, (', ' + mod) if mod else ''),
               prazo_fatal=fatal, rotulo='COMUNICAR A CLIENTE SOBRE A AUDIENCIA'),
        _etapa(2, TT.ACOMPANHAMENTO, 'Dra. Faya', FER.proximo_dia_util(hoje, uf),
               'Conferir se a comunicacao saiu certa (data, hora, modalidade, link ou endereco) e se a cliente confirmou '
               'presenca%s. Concluir quando as devolutivas estiverem completas.'
               % (' e mandou o rol de testemunhas' if tem_testemunha else ''),
               prazo_fatal=fatal, rotulo='FISCALIZAR A COMUNICACAO DA AUDIENCIA DE %s' % quando),
    ]
    etapas.extend(etapas_do_roteiro('audiencia', dia_aud, hoje, uf, 3, sub))
    return etapas


def _texto_do_item(it, nivel=0):
    """Todo texto de um item dos autos do SYNC (documento, movimento), ate 2 niveis."""
    if isinstance(it, dict) and nivel < 3:
        return ' '.join(_texto_do_item(v, nivel + 1) for v in it.values())
    if isinstance(it, (list, tuple)) and nivel < 3:
        return ' '.join(_texto_do_item(v, nivel + 1) for v in it)
    return str(it) if isinstance(it, str) else ''


def alvara_nos_autos(itens, desde=None):
    """Varre os autos (lista do SYNC) atras de alvara, mandado de levantamento,
    oficio ou comprovante de transferencia juntado a partir de `desde`. So le."""
    out = []
    for it in itens or []:
        if not isinstance(it, dict):
            continue
        texto = _texto_do_item(it)
        if not _ALVARA.search(_norm(texto)):
            continue
        data = ''
        for k in ('data', 'data_juntada', 'data_hora', 'criado_em'):
            if it.get(k):
                data = str(it[k])[:10]
                break
        if desde and data and data < str(desde)[:10]:
            continue
        out.append({'data': data, 'nome': re.sub(r'\s+', ' ', texto).strip()[:160], 'id': it.get('id')})
    return out


# O que o INSS e o juizo decidem -> o ato da cadeia. Sentenca vira recurso inominado (JEF / Turma Recursal) ou apelacao
# (vara federal); acordao vira pedido de uniformizacao (TNU) ou recurso especial (STJ), conforme a origem.
_JEF = re.compile(r'JUIZADO|\bJEF\b|TURMA RECURSAL|TURMAS RECURSAIS')
_PERICIA_DESIGNADA = re.compile(r'(DESIGN|MARCA|AGEND)\w*\s.{0,60}PERICIA|PERICIA.{0,60}(DESIGNAD|MARCAD|AGENDAD)')
_LAUDO_NA_PUBLICACAO = re.compile(r'(MANIFESTA\w*|IMPUGNA\w*|VISTA)\s.{0,30}LAUDO')
_QUESITOS_NA_PUBLICACAO = re.compile(r'QUESITOS?')


def ato_da_decisao(ato, falado, tem_prazo):
    """Ato efetivo da cadeia: a decisao que chegou vira o recurso ou a peca que cabe."""
    a = _norm(ato)
    if re.fullmatch(r'(SENTENCA|SENTENCA DE MERITO|SENTENCA HOMOLOGATORIA)', a):
        return 'RECURSO INOMINADO' if _JEF.search(falado) else 'APELACAO'
    if a.startswith('ACORDAO'):
        return 'PEDIDO DE UNIFORMIZACAO (TNU)' if _JEF.search(falado) else 'RECURSO ESPECIAL (STJ)'
    if 'EXIGENCIA' in a or (not a and 'EXIGENCIA' in falado):
        return 'CUMPRIMENTO DE EXIGENCIA'
    if 'INDEFERIMENTO' in a or (not a and 'INDEFERIMENTO' in falado):
        return 'RECURSO AO CRPS'
    if 'LAUDO' in a or (tem_prazo and _LAUDO_NA_PUBLICACAO.search(falado)):
        return 'IMPUGNACAO DE LAUDO'
    if 'QUESITO' in a:
        return 'QUESITOS'
    return ato


def cadeia_para(motor, intimacao, hoje=None, uf=''):
    """Monta as etapas que o fechamento cadastra para UMA intimacao (previdenciario).

    motor: a ficha do motor como o router grava no cache (ato, trilha, titularidade, vencimento,
           prazo_fatal_interno, prazos, responsavel, conferencia{providencia, quem, tarefas_sugeridas,
           vigiar_em, transito_em}, parceiro, cliente, parte_adversa, sigiloso...).
    Devolve {'etapas': [...], 'pf': {...}|None, 'pf_paralelo': {...}|None,
             'motivo_sem_cadeia': str|None, 'familia': str}.
    """
    hoje = hoje or dt.date.today()
    m = motor or {}
    conf = m.get('conferencia') or {}
    ato = _norm(m.get('ato'))
    trilha = _norm(m.get('trilha'))
    tit = _norm(m.get('titularidade'))
    venc = _data(m.get('vencimento'))
    interno = _data(m.get('prazo_fatal_interno')) or (FER.prazo_interno(venc, 2) if venc else None)
    processo = intimacao.get('processo') or ''
    produtor = quem(m.get('responsavel')) or _OPERACIONAL
    # quem redige e a operacional; a revisora so revisa e assina
    if produtor['id'] in (REVISORA_ID, AUTOMACAO_ID):
        produtor = _OPERACIONAL
    parceiro = m.get('parceiro') or {}
    etapas = []

    def pf_de(dia, ato_pf=None, v=None, sufixo=''):
        return {'ato': ato_pf or ato, 'data': dia.isoformat(), 'vencimento': (v or venc).isoformat() if (v or venc) else None,
                'cliente': m.get('cliente') or '', 'parte_adversa': m.get('parte_adversa') or '',
                'processo': processo, 'marcador': 'intim:%d%s' % (int(intimacao['id']), sufixo)}

    def saida(familia, pf=None, sem=None, pf_paralelo=None):
        # audiencia designada junto com outro prazo: as etapas da audiencia entram DEPOIS das do prazo, renumeradas
        aud = m.get('audiencia') or {}
        if aud.get('data') and 'AUDIENCIA' not in ato and familia not in ('sigilo', 'duplicada'):
            try:
                from .controladoria_motor import conferencia as CF
                conf_aud = CF._pop18(CF._norm(intimacao.get('texto') or ''))
            except Exception:
                conf_aud = {}
            base = len(etapas)
            for e in etapas_da_audiencia(m.get('cliente') or intimacao.get('cliente'), conf_aud, dict(aud, tem=True), hoje, uf):
                e['etapa'] = int(e.get('etapa') or 0) + base
                etapas.append(e)
            if base == 0:
                familia, sem = 'audiencia', None
        return {'etapas': etapas, 'pf': pf, 'pf_paralelo': pf_paralelo, 'familia': familia, 'motivo_sem_cadeia': sem}

    falado = _norm(' '.join(str(x or '') for x in (m.get('ato'), conf.get('providencia'), intimacao.get('resumo'),
                                                    intimacao.get('texto'))))

    if m.get('sigiloso'):
        return saida('sigilo', sem='Processo sigiloso: o teor nao vem pelo DJEN. Conferir nos autos e cadastrar a mao.')

    # 1) Processo de parceiro (carteira da parceira, ou encaminhado): so comunicar, uma tarefa, sem cadeia nossa.
    if m.get('carteira') == 'parceira':
        etapas.append(_etapa(1, COMUNICAR_PARCEIRA, QUEM_COMUNICA_PARCEIRA, FER.proximo_dia_util(hoje, uf, incluir_hoje=True),
                             'Comunicar o parceiro da publicacao (%s) no processo %s, pelo botao "Comunicar a parceira" da '
                             'intimacao: a mensagem leva o teor, o prazo fatal (preenchido no envio) e o interno, e pede a '
                             'confirmacao do recebimento. Concluir so com a confirmacao dele.%s'
                             % (ato.title(), processo, (' Fatal interno %s.' % _br(interno)) if interno else ''),
                             prazo_fatal=venc.isoformat() if venc else None,
                             rotulo='COMUNICAR A PARCEIRA: ' + ato.title()))
        return saida('parceira', pf=pf_de(interno) if (venc and interno) else None)
    if parceiro and _norm(parceiro.get('modo')) == 'ENCAMINHAR':
        nome_p = parceiro.get('nome') or 'parceiro'
        etapas.append(_etapa(1, INFORMAR_PARCEIRO, 'Dra. Faya', FER.proximo_dia_util(hoje, uf, incluir_hoje=True),
                             'Informar %s da publicacao (%s) no processo %s, pelo botao "Atualizar o parceiro" da intimacao '
                             '(WhatsApp e e-mail, so no clique): a mensagem leva o teor e o prazo fatal interno do escritorio, '
                             'nunca o processual. A tarefa conclui sozinha quando a mensagem sai.%s %s'
                             % (nome_p, ato.title(), processo, (' Fatal interno %s.' % _br(interno)) if interno else '',
                                conf.get('providencia') or ''),
                             prazo_fatal=venc.isoformat() if venc else None, rotulo='INFORMAR O PARCEIRO: ' + nome_p))
        return saida('parceiro', pf=pf_de(interno) if (venc and interno) else None)

    # 2) Decidimos nao recorrer: ciencia e verificacao, no dia util seguinte ao fim do prazo, de que a parte
    #    contraria nao recorreu (se recorreu, nascem as contrarrazoes).
    if _norm(m.get('decisao_recurso')) == 'NAO_RECORRER':
        dia = uteis_depois(venc, 1, uf) if venc else FER.proximo_dia_util(hoje, uf)
        etapas.append(_etapa(1, VERIFICAR_RECURSO, 'Dra. Faya', max(dia, hoje),
                             'Decidimos nao recorrer de %s. Conferir nos autos se a parte contraria recorreu: recorreu, abrir as '
                             'contrarrazoes; nao recorreu, registrar o transito e avisar a cliente.' % (ato.title() or 'a decisao'),
                             rotulo='VERIFICAR SE A PARTE CONTRARIA RECORREU'))
        return saida('nao_recorrer')

    # 3) Prazo da outra parte com vigia do transito: ACOMPANHAMENTO na data do vigia
    if conf.get('vigiar_em') or conf.get('transito_em'):
        for i, t in enumerate(conf.get('tarefas_sugeridas') or [], 1):
            dia = _data(t.get('vencimento_interno') or t.get('vencimento')) or hoje
            etapas.append(_etapa(i, t.get('tipo') or TT.ACOMPANHAMENTO, t.get('para') or 'Dra. Faya',
                                 max(dia, hoje), t.get('texto') or '', condicional=bool(t.get('condicional')),
                                 prazo_fatal=t.get('vencimento')))
        if not etapas:
            dia = _data(conf.get('vigiar_em') or conf.get('transito_em')) or hoje
            etapas.append(_etapa(1, TT.ACOMPANHAMENTO, 'Dra. Faya', max(dia, hoje),
                                 'Conferir nos autos se a parte contraria peticionou; nao havendo, o transito se consolida.'))
        return saida('vigia')

    # 4) Audiencia e pericia vem antes da ciencia: a publicacao nao tem prazo de peca, mas tem providencia.
    if 'AUDIENCIA' in ato:
        etapas.extend(etapas_da_audiencia(m.get('cliente') or intimacao.get('cliente'), conf, _compromisso(intimacao), hoje, uf))
        return saida('audiencia')
    if 'PERICIA' in ato or (not venc and _PERICIA_DESIGNADA.search(falado)):
        comp = dict(_compromisso(intimacao) or {})
        if not _data(comp.get('data')):
            # o leitor de compromisso nao pega toda pericia: a data vem da frase "pericia ... dd/mm/aaaa"
            mdat = re.search(r'PERICIA.{0,160}?(\d{2}/\d{2}/\d{4})', falado)
            if mdat:
                comp['data'] = dt.datetime.strptime(mdat.group(1), '%d/%m/%Y').date().isoformat()
        dia_p = _data(comp.get('data'))
        etapas.extend(etapas_da_pericia(comp, hoje, uf))
        if not dia_p:
            return saida('pericia', sem='Pericia sem data no texto: cadastrar a data na Agenda; as etapas ficam para hoje.')
        return saida('pericia', pf=pf_de(dia_p))
    if (('PAUTA' in ato or 'JULGAMENTO' in ato or 'SUSTENTACAO' in ato or _PAUTA.search(falado))
            and not m.get('copia_de_adverso') and not venc):
        etapas.extend(etapas_da_sustentacao(_compromisso(intimacao), hoje, uf))
        return saida('sustentacao')

    # 5) RPV expedida, precatorio ou pagamento liberado, sem prazo nosso: acompanhar o pagamento e lancar a receita.
    if _ALVARA.search(falado) and not venc and tit != 'CONTRARIA' and not m.get('copia_de_adverso'):
        etapas.extend(etapas_do_alvara(hoje, 'publicacao de %s' % (_br(intimacao.get('data')) or 'hoje'), uf,
                                       valores=m.get('valores_citados')))
        return saida('rpv')

    # 6) Nada a fazer: ciencia, copia da contraria, prazo so deles
    if tit == 'CONTRARIA' or trilha == 'CIENCIA' or (not venc and trilha not in ('PECA', 'MEIO')):
        sug = m.get('sugestao_conclusao') or {}
        return saida('ciencia', sem=sug.get('texto') or 'Sem prazo nosso: concluir a intimacao (ciencia).')

    # 7) A conferencia ja trouxe as tarefas (pagamento em execucao e afins)
    if conf.get('tarefas_sugeridas'):
        for i, t in enumerate(conf['tarefas_sugeridas'], 1):
            dia = _data(t.get('vencimento_interno') or t.get('vencimento')) or (interno or hoje)
            etapas.append(_etapa(i, t.get('tipo') or TT.PETICAO_DE_MEIO, t.get('para') or 'Dra. Faya',
                                 max(dia, hoje), t.get('texto') or '', prazo_fatal=(venc.isoformat() if venc else None)))
        return saida('sugeridas', pf=pf_de(interno) if (venc and interno) else None)

    # 8) Sem data mas e nosso (teor fora do DJEN, decisao sem teor): conferir nos autos
    if not venc or not interno:
        etapas.append(_etapa(1, TT.DILIGENCIA, 'Dra. Faya', hoje,
                             'Conferir o teor nos autos e cadastrar o prazo, se houver. %s' % (conf.get('providencia') or '')))
        return saida('conferir')

    # 9) Decisao monocratica de relator abre analise com prazo de cautela
    if ato == 'ANALISE DE DECISAO MONOCRATICA':
        etapas.append(_etapa(1, TT.ANALISE, 'Dra. Faya', hoje,
                             'Decidir sobre a decisao monocratica: cabe agravo interno, embargos de declaracao ou nada? '
                             'Prazo de cautela com fatal interno %s. Registre a decisao nesta tarefa.' % _br(interno),
                             prazo_fatal=venc.isoformat(), rotulo='ANALISE DA DECISAO MONOCRATICA'))
        etapas.append(_etapa(2, VALIDAR_ANALISE, 'Dra. Faya', interno,
                             'Validar a decisao sobre a monocratica: agravo interno, embargos ou ciencia. Cabendo peca, '
                             'abrir pela intimacao (Gerar peca).', prazo_fatal=venc.isoformat(),
                             rotulo='DECIDIR SOBRE A DECISAO MONOCRATICA'))
        return saida('monocratica', pf=pf_de(interno))

    # 10) MEIO com prazo: a operacional escreve a peticao de meio, a revisora revisa e a operacional protocola.
    #     Guia e custas (preparo, deposito) seguem direto para o protocolo.
    if trilha == 'MEIO' or _MEIO_FLAVIA.search(ato):
        tipo1 = TT.EMITIR_GUIA if re.search(r'CUSTAS|GUIA|DEPOSITO|PREPARO', ato) else TT.PETICAO_DE_MEIO
        if tipo1 == TT.PETICAO_DE_MEIO:
            d1, d_rev_meio, d_prot_meio = FER.ajustar_cadeia_ferias(
                [uteis_antes(interno, 2, uf), uteis_antes(interno, 1, uf), interno], venc, piso=hoje)
            etapas.append(_etapa(1, tipo1, _OPERACIONAL['nome'], d1, conf.get('providencia') or ato.title(), prazo_fatal=venc.isoformat()))
            etapas.append(_etapa(2, TT.REVISAO, 'Dra. Faya', d_rev_meio,
                                 'Revisar a peticao de meio (link na tarefa anterior) e assinar.', prazo_fatal=venc.isoformat(),
                                 rotulo='REVISAO DA PETICAO DE MEIO'))
            etapas.append(_etapa(3, TT.PROTOCOLO, _OPERACIONAL['nome'], d_prot_meio,
                                 'Protocolo no fatal interno %s.' % _br(interno), prazo_fatal=venc.isoformat()))
            return saida('meio', pf=pf_de(interno))
        d1, d_prot_meio = FER.ajustar_cadeia_ferias([uteis_antes(interno, 1, uf), interno], venc, piso=hoje)
        etapas.append(_etapa(1, tipo1, _OPERACIONAL['nome'], d1, conf.get('providencia') or ato.title(), prazo_fatal=venc.isoformat()))
        etapas.append(_etapa(2, TT.PROTOCOLO, _OPERACIONAL['nome'], d_prot_meio,
                             'Protocolo no fatal interno %s.' % _br(interno), prazo_fatal=venc.isoformat()))
        return saida('meio', pf=pf_de(interno))

    # 11) PECA com prazo nosso: o criterio unico. Nos recursos, a cadeia e datada pelo prazo mais curto
    #     (embargos de declaracao em paralelo), que e o que nao perdoa.
    ato_eff = ato_da_decisao(ato, falado, True)
    quem_produz = produtor['nome']
    venc_c, interno_c, nota, pf_par = venc, interno, '', None
    if precisa_estrategia(ato_eff):
        for p in (m.get('prazos') or []):
            v, i = _data(p.get('vencimento')), _data(p.get('prazo_fatal_interno'))
            if p.get('paralelo') and v and v < venc_c:
                venc_c, interno_c = v, i or FER.prazo_interno(v, 2)
        if venc_c != venc:
            nota = ('Datas pelo prazo mais curto (embargos de declaracao, fatal interno %s); se o recurso for direto, o '
                    'fatal interno e %s.' % (_br(interno_c), _br(interno)))
            pf_par = pf_de(interno_c, 'EMBARGOS DE DECLARACAO', venc_c, ':ed')
    etapas.extend(etapas_da_peca(ato_eff, quem_produz, venc_c, interno_c, hoje, uf, conf.get('providencia') or '',
                                 nota=nota, polo=_norm(m.get('nosso_polo')).lower() or None,
                                 tipo_peca=tipo_da_peca(ato_eff)))
    return saida('peca', pf=pf_de(interno), pf_paralelo=pf_par)


# ---------------------------------------------------------------------------
# Banco
# ---------------------------------------------------------------------------

def _con(db=None):
    c = sqlite3.connect(db or _DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')
    return c


def garantir(c):
    cols = {r[1] for r in c.execute('PRAGMA table_info(tarefas)')}
    for nome, tipo in (('cadeia', 'TEXT'), ('etapa', 'INTEGER')):
        if nome not in cols:
            c.execute('ALTER TABLE tarefas ADD COLUMN %s %s' % (nome, tipo))
    c.execute('CREATE INDEX IF NOT EXISTS ix_tarefa_cadeia ON tarefas(cadeia, etapa)')
    c.execute('''CREATE TABLE IF NOT EXISTS revisao_fila (
                   id INTEGER PRIMARY KEY AUTOINCREMENT, tarefa_id INTEGER NOT NULL, tarefa_peca_id INTEGER,
                   intimacao_id INTEGER, processo_numero TEXT, skill TEXT, links TEXT,
                   status TEXT DEFAULT 'aguardando', resultado TEXT, criado_em REAL, iniciado_em REAL,
                   terminado_em REAL)''')
    # a ficha da intimacao por cadeia: a intimacao some do cache dias depois de tratada e o
    # vigia do João precisa de ato, prazos, partes e o texto da publicacao (06/10/2026)
    c.execute('''CREATE TABLE IF NOT EXISTS motor_fichas (
                   cadeia TEXT PRIMARY KEY, ficha TEXT, criado_em REAL)''')
    # modo 'analise' = estrategia do recurso; 'v1' = primeira versao da peca
    c.execute('''CREATE TABLE IF NOT EXISTS producao_fila (
                   id INTEGER PRIMARY KEY AUTOINCREMENT, tarefa_id INTEGER NOT NULL, intimacao_id INTEGER,
                   processo_numero TEXT, skill TEXT, status TEXT DEFAULT 'aguardando', resultado TEXT,
                   criado_em REAL, iniciado_em REAL, terminado_em REAL, modo TEXT DEFAULT 'v1')''')
    if 'modo' not in {r[1] for r in c.execute('PRAGMA table_info(producao_fila)')}:
        c.execute("ALTER TABLE producao_fila ADD COLUMN modo TEXT DEFAULT 'v1'")
    # PF da cadeia, para marcar [ok] no protocolo (vale para 'intim:' e 'tarefa:')
    c.execute('''CREATE TABLE IF NOT EXISTS motor_pf (
                   cadeia TEXT PRIMARY KEY, evento_id TEXT, link TEXT, data TEXT, criado_em REAL)''')
    garantir_historico(c)
    c.execute('''CREATE TABLE IF NOT EXISTS sync_intim_agenda (
                   id INTEGER PRIMARY KEY, evento_id TEXT, link TEXT, data TEXT,
                   titulo TEXT, por TEXT, espelho_outlook INTEGER, criado_em REAL)''')


def garantir_historico(c):
    """Unica definicao de jur_historico (fase 2, T5, 03/11/2026). IF NOT EXISTS: banco que ja tem a tabela
    (com entidade_id INTEGER) segue como esta, sem migrar; o SQLite guarda texto de CNJ do mesmo jeito."""
    c.execute('''CREATE TABLE IF NOT EXISTS jur_historico (
                   id INTEGER PRIMARY KEY AUTOINCREMENT, entidade TEXT, entidade_id TEXT,
                   acao TEXT, detalhe TEXT, por TEXT, em REAL)''')


def historico(c, entidade, entidade_id, acao, detalhe, por):
    garantir_historico(c)
    c.execute('INSERT INTO jur_historico (entidade, entidade_id, acao, detalhe, por, em) VALUES (?,?,?,?,?,?)',
              (entidade, str(entidade_id), acao, (detalhe or '')[:2000], por, time.time()))


def ja_cadastrado(c, intimacao_id, processo=None):
    """O que ja existe para esta intimacao: tarefas do motor/da tela e o evento do PF."""
    garantir(c)
    ref = str(int(intimacao_id))
    tarefas = [dict(r) for r in c.execute(
        "SELECT id, tipo, titulo, status, data, prazo_interno, etapa, origem FROM tarefas "
        "WHERE origem IN ('motor','intimacao') AND (origem_ref=? OR origem_ref LIKE ?) ORDER BY etapa, id", (ref, ref + ':e%'))]
    ev = c.execute('SELECT evento_id, link, data FROM sync_intim_agenda WHERE id=?', (int(intimacao_id),)).fetchone()
    return {'tarefas': tarefas, 'pf': dict(ev) if ev and ev['evento_id'] else None}


def _responsaveis_de(texto):
    out = []
    for parte in re.split(r'[,;/]| e ', str(texto or '')):
        q = quem(parte)
        if q and q['id'] not in [x['id'] for x in out]:
            out.append(q)
    return out


def _responsaveis_por_id(c, ids):
    """Na conferencia a pessoa ESCOLHE quem faz na lista da equipe (antes digitava, e um
    nome fora da EQUIPE, como a equipe, caia na Dra. Faya). Id > 0 = usuarios; id < 0 = parceiro (-id)."""
    out = []
    for v in ids or []:
        try:
            i = int(v)
        except (TypeError, ValueError):
            continue
        if not i or i in [x['id'] for x in out]:
            continue
        try:
            if i > 0:
                r = c.execute('SELECT id, nome FROM usuarios WHERE id=?', (i,)).fetchone()
                if r:
                    out.append({'id': r[0], 'nome': r[1]})
            else:
                r = c.execute('SELECT nome FROM tarefa_parceiros WHERE id=?', (-i,)).fetchone()
                if r:
                    out.append({'id': i, 'nome': r[0]})
        except Exception:
            continue
    return out


def _na_fila(c, tarefa_id, modo):
    return c.execute('SELECT 1 FROM producao_fila WHERE tarefa_id=? AND modo=?', (tarefa_id, modo)).fetchone()


def cadastrar(c, intimacao, motor, etapas, por, criar_pf=True, agenda=None, uf='', observacao='', data_pf=None,
              motivo_pf=''):
    """Grava as etapas escolhidas na tela como tarefas, o PF e os compromissos.

    `etapas`: lista no formato de cadeia_para (a tela pode ter tirado ou
    trocado responsavel/data). `agenda`: modulo agenda_google ja importado, ou
    None para nao tocar na agenda (testes). Devolve o relatorio do que fez.
    Nao marca a intimacao como tratada: isso e o router, depois de gravar.
    """
    garantir(c)
    iid = int(intimacao['id'])
    ref = str(iid)
    cadeia = 'intim:%s' % ref
    processo = intimacao.get('processo') or ''
    m = motor or {}
    agora = time.time()
    feitas, puladas, avisos = [], [], []
    cliente = (m.get('cliente') or intimacao.get('cliente') or '').strip()
    adversa = (m.get('parte_adversa') or '').strip()
    partes = ('%s x %s' % (cliente, adversa)).strip(' x') if (cliente or adversa) else ''
    c.execute('INSERT OR REPLACE INTO motor_fichas (cadeia, ficha, criado_em) VALUES (?,?,?)', (cadeia, json.dumps({
        'processo': processo, 'tribunal': intimacao.get('tribunal'), 'cliente': cliente, 'parte_adversa': adversa,
        'ato': m.get('ato'), 'titularidade': m.get('titularidade'), 'vencimento': m.get('vencimento'),
        'prazo_fatal_interno': m.get('prazo_fatal_interno'), 'prazos': m.get('prazos'),
        'providencia': (m.get('conferencia') or {}).get('providencia'),
        'publicacao': str(intimacao.get('texto') or intimacao.get('resumo') or '')[:6000]}, ensure_ascii=False), agora))
    etapas = sorted(etapas, key=lambda x: int(x.get('etapa') or 0))
    # ha etapa antes da redacao: porta de pessoa (contador) ou a ANALISE do João, que ja redige
    tem_estrategia = any(_norm(x.get('tipo')) in _PORTAS + (TT.ANALISE,) for x in etapas)
    primeira = int(etapas[0].get('etapa') or 0) if etapas else 0
    # a conferencia pode ter o mesmo tipo duas vezes (duas peticoes, por exemplo);
    # tipo repetido na lista e conferido por tipo E etapa, para a segunda nao ser "pulada"
    _vezes = {}
    for _x in etapas:
        _t = _norm(_x.get('tipo'))
        _vezes[_t] = _vezes.get(_t, 0) + 1
    _vistos = set()

    for e in etapas:
        tipo = _norm(e.get('tipo'))
        if e.get('aviso') and e['aviso'] not in avisos:
            avisos.append(e['aviso'])
        rotulo = e.get('rotulo') or tipo
        titulo = ('%s - %s' % (rotulo, partes)) if partes else rotulo
        if processo:
            titulo += ' - ' + processo
        # o indice unico e origem+origem_ref+tipo: a 1a vez do tipo usa a intimacao; as seguintes, '<intimacao>:e<etapa>'
        # (a mesma marca que ja_cadastrado procura)
        ref_t = ('%s:e%s' % (ref, int(e.get('etapa') or 0))) if (_vezes.get(tipo, 0) > 1 and tipo in _vistos) else ref
        _vistos.add(tipo)
        existe = c.execute("SELECT id FROM tarefas WHERE origem='motor' AND origem_ref=? AND tipo=?",
                           (ref_t, tipo)).fetchone()
        if existe:
            puladas.append({'tipo': tipo, 'id': existe['id'], 'motivo': 'ja existia'})
            continue
        responsaveis = _responsaveis_por_id(c, e.get('para_ids')) or _responsaveis_de(e.get('para'))
        if not responsaveis:
            avisos.append('etapa %s sem responsavel reconhecido (%s): ficou com a Dra. Faya' % (e.get('etapa'), e.get('para')))
            responsaveis = [quem('Dra. Faya')]
        data = _data(e.get('data')) or dt.date.today()
        descricao = (e.get('texto') or '').strip()
        descricao += '\n\nEtapa %s da cadeia %s (intimacao %s). Processo: %s' % (
            e.get('etapa'), cadeia, ref, processo or 'sem numero')
        # o que a pessoa escreveu na conferencia vai para quem executa, com o nome dela
        if str(e.get('obs') or '').strip():
            descricao += '\n\nOBSERVACAO DA CONFERENCIA (%s): %s' % (por, str(e['obs']).strip()[:1500])
        if str(observacao or '').strip():
            descricao += '\n\nOBSERVACAO GERAL DA CONFERENCIA (%s): %s' % (por, str(observacao).strip()[:1500])
        if e.get('skill'):
            descricao += '\nSkill da revisao: %s' % e['skill']
        if e.get('skill_producao'):
            descricao += '\nSkill da primeira versao: %s' % e['skill_producao']
        if e.get('skill_analise'):
            descricao += '\nSkills da analise: %s' % e['skill_analise']
        prioridade = 'importante' if int(e.get('etapa') or 0) == primeira else 'normal'
        cur = c.execute(
            "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, "
            "prazo_fatal, prazo_interno, trilha, prioridade, status, origem, origem_ref, criado_por, "
            "criado_em, atualizado_em, cadeia, etapa) VALUES (?,?,?,?,?,?,?,?,?,?,?,'aberta','motor',?,?,?,?,?,?)",
            (tipo, titulo, descricao, processo or None, cliente or None, adversa or None, data.isoformat(),
             e.get('prazo_fatal') or m.get('vencimento'), data.isoformat(), m.get('trilha'), prioridade, ref_t,
             por, agora, agora, cadeia, int(e.get('etapa') or 0)))
        tid = cur.lastrowid
        for r in responsaveis:
            c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                      'VALUES (?,?,?,?,0)', (tid, r['id'], r['nome'], 1 if prioridade == 'importante' else 0))
        _por_plantao(c, tid, tipo)
        historico(c, 'tarefa', tid, 'criada', 'fechamento da intimacao %s, etapa %s (%s) para %s'
                  % (ref, e.get('etapa'), tipo, ', '.join(r['nome'] for r in responsaveis)), por)
        # filas da automacao: a analise entra ja; a v1 entra ja quando nao ha
        # estrategia a validar antes (nos recursos, so depois da ESTRATEGIA)
        na_fila = None
        if tipo == TT.ANALISE:
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'analise')", (tid, iid, processo or None, e.get('skill_analise'), 'aguardando', agora))
            na_fila = 'analise'
        elif tipo == 'CALCULO DE HONORARIOS':
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'honorarios')", (tid, iid, processo or None, 'calculo-honorarios', 'aguardando', agora))
            na_fila = 'honorarios'
        elif tipo == 'COMUNICAR CLIENTE AUDIENCIA':
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'pop18')", (tid, iid, processo or None, 'pop-18-audiencia', 'aguardando', agora))
            na_fila = 'pop18'
        elif tipo == 'RECADO PARA PARCEIRO' and any(r['id'] == AUTOMACAO_ID for r in responsaveis):
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'parceiro')", (tid, iid, processo or None, 'encaminhar-ao-parceiro', 'aguardando', agora))
            na_fila = 'parceiro'
        elif tipo == 'ROTEIRO':
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'roteiro')", (tid, iid, processo or None,
                                                         'roteiro-%s' % (e.get('evento') or 'audiencia'), 'aguardando', agora))
            na_fila = 'roteiro'
        elif e.get('skill_producao') and not tem_estrategia:
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'v1')", (tid, iid, processo or None, e['skill_producao'], 'aguardando', agora))
            na_fila = 'v1'
        feitas.append({'id': tid, 'tipo': tipo, 'etapa': e.get('etapa'), 'data': data.isoformat(),
                       'responsaveis': [r['nome'] for r in responsaveis], 'titulo': titulo,
                       'parceiros': [r for r in responsaveis if r['id'] < 0], 'fila': na_fila})
    c.commit()

    # PF na agenda (marcador intim:<id>) e, nos recursos, o PF do prazo mais curto
    pf_info = None
    # "sempre poder marcar": sem prazo do motor, o PF entra na data que a pessoa informou na tela
    tem_prazo_motor = bool(m.get('prazo_fatal_interno') and m.get('vencimento'))
    if criar_pf and agenda is not None and (tem_prazo_motor or data_pf):
        def marcar(marcador, ato_pf, dia, venc_pf):
            ja = agenda.achar_por_marcador(marcador)
            if ja and (ja.get('extendedProperties') or {}).get('private', {}).get('esc', marcador) == marcador:
                return {'evento_id': ja.get('id'), 'link': ja.get('htmlLink'), 'ja_existia': True}
            titulo_pf = agenda.titulo_pf(ato_pf or 'PRAZO', cliente or 'CLIENTE', adversa or 'PARTE ADVERSA', processo)
            desc = ('PRAZO FATAL INTERNO (data deste evento): %s\nPrazo processual: %s\n%s\nProcesso: %s\n'
                    'Tarefas no Sistema Faya Barreiros: https://sistema.escritorio.adv.br/tarefas'
                    % (_br(dia), _br(venc_pf) or 'nao calculado pelo motor (PF marcado na conferencia)',
                       (m.get('conferencia') or {}).get('providencia') or '', processo))
            ev = agenda.criar_prazo(titulo_pf, str(dia)[:10], desc, agenda.convidados_para(m.get('trilha')), None,
                                    marcador, '', processo)
            return {'evento_id': ev.get('id'), 'link': ev.get('htmlLink'), 'ja_existia': False}
        try:
            # a data do PF pode ter sido corrigida no fechamento, com motivo
            dia_pf = str(data_pf or m['prazo_fatal_interno'])[:10]
            if not tem_prazo_motor:
                historico(c, 'intimacao', iid, 'pf-marcado', 'PF marcado na conferencia em %s por %s (o motor nao calculou '
                          'prazo): %s' % (_br(dia_pf), por, (motivo_pf or '').strip()[:500] or 'sem motivo escrito'), por)
            elif data_pf and dia_pf != str(m['prazo_fatal_interno'])[:10]:
                historico(c, 'intimacao', iid, 'pf-corrigido', 'PF de %s para %s por %s: %s' % (
                    _br(m['prazo_fatal_interno']), _br(dia_pf), por, (motivo_pf or '').strip()[:500]), por)
            pf_info = marcar(cadeia, m.get('ato'), dia_pf, m.get('vencimento'))
            c.execute('INSERT OR REPLACE INTO sync_intim_agenda (id, evento_id, link, data, titulo, por, '
                      'espelho_outlook, criado_em) VALUES (?,?,?,?,?,?,0,?)',
                      (iid, pf_info['evento_id'], pf_info.get('link'), dia_pf,
                       'PF ' + (m.get('ato') or ''), por, agora))
            c.execute('INSERT OR REPLACE INTO motor_pf (cadeia, evento_id, link, data, criado_em) VALUES (?,?,?,?,?)',
                      (cadeia, pf_info['evento_id'], pf_info.get('link'), dia_pf, agora))
            par = cadeia_para(m, intimacao, uf=uf).get('pf_paralelo') if tem_prazo_motor else None
            if par:
                p2 = marcar(par['marcador'], par['ato'], par['data'], par['vencimento'])
                pf_info['paralelo'] = p2
            c.commit()
        except Exception as e:  # a agenda e um extra: a tarefa ja esta gravada
            avisos.append('PF nao foi para a agenda: %s' % str(e)[:160])
    # compromisso de cada etapa na agenda de quem executa (regra do escritorio:
    # toda tarefa aberta tem o seu compromisso). O PROTOCOLO usa o proprio PF e
    # as etapas da automacao nao ocupam a agenda de ninguem.
    if agenda is not None:
        try:
            from . import tarefas_prazo as TP
            for f in feitas:
                if _norm(f['tipo']) == TT.PROTOCOLO:
                    continue
                emails = [r['email'] for r in c.execute(
                    'SELECT u.email FROM tarefa_responsaveis r JOIN usuarios u ON u.id=r.usuario_id '
                    'WHERE r.tarefa_id=? AND r.usuario_id>0 AND r.usuario_id != ?', (f['id'], AUTOMACAO_ID))]
                if not emails:
                    continue
                t = dict(c.execute('SELECT * FROM tarefas WHERE id=?', (f['id'],)).fetchone())
                ev, erro = TP.marcar_na_agenda(t, emails)
                if ev:
                    c.execute('UPDATE tarefas SET evento_id=? WHERE id=?', (ev, f['id']))
                elif erro and erro != 'sem prazo interno':
                    avisos.append('compromisso da etapa %s: %s' % (f['etapa'], erro))
            c.commit()
        except Exception as e:
            avisos.append('compromissos das etapas: %s' % str(e)[:160])
    return {'tarefas': feitas, 'puladas': puladas, 'pf': pf_info, 'avisos': avisos, 'cadeia': cadeia}


# ---------------------------------------------------------------------------
# Passagem de etapa: chamado quando uma tarefa da cadeia e concluida
# ---------------------------------------------------------------------------

def _peca_escolhida(descricao):
    """A linha 'PECA: ...' da tarefa de estrategia, normalizada; None se nao houver."""
    m = re.search(r'^\s*PE[CÇ]A\s*:\s*(.+)$', str(descricao or ''), flags=re.M | re.I)
    return _norm(m.group(1)) if m else None


def ao_concluir(c, tarefa_id, por, agenda=None):
    """Depois que a tarefa foi concluida: deixa a etapa seguinte na vez; valida a
    estrategia e enfileira a redacao; enfileira a revisao final quando a pessoa
    termina a revisao da v1; marca [ok] no PF e abre ATUALIZAR CLIENTE quando o
    PROTOCOLO termina. Nunca conclui nada. Devolve o que fez."""
    garantir(c)
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not t or not t['cadeia'] or t['status'] != 'concluida':
        return None
    t = dict(t)
    tipo_c = _norm(t['tipo'])
    de_intim = t['cadeia'].startswith('intim:')
    iid = t['cadeia'].split(':')[-1]
    ref = iid if de_intim else t['cadeia']           # o origem_ref das tarefas desta cadeia
    feito = {'cadeia': t['cadeia'], 'etapa': t['etapa'], 'proxima': None, 'producao_fila': None,
             'revisao_fila': None, 'pf_ok': None, 'atualizar_cliente': None, 'decisao_advogada': None}
    prox = c.execute("SELECT * FROM tarefas WHERE cadeia=? AND etapa>? AND status='aberta' "
                     "ORDER BY etapa LIMIT 1", (t['cadeia'], int(t['etapa'] or 0))).fetchone()
    agora = time.time()
    if prox:
        prox = dict(prox)
        c.execute("UPDATE tarefas SET prioridade='importante', atualizado_em=? WHERE id=?", (agora, prox['id']))
        c.execute('UPDATE tarefa_responsaveis SET importante=1 WHERE tarefa_id=?', (prox['id'],))
        nomes = ', '.join(r[0] for r in c.execute(
            'SELECT nome FROM tarefa_responsaveis WHERE tarefa_id=?', (prox['id'],)))
        historico(c, 'tarefa', prox['id'], 'na-vez',
                  'etapa %s (%s) concluida por %s; etapa %s (%s) na vez de %s'
                  % (t['etapa'], t['tipo'], por, prox['etapa'], prox['tipo'], nomes), por)
        feito['proxima'] = {'id': prox['id'], 'tipo': prox['tipo'], 'etapa': prox['etapa'], 'responsaveis': nomes}

    # A decisao do recurso (ANALISE da revisora): "PECA: NAO RECORRER" para a cadeia. As etapas seguintes saem da
    # fila (cancelada) e a decisao fica registrada na linha do tempo. Qualquer outra linha PECA: segue a cadeia.
    nao_recorrer = False
    if tipo_c == TT.ANALISE and re.search(r'^\s*PECA\s*:\s*NAO RECORRER', str(t.get('descricao') or ''), flags=re.M | re.I):
        nao_recorrer = True
        seguintes = [r[0] for r in c.execute("SELECT id FROM tarefas WHERE cadeia=? AND etapa>? AND status='aberta'",
                                             (t['cadeia'], int(t['etapa'] or 0)))]
        for sid in seguintes:
            c.execute("UPDATE tarefas SET status='cancelada', atualizado_em=? WHERE id=?", (agora, sid))
        historico(c, 'cadeia', t['cadeia'], 'nao-recorrer', 'decisao da revisora por NAO RECORRER (%s); etapas canceladas: %s'
                  % (por, seguintes), por)
        feito['nao_recorrer'] = seguintes
        feito['proxima'] = None

    # a Dra. Faya validou o que a audiencia gerou: cada providencia que ficou vira tarefa
    if tipo_c == 'VALIDAR PROVIDENCIAS DA AUDIENCIA':
        feito['providencias'] = _abrir_providencias_validadas(c, t, por)

    # a pessoa terminou a revisao da v1: a revisao final da controladoria entra na fila.
    # Vale pelo que vem DEPOIS (a etapa REVISAO), nao pelo tipo da tarefa concluida:
    # nas pecas que nascem de tarefa, a etapa 1 e a propria tarefa cadastrada (tipo da peca).
    if prox and _norm(prox['tipo']) == TT.REVISAO and tipo_c != TT.ANALISE and not nao_recorrer:
        todos = _LINK.findall(t.get('descricao') or '')
        links = [u for u in todos if 'sistema.escritorio.adv.br' not in u]
        if links:
            c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ? WHERE id=?",
                      ('\n\nPeca para revisar: ' + '\n'.join(links), prox['id']))
        ms = re.search(r'Skill da revisao: (\S+)', prox.get('descricao') or '')
        skill = ms.group(1) if ms else skill_de_revisao(t['tipo'])
        c.execute('INSERT INTO revisao_fila (tarefa_id, tarefa_peca_id, intimacao_id, processo_numero, skill, '
                  'links, status, criado_em) VALUES (?,?,?,?,?,?,?,?)',
                  (prox['id'], t['id'], int(iid) if (de_intim and iid.isdigit()) else None, t.get('processo_numero'),
                   skill, json.dumps(links), 'aguardando' if links else 'sem-link', agora))
        feito['revisao_fila'] = {'skill': skill, 'links': links, 'status': 'aguardando' if links else 'sem-link'}

    if tipo_c == TT.PROTOCOLO:
        ev = c.execute('SELECT evento_id FROM motor_pf WHERE cadeia=?', (t['cadeia'],)).fetchone()
        if not ev and de_intim and iid.isdigit():
            ev = c.execute('SELECT evento_id FROM sync_intim_agenda WHERE id=?', (int(iid),)).fetchone()
        if ev and ev['evento_id'] and agenda is not None:
            try:
                agenda.marcar_cumprido(ev['evento_id'], True)
                feito['pf_ok'] = ev['evento_id']
                historico(c, 'cadeia', t['cadeia'], 'pf-ok', 'PF marcado [ok] na agenda apos o protocolo por %s' % por, por)
            except Exception as e:
                feito['pf_ok'] = 'falhou: %s' % str(e)[:120]
        # depois do protocolo: a ATUALIZACAO DO CLIENTE e feita pela automacao 
        # e a Dra. Faya ganha o acompanhamento para fiscalizar se saiu e se saiu certa
        atual = abrir_atualizacao_do_cliente(
            c, t['cadeia'], ref, 'o protocolo de %s' % (t.get('titulo') or 'peca').split(' - ')[0].lower(),
            t.get('processo_numero'), t.get('cliente'), t.get('parte_adversa'), int(t['etapa'] or 0) + 1, por)
        if atual:
            feito['atualizar_cliente'] = atual['atualizar']
            feito['fiscalizar_atualizacao'] = atual['fiscalizar']
    c.commit()
    return feito


# ---------------------------------------------------------------------------
# Peca que nasce de TAREFA cadastrada, e nao de intimacao (replica, impugnacao ao laudo, quesitos)
#
# O prazo dessas pecas vem da ata ou de um despacho, nao da publicacao. A tarefa e cadastrada com o prazo; a
# automacao varre as tarefas, acha a peca a fazer e monta em volta dela a MESMA cadeia de toda peca.
# ---------------------------------------------------------------------------

def varrer_tarefas_para_producao(c, agenda=None, hoje=None, uf=''):
    """Acha tarefa aberta de peca que nasce de tarefa (replica, impugnacao, quesitos) ainda sem cadeia, monta as etapas
    seguintes em volta dela, poe a v1 na fila e marca o PF. So prepara: nao
    produz e nao conclui. Chamado pelo robo das filas a cada rodada."""
    garantir(c)
    hoje = hoje or dt.date.today()
    agora = time.time()
    novas = []
    # so o que nasceu AQUI: tarefa do espelho do ADVBOX ja esta em andamento por la e nao ganha cadeia
    linhas = c.execute("SELECT * FROM tarefas WHERE status='aberta' AND (cadeia IS NULL OR cadeia='') "
                       "AND COALESCE(origem,'') != 'advbox'").fetchall()
    for linha in linhas:
        t = dict(linha)
        tipo = _norm(t['tipo'])
        if not _NASCE_DE_TAREFA.search(tipo) or _na_fila(c, t['id'], 'v1'):
            continue
        cadeia = 'tarefa:%d' % t['id']
        venc = _data(t.get('prazo_fatal')) or _data(t.get('data'))
        interno = _data(t.get('prazo_interno')) if _data(t.get('prazo_fatal')) else None
        if venc and (not interno or interno > venc):
            interno = FER.prazo_interno(venc, 2)
        if not venc:
            interno = hoje
        resp = [r['nome'] for r in c.execute(
            'SELECT nome FROM tarefa_responsaveis WHERE tarefa_id=? AND usuario_id != ?', (t['id'], AUTOMACAO_ID))]
        dono = quem(resp[0]) if resp else None
        if not dono or dono['id'] == AUTOMACAO_ID:
            dono = _OPERACIONAL
            c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                      'VALUES (?,?,?,1,0)', (t['id'], dono['id'], dono['nome']))
        quem_produz = dono['nome'] if dono['id'] > 0 else 'parceiro'
        etapas = etapas_da_peca(tipo, quem_produz, venc, interno, hoje, uf, com_estrategia=False, tipo_peca=tipo)
        e1 = etapas[0]
        skill = e1.get('skill_producao')        # sem skill de redacao (quesitos, laudo): a pessoa produz a etapa 1
        c.execute("UPDATE tarefas SET cadeia=?, etapa=1, descricao=COALESCE(descricao,'') || ?, atualizado_em=? WHERE id=?",
                  (cadeia, '\n\n' + e1['texto'] + (('\nSkill da primeira versao: %s' % skill) if skill else ''), agora, t['id']))
        criadas = []
        partes = (t.get('titulo') or '').split(' - ', 1)[-1] if ' - ' in (t.get('titulo') or '') else (t.get('cliente') or '')
        for e in etapas[1:]:
            tipo_e = _norm(e['tipo'])
            if c.execute("SELECT 1 FROM tarefas WHERE origem='motor' AND origem_ref=? AND tipo=?", (cadeia, tipo_e)).fetchone():
                continue
            desc = e['texto'] + '\n\nEtapa %s da cadeia %s. Processo: %s' % (
                e['etapa'], cadeia, t.get('processo_numero') or 'sem numero')
            if e.get('skill'):
                desc += '\nSkill da revisao: %s' % e['skill']
            cur = c.execute(
                "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, "
                "prazo_fatal, prazo_interno, trilha, prioridade, status, origem, origem_ref, criado_por, "
                "criado_em, atualizado_em, cadeia, etapa) VALUES (?,?,?,?,?,?,?,?,?,'PECA','normal','aberta','motor',?,?,?,?,?,?)",
                (tipo_e, ('%s - %s' % (e.get('rotulo') or tipo_e, partes)).strip(' -'), desc, t.get('processo_numero'),
                 t.get('cliente'), t.get('parte_adversa'), e['data'], venc.isoformat() if venc else None, e['data'],
                 cadeia, 'motor das tarefas', agora, agora, cadeia, int(e['etapa'])))
            for r in _responsaveis_de(e['para']) or [quem('Dra. Faya')]:
                c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                          'VALUES (?,?,?,0,0)', (cur.lastrowid, r['id'], r['nome']))
            _por_plantao(c, cur.lastrowid, tipo_e)
            criadas.append({'id': cur.lastrowid, 'tipo': tipo_e, 'etapa': e['etapa'], 'data': e['data'], 'para': e['para']})
        c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                  "VALUES (?,?,?,?,?,?,'v1')", (t['id'], None, t.get('processo_numero'), skill or 'sem-skill',
                                                'aguardando' if skill else 'sem-skill', agora))
        historico(c, 'tarefa', t['id'], 'cadeia-montada',
                  'varredura: %s virou a etapa 1 da cadeia %s; v1 na fila (skill %s); etapas %s'
                  % (t['tipo'], cadeia, skill, ', '.join('#%s %s' % (x['id'], x['tipo']) for x in criadas)), 'motor das tarefas')
        pf = None
        if agenda is not None and venc:
            try:
                ev = agenda.achar_por_marcador(cadeia)
                if not ev:
                    titulo_pf = agenda.titulo_pf(tipo, t.get('cliente') or 'CLIENTE',
                                                 t.get('parte_adversa') or 'PARTE ADVERSA', t.get('processo_numero') or '')
                    desc = ('PRAZO FATAL INTERNO (data deste evento): %s\nPrazo processual: %s\nProcesso: %s\n'
                            'Tarefas no Sistema Faya Barreiros: https://sistema.escritorio.adv.br/tarefas'
                            % (_br(interno), _br(venc), t.get('processo_numero') or ''))
                    ev = agenda.criar_prazo(titulo_pf, interno.isoformat(), desc, agenda.convidados_para('PECA'), None,
                                            cadeia, '', t.get('processo_numero') or '')
                c.execute('INSERT OR REPLACE INTO motor_pf (cadeia, evento_id, link, data, criado_em) VALUES (?,?,?,?,?)',
                          (cadeia, ev.get('id'), ev.get('htmlLink'), interno.isoformat(), agora))
                pf = ev.get('id')
            except Exception as e:
                pf = 'falhou: %s' % str(e)[:120]
        novas.append({'id': t['id'], 'tipo': t['tipo'], 'processo': t.get('processo_numero'), 'skill': skill,
                      'cadeia': cadeia, 'etapas': criadas, 'pf': pf, 'sem_prazo': not venc})
    c.commit()
    return novas


# ---------------------------------------------------------------------------
# O que o robo das filas chama quando termina cada trabalho
# ---------------------------------------------------------------------------

def _bloco_links(links):
    rotulos = [('analise', 'Analise da decisao'), ('peca', 'Peca (DOCX timbrado)'), ('peca_editavel', 'Peca (EDITAVEL)'),
               ('parecer', 'Parecer da controladoria sobre a v1'),
               ('peca_com_ajustes', 'Peca com os ajustes marcados (DOCX)'),
               ('peca_com_ajustes_editavel', 'Peca com os ajustes marcados (EDITAVEL)'),
               ('relatorio', 'Relatorio da controladoria (DOCX)'),
               ('relatorio_editavel', 'Relatorio da controladoria (EDITAVEL)')]
    conhecidos = dict(rotulos)
    linhas = ['%s: %s' % (rot, links[k]) for k, rot in rotulos if (links or {}).get(k)]
    linhas += ['%s: %s' % (k, v) for k, v in (links or {}).items() if k not in conhecidos and v]
    return '\n'.join(linhas) or 'sem links'


def _fechar_a_propria(c, tarefa_id, por, motivo, agenda=None):
    """A automacao fecha a PROPRIA tarefa (so quando nao ha pessoa pendente nela)
    e passa a vez. Devolve a passagem, ou None se a tarefa tem gente e fica aberta."""
    agora = time.time()
    de_gente = c.execute('SELECT COUNT(*) FROM tarefa_responsaveis WHERE tarefa_id=? AND usuario_id != ? '
                         'AND concluido_em IS NULL', (tarefa_id, AUTOMACAO_ID)).fetchone()[0]
    if de_gente:
        # a parte da automacao fica marcada (quem olha a tarefa ve "o João ja fez a dela");
        # a tarefa segue aberta ate a pessoa de plantao concluir a dela (06/10/2026)
        c.execute('UPDATE tarefa_responsaveis SET concluido_em=? WHERE tarefa_id=? AND usuario_id=? AND concluido_em IS NULL',
                  (agora, tarefa_id, AUTOMACAO_ID))
        historico(c, 'tarefa', tarefa_id, 'entregue', motivo + '; a tarefa tem responsavel humano e fica aberta', por)
        c.commit()
        return None
    c.execute('UPDATE tarefa_responsaveis SET concluido_em=? WHERE tarefa_id=? AND concluido_em IS NULL',
              (agora, tarefa_id))
    c.execute("UPDATE tarefas SET status='concluida', concluida_em=?, atualizado_em=? WHERE id=?",
              (agora, agora, tarefa_id))
    historico(c, 'tarefa', tarefa_id, 'concluida-pela-automacao', motivo + '; a automacao fechou a propria tarefa', por)
    c.commit()
    return ao_concluir(c, tarefa_id, por, agenda) or {}


def entregar_analise(c, tarefa_analise_id, estrategia, peca_sugerida, links=None, por=AUTOMACAO, agenda=None):
    """O João terminou a analise, definiu a estrategia e redigiu a peca: tudo entra na
    tarefa de revisao da Dra. Faya, com a linha PECA no topo, a estrategia adotada e o porque, e
    os links. O João fecha a propria tarefa. Quem decide como seguir e a Dra. Faya."""
    garantir(c)
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_analise_id,)).fetchone()
    if not t or _norm(t['tipo']) != TT.ANALISE or not t['cadeia']:
        return None
    seg = c.execute("SELECT * FROM tarefas WHERE cadeia=? AND etapa>? ORDER BY etapa LIMIT 1",
                    (t['cadeia'], int(t['etapa'] or 0))).fetchone()
    topo = ('PECA: %s\n(troque a linha acima se preferir outra peca; para o João refazer, escreva uma linha REFAZER: e a '
            'orientacao)\n\nESTRATEGIA ADOTADA E POR QUE:\n%s\n\n%s\n\n'
            % (_norm(peca_sugerida) or 'A DEFINIR', (estrategia or '').strip(),
               ('PRIMEIRA VERSAO E ANALISE:\n' + _bloco_links(links)) if links else 'Sem peca anexada.'))
    nova = None
    if seg:
        c.execute("UPDATE tarefas SET descricao=? || COALESCE(descricao,''), prioridade='importante', atualizado_em=? WHERE id=?",
                  (topo, agora, seg['id']))
        c.execute('UPDATE tarefa_responsaveis SET importante=1 WHERE tarefa_id=?', (seg['id'],))
    else:
        # passo a passo (07/10/2026): a revisao da Dra. Faya nasce agora, com a sintese antes dos links
        lista = [v for k, v in (links or {}).items() if v and 'pasta' not in k] if isinstance(links, dict) else list(links or [])
        nova = nascer_proxima(c, dict(t), por, lista, bloco=topo.strip(), bloco_primeiro=True)
        if nova:
            seg = c.execute('SELECT * FROM tarefas WHERE id=?', (nova['id'],)).fetchone()
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='analise'",
              (agora, json.dumps({'peca_sugerida': peca_sugerida, 'links': links}, ensure_ascii=False), tarefa_analise_id))
    passagem = _fechar_a_propria(c, tarefa_analise_id, por, 'analise, estrategia e primeira versao entregues (peca: %s)'
                                 % (peca_sugerida or 'a definir'), agenda)
    return {'revisao_da_estrategia_em': seg['id'] if seg else None, 'passagem': passagem, 'fechou_a_propria': passagem is not None}


def abrir_tarefas_de_alvara(c, processo, evidencia, cliente='', adversa='', por='motor das tarefas', hoje=None, uf=''):
    """O vigia dos autos achou alvara ou valor liberado: abre o calculo previo dos
    honorarios (automacao) e a tarefa da Dra. Faya. Uma vez por processo e data."""
    garantir(c)
    hoje = hoje or dt.date.today()
    agora = time.time()
    cadeia = 'alvara:%s:%s' % (processo, (evidencia or {}).get('data') or 'sd')
    if c.execute('SELECT 1 FROM tarefas WHERE cadeia=?', (cadeia,)).fetchone():
        return None
    onde = '%s, juntado em %s' % ((evidencia or {}).get('nome') or 'alvara', _br((evidencia or {}).get('data')) or 'data nao informada')
    partes = ('%s x %s' % (cliente or '', adversa or '')).strip(' x')
    criadas = []
    for e in etapas_do_alvara(hoje, onde, uf):
        tipo = _norm(e['tipo'])
        titulo = ' - '.join(x for x in (e['rotulo'], partes, processo) if x)
        cur = c.execute(
            "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, prazo_interno, "
            "trilha, prioridade, status, origem, origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa) "
            "VALUES (?,?,?,?,?,?,?,?,'MEIO',?,'aberta','motor',?,?,?,?,?,?)",
            (tipo, titulo, e['texto'] + '\n\nEtapa %s da cadeia %s. Processo: %s' % (e['etapa'], cadeia, processo),
             processo, cliente or None, adversa or None, e['data'], e['data'],
             'importante' if e['etapa'] == 1 else 'normal', cadeia, por, agora, agora, cadeia, e['etapa']))
        r = quem(e['para'])
        c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                  'VALUES (?,?,?,0,0)', (cur.lastrowid, r['id'], r['nome']))
        if tipo == 'CALCULO DE HONORARIOS':
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'honorarios')", (cur.lastrowid, None, processo, 'calculo-honorarios', 'aguardando', agora))
        _por_plantao(c, cur.lastrowid, tipo)
        criadas.append({'id': cur.lastrowid, 'tipo': tipo, 'para': r['nome'], 'data': e['data']})
    historico(c, 'processo', processo, 'alvara', 'vigia dos autos: %s; tarefas %s'
              % (onde, ', '.join('#%s %s' % (x['id'], x['tipo']) for x in criadas)), por)
    c.commit()
    return {'cadeia': cadeia, 'tarefas': criadas}


def entregar_calculo_honorarios(c, tarefa_calculo_id, calculo, links=None, por=AUTOMACAO):
    """O calculo previo dos honorarios ficou pronto: entra na tarefa da Dra. Faya, que
    valida, lanca e paga o cliente. A automacao fecha a propria tarefa de calculo."""
    garantir(c)
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_calculo_id,)).fetchone()
    if not t or _norm(t['tipo']) != 'CALCULO DE HONORARIOS' or not t['cadeia']:
        return None
    seg = c.execute("SELECT * FROM tarefas WHERE cadeia=? AND etapa>? ORDER BY etapa LIMIT 1",
                    (t['cadeia'], int(t['etapa'] or 0))).fetchone()
    if seg:
        c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, atualizado_em=? WHERE id=?",
                  ('\n\nCALCULO PREVIO DOS HONORARIOS (automacao; validar antes de lancar):\n%s%s'
                   % ((calculo or '').strip(), ('\n' + _bloco_links(links)) if links else ''), agora, seg['id']))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='honorarios'",
              (agora, json.dumps({'calculo': calculo, 'links': links}, ensure_ascii=False), tarefa_calculo_id))
    passagem = _fechar_a_propria(c, tarefa_calculo_id, por, 'calculo previo dos honorarios entregue')
    return {'receita_em': seg['id'] if seg else None, 'passagem': passagem, 'fechou_a_propria': passagem is not None}


def entregar_pop18(c, tarefa_id, relato, por=AUTOMACAO):
    """A automacao comunicou a cliente: o relato (o que foi, para quem e
    quando) entra na tarefa de fiscalizacao da Dra. Faya e a automacao fecha a propria."""
    garantir(c)
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not t or _norm(t['tipo']) != 'COMUNICAR CLIENTE AUDIENCIA' or not t['cadeia']:
        return None
    acomp = c.execute("SELECT id FROM tarefas WHERE cadeia=? AND tipo=? ORDER BY etapa LIMIT 1",
                      (t['cadeia'], TT.ACOMPANHAMENTO)).fetchone()
    if acomp:
        c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, atualizado_em=? WHERE id=?",
                  ('\n\nO QUE A AUTOMACAO ENVIOU :\n' + (relato or '').strip(), agora, acomp['id']))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='pop18'",
              (agora, json.dumps({'relato': relato}, ensure_ascii=False), tarefa_id))
    passagem = _fechar_a_propria(c, tarefa_id, por, 'comunicacao ao cliente feita')
    return {'fiscalizacao_em': acomp['id'] if acomp else None, 'passagem': passagem, 'fechou_a_propria': passagem is not None}


def entregar_roteiro(c, tarefa_id, pontos_de_atencao, links=None, por=AUTOMACAO):
    """O roteiro da audiencia ou da sustentacao ficou pronto: o link e os pontos de
    atencao entram na tarefa de estudo da Dra. Faya e a automacao fecha a propria."""
    garantir(c)
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not t or _norm(t['tipo']) != 'ROTEIRO' or not t['cadeia']:
        return None
    estudo = c.execute("SELECT id FROM tarefas WHERE cadeia=? AND tipo='ESTUDAR ROTEIRO' ORDER BY etapa LIMIT 1",
                       (t['cadeia'],)).fetchone()
    if estudo:
        c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, prioridade='importante', atualizado_em=? WHERE id=?",
                  ('\n\nROTEIRO PRONTO (automacao):\n%s\n\nPONTOS DE ATENCAO:\n%s'
                   % (_bloco_links(links), (pontos_de_atencao or '').strip()), agora, estudo['id']))
        c.execute('UPDATE tarefa_responsaveis SET importante=1 WHERE tarefa_id=?', (estudo['id'],))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='roteiro'",
              (agora, json.dumps({'links': links, 'pontos': pontos_de_atencao}, ensure_ascii=False), tarefa_id))
    passagem = _fechar_a_propria(c, tarefa_id, por, 'roteiro entregue para estudo')
    return {'estudo_em': estudo['id'] if estudo else None, 'passagem': passagem, 'fechou_a_propria': passagem is not None}


def entregar_recado_parceiro(c, tarefa_id, relato, por=AUTOMACAO):
    """A automacao encaminhou a intimacao ao parceiro: o relato entra na tarefa de
    fiscalizacao da Dra. Faya e a automacao fecha a propria. A confirmacao do parceiro
    chega depois, pelo vigia das respostas (registrar_resposta)."""
    garantir(c)
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not t or _norm(t['tipo']) != 'RECADO PARA PARCEIRO' or not t['cadeia']:
        return None
    acomp = c.execute("SELECT id FROM tarefas WHERE cadeia=? AND tipo=? ORDER BY etapa LIMIT 1",
                      (t['cadeia'], TT.ACOMPANHAMENTO)).fetchone()
    if acomp:
        c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, atualizado_em=? WHERE id=?",
                  ('\n\nO QUE A AUTOMACAO ENVIOU AO PARCEIRO:\n' + (relato or '').strip(), agora, acomp['id']))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='parceiro'",
              (agora, json.dumps({'relato': relato}, ensure_ascii=False), tarefa_id))
    passagem = _fechar_a_propria(c, tarefa_id, por, 'intimacao encaminhada ao parceiro')
    return {'fiscalizacao_em': acomp['id'] if acomp else None, 'passagem': passagem, 'fechou_a_propria': passagem is not None}


def registrar_resposta(c, cadeia, autor, texto, quando=None, por='vigia das respostas'):
    """Resposta de cliente, testemunha ou parceiro: vai para a tarefa de fiscalizacao."""
    return registrar_resposta_audiencia(c, cadeia, autor, texto, quando, por)


def registrar_resposta_audiencia(c, cadeia, autor, texto, quando=None, por='vigia das respostas'):
    """O vigia das respostas achou devolutiva do cliente ou da testemunha: escreve na
    tarefa de fiscalizacao da Dra. Faya e a deixa importante. So registra; quem conclui e ela."""
    garantir(c)
    agora = time.time()
    acomp = c.execute("SELECT id, status FROM tarefas WHERE cadeia=? AND tipo=? ORDER BY etapa LIMIT 1",
                      (cadeia, TT.ACOMPANHAMENTO)).fetchone()
    if not acomp:
        return None
    c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, prioridade='importante', atualizado_em=? WHERE id=?",
              ('\n\nRESPOSTA (%s, %s): %s' % (autor or 'cliente', quando or dt.datetime.now().strftime('%d/%m %H:%M'),
                                              (texto or '').strip()[:1500]), agora, acomp['id']))
    c.execute('UPDATE tarefa_responsaveis SET importante=1 WHERE tarefa_id=?', (acomp['id'],))
    historico(c, 'tarefa', acomp['id'], 'resposta-audiencia', 'resposta de %s registrada' % (autor or 'cliente'), por)
    c.commit()
    return {'tarefa': acomp['id'], 'aberta': acomp['status'] == 'aberta'}


def entregar_v1(c, tarefa_id, links, por=AUTOMACAO):
    """A primeira versao ficou pronta (ja passada pela controladoria): os links
    entram na tarefa de quem revisa e a tarefa fica importante. Nao conclui nada."""
    garantir(c)
    agora = time.time()
    row = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not row:
        return None
    if _so_automacao(c, tarefa_id) and row['cadeia']:
        # passo a passo (07/10/2026): a tarefa e so do João; a entrega abre a tarefa de quem revisa
        t = dict(row)
        volta = None
        try:
            r = c.execute("SELECT resultado FROM producao_fila WHERE tarefa_id=? AND modo='v1' ORDER BY id DESC", (tarefa_id,)).fetchone()
            volta = (json.loads(r['resultado']) if r and r['resultado'] else {}).get('volta_para')
        except Exception:
            volta = None
        lista = [links.get('peca_editavel') or links.get('peca')] if isinstance(links, dict) else list(links or [])
        lista = [u for u in lista if u]
        bloco = 'PRIMEIRA VERSAO PRONTA (João, %s):\n%s' % (dt.datetime.now().strftime('%d/%m %H:%M'), _bloco_links(links))
        c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='v1'",
                  (agora, json.dumps({'links': links, 'volta_para': volta}, ensure_ascii=False), tarefa_id))
        nova = nascer_proxima(c, t, por, lista, bloco=bloco, tpl=volta, bloco_primeiro=True)
        historico(c, 'tarefa', tarefa_id, 'v1-entregue', 'primeira versao entregue pela automacao; tarefa seguinte #%s' % (nova or {}).get('id'), por)
        c.commit()
        passagem = _fechar_a_propria(c, tarefa_id, por, 'primeira versao entregue')
        return {'tarefa': tarefa_id, 'links': links, 'nova': nova, 'passagem': passagem}
    c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, prioridade='importante', atualizado_em=? WHERE id=?",
              ('\n\nPRIMEIRA VERSAO PRONTA (automacao):\n' + _bloco_links(links), agora, tarefa_id))
    c.execute('UPDATE tarefa_responsaveis SET importante=1 WHERE tarefa_id=?', (tarefa_id,))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='v1'",
              (agora, json.dumps({'links': links}, ensure_ascii=False), tarefa_id))
    historico(c, 'tarefa', tarefa_id, 'v1-entregue', 'primeira versao entregue pela automacao: ' + _bloco_links(links)[:400], por)
    c.commit()
    return {'tarefa': tarefa_id, 'links': links}


def entregar_revisao(c, tarefa_revisao_id, links, status_revisao, por=AUTOMACAO, agenda=None, hoje=None):
    """A revisao final da controladoria ficou pronta. Os links e o STATUS entram
    na tarefa seguinte (a da Dra. Faya); a automacao fecha a PROPRIA tarefa de
    revisao e a etapa da Dra. Faya fica na vez. NAO APROVADA abre a decisao da
    Dra. Faya. Tarefa de pessoa nenhuma e concluida aqui."""
    garantir(c)
    hoje = hoje or dt.date.today()
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_revisao_id,)).fetchone()
    if not t or _norm(t['tipo']) != TT.REVISAO or not t['cadeia']:
        return None
    t = dict(t)
    status = _norm(status_revisao) or 'SEM STATUS'
    seg = c.execute("SELECT * FROM tarefas WHERE cadeia=? AND etapa>? ORDER BY etapa LIMIT 1",
                    (t['cadeia'], int(t['etapa'] or 0))).fetchone()
    bloco = ('\n\nREVISAO DA CONTROLADORIA: %s.\nVermelho tachado = sai; vermelho = entra; colchetes = marcador. '
             'Nada em vermelho vai ao protocolo.\n%s' % (status, _bloco_links(links)))
    nova = None
    if seg:
        c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, atualizado_em=? WHERE id=?",
                  (bloco, agora, seg['id']))
    else:
        # passo a passo (07/10/2026): a tarefa de ajustes nasce agora, com o parecer e os links
        lista = [v for k, v in (links or {}).items() if v and 'pasta' not in k] if isinstance(links, dict) else list(links or [])
        nova = nascer_proxima(c, t, por, lista, bloco=bloco.strip(), hoje=hoje)
        if nova:
            seg = c.execute('SELECT * FROM tarefas WHERE id=?', (nova['id'],)).fetchone()
    c.execute("UPDATE revisao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=?",
              (agora, json.dumps({'links': links, 'status_revisao': status}, ensure_ascii=False), tarefa_revisao_id))
    decisao = None
    if 'NAO APROVADA' in status and not c.execute(
            "SELECT 1 FROM tarefas WHERE origem='motor' AND origem_ref=? AND tipo='DECISAO DA REVISAO'",
            (t['origem_ref'],)).fetchone():
        cur = c.execute(
            "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, prazo_fatal, "
            "prazo_interno, trilha, prioridade, status, origem, origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa) "
            "VALUES ('DECISAO DA REVISAO', ?, ?, ?, ?, ?, ?, ?, ?, 'PECA', 'urgente', 'aberta', 'motor', ?, ?, ?, ?, ?, ?)",
            ('DECISAO: revisao NAO APROVADA - ' + (t.get('titulo') or '').split(' - ', 1)[-1],
             'A controladoria nao aprovou a peca. Decidir a estrategia antes dos ajustes.' + bloco,
             t.get('processo_numero'), t.get('cliente'), t.get('parte_adversa'), hoje.isoformat(), t.get('prazo_fatal'),
             hoje.isoformat(), t['origem_ref'], por, agora, agora, t['cadeia'], int(t['etapa'] or 0)))
        pam = quem('Dra. Faya')
        c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                  'VALUES (?,?,?,1,1)', (cur.lastrowid, pam['id'], pam['nome']))
        decisao = cur.lastrowid
    c.commit()
    passagem = _fechar_a_propria(c, tarefa_revisao_id, por, 'revisao da controladoria entregue (%s)' % status, agenda)
    return {'status_revisao': status, 'seguinte': seg['id'] if seg else None, 'decisao_advogada': decisao,
            'passagem': passagem, 'fechou_a_propria': passagem is not None, 'nova': nova}


def abrir_atualizacao_do_cliente(c, cadeia, ref, motivo, processo, cliente, adversa, etapa, por='motor das tarefas',
                                 hoje=None, uf=''):
    """Atualizacao da cliente: quem atualiza e a AUTOMACAO,
    pelo WhatsApp do escritorio e com o texto aprovado; a Dra. Faya ganha um
    acompanhamento para fiscalizar. O cliente ve o movimento inteiro no Portal;
    a mensagem avisa e manda para la. Uma vez por cadeia."""
    garantir(c)
    if c.execute("SELECT 1 FROM tarefas WHERE cadeia=? AND tipo=?", (cadeia, TT.ATUALIZAR_CLIENTE)).fetchone():
        return None
    hoje = hoje or dt.date.today()
    agora = time.time()
    dia = FER.proximo_dia_util(hoje, uf, incluir_hoje=True)
    partes = ('%s x %s' % (cliente or '', adversa or '')).strip(' x')
    sufixo = ' - '.join(x for x in (partes, processo) if x)
    linhas = (
        (TT.ATUALIZAR_CLIENTE, 'ATUALIZAR O CLIENTE (automacao)', 'João', dia, etapa,
         'Atualizacao da cliente pela automacao sobre %s: mensagem pelo WhatsApp do escritorio, com o texto '
         'aprovado, sem travessao e sem promessa de resultado, avisando que ha novidade e pedindo que ele abra o Portal '
         'do Cliente, onde esta o movimento inteiro. Cliente de parceiro nao recebe direto. O que foi enviado entra na '
         'tarefa de fiscalizacao da Dra. Faya.' % motivo),
        (TT.ACOMPANHAMENTO, 'FISCALIZAR A ATUALIZACAO DO CLIENTE', 'Dra. Faya', FER.proximo_dia_util(dia, uf), etapa + 1,
         'Fiscalizar a automacao: conferir se a atualizacao sobre %s saiu, se saiu certa e para a pessoa '
         'certa, e se o cliente respondeu. O que a automacao enviou entra aqui embaixo.' % motivo),
    )
    ids = {}
    for tipo, rotulo, para, quando, n, texto in linhas:
        if c.execute("SELECT 1 FROM tarefas WHERE origem='motor' AND origem_ref=? AND tipo=?", (ref, tipo)).fetchone():
            continue                      # a cadeia ja tem tarefa desse tipo
        cur = c.execute(
            "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, prazo_interno, "
            "prioridade, status, origem, origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa) "
            "VALUES (?,?,?,?,?,?,?,?,'normal','aberta','motor',?,?,?,?,?,?)",
            (tipo, (rotulo + ' - ' + sufixo).strip(' -'), texto, processo, cliente, adversa, quando.isoformat(),
             quando.isoformat(), ref, 'motor das tarefas', agora, agora, cadeia, n))
        r = quem(para)
        c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                  'VALUES (?,?,?,0,0)', (cur.lastrowid, r['id'], r['nome']))
        _por_plantao(c, cur.lastrowid, tipo)
        ids[tipo] = cur.lastrowid
        if tipo == TT.ATUALIZAR_CLIENTE:
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,'atualizacao')", (cur.lastrowid, int(ref) if str(ref).isdigit() else None,
                                                             processo, 'pop-16-atualizacao', 'aguardando', agora))
    if not ids:
        return None
    historico(c, 'cadeia', cadeia, 'atualizacao-do-cliente', 'atualizacao sobre %s: %s' % (
        motivo, ', '.join('#%s %s' % (v, k) for k, v in ids.items())), por)
    return {'atualizar': ids.get(TT.ATUALIZAR_CLIENTE), 'fiscalizar': ids.get(TT.ACOMPANHAMENTO)}


def entregar_atualizacao(c, tarefa_id, relato, por=AUTOMACAO):
    """A automacao atualizou o cliente: o relato (texto, para quem, quando) entra na
    tarefa de fiscalizacao da Dra. Faya e a automacao fecha a propria tarefa."""
    garantir(c)
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not t or _norm(t['tipo']) != TT.ATUALIZAR_CLIENTE or not t['cadeia']:
        return None
    fisc = c.execute("SELECT id FROM tarefas WHERE cadeia=? AND tipo=? AND etapa>? ORDER BY etapa LIMIT 1",
                     (t['cadeia'], TT.ACOMPANHAMENTO, int(t['etapa'] or 0))).fetchone()
    if fisc:
        c.execute("UPDATE tarefas SET descricao=COALESCE(descricao,'') || ?, atualizado_em=? WHERE id=?",
                  ('\n\nO QUE A AUTOMACAO ENVIOU AO CLIENTE:\n' + (relato or '').strip(), agora, fisc['id']))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='atualizacao'",
              (agora, json.dumps({'relato': relato}, ensure_ascii=False), tarefa_id))
    passagem = _fechar_a_propria(c, tarefa_id, por, 'cliente atualizado')
    return {'fiscalizacao_em': fisc['id'] if fisc else None, 'passagem': passagem, 'fechou_a_propria': passagem is not None}


# ---------------------------------------------------------------------------
# Consultoria pelo canal central (legado do PAB; no previdenciario nao ha skill por cliente)
#
# O cliente empresa manda a duvida pelo WhatsApp do escritorio; um agente que
# so conhece a empresa dele colhe o problema, acalma, entende a urgencia e troca a
# etapa do CRM para "solicitacao de consultoria". A partir dai: a automacao entende
# o caso, ativa as instrucoes da IVA e a skill do cliente, faz o relatorio, e nasce
# a tarefa da Dra. Faya e da Dra. Faya para validarem a devolutiva, com a Dra. Faya
# responsavel por da-la ao cliente. Junto nasce o caso de consultoria no Sistema
# Faya Barreiros, para constar no Portal do Cliente.
# ---------------------------------------------------------------------------
SKILL_CONSULTORIA = {}   # previdenciario: sem skills de consultoria por cliente (era juridico/clientes_empresa.json)


def _tem_tabela(c, nome):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nome,)).fetchone())


def abrir_consultoria(c, cliente, duvida, urgencia='', conversa_id=None, por='agente do canal central', hoje=None):
    """A etapa do CRM virou "solicitacao de consultoria": abre a tarefa da automacao
    de entender o caso e fazer o relatorio. Uma por conversa e dia."""
    garantir(c)
    hoje = hoje or dt.date.today()
    agora = time.time()
    cadeia = 'consultoria:%s:%s' % (conversa_id or 'sem-conversa', hoje.isoformat())
    if c.execute('SELECT 1 FROM tarefas WHERE cadeia=?', (cadeia,)).fetchone():
        return None
    skill = next((sk for nome, sk in SKILL_CONSULTORIA.items() if re.search(r'\b%s\b' % nome, _norm(cliente))), 'consultoria-pj')
    urgente = bool(re.search(r'URGENT|HOJE|AGORA|IMEDIAT', _norm(urgencia)))
    texto = ('Consultoria pedida por %s pelo canal central. O que o cliente relatou ao agente: %s\nUrgencia no retorno: %s\n\n'
             'A automacao entende o caso, ativa as instrucoes da IVA e a skill %s (com a norma coletiva do cliente) e faz o '
             'relatorio com a devolutiva proposta. Ao entregar, nasce o caso de consultoria, que aparece no Portal do '
             'Cliente, e a tarefa de validacao da Dra. Faya e da Dra. Faya.'
             % (cliente, (duvida or '').strip()[:1500], urgencia or 'nao informada', skill))
    cur = c.execute(
        "INSERT INTO tarefas (tipo, titulo, descricao, cliente, data, prazo_interno, trilha, prioridade, status, origem, "
        "origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa, conversa_id) "
        "VALUES ('RELATORIO DE CONSULTORIA', ?, ?, ?, ?, ?, 'MEIO', ?, 'aberta', 'motor', ?, ?, ?, ?, ?, 1, ?)",
        ('RELATORIO DE CONSULTORIA - %s' % cliente, texto, cliente, hoje.isoformat(), hoje.isoformat(),
         'urgente' if urgente else 'importante', cadeia, por, agora, agora, cadeia, conversa_id))
    a = quem('João')
    c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
              'VALUES (?,?,?,1,?)', (cur.lastrowid, a['id'], a['nome'], 1 if urgente else 0))
    c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
              "VALUES (?,?,?,?,?,?,'consultoria')", (cur.lastrowid, None, None, skill, 'aguardando', agora))
    _por_plantao(c, cur.lastrowid, 'RELATORIO DE CONSULTORIA')
    historico(c, 'tarefa', cur.lastrowid, 'criada', 'consultoria de %s aberta pelo canal central (skill %s)' % (cliente, skill), por)
    c.commit()
    return {'cadeia': cadeia, 'tarefa': cur.lastrowid, 'skill': skill, 'urgente': urgente}


def entregar_consultoria(c, tarefa_relatorio_id, titulo, relatorio, links=None, portal_cliente_id=None, por=AUTOMACAO,
                         hoje=None, uf=''):
    """O relatorio da consultoria ficou pronto: nasce o caso de consultoria no
    Sistema Faya Barreiros (e a linha dele no Portal do Cliente, so com o status) e a tarefa
    da Dra. Faya e da Dra. Faya para validarem a devolutiva; a Dra. Faya e quem responde ao
    cliente. A automacao fecha a propria tarefa. A devolutiva so vai ao cliente
    pela mao da Dra. Faya, depois de validada."""
    garantir(c)
    hoje = hoje or dt.date.today()
    agora = time.time()
    t = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_relatorio_id,)).fetchone()
    if not t or _norm(t['tipo']) != 'RELATORIO DE CONSULTORIA' or not t['cadeia']:
        return None
    t = dict(t)
    avisos, caso_id = [], None
    if c.execute("SELECT 1 FROM tarefas WHERE cadeia=? AND tipo='CONSULTORIA'", (t['cadeia'],)).fetchone():
        return None
    fl = quem('Dra. Faya')
    if _tem_tabela(c, 'casos'):
        cur = c.execute(
            "INSERT INTO casos (titulo, tipo, area, cliente_nome, responsavel, responsavel_id, status, notas, criado_por, "
            "criado_em, atualizado_em, conversa_id, origem) VALUES (?, 'consultoria', 'PREVIDENCIARIO', ?, ?, ?, 'ativo', ?, ?, ?, ?, ?, ?)",
            (titulo, t.get('cliente'), fl['nome'], fl['id'], (t.get('descricao') or '')[:3000], por, agora, agora,
             t.get('conversa_id'), 'canal central'))
        caso_id = cur.lastrowid
    else:
        avisos.append('tabela de casos nao encontrada: o caso de consultoria nao foi criado')
    portal = None
    if portal_cliente_id and _tem_tabela(c, 'portal_painel_consultoria'):
        cur = c.execute(
            "INSERT INTO portal_painel_consultoria (cliente_id, titulo, texto, ordem, criado_em, desde, tipo) "
            "VALUES (?, ?, ?, 0, ?, ?, 'caso')",
            (int(portal_cliente_id), titulo, 'Consulta recebida em %s. A equipe esta analisando; a devolutiva chega pelo '
             'canal do escritorio.' % _br(hoje), agora, hoje.isoformat()))
        portal = cur.lastrowid
    elif not portal_cliente_id:
        avisos.append('cliente do Portal nao informado: o caso nao entrou no Portal')
    corpo = ('Validar a devolutiva da consultoria de %s: "%s".\nresponsável valida o conteudo juridico; Dra. Faya valida e e a responsavel '
             'por dar a devolutiva ao cliente (e-mail e WhatsApp do escritorio), de acordo com o relatorio abaixo. Cada uma '
             'conclui a sua parte.\n\nRELATORIO DA AUTOMACAO:\n%s%s'
             % (t.get('cliente') or 'cliente', titulo, (relatorio or '').strip(), ('\n' + _bloco_links(links)) if links else ''))
    dia = FER.proximo_dia_util(hoje, uf, incluir_hoje=True)
    cols = {r[1] for r in c.execute('PRAGMA table_info(tarefas)')}
    cur = c.execute(
        "INSERT INTO tarefas (tipo, titulo, descricao, cliente, data, prazo_interno, trilha, prioridade, status, origem, "
        "origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa, conversa_id) "
        "VALUES ('CONSULTORIA', ?, ?, ?, ?, ?, 'MEIO', ?, 'aberta', 'motor', ?, ?, ?, ?, ?, 2, ?)",
        ('CONSULTORIA: VALIDAR E DAR A DEVOLUTIVA - %s - %s' % (t.get('cliente') or '', titulo), corpo, t.get('cliente'),
         dia.isoformat(), dia.isoformat(), t.get('prioridade') or 'importante', t['cadeia'], por, agora, agora, t['cadeia'],
         t.get('conversa_id')))
    tid = cur.lastrowid
    if caso_id and 'caso_id' in cols:
        c.execute('UPDATE tarefas SET caso_id=? WHERE id IN (?, ?)', (caso_id, tid, tarefa_relatorio_id))
    for r in (quem('Dra. Faya'), fl):
        c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) '
                  'VALUES (?,?,?,1,0)', (tid, r['id'], r['nome']))
    c.execute("UPDATE producao_fila SET status='entregue', terminado_em=?, resultado=? WHERE tarefa_id=? AND modo='consultoria'",
              (agora, json.dumps({'titulo': titulo, 'caso': caso_id, 'links': links}, ensure_ascii=False), tarefa_relatorio_id))
    historico(c, 'tarefa', tid, 'criada', 'consultoria "%s": caso #%s%s; validacao da Dra. Faya e da Dra. Faya, devolutiva pela Dra. Faya'
              % (titulo, caso_id, (', Portal #%s' % portal) if portal else ''), por)
    c.commit()
    passagem = _fechar_a_propria(c, tarefa_relatorio_id, por, 'relatorio da consultoria entregue')
    return {'caso': caso_id, 'portal': portal, 'validacao': tid, 'avisos': avisos, 'passagem': passagem,
            'fechou_a_propria': passagem is not None}


# ---------------------------------------------------------------------------
# Vigia pos-audiencia: a varredura no processo completo acha as providencias geradas pela ata (impugnacao do
# laudo, quesitos, designacao de pericia, replica) e cadastra uma tarefa para a Dra. Faya validar.
# O robo le a ata nos autos e chama providencias_da_ata + abrir_validacao_pos_audiencia.
# Quando a Dra. Faya conclui a validacao, cada linha que ela deixou vira tarefa; as de
# peca caem na varredura e ganham a cadeia inteira.
# ---------------------------------------------------------------------------
_EXTENSO_DIAS = {'CINCO': 5, 'OITO': 8, 'DEZ': 10, 'QUINZE': 15, 'VINTE': 20, 'TRINTA': 30, 'TRES': 3, 'DOIS': 2,
                 'QUARENTA E OITO HORAS': 2}
_ATA = [
    ('REPLICA', re.compile(r'\bREPLICA\b|MANIFESTA\w+ SOBRE (A )?(DEFESA|CONTESTACAO)|IMPUGNA\w+ (A|DA) (DEFESA|CONTESTACAO)|'
                           r'VISTA (A|AO) (PARTE )?(RECLAMANTE|AUTORA?|SEGURAD[OA]) DA (DEFESA|CONTESTACAO)')),
    ('MANIFESTACAO SOBRE LAUDO', re.compile(r'(MANIFESTA\w+|IMPUGNA\w+) (SOBRE|AO|DO|ACERCA DO) (O )?LAUDO|VISTA (AS PARTES )?DO LAUDO')),
    ('QUESITOS', re.compile(r'QUESITOS')),
    ('PERICIA', re.compile(r'(DESIGN|DETERMIN|NOMEI|DEFIR)\w* .{0,80}(PERICIA|PERITO)|(PERICIA|PERITO).{0,60}(DESIGNAD|NOMEAD|DETERMINAD)')),
    ('NOVA AUDIENCIA', re.compile(r'REDESIGN\w+|ADI\w+ A AUDIENCIA|DESIGN\w+ (NOVA )?AUDIENCIA|AUDIENCIA DE (PROSSEGUIMENTO|ENCERRAMENTO)|'
                                  r'AUDIENCIA .{0,40}(PARA O DIA|EM PROSSEGUIMENTO)')),
    ('JUNTAR DOCUMENTOS', re.compile(r'JUNT(AR|ADA|E) .{0,40}DOCUMENTOS?|APRESENT\w+ .{0,30}DOCUMENTOS?')),
    ('ACORDO', re.compile(r'HOMOLOG\w+ .{0,30}ACORDO|ACORDO .{0,40}HOMOLOGAD|CONCILIACAO ACEITA|AS PARTES SE CONCILIARAM')),
    ('AGUARDAR SENTENCA', re.compile(r'CONCLUSOS? PARA (SENTENCA|JULGAMENTO)|JULGAMENTO (DESIGNADO|SINE DIE)|SENTENCA SERA (PROFERIDA|PUBLICADA)')),
]
# providencia validada -> (tipo da tarefa, quem, e peca?)
_PROVIDENCIA_TAREFA = [
    (re.compile(r'REPLICA|DEFESA|CONTESTACAO'), 'REPLICA', 'Dra. Faya', True),
    (re.compile(r'LAUDO'), 'MANIFESTACAO SOBRE LAUDO', 'Dra. Faya', True),
    (re.compile(r'QUESITO'), 'QUESITOS', 'Dra. Faya', True),
    (re.compile(r'PERICIA|PERITO'), 'PERICIA DESIGNADA', 'Dra. Faya', False),
    (re.compile(r'AUDIENCIA'), 'AUDIENCIA', 'Dra. Faya', False),
    (re.compile(r'DOCUMENTO'), TT.PETICAO_DE_MEIO, 'Dra. Faya', False),
    (re.compile(r'ACORDO'), 'ACOMPANHAR IMPLANTACAO DECISAO', 'Dra. Faya', False),
    (re.compile(r'SENTENCA|JULGAMENTO'), TT.ACOMPANHAMENTO, 'Dra. Faya', False),
]
_OQUE = {
    'PERICIA DESIGNADA': 'Pericia designada na audiencia: cadastrar na Agenda (data, local, perito), conferir assistente tecnico e avisar o cliente.',
    'AUDIENCIA': 'Nova audiencia marcada na ata: cadastrar na Agenda e montar o roteiro.',
    TT.PETICAO_DE_MEIO: 'Juntada de documentos determinada na audiencia: reunir e peticionar no prazo.',
    'ACOMPANHAR IMPLANTACAO DECISAO': 'Acordo homologado em audiencia: controlar as parcelas e preparar o parecer terminativo.',
    TT.ACOMPANHAMENTO: 'Processo concluso para sentenca: acompanhar a publicacao.',
}


def _dias_perto(texto, pos, raio=220):
    janela = texto[max(0, pos - 60): pos + raio]
    m = re.search(r'(\d{1,2}) ?(?:\([A-Z ]+\) ?)?DIAS', janela)
    if m:
        return int(m.group(1))
    for palavra, n in _EXTENSO_DIAS.items():
        if re.search(r'\b%s\b ?(?:\(\d+\) ?)?(DIAS|$)' % palavra, janela):
            return n
    return None


def providencias_da_ata(texto, data_audiencia=None, uf=''):
    """Le a ata e devolve as providencias que ela gerou, com o prazo quando da para
    calcular (dias uteis contados da audiencia, em que as partes saem intimadas).
    So le e sugere: quem valida e a Dra. Faya."""
    t = _norm(texto)
    dia = _data(data_audiencia)
    achadas, vistos = [], set()
    for tipo, rx in _ATA:
        m = rx.search(t)
        if not m or tipo in vistos:
            continue
        vistos.add(tipo)
        dias = _dias_perto(t, m.start()) if tipo not in ('ACORDO', 'AGUARDAR SENTENCA', 'NOVA AUDIENCIA', 'PERICIA') else None
        prazo = uteis_depois(dia, dias, uf).isoformat() if (dia and dias) else None
        trecho = re.sub(r'\s+', ' ', t[max(0, m.start() - 80): m.end() + 160]).strip()
        achadas.append({'tipo': tipo, 'dias': dias, 'prazo': prazo, 'trecho': trecho})
    return achadas


def abrir_validacao_pos_audiencia(c, processo, data_audiencia, providencias, cliente='', adversa='', link_ata=None,
                                  observacao='', por='vigia pos-audiencia', hoje=None, uf=''):
    """Abre a tarefa da Dra. Faya de validar o que a audiencia gerou. Uma por processo e
    audiencia. Mesmo sem nada achado a tarefa nasce, para ninguem ficar sem conferir."""
    garantir(c)
    hoje = hoje or dt.date.today()
    agora = time.time()
    cadeia = 'audiencia:%s:%s' % (processo, str(data_audiencia)[:10])
    if c.execute('SELECT 1 FROM tarefas WHERE cadeia=?', (cadeia,)).fetchone():
        return None
    linhas = ['PROVIDENCIA: %s | PRAZO: %s' % (p['tipo'], p.get('prazo') or '-') for p in (providencias or [])]
    topo = ('\n'.join(linhas) if linhas else 'PROVIDENCIA: (a automacao nao achou nenhuma na ata)') + \
        '\n(uma providencia por linha; apague a que nao procede, corrija o tipo ou a data e acrescente o que faltar no mesmo formato)'
    partes = ('%s x %s' % (cliente or '', adversa or '')).strip(' x')
    corpo = ('%s\n\nValidar o que a audiencia de %s gerou. A automacao leu o processo inteiro e a ata e levantou as '
             'providencias acima. Ao concluir, cada linha que ficar vira tarefa: as de peca (razoes finais, replica, laudo, '
             'quesitos) ja nascem com a cadeia inteira e a primeira versao em fila; pericia e nova audiencia vao para a '
             'Dra. Faya cadastrar na Agenda.%s%s\n\nO QUE A ATA DIZ:\n%s'
             % (topo, _br(data_audiencia), ('\nAta: %s' % link_ata) if link_ata else '',
                ('\n' + observacao) if observacao else '',
                '\n'.join('- %s%s: "%s"' % (p['tipo'], (' (%s dias)' % p['dias']) if p.get('dias') else '', p['trecho'][:300])
                          for p in (providencias or [])) or '- nada identificado; conferir a ata nos autos'))
    curto = min([_data(p['prazo']) for p in (providencias or []) if p.get('prazo')] or [None], key=lambda d: d or dt.date.max)
    dia = FER.proximo_dia_util(hoje, uf, incluir_hoje=True)
    cur = c.execute(
        "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, prazo_fatal, prazo_interno, "
        "trilha, prioridade, status, origem, origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa) "
        "VALUES ('VALIDAR PROVIDENCIAS DA AUDIENCIA', ?, ?, ?, ?, ?, ?, ?, ?, 'PECA', 'importante', 'aberta', 'motor', ?, ?, ?, ?, ?, 1)",
        (' - '.join(x for x in ('VALIDAR AS PROVIDENCIAS DA AUDIENCIA DE %s' % _br(data_audiencia), partes, processo) if x), corpo,
         processo, cliente or None, adversa or None, dia.isoformat(), curto.isoformat() if curto else None, dia.isoformat(),
         cadeia, por, agora, agora, cadeia))
    b = quem('Dra. Faya')
    c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) VALUES (?,?,?,1,0)',
              (cur.lastrowid, b['id'], b['nome']))
    historico(c, 'processo', processo, 'pos-audiencia', 'audiencia de %s: %s; validacao da Dra. Faya #%s'
              % (_br(data_audiencia), ', '.join(p['tipo'] for p in (providencias or [])) or 'nada identificado', cur.lastrowid), por)
    c.commit()
    return {'cadeia': cadeia, 'tarefa': cur.lastrowid, 'providencias': [p['tipo'] for p in (providencias or [])]}


def _abrir_providencias_validadas(c, t, por):
    """A Dra. Faya concluiu a validacao: cada linha PROVIDENCIA que ficou vira tarefa."""
    agora = time.time()
    hoje = dt.date.today()
    criadas = []
    partes = ('%s x %s' % (t.get('cliente') or '', t.get('parte_adversa') or '')).strip(' x')
    for m in re.finditer(r'^\s*PROVID[EÊ]NCIA\s*:\s*([^|\n]+?)\s*(?:\|\s*PRAZO\s*:\s*([^\n|]*))?\s*$',
                         str(t.get('descricao') or ''), flags=re.M | re.I):
        dito = _norm(m.group(1))
        if not dito or dito.startswith('('):
            continue
        bruto = (m.group(2) or '').strip()
        br = re.match(r'(\d{2})/(\d{2})/(\d{4})', bruto)
        prazo = _data('%s-%s-%s' % (br.group(3), br.group(2), br.group(1))) if br else _data(bruto)
        tipo, para, peca = next(((tp, pa, pc) for rx, tp, pa, pc in _PROVIDENCIA_TAREFA if rx.search(dito)), (dito[:60], 'Dra. Faya', False))
        if c.execute("SELECT 1 FROM tarefas WHERE origem='motor' AND origem_ref=? AND tipo=?", (t['cadeia'], tipo)).fetchone():
            continue
        dia = prazo or FER.proximo_dia_util(hoje, incluir_hoje=True)
        texto = _OQUE.get(tipo) or ('%s: prazo fixado na audiencia%s. A automacao monta a cadeia e, havendo skill, a primeira versao.'
                                    % (tipo.title(), (', ate %s' % _br(prazo)) if prazo else ''))
        cur = c.execute(
            "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, prazo_fatal, prazo_interno, "
            "trilha, prioridade, status, origem, origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,'importante','aberta','motor',?,?,?,?,?,?)",
            (tipo, ' - '.join(x for x in (tipo, partes, t.get('processo_numero')) if x),
             texto + '\n\nValidado por %s na tarefa #%s (%s).' % (por, t['id'], t['cadeia']), t.get('processo_numero'),
             t.get('cliente'), t.get('parte_adversa'), dia.isoformat(), prazo.isoformat() if prazo else None,
             (FER.prazo_interno(prazo, 2) if prazo else dia).isoformat(), 'PECA' if peca else 'MEIO', t['cadeia'], por, agora, agora,
             None if peca else t['cadeia'], None if peca else 2))
        r = quem(para)
        c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) VALUES (?,?,?,1,0)',
                  (cur.lastrowid, r['id'], r['nome']))
        criadas.append({'id': cur.lastrowid, 'tipo': tipo, 'para': r['nome'], 'prazo': prazo.isoformat() if prazo else None, 'peca': peca})
    historico(c, 'tarefa', t['id'], 'providencias-validadas', 'validadas por %s: %s'
              % (por, ', '.join('#%s %s' % (x['id'], x['tipo']) for x in criadas) or 'nenhuma'), por)
    return criadas


# ---------------------------------------------------------------------------
# Fluxo passo a passo: a cadeia nao nasce inteira. Cada tarefa traz a
# providencia a executar e a PROXIMA ETAPA SUGERIDA; quem executa clica em "Concluir e
# encaminhar" e a tarefa seguinte nasce para o responsavel. Quando a seguinte e do João,
# ela entra na fila, faz o intake e, ao entregar, abre ela mesma a tarefa seguinte.
# O gabarito das etapas fica na ficha da cadeia (motor_fichas.ficha['etapas']).
# Uma pessoa por tarefa; o João sozinha nas dela; a Dra. Faya recebe relatorio.
# ---------------------------------------------------------------------------

def gabarito_da_cadeia(c, cadeia):
    """(ficha, etapas) da cadeia; etapas e o gabarito das proximas tarefas."""
    r = c.execute('SELECT ficha FROM motor_fichas WHERE cadeia=?', (cadeia,)).fetchone()
    try:
        f = json.loads(r['ficha']) if r and r['ficha'] else {}
    except (ValueError, TypeError):
        f = {}
    return f, list(f.get('etapas') or [])


def proxima_da_cadeia(c, cadeia, etapa_atual):
    """O gabarito da etapa seguinte a `etapa_atual`, ou None no fim da cadeia."""
    _, etapas = gabarito_da_cadeia(c, cadeia)
    cand = [e for e in etapas if int(e.get('etapa') or 0) > int(etapa_atual or 0)]
    return dict(min(cand, key=lambda e: int(e.get('etapa') or 0))) if cand else None


def etapa_do_gabarito(c, cadeia, etapa):
    _, etapas = gabarito_da_cadeia(c, cadeia)
    for e in etapas:
        if int(e.get('etapa') or 0) == int(etapa or 0):
            return dict(e)
    return None


def resumo_proxima(c, t):
    """O que a tela mostra no perfil: a proxima etapa sugerida de uma tarefa aberta da cadeia."""
    if not t or not t.get('cadeia') or t.get('status') != 'aberta':
        return None
    tpl = proxima_da_cadeia(c, t['cadeia'], t.get('etapa'))
    if not tpl:
        return None
    q = quem(tpl.get('para'))
    return {'etapa': tpl.get('etapa'), 'tipo': _norm(tpl.get('tipo')), 'rotulo': tpl.get('rotulo') or _norm(tpl.get('tipo')),
            'para': (q or {}).get('nome') or tpl.get('para'), 'automacao': bool(q and q['id'] == AUTOMACAO_ID),
            'data': tpl.get('data'), 'pede_link': _norm(tpl.get('tipo')) in (TT.REVISAO, TT.AJUSTES, TT.PROTOCOLO)}


def _links_da_descricao(desc):
    out = []
    for u in _LINK.findall(str(desc or '')):
        u = u.rstrip('.,;:)')
        if 'sistema.escritorio.adv.br' in u or u in out:
            continue
        out.append(u)
    return out


def link_editavel(desc):
    """O primeiro link de Google Docs da descricao (a versao editavel, que e onde a pessoa revisa)."""
    for u in _links_da_descricao(desc):
        if 'docs.google.com/document' in u:
            return u
    return None


_REFAZER = re.compile(r'^\s*REFAZER\b\s*[:\-]?\s*(.*)$', flags=re.M | re.I)


def texto_da_etapa(tpl, bloco='', proxima=None, bloco_primeiro=False):
    """O texto da tarefa que nasce: a providencia (gabarito), a entrega da etapa anterior e a proxima sugerida."""
    corpo = (tpl.get('texto') or '').strip()
    partes = [bloco.strip(), corpo] if bloco_primeiro else [corpo, bloco.strip()]
    if proxima:
        q = quem(proxima.get('para'))
        nome = (q or {}).get('nome') or str(proxima.get('para') or '')
        pede = _norm(proxima.get('tipo')) in (TT.REVISAO, TT.AJUSTES, TT.PROTOCOLO)
        partes.append('PRÓXIMA ETAPA SUGERIDA: %s (%s%s). Com a providência feita, clique em "Concluir e encaminhar para %s"%s.'
                      % (proxima.get('rotulo') or _norm(proxima.get('tipo')), nome,
                         (', ' + _br(proxima.get('data'))) if proxima.get('data') else '', nome.split()[0],
                         ' e informe o link da entrega' if pede else ''))
    else:
        partes.append('ÚLTIMA ETAPA DA CADEIA: ao concluir, a cadeia termina.')
    return '\n\n'.join(p for p in partes if p)


def nascer_proxima(c, atual, por, links=None, bloco='', agenda=None, tpl=None, fila_extra=None, hoje=None, bloco_primeiro=False):
    """Cria a tarefa da proxima etapa (gabarito) a partir da tarefa `atual` (dict). `links`: as URLs
    da entrega (lista); `bloco`: texto pronto da entrega (vale no lugar dos links); `tpl`: gabarito
    explicito (usado no REFAZER e no retorno do João); `fila_extra`: JSON gravado em
    producao_fila.resultado (orientacao do refazer e para onde a entrega volta). Devolve a nova."""
    garantir(c)
    cadeia = atual.get('cadeia')
    if not cadeia:
        return None
    ficha, _ = gabarito_da_cadeia(c, cadeia)
    tpl = tpl or proxima_da_cadeia(c, cadeia, atual.get('etapa'))
    if not tpl:
        return None
    etapa = int(tpl.get('etapa') or 0)
    ja = c.execute("SELECT id FROM tarefas WHERE cadeia=? AND etapa=? AND status='aberta' AND id != ?",
                   (cadeia, etapa, int(atual.get('id') or 0))).fetchone()
    if ja:
        return {'id': ja['id'], 'ja_existia': True, 'etapa': etapa}
    q = quem(tpl.get('para')) or quem('Dra. Faya')
    hoje = hoje or dt.date.today()
    data = _data(tpl.get('data')) or hoje
    if data < hoje:
        data = hoje
    tipo = _norm(tpl.get('tipo'))
    rotulo = tpl.get('rotulo') or tipo
    proxima2 = proxima_da_cadeia(c, cadeia, etapa)
    entrega = bloco or ('ENTREGA DA ETAPA ANTERIOR (%s, %s):\n%s' % (por, dt.datetime.now().strftime('%d/%m %H:%M'),
                                                                     '\n'.join(links)) if links else '')
    desc = texto_da_etapa(tpl, entrega, proxima2, bloco_primeiro)
    if tpl.get('skill'):
        desc += '\nSkill da revisao: %s' % tpl['skill']
    if tpl.get('skill_producao'):
        desc += '\nSkill da primeira versao: %s' % tpl['skill_producao']
    iid_txt = cadeia.split(':')[-1] if cadeia.startswith('intim:') else ''
    ref = iid_txt or str(atual.get('origem_ref') or cadeia)
    # as cadeias antigas ja tiveram tarefas desses tipos para a mesma intimacao (UNIQUE origem+ref+tipo):
    # a que nasce do encaminhar ganha o sufixo :e<etapa> quando o tipo ja existe
    ref_novo = ref
    if c.execute("SELECT 1 FROM tarefas WHERE origem='motor' AND origem_ref=? AND tipo=?", (ref, _norm(tpl.get('tipo')))).fetchone():
        ref_novo = '%s:e%s' % (ref, etapa)
    processo = atual.get('processo_numero') or ficha.get('processo') or ''
    cliente = (atual.get('cliente') or ficha.get('cliente') or '').strip()
    adversa = (atual.get('parte_adversa') or ficha.get('parte_adversa') or '').strip()
    desc += '\n\nEtapa %s da cadeia %s (intimacao %s). Processo: %s' % (etapa, cadeia, ref, processo or 'sem numero')
    partes = ('%s x %s' % (cliente, adversa)).strip(' x') if (cliente or adversa) else ''
    titulo = ' - '.join(x for x in (rotulo, partes, processo) if x)
    agora = time.time()
    cur = c.execute(
        "INSERT INTO tarefas (tipo, titulo, descricao, processo_numero, cliente, parte_adversa, data, prazo_fatal, prazo_interno, "
        "trilha, prioridade, status, origem, origem_ref, criado_por, criado_em, atualizado_em, cadeia, etapa) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,'importante','aberta','motor',?,?,?,?,?,?)",
        (tipo, titulo, desc, processo or None, cliente or None, adversa or None, data.isoformat(),
         tpl.get('prazo_fatal') or atual.get('prazo_fatal') or ficha.get('vencimento'),
         tpl.get('prazo_interno') or data.isoformat(), atual.get('trilha') or ficha.get('trilha'), ref_novo, por, agora, agora, cadeia, etapa))
    tid = cur.lastrowid
    c.execute('INSERT OR REPLACE INTO tarefa_responsaveis (tarefa_id, usuario_id, nome, importante, urgente) VALUES (?,?,?,1,0)',
              (tid, q['id'], q['nome']))
    historico(c, 'tarefa', tid, 'criada', 'nasceu do encaminhar da tarefa #%s: etapa %s (%s) para %s'
              % (atual.get('id'), etapa, tipo, q['nome']), por)
    fila = None
    if q['id'] == AUTOMACAO_ID:
        iid = int(iid_txt) if iid_txt.isdigit() else None
        extra = json.dumps(fila_extra, ensure_ascii=False) if fila_extra else None
        if tipo == TT.REVISAO:
            c.execute('INSERT INTO revisao_fila (tarefa_id, tarefa_peca_id, intimacao_id, processo_numero, skill, links, status, criado_em) '
                      'VALUES (?,?,?,?,?,?,?,?)',
                      (tid, atual.get('id'), iid, processo or None, tpl.get('skill') or skill_de_revisao(ficha.get('ato')),
                       json.dumps(links or []), 'aguardando' if links else 'sem-link', agora))
            fila = 'revisao'
        elif tipo in (TT.PECA, TT.ANALISE):
            modo = 'analise' if tipo == TT.ANALISE else 'v1'
            skill = tpl.get('skill_analise') if modo == 'analise' else (tpl.get('skill_producao') or skill_de_producao(ficha.get('ato')) or 'sem-skill')
            c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, resultado, criado_em, modo) "
                      "VALUES (?,?,?,?,?,?,?,?)", (tid, iid, processo or None, skill, 'aguardando', extra, agora, modo))
            fila = modo
        else:
            modos = {'CALCULO DE HONORARIOS': ('honorarios', 'calculo-honorarios'), 'COMUNICAR CLIENTE AUDIENCIA': ('pop18', 'pop-18-audiencia'),
                     'RECADO PARA PARCEIRO': ('parceiro', 'encaminhar-ao-parceiro'), 'ROTEIRO': ('roteiro', 'roteiro-%s' % (tpl.get('evento') or 'audiencia'))}
            if tipo in modos:
                c.execute("INSERT INTO producao_fila (tarefa_id, intimacao_id, processo_numero, skill, status, criado_em, modo) "
                          "VALUES (?,?,?,?,?,?,?)", (tid, iid, processo or None, modos[tipo][1], 'aguardando', agora, modos[tipo][0]))
                fila = modos[tipo][0]
    c.commit()
    return {'id': tid, 'tipo': tipo, 'etapa': etapa, 'para': q['nome'], 'automacao': q['id'] == AUTOMACAO_ID,
            'data': data.isoformat(), 'fila': fila, 'titulo': titulo}


def encaminhar(c, tarefa_id, por, link=None, obs=None, agenda=None, hoje=None):
    """O botao "Concluir e encaminhar": conclui a tarefa e faz nascer a proxima do gabarito, com o link
    da entrega. Uma linha REFAZER: na descricao manda a peca de volta para o João (tarefa dela),
    que ao entregar reabre esta etapa para a mesma pessoa."""
    garantir(c)
    row = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not row:
        raise LookupError('tarefa %s nao existe' % tarefa_id)
    t = dict(row)
    if t['status'] != 'aberta':
        raise ValueError('a tarefa ja esta concluida')
    if not t.get('cadeia'):
        raise ValueError('a tarefa nao faz parte de uma cadeia')
    desc = str(t.get('descricao') or '')
    mref = _REFAZER.search(desc)
    links = [link.strip()] if (link or '').strip() else []
    if not links:
        ed = link_editavel(desc)
        links = [ed] if ed else _links_da_descricao(desc)[:1]
    agora = time.time()
    c.execute('UPDATE tarefa_responsaveis SET concluido_em=? WHERE tarefa_id=? AND concluido_em IS NULL', (agora, tarefa_id))
    c.execute("UPDATE tarefas SET status='concluida', concluida_em=?, atualizado_em=?, descricao=COALESCE(descricao,'') || ? WHERE id=?",
              (agora, agora, '\n\nENCAMINHADA por %s em %s%s' % (por, dt.datetime.now().strftime('%d/%m/%Y %H:%M'),
                                                                 (': ' + str(obs).strip()[:800]) if (obs or '').strip() else ''), tarefa_id))
    c.commit()
    orientacao = None
    nova = None
    if mref:
        # refazer: o João ganha a tarefa dela; a entrega volta para esta etapa (mesma pessoa)
        orientacao = mref.group(1).strip()[:1500] or 'refazer conforme a orientacao da tarefa'
        ficha, _ = gabarito_da_cadeia(c, t['cadeia'])
        volta = etapa_do_gabarito(c, t['cadeia'], t.get('etapa')) or {
            'etapa': t.get('etapa'), 'tipo': t.get('tipo'), 'para': 'Dra. Faya', 'rotulo': (t.get('titulo') or '').split(' - ')[0], 'texto': ''}
        volta['texto'] = (volta.get('texto') or '').strip() or 'Revisar a nova versao do João.'
        tpl_ref = {'etapa': int(t.get('etapa') or 0), 'tipo': TT.PECA, 'para': 'João', 'rotulo': 'REFAZER A PEÇA (João)',
                   'skill_producao': volta.get('skill_producao') or skill_de_producao(ficha.get('ato')),
                   'texto': 'João: refazer a peça conforme a orientação de %s: %s\nAo entregar, a tarefa de revisão volta para %s.'
                            % (por, orientacao, por)}
        historico(c, 'tarefa', tarefa_id, 'refazer', '%s pediu para refazer: %s' % (por, orientacao), por)
        nova = nascer_proxima(c, t, por, links, agenda=agenda, tpl=tpl_ref, hoje=hoje,
                              fila_extra={'refazer': orientacao, 'pedido_por': por, 'volta_para': volta})
    else:
        try:
            ao_concluir(c, tarefa_id, por, agenda)          # protocolo: [ok] no PF e atualizar cliente
        except Exception:
            pass
        nova = nascer_proxima(c, t, por, links, agenda=agenda, hoje=hoje)
    historico(c, 'tarefa', tarefa_id, 'encaminhada', 'encaminhada para #%s (%s, %s)' % (
        (nova or {}).get('id'), (nova or {}).get('tipo'), (nova or {}).get('para')) if nova else 'encaminhada: fim da cadeia', por)
    c.commit()
    return {'concluida': tarefa_id, 'nova': nova, 'refazer': orientacao, 'links': links}


def apos_concluir(c, tarefa_id, por, agenda=None, hoje=None):
    """Quem usa o botao Concluir comum numa tarefa da cadeia nao trava o fluxo: se o gabarito tem
    proxima etapa e nao ha tarefa aberta dela, ela nasce aqui (sem link informado, vai o editavel)."""
    row = c.execute('SELECT * FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not row or row['status'] != 'concluida' or not row['cadeia']:
        return None
    t = dict(row)
    if c.execute("SELECT 1 FROM tarefas WHERE cadeia=? AND etapa>? AND status='aberta'", (t['cadeia'], int(t.get('etapa') or 0))).fetchone():
        return None
    if not proxima_da_cadeia(c, t['cadeia'], t.get('etapa')):
        return None
    ed = link_editavel(t.get('descricao'))
    return nascer_proxima(c, t, por, [ed] if ed else _links_da_descricao(t.get('descricao'))[:1], agenda=agenda, hoje=hoje)


def _so_automacao(c, tarefa_id):
    return c.execute('SELECT COUNT(*) FROM tarefa_responsaveis WHERE tarefa_id=? AND usuario_id != ?',
                     (tarefa_id, AUTOMACAO_ID)).fetchone()[0] == 0


def cadeia_da_tarefa(c, tarefa_id):
    """As irmas da mesma cadeia, para a tela mostrar 'etapa 2 de 4'."""
    garantir(c)
    t = c.execute('SELECT cadeia FROM tarefas WHERE id=?', (tarefa_id,)).fetchone()
    if not t or not t['cadeia']:
        return []
    out = []
    for r in c.execute('SELECT id, etapa, tipo, titulo, status, data FROM tarefas WHERE cadeia=? ORDER BY etapa, id',
                       (t['cadeia'],)):
        d = dict(r)
        d['responsaveis'] = [x[0] for x in c.execute(
            'SELECT nome FROM tarefa_responsaveis WHERE tarefa_id=?', (r['id'],))]
        out.append(d)
    return out


if __name__ == '__main__':
    hoje = dt.date(2026, 12, 10)

    def tipos(r):
        return [e['tipo'] for e in r['etapas']]

    def paras(r):
        return [e['para'] for e in r['etapas']]

    M = {'trilha': 'PECA', 'titularidade': 'NOSSO', 'cliente': 'FICTICIA A', 'parte_adversa': 'INSS (EXEMPLO)',
         'responsavel': 'Dra. Faya', 'conferencia': {}}

    # --- cadeias (sem banco). Exemplos ficticios.
    # 1) intimacao de pericia: preparo (operacional) + orientacao da cliente, com PF na data da pericia
    r = cadeia_para(dict(M, ato='PERICIA', vencimento=None, prazo_fatal_interno=None),
                    {'id': 9001, 'processo': '0000001-00.2026.4.01.9999', 'texto': 'Designada pericia medica para 20/01/2027 as 09:00.'},
                    hoje=hoje)
    assert r['familia'] == 'pericia' and tipos(r) == [TT.PREPARO_PERICIA, TT.ACOMPANHAMENTO], r
    assert paras(r) == ['João Vitor', 'João Vitor'] and r['pf']['data'] == '2027-01-20', r
    assert r['etapas'][0]['data'] == '2027-01-13' and r['etapas'][1]['data'] == '2027-01-18', [e['data'] for e in r['etapas']]

    # 2) intimacao de laudo: impugnacao (operacional), revisao (revisora), ajustes e protocolo
    r = cadeia_para(dict(M, ato='IMPUGNACAO DE LAUDO', vencimento='2027-01-15', prazo_fatal_interno='2027-01-12'),
                    {'id': 9002, 'processo': '0000002'}, hoje=hoje)
    assert tipos(r) == [TT.IMPUGNACAO_LAUDO, TT.REVISAO, TT.AJUSTES, TT.PROTOCOLO], tipos(r)
    assert paras(r) == ['João Vitor', 'Dra. Faya', 'João Vitor', 'João Vitor'], paras(r)
    assert r['pf']['data'] == '2027-01-12' and r['pf']['vencimento'] == '2027-01-15'

    # 3) sentenca do Juizado: recurso inominado (Turma Recursal), com a decisao da revisora antes
    r = cadeia_para(dict(M, ato='SENTENCA', vencimento='2027-01-20', prazo_fatal_interno='2027-01-18'),
                    {'id': 9003, 'processo': '0000003', 'texto': 'Juizado Especial Federal: sentenca de improcedencia.'}, hoje=hoje)
    assert tipos(r) == [TT.ANALISE, TT.RECURSO_TURMA_RECURSAL, TT.REVISAO, TT.AJUSTES, TT.PROTOCOLO], tipos(r)
    assert r['etapas'][1]['rotulo'] == 'RECURSO INOMINADO' and r['etapas'][0]['para'] == 'Dra. Faya', r
    assert paras(r)[-1] == 'João Vitor, Dra. Faya', paras(r)           # recurso: a revisora protocola junto

    # 4) RPV expedida: acompanhar o pagamento (operacional) e lancar a receita e pagar a cliente (revisora)
    r = cadeia_para(dict(M, ato='EXPEDICAO DE RPV', vencimento=None, prazo_fatal_interno=None),
                    {'id': 9004, 'processo': '0000004', 'texto': 'Expedida RPV em favor da autora.'}, hoje=hoje)
    assert r['familia'] == 'rpv' and tipos(r) == [TT.RPV_PRECATORIO, 'LANCAMENTO DE RECEITA'], tipos(r)
    assert paras(r) == ['João Vitor', 'Dra. Faya'] and r['pf'] is None

    # 5) acordao: cabimento pela revisora; TRF -> REsp (STJ); Turma Recursal -> TNU
    r = cadeia_para(dict(M, ato='ACORDAO', vencimento='2027-01-25', prazo_fatal_interno='2027-01-21'),
                    {'id': 9005, 'processo': '0000005', 'texto': 'Acordao da 2a Turma do TRF1.'}, hoje=hoje)
    assert tipos(r)[0] == TT.ANALISE and r['etapas'][1]['rotulo'] == 'RECURSO ESPECIAL (STJ)', r
    r = cadeia_para(dict(M, ato='ACORDAO', vencimento='2027-01-25', prazo_fatal_interno='2027-01-21'),
                    {'id': 9006, 'processo': '0000006', 'texto': 'Acordao da Turma Recursal do Juizado.'}, hoje=hoje)
    assert r['etapas'][1]['rotulo'] == 'PEDIDO DE UNIFORMIZACAO (TNU)' and r['etapas'][1]['tipo'] == TT.RECURSO_TURMA_RECURSAL, r

    # 6) exigencia do INSS e indeferimento (recurso ao CRPS)
    r = cadeia_para(dict(M, ato='EXIGENCIA', vencimento='2027-01-14', prazo_fatal_interno='2027-01-12'), {'id': 9007, 'processo': '0007'}, hoje=hoje)
    assert tipos(r)[0] == TT.CUMPRIMENTO_EXIGENCIA and r['pf']['data'] == '2027-01-12', tipos(r)
    r = cadeia_para(dict(M, ato='INDEFERIMENTO', vencimento='2027-01-30', prazo_fatal_interno='2027-01-26'), {'id': 9008, 'processo': '0008'}, hoje=hoje)
    assert tipos(r)[1] == TT.RECURSO_CRPS and r['etapas'][1]['rotulo'] == 'RECURSO AO CRPS', tipos(r)

    # 7) nao recorrer e processo de parceira: nenhuma cadeia de peca
    r = cadeia_para(dict(M, ato='SENTENCA', decisao_recurso='NAO_RECORRER', vencimento='2027-01-20', prazo_fatal_interno='2027-01-18'),
                    {'id': 9009, 'processo': '0009'}, hoje=hoje)
    assert r['familia'] == 'nao_recorrer' and tipos(r) == [VERIFICAR_RECURSO], r
    r = cadeia_para(dict(M, carteira='parceira', ato='REPLICA', vencimento='2027-01-20', prazo_fatal_interno='2027-01-18'),
                    {'id': 9010, 'processo': '0010'}, hoje=hoje)
    assert tipos(r) == [COMUNICAR_PARCEIRA], r

    # 8) pessoas: a revisora e a operacional resolvem pelo nome e pelo papel
    assert quem('Dra. Faya')['id'] == REVISORA_ID and quem('João Vitor')['id'] == _OPERACIONAL['id']
    assert quem('operacional')['nome'] == _OPERACIONAL['nome'] and quem('nao existe') is None

    # --- banco de teste: cadastro, passagem de etapa e nao recorrer
    def banco():
        b = sqlite3.connect(':memory:')
        b.row_factory = sqlite3.Row
        b.execute('''CREATE TABLE tarefas (id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT, titulo TEXT, descricao TEXT,
            processo_numero TEXT, lawsuits_id TEXT, cliente TEXT, parte_adversa TEXT, pasta_drive TEXT, data TEXT, hora TEXT,
            prazo_fatal TEXT, prazo_interno TEXT, trilha TEXT, prioridade TEXT, status TEXT DEFAULT 'aberta', origem TEXT,
            origem_ref TEXT, criado_por TEXT, criado_em REAL, atualizado_em REAL, concluida_em REAL, evento_id TEXT)''')
        b.execute('CREATE UNIQUE INDEX ix ON tarefas(origem, origem_ref, tipo)')
        b.execute('''CREATE TABLE tarefa_responsaveis (id INTEGER PRIMARY KEY AUTOINCREMENT, tarefa_id INTEGER,
            usuario_id INTEGER, nome TEXT, concluido_em REAL, importante INTEGER DEFAULT 0, urgente INTEGER DEFAULT 0)''')
        b.execute('CREATE UNIQUE INDEX ixr ON tarefa_responsaveis(tarefa_id, usuario_id)')
        garantir(b)
        return b

    def tid_de(b, cadeia, tipo):
        return b.execute('SELECT id FROM tarefas WHERE cadeia=? AND tipo=?', (cadeia, tipo)).fetchone()[0]

    b = banco()
    it = {'id': 500, 'processo': '0002'}
    r2 = cadeia_para(dict(M, ato='RECURSO ORDINARIO', vencimento='2027-01-20', prazo_fatal_interno='2027-01-18'), it, hoje=hoje)
    rel = cadastrar(b, it, dict(M, ato='RECURSO ORDINARIO', vencimento='2027-01-20', prazo_fatal_interno='2027-01-18'),
                    r2['etapas'], 'Dra. Faya (teste)', agenda=None)
    assert len(rel['tarefas']) == 5 and cadastrar(b, it, {}, r2['etapas'], 'x', agenda=None)['tarefas'] == [], 'fechamento duplicou'
    analise = tid_de(b, 'intim:500', TT.ANALISE)
    # a revisora decide NAO RECORRER: a cadeia para e as etapas seguintes saem da fila
    b.execute("UPDATE tarefas SET descricao=? WHERE id=?", ('PECA: NAO RECORRER\nAcordo do cliente nao sera fechado.', analise))
    b.execute("UPDATE tarefas SET status='concluida' WHERE id=?", (analise,))
    b.execute("UPDATE tarefa_responsaveis SET concluido_em=1 WHERE tarefa_id=?", (analise,))
    pn = ao_concluir(b, analise, 'Dra. Faya (teste)')
    assert pn['nao_recorrer'] and b.execute("SELECT COUNT(*) FROM tarefas WHERE cadeia='intim:500' AND status='cancelada'").fetchone()[0] == 4, pn

    # a outra cadeia segue: a peca concluida passa a vez para a revisao da revisora (com revisao_fila)
    b = banco()
    it = {'id': 501, 'processo': '0011'}
    r3 = cadeia_para(dict(M, ato='IMPUGNACAO DE LAUDO', vencimento='2027-01-15', prazo_fatal_interno='2027-01-12'), it, hoje=hoje)
    cadastrar(b, it, {}, r3['etapas'], 'Dra. Faya (teste)', agenda=None)
    peca = tid_de(b, 'intim:501', TT.IMPUGNACAO_LAUDO)
    b.execute("UPDATE tarefas SET status='concluida', descricao=? WHERE id=?",
              ('Impugnacao pronta: https://drive.google.com/file/d/EX1/view', peca))
    b.execute("UPDATE tarefa_responsaveis SET concluido_em=1 WHERE tarefa_id=?", (peca,))
    pa = ao_concluir(b, peca, 'João Vitor (teste)')
    assert pa['proxima']['tipo'] == TT.REVISAO and pa['revisao_fila'] is not None, pa
    assert b.execute("SELECT importante FROM tarefa_responsaveis WHERE tarefa_id=?", (pa['proxima']['id'],)).fetchone()[0] == 1

    # varredura: replica cadastrada depois de uma ata entra na cadeia previdenciaria (peca de replica, revisao, ajustes, protocolo)
    b = banco()
    b.execute("INSERT INTO tarefas (tipo, titulo, status, origem, origem_ref, cadeia, etapa, processo_numero, cliente, prazo_fatal, data) "
              "VALUES ('REPLICA', 'REPLICA - FICTICIA A - 0012', 'aberta', 'manual', 'manual:12', NULL, NULL, '0012', 'FICTICIA A', "
              "'2027-02-02', '2026-12-10')")
    rv = varrer_tarefas_para_producao(b, agenda=None, hoje=hoje)
    assert len(rv) == 1 and rv[0]['cadeia'].startswith('tarefa:'), rv
    assert [e['tipo'] for e in rv[0]['etapas']] == [TT.REVISAO, TT.AJUSTES, TT.PROTOCOLO], rv

    print('motor_tarefas (previdenciario): bateria ok (pericia com preparo e orientacao; laudo; sentenca com recurso inominado; '
          'acordao com TNU/REsp; RPV; exigencia; CRPS; nao recorrer cancela a cadeia; passagem de etapa; varredura de replica)')
