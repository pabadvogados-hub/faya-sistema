"""
ROTEIRO (CHECKLIST) POR TIPO DE TAREFA - Sistema Faya Barreiros (29/09/2026).

Pedido do Titular (audio de 29/09 para a Advogada): cada tarefa traz o seu
checklist, e o assistente do dia diz em que ponto a pessoa esta ("Advogada, hoje
vence a inicial da a equipe; voce ja recebeu, esta no ponto de fazer a entrevista").

Os primeiros roteiros sairam do que o escritorio ja escreve:
  - REVISAO DE PECA: o roteiro que o Titular ditou (recebe, analisa transcricao/
    documentos/inicial, levanta duvidas, entrevista o cliente, finaliza, Advogada protocola);
  - PROTOCOLO: as instrucoes que o fechamento da inicial ja poe na tarefa da Advogada;
  - PREPARACAO PARA AUDIENCIA: os quatro pontos do checklist do vigia de audiencias.
O admin muda ou cria roteiro por PUT /api/roteiros/{tipo}.

Marcar uma etapa grava quem e quando, e escreve na linha do tempo do processo.
"""
import json
import time
import unicodedata
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import andamentos_nucleo as A
from .. import tarefas_tipos as TT
from ..deps import usuario_atual

router = APIRouter(prefix="/api/roteiros", tags=["roteiros"])

PADRAO = {
    "REVISAO DE PEÇA": [
        ("recebido", "Recebeu o caso: peça, documentos e transcrição da reunião"),
        ("analise", "Analisou a transcrição, os documentos e a inicial"),
        ("duvidas", "Anotou as dúvidas do caso"),
        ("entrevista", "Fez a entrevista com o cliente"),
        ("finalizou", "Finalizou a peça com os ajustes"),
        ("protocolo", "Encaminhou para a revisora protocolar e assinar"),
    ],
    "PROTOCOLO": [
        ("versao", "Conferiu que a peça é a versão aprovada na revisão"),
        ("documentos", "Separou os documentos do sumário na pasta do caso, na ordem"),
        ("protocolou", "Protocolou no tribunal ou no Meu INSS"),
        ("comprovante", "Salvou o comprovante de protocolo na pasta do caso (OneDrive)"),
        ("registrou", "Registrou o protocolo na linha do tempo do processo"),
    ],
    "PREPARAÇÃO PARA AUDIENCIA": [
        ("documentos", "Tudo o que precisava estar juntado está nos autos"),
        ("roteiro", "Roteiro de audiência pronto na pasta do caso"),
        ("cliente", "Cliente e testemunhas cientes de data, hora e local"),
        ("modalidade", "Modalidade confirmada (e despacho, se pedimos mudança)"),
    ],
    # ---- previdenciario (POPs PREV-01..07). Checklist de cada tipo, o que o POP pede antes de sair.
    "ANALISE PREVIDENCIARIA": [
        ("perguntas", "Respondeu as perguntas de entrada (benefício, DER, indeferimento, CNIS, processo)"),
        ("documentos", "Documentos do produto reunidos (carta do INSS, CNIS, PPP/LTCAT, atestados)"),
        ("viabilidade", "Registrou a conclusão: viável, inviável ou depende de documento [CONFERIR]"),
        ("registro", "Registrou a triagem no caso, com a fonte de cada dado"),
    ],
    "CONFERENCIA DE CNIS": [
        ("vinculos", "Conferiu vínculos do CNIS com CTPS e carnês, com a fonte de cada um"),
        ("pendencias", "Listou as pendências do CNIS e o documento que resolve cada uma"),
        ("atualizacao", "Pediu a atualização do CNIS ao cliente ou ao INSS, quando for o caso"),
    ],
    "CALCULO PREVIDENCIARIO": [
        ("cnis", "CNIS conferido antes de calcular (vínculos e pendências)"),
        ("quadro", "Quadro de vínculos com início, fim, categoria e fonte"),
        ("tempo", "Carência e tempo de contribuição até a DER e até hoje"),
        ("regras", "Comparou as regras (direito adquirido, pontos, idade, pedágios)"),
        ("valor_causa", "Valor da causa: vencidas até o ajuizamento + 12 vincendas"),
        ("conferido", "Número conferido com o software e com a fonte; revisora ciente"),
    ],
    "REQUERIMENTO ADMINISTRATIVO": [
        ("documentos", "Documentos do requerimento juntados e conferidos"),
        ("protocolo", "Requerimento feito no Meu INSS"),
        ("numero", "Número do protocolo e a data (DER) registrados no caso"),
        ("acompanhar", "Acompanhamento do pedido combinado (prazo de resposta do INSS anotado)"),
    ],
    "CUMPRIMENTO DE EXIGENCIA": [
        ("exigencia", "Exigência lida e prazo anotado"),
        ("documentos", "Documentos reunidos para responder a exigência"),
        ("resposta", "Resposta enviada dentro do prazo"),
        ("comprovante", "Comprovante salvo na pasta do caso"),
    ],
    "PREPARO PARA PERICIA": [
        ("laudos", "Atestados e laudos reunidos e juntados (ou prontos para juntar)"),
        ("quesitos", "Quesitos preparados para o caso (incapacidade, BPC, PcD, adicional de 25%)"),
        ("cliente", "Cliente orientado sobre data, local, horário e documentos da perícia"),
        ("modalidade", "Perícia confirmada (presencial ou remota) e registrada no caso"),
    ],
    "PREPARO PARA AVALIACAO SOCIAL": [
        ("documentos", "Documentos da família e da renda reunidos (BPC/LOAS)"),
        ("roteiro", "Cliente orientado sobre a visita ou entrevista da avaliação social"),
        ("data", "Data da avaliação confirmada e registrada no caso"),
    ],
    "PETICAO INICIAL": [
        ("modelo", "Modelo escolhido na triagem e campos conferidos (sem [CONFERIR] pendente)"),
        ("minuta", "Minuta montada a partir do modelo, com a ordem da peça mantida"),
        ("valor_causa", "Valor da causa conferido com o cálculo"),
        ("quesitos", "Quesitos anexados, quando houver perícia"),
        ("revisao", "Revisora aprovou a minuta e assinou"),
    ],
    "REPLICA": [
        ("contestacao", "Contestação lida e pontos a rebater anotados"),
        ("laudo", "Laudo anexado e conferido"),
        ("minuta", "Réplica redigida e conferida"),
        ("protocolo", "Réplica protocolada no prazo"),
    ],
    "IMPUGNACAO DE LAUDO": [
        ("laudo", "Laudo pericial lido e confrontado com o caso"),
        ("quesitos", "Quesitos complementares preparados"),
        ("minuta", "Impugnação redigida e conferida"),
        ("protocolo", "Impugnação protocolada no prazo"),
    ],
    "QUESITOS": [
        ("caso", "Quesitos conferidos com o caso e o tipo de benefício"),
        ("anexados", "Quesitos anexados ao processo"),
    ],
    "RECURSO AO CRPS": [
        ("motivo", "Motivo do indeferimento transcrito da carta"),
        ("prazo", "Prazo de recurso conferido com a data de ciência"),
        ("fundamento", "Fundamento requisito a requisito, com prova e cálculo (se carência ou tempo)"),
        ("protocolo", "Recurso protocolado no Meu INSS e comprovante salvo"),
    ],
    "RECURSO TURMA RECURSAL": [
        ("decisao", "Sentença ou acórdão recorrido lido e prazo conferido"),
        ("minuta", "Recurso redigido e conferido"),
        ("protocolo", "Recurso protocolado no prazo"),
    ],
    "RECURSO AO TRF": [
        ("decisao", "Acórdão recorrido lido e prazo conferido"),
        ("minuta", "Recurso redigido e conferido"),
        ("protocolo", "Recurso protocolado no prazo"),
    ],
    "LIQUIDACAO E CUMPRIMENTO": [
        ("titulo", "Sentença ou acórdão transitado em julgado conferido"),
        ("calculo", "Cálculo de liquidação feito e conferido com o título"),
        ("cumprimento", "Cumprimento de sentença protocolado"),
    ],
    "RPV PRECATORIO": [
        ("requisicao", "Requisição de pagamento expedida e conferida"),
        ("conta", "Conta e valores conferidos com o cálculo"),
        ("acompanhar", "Pagamento acompanhado até o saque"),
        ("cliente", "Cliente avisado do valor e da forma de saque"),
    ],
    "IMPLANTACAO DO BENEFICIO": [
        ("implantado", "Benefício implantado conferido no Meu INSS"),
        ("dib_rmi", "DIB e RMI conferidas com a decisão"),
        ("cliente", "Cliente avisado da implantação"),
    ],
    "REVISAO DE BENEFICIO": [
        ("carta", "Carta de concessão e memória de cálculo obtidas"),
        ("tese", "Tese de revisão analisada e registrada"),
        ("caminho", "Caminho definido: pedido administrativo ou ação"),
    ],
    "DEMANDA EXTERNA DE CALCULO": [
        ("documentos", "Documentos do parceiro conferidos (até 1 dia útil)"),
        ("calculo", "Cálculo feito e conferido contra o título e o cálculo adverso"),
        ("nota", "PDF do cálculo e nota técnica curta prontos"),
        ("entrega", "Entregue ao parceiro no prazo interno (prazo do parceiro menos 2 dias úteis)"),
    ],
    "PLANEJAMENTO PREVIDENCIARIO": [
        ("documentos", "Documentos completos do checklist do produto"),
        ("cenarios", "Cenários por regra, data e coeficiente montados"),
        ("relatorio", "Relatório conferido e pronto na pasta do caso"),
        ("entrega", "Explicação simples ao cliente (reunião ou áudio) e registro no caso"),
    ],
}

# Sequencia de tarefas por produto (POP do caso: triagem -> calculo -> peca -> protocolo -> implantacao).
# `faz`: quem prepara (operacional) ou quem decide, revisa e assina (revisora). `obs`: quando a etapa entra.
# Os nomes de pessoa nao ficam aqui: vem de TT.RESPONSAVEIS_PADRAO (FAYA_RESP_REVISORA / FAYA_RESP_OPERACIONAL).
PRODUTOS = [
    {"chave": "aposentadoria_adm", "rotulo": "Aposentadoria: fase administrativa", "etapas": [
        {"tipo": "ANALISE PREVIDENCIARIA", "faz": "operacional", "obs": "triagem do caso novo"},
        {"tipo": "CONFERENCIA DE CNIS", "faz": "operacional", "obs": ""},
        {"tipo": "CALCULO PREVIDENCIARIO", "faz": "operacional", "obs": "a revisora confere o número"},
        {"tipo": "REQUERIMENTO ADMINISTRATIVO", "faz": "revisora", "obs": "a revisora decide e assina o pedido"},
        {"tipo": "CUMPRIMENTO DE EXIGENCIA", "faz": "operacional", "obs": "se o INSS fizer exigência"},
        {"tipo": "RECURSO AO CRPS", "faz": "revisora", "obs": "se o pedido for indeferido"},
    ]},
    {"chave": "aposentadoria_judicial", "rotulo": "Aposentadoria: fase judicial", "etapas": [
        {"tipo": "PETICAO INICIAL", "faz": "revisora", "obs": "a revisora aprova e assina"},
        {"tipo": "QUESITOS", "faz": "operacional", "obs": "se houver perícia"},
        {"tipo": "REPLICA", "faz": "operacional", "obs": "após a contestação"},
        {"tipo": "IMPUGNACAO DE LAUDO", "faz": "operacional", "obs": "se o laudo for desfavorável"},
        {"tipo": "RECURSO TURMA RECURSAL", "faz": "revisora", "obs": "sentença desfavorável no JEF"},
        {"tipo": "RECURSO AO TRF", "faz": "revisora", "obs": "acórdão desfavorável"},
        {"tipo": "LIQUIDACAO E CUMPRIMENTO", "faz": "operacional", "obs": "após o trânsito em julgado"},
        {"tipo": "RPV PRECATORIO", "faz": "operacional", "obs": "pagamento pelo tribunal"},
        {"tipo": "IMPLANTACAO DO BENEFICIO", "faz": "operacional", "obs": "a conferir no Meu INSS"},
    ]},
    {"chave": "incapacidade_pericia", "rotulo": "Incapacidade: perícia", "etapas": [
        {"tipo": "ANALISE PREVIDENCIARIA", "faz": "operacional", "obs": "qualidade de segurado e DII"},
        {"tipo": "CONFERENCIA DE CNIS", "faz": "operacional", "obs": ""},
        {"tipo": "REQUERIMENTO ADMINISTRATIVO", "faz": "revisora", "obs": "perícia do INSS antes do judicial"},
        {"tipo": "PREPARO PARA PERICIA", "faz": "operacional", "obs": "laudos e cliente orientado"},
        {"tipo": "QUESITOS", "faz": "operacional", "obs": "quesitos da perícia judicial"},
        {"tipo": "PETICAO INICIAL", "faz": "revisora", "obs": "se o INSS negar"},
        {"tipo": "IMPUGNACAO DE LAUDO", "faz": "operacional", "obs": "se o laudo for desfavorável"},
        {"tipo": "IMPLANTACAO DO BENEFICIO", "faz": "operacional", "obs": ""},
    ]},
    {"chave": "bpc_loas", "rotulo": "BPC/LOAS: avaliação social", "etapas": [
        {"tipo": "ANALISE PREVIDENCIARIA", "faz": "operacional", "obs": "renda familiar e deficiência"},
        {"tipo": "REQUERIMENTO ADMINISTRATIVO", "faz": "revisora", "obs": "pedido no Meu INSS"},
        {"tipo": "PREPARO PARA AVALIACAO SOCIAL", "faz": "operacional", "obs": "visita ou entrevista"},
        {"tipo": "PREPARO PARA PERICIA", "faz": "operacional", "obs": "se houver perícia médica"},
        {"tipo": "PETICAO INICIAL", "faz": "revisora", "obs": "se o pedido for negado"},
        {"tipo": "QUESITOS", "faz": "operacional", "obs": "quesitos sobre deficiência e renda"},
        {"tipo": "IMPLANTACAO DO BENEFICIO", "faz": "operacional", "obs": ""},
    ]},
    {"chave": "revisao", "rotulo": "Revisão de benefício", "etapas": [
        {"tipo": "ANALISE PREVIDENCIARIA", "faz": "operacional", "obs": "carta de concessão e memória"},
        {"tipo": "CONFERENCIA DE CNIS", "faz": "operacional", "obs": ""},
        {"tipo": "CALCULO PREVIDENCIARIO", "faz": "operacional", "obs": "diferença a receber"},
        {"tipo": "REVISAO DE BENEFICIO", "faz": "revisora", "obs": "a tese é decidida pela revisora"},
        {"tipo": "REQUERIMENTO ADMINISTRATIVO", "faz": "revisora", "obs": "via administrativa"},
        {"tipo": "PETICAO INICIAL", "faz": "revisora", "obs": "se for ação"},
        {"tipo": "IMPLANTACAO DO BENEFICIO", "faz": "operacional", "obs": "benefício revisado"},
    ]},
    {"chave": "planejamento", "rotulo": "Planejamento previdenciário", "etapas": [
        {"tipo": "ANALISE PREVIDENCIARIA", "faz": "operacional", "obs": "documentos completos"},
        {"tipo": "CONFERENCIA DE CNIS", "faz": "operacional", "obs": ""},
        {"tipo": "CALCULO PREVIDENCIARIO", "faz": "operacional", "obs": "cenários"},
        {"tipo": "PLANEJAMENTO PREVIDENCIARIO", "faz": "revisora", "obs": "a revisora assina o relatório"},
    ]},
    {"chave": "demanda_parceiro", "rotulo": "Demanda externa de cálculo (parceiro)", "etapas": [
        {"tipo": "DEMANDA EXTERNA DE CALCULO", "faz": "operacional", "obs": "prazo do parceiro menos 2 dias úteis"},
        {"tipo": "CALCULO PREVIDENCIARIO", "faz": "operacional", "obs": "conferido contra o título"},
        {"tipo": "DEMANDA EXTERNA DE CALCULO", "faz": "revisora", "obs": "entrega e nota técnica assinadas"},
    ]},
]


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return " ".join(s.upper().split())


def garantir(c):
    c.execute("""CREATE TABLE IF NOT EXISTS tarefa_roteiros (
                   tipo_norm TEXT PRIMARY KEY, tipo TEXT, etapas TEXT,
                   atualizado_por TEXT, atualizado_em REAL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS tarefa_checklist (
                   tarefa_id INTEGER NOT NULL, chave TEXT NOT NULL, feito INTEGER DEFAULT 0,
                   por TEXT, em REAL, PRIMARY KEY (tarefa_id, chave))""")
    # INSERT OR IGNORE em todo start: roteiro que o admin ja mudou nao e sobrescrito, e os tipos
    # previdenciarios novos entram em bancos que ja tinham os roteiros antigos.
    for tipo, etapas in PADRAO.items():
        c.execute("INSERT OR IGNORE INTO tarefa_roteiros VALUES (?,?,?,?,?)",
                  (norm(tipo), tipo, json.dumps([{"chave": k, "rotulo": r} for k, r in etapas],
                                                 ensure_ascii=False), "padrão", time.time()))
    c.commit()


def roteiro_do_tipo(c, tipo):
    r = c.execute("SELECT etapas FROM tarefa_roteiros WHERE tipo_norm=?", (norm(tipo),)).fetchone()
    return json.loads(r[0]) if r else None


def progresso(c, tarefa_id, tipo):
    """{etapas, feitos, total, proxima} ou None se o tipo nao tem roteiro."""
    etapas = roteiro_do_tipo(c, tipo)
    if not etapas:
        return None
    marc = {r[0]: r for r in c.execute("SELECT chave, feito, por, em FROM tarefa_checklist WHERE tarefa_id=?",
                                       (tarefa_id,))}
    saida = []
    for e in etapas:
        m = marc.get(e["chave"])
        saida.append({"chave": e["chave"], "rotulo": e["rotulo"], "feito": bool(m and m[1]),
                      "por": m[2] if m and m[1] else None, "em": m[3] if m and m[1] else None})
    feitos = sum(1 for e in saida if e["feito"])
    prox = next((e["rotulo"] for e in saida if not e["feito"]), None)
    return {"etapas": saida, "feitos": feitos, "total": len(saida), "proxima": prox}


def _nome(user):
    return getattr(user, "nome", None) or getattr(user, "email", None) or "sistema"


@router.get("/produtos")
def produtos(user=Depends(usuario_atual)):
    """Sequencia de tarefas de cada produto previdenciario, com quem faz cada etapa.

    Os nomes da revisora e do operacional vem de tarefas_tipos.RESPONSAVEIS_PADRAO (configuravel por
    FAYA_RESP_REVISORA / FAYA_RESP_OPERACIONAL). So leitura: o admin ajusta a sequencia no codigo.
    """
    return {"produtos": PRODUTOS,
            "responsaveis": {"revisora": TT.RESPONSAVEIS_PADRAO["revisora"],
                             "operacional": TT.RESPONSAVEIS_PADRAO["operacional"]}}


@router.get("")
def listar(user=Depends(usuario_atual)):
    c = A.con()
    try:
        garantir(c)
        return {"roteiros": [{"tipo": r[0], "etapas": json.loads(r[1]), "atualizado_por": r[2]}
                             for r in c.execute("SELECT tipo, etapas, atualizado_por FROM tarefa_roteiros ORDER BY tipo")]}
    finally:
        c.close()


class Etapa(BaseModel):
    chave: str
    rotulo: str


class RoteiroIn(BaseModel):
    etapas: List[Etapa]


@router.put("/{tipo}")
def salvar(tipo: str, dados: RoteiroIn, user=Depends(usuario_atual)):
    if (getattr(user, "papel", "") or "") != "admin":
        raise HTTPException(403, "So administrador muda roteiro")
    etapas = [{"chave": e.chave.strip()[:40], "rotulo": e.rotulo.strip()[:200]} for e in dados.etapas
              if e.chave.strip() and e.rotulo.strip()]
    if len({e["chave"] for e in etapas}) != len(etapas):
        raise HTTPException(400, "chaves repetidas")
    c = A.con()
    try:
        garantir(c)
        if etapas:
            c.execute("INSERT OR REPLACE INTO tarefa_roteiros VALUES (?,?,?,?,?)",
                      (norm(tipo), tipo.strip(), json.dumps(etapas, ensure_ascii=False), _nome(user), time.time()))
        else:
            c.execute("DELETE FROM tarefa_roteiros WHERE tipo_norm=?", (norm(tipo),))
        c.commit()
        return {"ok": True, "tipo": tipo, "etapas": etapas}
    finally:
        c.close()


def _tarefa(c, tid):
    t = c.execute("SELECT id, tipo, titulo, processo_numero FROM tarefas WHERE id=?", (tid,)).fetchone()
    if not t:
        raise HTTPException(404, "Tarefa nao encontrada")
    return t


@router.get("/tarefa/{tid}")
def da_tarefa(tid: int, user=Depends(usuario_atual)):
    c = A.con()
    try:
        garantir(c)
        t = _tarefa(c, tid)
        return {"tarefa_id": tid, "tipo": t["tipo"], "checklist": progresso(c, tid, t["tipo"])}
    finally:
        c.close()


class MarcaIn(BaseModel):
    feito: bool = True


@router.post("/tarefa/{tid}/{chave}")
def marcar(tid: int, chave: str, dados: MarcaIn, user=Depends(usuario_atual)):
    c = A.con()
    try:
        garantir(c)
        t = _tarefa(c, tid)
        etapas = roteiro_do_tipo(c, t["tipo"]) or []
        etapa = next((e for e in etapas if e["chave"] == chave), None)
        if not etapa:
            raise HTTPException(404, "Etapa nao existe no roteiro deste tipo de tarefa")
        c.execute("INSERT INTO tarefa_checklist (tarefa_id, chave, feito, por, em) VALUES (?,?,?,?,?) "
                  "ON CONFLICT(tarefa_id, chave) DO UPDATE SET feito=excluded.feito, por=excluded.por, em=excluded.em",
                  (tid, chave, int(dados.feito), _nome(user), time.time()))
        # (nao mexe em tarefas.atualizado_em: no espelho do ADVBOX isso marcaria a
        # tarefa como editada aqui e ela pararia de receber mudancas de la)
        # na linha do tempo do processo, para quem abrir o caso ver o andamento
        p = c.execute("SELECT id, numero, advbox_id FROM jur_processos WHERE numero=?",
                      (t["processo_numero"] or "#",)).fetchone() if t["processo_numero"] else None
        if p and dados.feito:
            c.execute("INSERT INTO jur_andamentos (processo_id, processo_numero, lawsuit_id, tipo, texto, autor, "
                      "autor_id, criado_em, origem, chave) VALUES (?,?,?,?,?,?,?,?,'sistema',?)",
                      (p["id"], p["numero"], p["advbox_id"] or None, "CHECKLIST",
                       "%s: %s" % (t["tipo"], etapa["rotulo"]), _nome(user), user.id, A.agora_txt(),
                       "chk:%d:%s:%s" % (tid, chave, time.time())))
        c.commit()
        return {"ok": True, "checklist": progresso(c, tid, t["tipo"])}
    finally:
        c.close()
