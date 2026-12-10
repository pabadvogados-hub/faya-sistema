# -*- coding: utf-8 -*-
"""Aba ENTREVISTA da ficha do SEGURADO (triagem previdenciária, Faya Barreiros).

O modal "Ficha do cliente" do chat ao vivo tem campos genéricos e um campo de
Anotações. A triagem previdenciária não cabe ali: são dezenas de perguntas sobre NB,
DER, CNIS, PPP, DII, laudos, BPC, renda familiar e dependência. Esta aba põe cada
pergunta em um campo de verdade, para a equipe EXTRAIR resposta por resposta depois.

DESENHO
- Tabela própria `ficha_entrevista`, chave/valor: (conversa_id, campo, valor).
  Acrescentar pergunta depois não exige migração nem repatch do frontend.
- O ESQUEMA das perguntas mora AQUI. O frontend só desenha o que este endpoint
  devolve, então mudar pergunta é editar este arquivo.
- Router e tabela NOVOS. Não encosta em `atendimento.py`, no modelo `Conversa`
  nem em nenhum fluxo existente.
- Dado não confirmado fica em branco: não se preenche NB, DER, DII, CID, salário ou
  tempo de contribuição de memória. Tempo, carência e valores saem do CNIS e do
  cálculo (POP-PREV-02); datas de prazo são conferidas no dia [CONFERIR].

BASE: FAYA_BARREIROS_PREV (checklists CK-DIAG-PREV-01 a 06, POP-PREV-01).

TRANSCRIÇÃO
A equipe pode anexar aqui o arquivo da transcrição. Ele vai para a mesma pasta do
lead no Drive que o `subir-drive` já usa (`drive_leads`), com o nome do cliente
no arquivo, que é por onde o `transcricao_drive.py` procura.
Atenção de quem for mexer: ligação feita PELO RAMAL já é gravada e transcrita
sozinha pelo `transcrever_ligacoes.py` (cron 1/min) e anexada na conversa. Este
anexo é o plano B, para ligação feita fora do ramal.
"""
import io
import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..deps import usuario_atual
from ..database import get_db, Usuario

router = APIRouter(prefix='/api/ficha-entrevista', tags=['ficha-entrevista'])

MAX_ANEXO = 20 * 1024 * 1024          # 20 MB
EXT_OK = ('.txt', '.md', '.docx', '.doc', '.pdf', '.rtf', '.odt')


def _c(cid, label, tipo='texto', obrig=False, opcoes=None):
    d = {'id': cid, 'label': label, 'tipo': tipo}
    if obrig:
        d['obrigatorio'] = True
    if opcoes:
        d['opcoes'] = opcoes
    return d


# --- O esquema. Cada bloco vira um título; cada campo, um input. -------------
# tipo: 'texto' (uma linha) | 'area' (várias linhas) | 'opcao' (select)
BLOCOS = [
    {'id': 'identificacao', 'titulo': 'Identificação do segurado',
     'ajuda': 'CPF, RG e NIT vêm do documento (CNH ou RG, CNIS). Nome completo como está no RG. '
              'Não preencher de memória.',
     'campos': [
         _c('nome', 'Nome completo (como no RG)', obrig=True),
         _c('cpf', 'CPF (000.000.000-00)', obrig=True),
         _c('rg', 'RG e órgão emissor'),
         _c('nit', 'NIT ou PIS/PASEP (número de inscrição no INSS)'),
         _c('data_nascimento', 'Data de nascimento (DD/MM/AAAA)', obrig=True),
         _c('nacionalidade', 'Nacionalidade'),
         _c('estado_civil', 'Estado civil', 'opcao', False,
            ['', 'Solteiro(a)', 'Casado(a)', 'União estável', 'Divorciado(a)', 'Viúvo(a)', 'Separado(a)']),
         _c('profissao', 'Profissão habitual (como trabalha de fato)'),
         _c('endereco', 'Endereço completo (rua, número, bairro, cidade/UF e CEP)', 'area', True),
         _c('telefone', 'Telefone (com DDD)'),
         _c('email', 'E-mail'),
     ]},
    {'id': 'beneficio', 'titulo': 'Benefício pretendido e pedido no INSS',
     'ajuda': 'A resposta de "já pediu no INSS?" decide o caminho: novo pedido, recurso ao CRPS ou ação. '
              'Sem NB e DER não se começa a triagem.',
     'campos': [
         _c('beneficio_pretendido', 'Benefício que quer, perdeu ou quer revisar', 'opcao', True,
            ['', 'Aposentadoria por tempo de contribuição', 'Aposentadoria por idade',
             'Aposentadoria especial', 'Aposentadoria por pontos', 'Aposentadoria da pessoa com deficiência',
             'Auxílio por incapacidade (auxílio-doença)', 'Aposentadoria por incapacidade permanente',
             'Auxílio-acidente', 'BPC/LOAS', 'Pensão por morte', 'Revisão de benefício',
             'Descontos indevidos ou RMC', 'Outro', 'Não sabe']),
         _c('ja_pediu_inss', 'Já fez requerimento no INSS?', 'opcao', True,
            ['', 'Não', 'Sim, foi negado', 'Sim, foi cessado', 'Sim, aguarda análise', 'Sim, foi concedido', 'Não sabe']),
         _c('nb', 'NB (número do benefício) ou número do protocolo'),
         _c('especie', 'Espécie do benefício (como consta na carta ou no Meu INSS)'),
         _c('der', 'DER: data de entrada do requerimento (DD/MM/AAAA)'),
         _c('dib', 'DIB: data de início do benefício, se concedido (DD/MM/AAAA)'),
         _c('dcb', 'DCB: data de cessação, se houve (DD/MM/AAAA)'),
         _c('rmi_carta', 'RMI e DIB como constam na carta de concessão [CONFERIR com a carta]', 'area'),
     ]},
    {'id': 'indeferimento', 'titulo': 'Indeferimento ou cessação',
     'ajuda': 'O prazo do recurso ao CRPS corre da CIÊNCIA do ato, não da data da carta. '
              'Anote a data da ciência e confira o prazo no dia [CONFERIR].',
     'campos': [
         _c('data_indeferimento', 'Data do indeferimento ou da cessação (DD/MM/AAAA)'),
         _c('data_ciencia', 'Data da ciência (Meu INSS, carta ou comunicado) (DD/MM/AAAA)'),
         _c('motivo_indeferimento', 'Motivo escrito na carta do INSS (transcrever como está)', 'area', True),
         _c('recurso_crps', 'Recurso ao CRPS', 'opcao', False,
            ['', 'Não apresentado', 'Protocolado', 'Julgado', 'Não sabe']),
         _c('carta_anexada', 'A carta do INSS está com a família?', 'opcao', False,
            ['', 'Sim, em PDF', 'Sim, em papel', 'Não', 'Não sabe']),
     ]},
    {'id': 'cnis', 'titulo': 'Histórico de contribuições e CNIS',
     'ajuda': 'O CNIS é o extrato previdenciário completo, com remunerações. Pendências e indicadores dele '
              'mudam a estratégia. Tempo e carência saem do CNIS e do cálculo, não de estimativa.',
     'campos': [
         _c('cnis_data_extracao', 'Data de emissão do CNIS (DD/MM/AAAA)'),
         _c('cnis_pendencias', 'Pendências e indicadores do CNIS (vínculo sem remuneração, período em aberto, '
                               'contribuição não reconhecida)', 'area'),
         _c('vinculos', 'Vínculos: empregador ou contribuinte, período (início e fim), tipo (CTPS, '
                        'contribuinte individual, facultativo, MEI, benefício)', 'area', True),
         _c('periodos_sem_registro', 'Períodos trabalhados sem registro ou sem recolhimento (quem pagou, como comprova)',
            'area'),
         _c('qualidade_segurado', 'Qualidade de segurado na data da incapacidade ou do óbito', 'opcao', False,
            ['', 'Mantida', 'Perdida', 'Período de graça a conferir', 'Não sabe']),
         _c('ctps_completa', 'CTPS: todas as páginas, inclusive as em branco após o último registro?', 'opcao', False,
            ['', 'Sim, enviada', 'Não, falta página', 'Não tem CTPS', 'Não sabe']),
     ]},
    {'id': 'vinculos_especial', 'titulo': 'Atividade habitual e atividade especial (PPP/LTCAT)',
     'ajuda': 'Tempo especial só conta com PPP ou LTCAT que indique o agente, a intensidade e a habitualidade. '
              'Anote o EPI, mas não conclua pelo uso de EPI sem conferir o documento.',
     'campos': [
         _c('atividade_habitual', 'Atividade habitual e o que o segurado faz no dia a dia', 'area', True),
         _c('ppp_empresas', 'Empresas com PPP ou LTCAT: nome, período, setor, cargo e agente nocivo '
                            '(ruído, calor, químico, eletricidade, outro)', 'area'),
         _c('ppp_responsavel', 'O PPP tem responsável técnico e carimbo da empresa?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não tem PPP', 'Não sabe']),
         _c('intensidade_agente', 'Intensidade ou concentração do agente informada no PPP (dB, ppm, outra)', 'area'),
         _c('uso_epi', 'Uso de EPI e se foi fornecido pela empresa (declaração do segurado)', 'area'),
         _c('pre_reforma', 'Algum período é anterior a 13/11/2019 (regra de conversão)?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não sabe']),
     ]},
    {'id': 'incapacidade', 'titulo': 'Incapacidade (DII, DID e laudos)',
     'ajuda': 'A DII é a data de início da incapacidade; a DID, a da doença. A DII se ancora no primeiro laudo '
              'que a registra. Sem laudo com data, a perícia tende a fixar a DII no exame.',
     'campos': [
         _c('did', 'DID: data de início da doença, segundo o laudo (DD/MM/AAAA)'),
         _c('dii', 'DII: data de início da incapacidade, segundo o primeiro laudo (DD/MM/AAAA)'),
         _c('cid', 'CID da doença (como consta no laudo)'),
         _c('laudos', 'Laudos, exames e atestados: data, médico, CID e o que afirmam', 'area', True),
         _c('incapaz_atividade', 'O laudo afirma incapacidade para a atividade habitual?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não diz', 'Não sabe']),
         _c('relatorio_medico', 'Relatório do médico assistente dizendo desde quando não pode trabalhar?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não sabe']),
         _c('pericia_inss', 'Perícia do INSS: data, resultado e DII fixada pela perícia', 'area'),
         _c('reabilitacao', 'Reabilitação profissional ou afastamento parcial indicados', 'area'),
         _c('alta_programada', 'Houve alta programada ou cessação com data marcada?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não sabe']),
     ]},
    {'id': 'bpc', 'titulo': 'BPC/LOAS: renda e grupo familiar',
     'ajuda': 'A renda per capita do grupo familiar é o que o INSS mais analisa. O CadÚnico precisa estar '
              'atualizado antes de requerer. Renda e limite são conferidos no dia [CONFERIR].',
     'campos': [
         _c('bpc_condicao', 'Condição para o BPC', 'opcao', False,
            ['', 'Idoso (65 anos ou mais)', 'Pessoa com deficiência', 'Não se aplica', 'Não sabe']),
         _c('impedimento_longo_prazo', 'Laudo indica impedimento de longo prazo (2 anos ou mais)?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não diz', 'Não se aplica']),
         _c('cadunico', 'CadÚnico (folha-resumo)', 'opcao', False,
            ['', 'Atualizado', 'Desatualizado', 'Não tem', 'Não sabe']),
         _c('grupo_familiar', 'Grupo familiar: nome, parentesco, idade, renda de cada um (ou "sem renda")', 'area'),
         _c('renda_familiar', 'Renda familiar total (R$) e de onde vem (salário, benefício, bico, pensão)', 'area'),
         _c('despesas_saude', 'Despesas de saúde mensais com comprovante (abatem da renda)', 'area'),
     ]},
    {'id': 'pensao', 'titulo': 'Pensão por morte (dependência)',
     'ajuda': 'Para a pensão, a qualidade de segurado do instituidor na data do óbito é o ponto principal. '
              'União estável sem início de prova material costuma ser indeferida.',
     'campos': [
         _c('data_obito', 'Data do óbito (DD/MM/AAAA)'),
         _c('qualidade_instituidor', 'Situação do instituidor na data do óbito', 'opcao', False,
            ['', 'Segurado ativo', 'Aposentado', 'Em gozo de benefício', 'Sem qualidade de segurado', 'Não sabe']),
         _c('dependentes', 'Dependentes: nome, parentesco, idade e situação', 'area'),
         _c('dependencia_economica', 'Dependência econômica do dependente (quem sustentava)', 'area'),
         _c('uniao_estavel', 'União estável', 'opcao', False,
            ['', 'Não se aplica', 'Sim, com prova material', 'Sim, sem prova material', 'Não sabe']),
         _c('filho_invalido', 'Filho maior inválido: invalidez anterior ao óbito?', 'opcao', False,
            ['', 'Não se aplica', 'Sim', 'Não', 'Não sabe']),
     ]},
    {'id': 'revisao', 'titulo': 'Revisão de benefício',
     'ajuda': 'A decadência de 10 anos conta do primeiro dia do mês seguinte ao primeiro pagamento (art. 103 da '
              'Lei 8.213/1991). Sem essa data não se fala em decadência.',
     'campos': [
         _c('primeiro_pagamento', 'Data do primeiro pagamento do benefício (DD/MM/AAAA)'),
         _c('ponto_revisao', 'O que se quer revisar: tempo especial, período não computado, RMI, teto, '
                             'acréscimo de 25%, outro', 'area'),
         _c('carta_concessao', 'Carta de concessão e memória de cálculo', 'opcao', False,
            ['', 'Tem', 'Não tem', 'Pediu ao INSS e não recebeu']),
         _c('hiscre', 'HISCRE (histórico de créditos) disponível?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não sabe']),
     ]},
    {'id': 'provas', 'titulo': 'Documentos e provas',
     'ajuda': 'Anote as negativas: "não tem PPP" e "nunca recebeu notificação do INSS" também entram.',
     'campos': [
         _c('documentos', 'Tem: CNIS, CTPS, carnês, holerites, carta do INSS, extrato do benefício, '
                          'certidões (nascimento, casamento, óbito), procuração antiga', 'area'),
         _c('negativas', 'NEGATIVAS expressas (não tem PPP, nunca foi a perícia, não tem CadÚnico, etc.)', 'area', True),
         _c('testemunhas', 'Testemunhas de vínculo ou de união estável (nome e contato)', 'area'),
     ]},
    {'id': 'urgencia', 'titulo': 'Prazos e urgência',
     'ajuda': 'Se algum prazo corre agora, ele vem primeiro. Não estime prazo de memória.',
     'campos': [
         _c('prazo_fatal', 'Prazo que corre agora: qual ato, data da ciência e prazo legal [CONFERIR]', 'area', True),
         _c('risco_subsistencia', 'Benefício suspenso ou cortado e o segurado está sem renda?', 'opcao', False,
            ['', 'Sim', 'Não', 'Não sabe']),
     ]},
]

# Todo bloco ganha um campo de observação próprio, no fim.
for _b in BLOCOS:
    _b['campos'].append(_c(f"obs_{_b['id']}", 'Observação', 'area'))

CAMPOS_VALIDOS = {c['id'] for b in BLOCOS for c in b['campos']}
OBRIGATORIOS = [c['id'] for b in BLOCOS for c in b['campos'] if c.get('obrigatorio')]

DDL = """
create table if not exists ficha_entrevista (
  id integer primary key autoincrement,
  conversa_id integer not null,
  campo varchar(60) not null,
  valor text,
  atualizado_em datetime,
  atualizado_por varchar(200)
);
create unique index if not exists ux_ficha_entrevista
  on ficha_entrevista (conversa_id, campo);
"""


async def _garantir_tabela(db: AsyncSession):
    for comando in DDL.strip().split(';'):
        if comando.strip():
            await db.execute(text(comando))


class RespostasReq(BaseModel):
    respostas: dict


@router.get('/campos')
async def campos(user: Usuario = Depends(usuario_atual)):
    """O esquema das perguntas. O frontend desenha a partir daqui."""
    return {'blocos': BLOCOS, 'obrigatorios': OBRIGATORIOS}


@router.get('/{conversa_id}')
async def ler(conversa_id: int, user: Usuario = Depends(usuario_atual),
              db: AsyncSession = Depends(get_db)):
    await _garantir_tabela(db)
    linhas = (await db.execute(
        text('select campo, valor from ficha_entrevista where conversa_id=:c'),
        {'c': conversa_id})).fetchall()
    respostas = {campo: valor for campo, valor in linhas}
    faltando = [c for c in OBRIGATORIOS if not (respostas.get(c) or '').strip()]
    return {'ok': True, 'conversa_id': conversa_id, 'respostas': respostas,
            'faltando': faltando, 'total_obrigatorios': len(OBRIGATORIOS)}


@router.put('/{conversa_id}')
async def gravar(conversa_id: int, req: RespostasReq,
                 user: Usuario = Depends(usuario_atual),
                 db: AsyncSession = Depends(get_db)):
    """Grava so os campos do esquema. Campo desconhecido e ignorado de proposito.

    NAO toca em wa_conversas: `atualizado_em` de la e lido pela fila da vendedora
    e pelos relatorios como 'ultima atividade do lead', e preencher ficha nao e
    atividade do lead.
    """
    await _garantir_tabela(db)
    agora = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    gravados = 0
    for campo, valor in (req.respostas or {}).items():
        if campo not in CAMPOS_VALIDOS:
            continue
        await db.execute(text(
            'insert into ficha_entrevista (conversa_id, campo, valor, atualizado_em, atualizado_por) '
            'values (:c, :k, :v, :t, :u) '
            'on conflict(conversa_id, campo) do update set '
            'valor=excluded.valor, atualizado_em=excluded.atualizado_em, '
            'atualizado_por=excluded.atualizado_por'),
            {'c': conversa_id, 'k': campo, 'v': (valor or ''), 't': agora, 'u': user.email})
        gravados += 1
    await db.commit()
    linhas = (await db.execute(
        text('select campo, valor from ficha_entrevista where conversa_id=:c'),
        {'c': conversa_id})).fetchall()
    respostas = {c: v for c, v in linhas}
    faltando = [c for c in OBRIGATORIOS if not (respostas.get(c) or '').strip()]
    return {'ok': True, 'gravados': gravados, 'faltando': faltando}


@router.post('/{conversa_id}/transcricao')
async def anexar_transcricao(conversa_id: int, arquivo: UploadFile = File(...),
                             user: Usuario = Depends(usuario_atual),
                             db: AsyncSession = Depends(get_db)):
    """Sobe o arquivo da transcricao para a pasta do lead no Google Drive.

    Nome do arquivo leva o NOME DO CLIENTE, porque e por ele que o
    `transcricao_drive.py` procura (busca por token do nome, nao por substring).
    """
    nome_arq = (arquivo.filename or 'transcricao.txt')
    if not nome_arq.lower().endswith(EXT_OK):
        raise HTTPException(400, f'Formato nao aceito. Use: {", ".join(EXT_OK)}')
    dados = await arquivo.read()
    if not dados:
        raise HTTPException(400, 'Arquivo vazio')
    if len(dados) > MAX_ANEXO:
        raise HTTPException(400, f'Arquivo maior que {MAX_ANEXO // (1024*1024)} MB')

    linha = (await db.execute(text(
        'select contato_nome, contato_telefone, drive_pasta_id from wa_conversas where id=:c'),
        {'c': conversa_id})).fetchone()
    if not linha:
        raise HTTPException(404, 'Conversa nao encontrada')
    nome_lead, telefone, pasta_id = linha[0] or '', linha[1] or '', linha[2] or ''
    if not nome_lead.strip():
        raise HTTPException(400, 'A conversa nao tem NOME do segurado. Preencha o nome na '
                                 'aba Ficha antes de anexar: a esteira procura a transcricao '
                                 'pelo nome do arquivo.')

    ext = '.' + nome_arq.rsplit('.', 1)[-1].lower()
    limpo = re.sub(r'[^\w\s-]', '', nome_lead).strip()[:60] or 'cliente'
    destino = f"Transcricao {limpo} {datetime.now().strftime('%Y-%m-%d')}{ext}"

    import sys
    sys.path.insert(0, '/opt/escritorio/INTEGRACOES')
    try:
        from google_integration import autenticar_google
        from googleapiclient.http import MediaIoBaseUpload
        from ..whatsapp import drive_leads
        drive, _ = autenticar_google()
        if pasta_id:
            pasta = {'id': pasta_id, 'url': ''}
        else:
            pasta = drive_leads.resolver_pasta_lead(drive, nome_lead, telefone)
        midia = MediaIoBaseUpload(io.BytesIO(dados), mimetype='application/octet-stream',
                                  resumable=False)
        criado = drive.files().create(
            body={'name': destino, 'parents': [pasta['id']]},
            media_body=midia, fields='id, webViewLink',
            supportsAllDrives=True).execute()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f'Falha ao subir para o Drive: {e}')

    link = criado.get('webViewLink', '')
    await _garantir_tabela(db)
    agora = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    await db.execute(text(
        'insert into ficha_entrevista (conversa_id, campo, valor, atualizado_em, atualizado_por) '
        'values (:c, :k, :v, :t, :u) on conflict(conversa_id, campo) do update set '
        'valor=excluded.valor, atualizado_em=excluded.atualizado_em, '
        'atualizado_por=excluded.atualizado_por'),
        {'c': conversa_id, 'k': '_transcricao_link', 'v': link, 't': agora, 'u': user.email})
    if not pasta_id and pasta.get('id'):
        await db.execute(text('update wa_conversas set drive_pasta_id=:p where id=:c'),
                         {'p': pasta['id'], 'c': conversa_id})
    await db.commit()
    return {'ok': True, 'arquivo': destino, 'link': link}
