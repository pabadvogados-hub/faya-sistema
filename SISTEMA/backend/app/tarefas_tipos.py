"""Vocabulario unico dos tipos de tarefa (fase 2, T1, 03/11/2026).

Antes havia tres vocabularios sem chave entre si: `tarefa_tipos.nome` (ADVBOX, com acento), os tipos do
catalogo do motor (catalogo_tarefas.json) e os nomes que o motor grava (sem acento, via `_norm`). Em
`tarefas.tipo` conviviam PETICAO DE MEIO e PETIÇÃO DE MEIO, REVISAO e REVISAO DE PEÇA.

Regra: o tipo gravado em tarefas.tipo e SEMPRE a forma normalizada (maiusculas, sem acento). Este modulo e
o unico lugar onde ficam
  * a funcao que normaliza (`norm_tipo`), usada pelo motor e pelo router;
  * os nomes dos tipos de etapa da cadeia (constantes), que o motor e o router importam;
  * o mapa tipo -> familia da etapa (producao, revisao, protocolo, ciencia), fundacao da decisao da Advogada de
    que, em cada etapa do fechamento, so aparecem os tipos da familia daquela etapa (secao 10, Ajuste 1;
    o filtro na tela e da fase 6);
  * a semente de `tarefa_tipos` (`semear`): so as constantes acima, nunca o catalogo.

Bateria: python -m app.tarefas_tipos
"""
import os
import re
import unicodedata


def norm_tipo(s):
    """Tipo de tarefa sem acento, em maiusculas: 'PETIÇÃO DE MEIO' e 'PETICAO DE MEIO' viram uma so."""
    s = unicodedata.normalize('NFKD', str(s or ''))
    return ''.join(ch for ch in s if not unicodedata.combining(ch)).upper().strip()


# ---------------------------------------------------------------- tipos de etapa da cadeia
ANALISE = 'ANALISE'
PECA = 'PECA'
REVISAO = 'REVISAO'
AJUSTES = 'AJUSTES'
PROTOCOLO = 'PROTOCOLO'
PETICAO_DE_MEIO = 'PETICAO DE MEIO'
CIENCIA = 'CIENCIA'
ATUALIZAR_CLIENTE = 'ATUALIZAR CLIENTE'
ACOMPANHAMENTO = 'ACOMPANHAMENTO'
DILIGENCIA = 'DILIGENCIA'
EMITIR_GUIA = 'EMITIR GUIA'
ENVIAR_AO_CONTADOR = 'ENVIAR AO CONTADOR'
COMENTARIO = 'COMENTARIO'
REVISAO_DE_PECA = 'REVISAO DE PECA'          # nome da tarefa no ADVBOX; o motor chama a mesma coisa de REVISAO

TIPOS_CADEIA = (ANALISE, PECA, REVISAO, AJUSTES, PROTOCOLO, PETICAO_DE_MEIO, CIENCIA, ATUALIZAR_CLIENTE,
                ACOMPANHAMENTO, DILIGENCIA, EMITIR_GUIA, ENVIAR_AO_CONTADOR)
# os demais tipos que o motor grava (cada um so aparece em um ponto do motor); entram na semente
# ---------------------------------------------------------------- tipos previdenciarios (Faya Barreiros)
# Lista do escritorio previdenciario (POPs PREV-01..07). Nomes sem acento, como o resto.
ANALISE_PREVIDENCIARIA = 'ANALISE PREVIDENCIARIA'
PLANEJAMENTO_PREVIDENCIARIO = 'PLANEJAMENTO PREVIDENCIARIO'
CALCULO_PREVIDENCIARIO = 'CALCULO PREVIDENCIARIO'
CONFERENCIA_CNIS = 'CONFERENCIA DE CNIS'
REQUERIMENTO_ADMINISTRATIVO = 'REQUERIMENTO ADMINISTRATIVO'
CUMPRIMENTO_EXIGENCIA = 'CUMPRIMENTO DE EXIGENCIA'
PREPARO_PERICIA = 'PREPARO PARA PERICIA'
PREPARO_AVALIACAO_SOCIAL = 'PREPARO PARA AVALIACAO SOCIAL'   # BPC/LOAS
PETICAO_INICIAL = 'PETICAO INICIAL'
REPLICA = 'REPLICA'
IMPUGNACAO_LAUDO = 'IMPUGNACAO DE LAUDO'
QUESITOS = 'QUESITOS'
RECURSO_CRPS = 'RECURSO AO CRPS'
RECURSO_TURMA_RECURSAL = 'RECURSO TURMA RECURSAL'
RECURSO_TRF = 'RECURSO AO TRF'
LIQUIDACAO_CUMPRIMENTO = 'LIQUIDACAO E CUMPRIMENTO'
RPV_PRECATORIO = 'RPV PRECATORIO'
IMPLANTACAO_BENEFICIO = 'IMPLANTACAO DO BENEFICIO'
REVISAO_BENEFICIO = 'REVISAO DE BENEFICIO'
DEMANDA_EXTERNA_CALCULO = 'DEMANDA EXTERNA DE CALCULO'

TIPOS_PREVIDENCIARIOS = (
    ANALISE_PREVIDENCIARIA, PLANEJAMENTO_PREVIDENCIARIO, CALCULO_PREVIDENCIARIO, CONFERENCIA_CNIS,
    REQUERIMENTO_ADMINISTRATIVO, CUMPRIMENTO_EXIGENCIA, PREPARO_PERICIA, PREPARO_AVALIACAO_SOCIAL, PETICAO_INICIAL, REPLICA,
    IMPUGNACAO_LAUDO, QUESITOS, RECURSO_CRPS, RECURSO_TURMA_RECURSAL, RECURSO_TRF, LIQUIDACAO_CUMPRIMENTO,
    RPV_PRECATORIO, IMPLANTACAO_BENEFICIO, REVISAO_BENEFICIO, DEMANDA_EXTERNA_CALCULO,
)

# Responsaveis padrao: o papel, e a pessoa. Os nomes sao buscados na tabela de usuarios pelo nome; a pessoa
# pode ser trocada sem mexer em codigo, por variavel de ambiente (FAYA_RESP_REVISORA, FAYA_RESP_OPERACIONAL).
RESPONSAVEIS_PADRAO = {
    'revisora': os.getenv('FAYA_RESP_REVISORA', 'Faya Barreiros'),      # revisa e assina
    'operacional': os.getenv('FAYA_RESP_OPERACIONAL', 'João Vitor'),    # operacional (prazos, pastas, protocolo)
}

TIPOS_DO_MOTOR = ('COMUNICAR CLIENTE AUDIENCIA', 'ROTEIRO', 'ESTUDAR ROTEIRO', 'CALCULO DE HONORARIOS',
                  'LANCAMENTO DE RECEITA', 'RELATORIO DE CONSULTORIA', 'RECADO PARA PARCEIRO', 'EMITIR BOLETO',
                  'DECISAO DA REVISAO', 'DECISAO DA ESTRATEGIA', 'VALIDAR PROVIDENCIAS DA AUDIENCIA',
                  'INSCRICAO SUSTENTACAO ORAL', 'INICIAL EXECUCAO CUMPRIMENTO SENTENCA', COMENTARIO,
                  # pacote de Intimacoes (13/11/2026): tipos novos das cadeias, dos achados e dos avisos
                  'CONTRAMINUTA', 'VALIDAR ANALISE', 'DECISAO DO CLIENTE', 'VERIFICAR RECURSO DA PARTE CONTRARIA',
                  'COMUNICAR A PARCEIRA', 'CONFIRMAR ACHADO', 'PROPOSTA DO CLIENTE', 'TENTATIVA DE ACORDO',
                  'INFORMAR O PARCEIRO')


def eh_comentario(tipo):
    """COMENTARIO com ou sem acento: os dados antigos continuam com COMENTÁRIO."""
    return norm_tipo(tipo).startswith('COMENT')


# ---------------------------------------------------------------- familia da etapa
FAMILIAS = {'producao': 'Produção', 'revisao': 'Revisão', 'protocolo': 'Protocolo', 'ciencia': 'Ciência'}
# Decisao da Advogada (secao 10, Ajuste 1, 03/11/2026): AJUSTES fica em revisao; ATUALIZAR CLIENTE fica em ciencia,
# junto de CIENCIA e ACOMPANHAMENTO.
_FAMILIA_EXATA = {
    ANALISE: 'producao', PECA: 'producao', PETICAO_DE_MEIO: 'producao', DILIGENCIA: 'producao',
    EMITIR_GUIA: 'producao', ENVIAR_AO_CONTADOR: 'producao',
    REVISAO: 'revisao', AJUSTES: 'revisao', REVISAO_DE_PECA: 'revisao', 'DECISAO DA REVISAO': 'revisao',
    PROTOCOLO: 'protocolo',
    CIENCIA: 'ciencia', ACOMPANHAMENTO: 'ciencia', ATUALIZAR_CLIENTE: 'ciencia',
    # previdenciario: o que e peca (producao), o que e acompanhamento do benefício (ciencia)
    ANALISE_PREVIDENCIARIA: 'producao', PLANEJAMENTO_PREVIDENCIARIO: 'producao', CALCULO_PREVIDENCIARIO: 'producao',
    CONFERENCIA_CNIS: 'producao', REQUERIMENTO_ADMINISTRATIVO: 'producao', CUMPRIMENTO_EXIGENCIA: 'producao',
    PREPARO_PERICIA: 'producao', PREPARO_AVALIACAO_SOCIAL: 'producao', PETICAO_INICIAL: 'producao', REPLICA: 'producao', IMPUGNACAO_LAUDO: 'producao',
    QUESITOS: 'producao', RECURSO_CRPS: 'producao', RECURSO_TURMA_RECURSAL: 'producao', RECURSO_TRF: 'producao',
    LIQUIDACAO_CUMPRIMENTO: 'producao', REVISAO_BENEFICIO: 'producao', DEMANDA_EXTERNA_CALCULO: 'producao',
    RPV_PRECATORIO: 'ciencia', IMPLANTACAO_BENEFICIO: 'ciencia',
    # pacote de Intimacoes (13/11/2026)
    'CONTRAMINUTA': 'producao', 'VALIDAR ANALISE': 'revisao', 'VERIFICAR RECURSO DA PARTE CONTRARIA': 'ciencia',
    'COMUNICAR A PARCEIRA': 'ciencia', 'INFORMAR O PARCEIRO': 'ciencia',
}
# tipos do ADVBOX que nao estao na lista acima, pela palavra que os define
_FAMILIA_POR_PALAVRA = (
    ('protocolo', re.compile(r'^PROTOCOLO|^CADASTRAMENTO DE PETICAO')),
    ('revisao', re.compile(r'^REVISA[OR]|^REANALISE DE PECA')),
    ('ciencia', re.compile(r'^CIENCIA|^ACOMPANH')),
    ('producao', re.compile(r'PETICAO|CONTESTACAO|REPLICA|RECURSO|EMBARGOS|AGRAVO|CONTRARRAZ|RAZOES FINAIS|'
                            r'MANIFESTACAO|IMPUGN|APELACAO|ELABORAR PECA')),
)


def familia_do_tipo(nome):
    """'producao', 'revisao', 'protocolo', 'ciencia', ou None quando o tipo nao e de etapa do fechamento."""
    n = norm_tipo(nome)
    if n in _FAMILIA_EXATA:
        return _FAMILIA_EXATA[n]
    for familia, rx in _FAMILIA_POR_PALAVRA:
        if rx.search(n):
            return familia
    return None


# ---------------------------------------------------------------- semente
def semear(c):
    """INSERT OR IGNORE em tarefa_tipos dos tipos de etapa da cadeia e dos tipos do motor, na forma normalizada.
    So as constantes deste modulo: o campo `advbox` do catalogo usa ' / ' como atalho de sufixo ("AUDIENCIA
    INICIAL / UNA / INSTRUCAO") e nao serve de lista de tipos. Um tipo que ja existe com outro acento
    (PETIÇÃO DE MEIO) nao ganha irmao sem acento: o /tipos junta os dois e a migracao normaliza o antigo.
    Idempotente. Nao faz commit. Devolve quantas linhas criou."""
    existentes = {norm_tipo(r[0]) for r in c.execute('SELECT nome FROM tarefa_tipos')}
    criadas = 0
    for nome, grupo in ([(n, 'Etapa da cadeia') for n in TIPOS_CADEIA] + [(n, 'Motor') for n in TIPOS_DO_MOTOR]
                        + [(n, 'Previdenciario') for n in TIPOS_PREVIDENCIARIOS]):
        n = norm_tipo(nome)
        if n in existentes:
            continue
        cur = c.execute("INSERT OR IGNORE INTO tarefa_tipos (nome, grupo, ativo, origem, criado_em) "
                        "VALUES (?, ?, 1, 'sistema', datetime('now'))", (n, grupo))
        criadas += cur.rowcount or 0
        existentes.add(n)
    return criadas


if __name__ == '__main__':
    import sqlite3
    assert norm_tipo('PETIÇÃO DE MEIO') == norm_tipo('peticao de meio ') == PETICAO_DE_MEIO
    assert norm_tipo('REVISAO DE PEÇA') == REVISAO_DE_PECA and norm_tipo(None) == ''
    assert eh_comentario('COMENTÁRIO') and eh_comentario('COMENTARIO') and not eh_comentario('PROTOCOLO')
    assert familia_do_tipo('PETIÇÃO DE MEIO') == 'producao' and familia_do_tipo('REVISAO DE PEÇA') == 'revisao'
    assert familia_do_tipo('PROTOCOLO (7663169)') == 'protocolo' and familia_do_tipo('LIGAR PARA CLIENTE') is None
    b = sqlite3.connect(':memory:')
    b.execute('CREATE TABLE tarefa_tipos (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE, grupo TEXT, '
              'tmp INTEGER, advbox_id INTEGER, ativo INTEGER DEFAULT 1, origem TEXT DEFAULT \'advbox\', criado_em TEXT)')
    b.execute("INSERT INTO tarefa_tipos (nome) VALUES ('PETIÇÃO DE MEIO')")
    n1 = semear(b)
    assert n1 == len(set(TIPOS_CADEIA) | set(TIPOS_DO_MOTOR) | set(TIPOS_PREVIDENCIARIOS)) - 1 and semear(b) == 0   # PETICAO DE MEIO ja existia com acento
    assert familia_do_tipo('PETICAO INICIAL') == 'producao' and familia_do_tipo('RPV PRECATORIO') == 'ciencia'
    assert familia_do_tipo('RECURSO AO CRPS') == 'producao' and familia_do_tipo('REVISAO DE BENEFICIO') == 'producao'
    assert all(familia_do_tipo(t) for t in TIPOS_PREVIDENCIARIOS)   # todo tipo previdenciario tem familia
    assert len(set(TIPOS_PREVIDENCIARIOS)) == len(TIPOS_PREVIDENCIARIOS)
    assert not set(TIPOS_PREVIDENCIARIOS) & (set(TIPOS_CADEIA) | set(TIPOS_DO_MOTOR))   # sem colisao de nome
    assert b.execute("SELECT COUNT(*) FROM tarefa_tipos WHERE nome='PETICAO DE MEIO'").fetchone()[0] == 0
    print('tarefas_tipos: bateria ok (%d tipos semeados)' % n1)
