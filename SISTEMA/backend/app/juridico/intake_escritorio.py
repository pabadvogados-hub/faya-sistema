# -*- coding: utf-8 -*-
"""INTAKE DO ESCRITORIO (Faya Barreiros Advocacia, previdenciario) - triagem do segurado -> pasta pronta.

run_intake(pdf_path, docs_extras, modo_teste, dados_crm, qualificacao, numero_contrato, dados_prontos) faz, em ordem:
  1. le a transcricao/ficha da reuniao e os documentos (pdf, docx, txt; imagem por OCR se houver);
  2. IA monta a FICHA DO SEGURADO (JSON): qualificacao (CPF, NIT, RG), beneficio (NB, especie, DER, DIB,
     DCB), indeferimento (motivo, data da ciencia), CNIS e vinculos, PPP/LTCAT, incapacidade (DII, DID,
     laudos), BPC (renda e grupo familiar), pensao (dependencia) e pontos a validar. Documento vence conversa:
     `qualificacao` (lida da CNH, do RG, do CNIS ou da carta do INSS) sobrescreve o que a IA ouviu;
  3. cria no Drive a pasta NOME DO CLIENTE com as subpastas padrao (ESC_SUBPASTAS_CLIENTE, por padrao
     ATOS INTERNOS, DOCUMENTOS DO CLIENTE, PASTA DO CLIENTE);
  4. gera Ficha (docx), Contrato de Honorarios, Procuracao e Declaracao de Hipossuficiencia a partir de
     juridico/modelos/ (tokens {{...}}) e sobe em ATOS INTERNOS; os documentos do segurado vao para
     DOCUMENTOS DO CLIENTE;
  5. grava cliente (CPF) + processo em FASE DE CONTRATACAO no banco do sistema;
  6. so envia para assinatura (ZapSign) com ESC_INTAKE_ZAPSIGN=1 E sem nenhum [PREENCHER] aberto.

Nada de dado inventado: campo que nao esta no material vira [PREENCHER: campo].
Tudo o que acontece sai em print (o router mostra o log na tela). modo_teste=True nao toca no
Drive nem no banco: grava os arquivos numa pasta local e devolve o resumo.
"""
import json
import os
import re
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MODELOS = AQUI / 'modelos'
DB = Path(__file__).resolve().parents[2] / 'sistema_esc.db'
MODELO_IA = os.getenv('ESC_MODELO_INTAKE', 'claude-opus-5-5')
CIDADE = os.getenv('ESC_CIDADE_ESCRITORIO', 'Salvador/BA')
RESPONSAVEL = os.getenv('ESC_RESPONSAVEL_PROCESSO', 'FAYA BARREIROS')
SUBPASTAS = [s.strip() for s in os.getenv('ESC_SUBPASTAS_CLIENTE',
                                         'ATOS INTERNOS,DOCUMENTOS DO CLIENTE,PASTA DO CLIENTE').split(',') if s.strip()]
PREENCHER = '[PREENCHER: %s]'
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro',
         'outubro', 'novembro', 'dezembro']

# Modelos de peca do escritorio (espelho de juridico/agentes_pecas.json, campo 'nome' de cada area).
AREAS = ['CONCESSÃO DE BENEFÍCIOS (AÇÃO JUDICIAL)', 'REVISÕES DE BENEFÍCIO', 'DESCONTOS, RESTITUIÇÃO E OUTRAS AÇÕES',
         'RECURSOS, RÉPLICA, PERÍCIA E EXECUÇÃO', 'ANÁLISE DE CASO, CÁLCULO E PLANEJAMENTO']

# Modelos de documento (juridico/modelos/, a partir de FAYA_BARREIROS_PREV/modelos/01 a 03, com tokens {{...}}).
TEMPLATES = [
    ('Contrato de Honorários', 'CONTRATO_HONORARIOS_PREVIDENCIARIO.docx', 'Contrato de Honorarios'),
    ('Procuração', 'PROCURACAO_PREVIDENCIARIA.docx', 'Procuracao'),
    ('Declaração de Hipossuficiência', 'DECLARACAO_HIPOSSUFICIENCIA.docx', 'Declaracao de Hipossuficiencia'),
]

LISTAS = ('vinculos', 'periodos_especiais', 'laudos', 'grupo_familiar', 'dependentes',
          'pontos_a_validar', 'pontos_atencao', 'documentos_faltantes', 'motivo_indeferimento')

CAMPOS = ['nome', 'cpf', 'rg', 'nit', 'nacionalidade', 'data_nascimento', 'estado_civil', 'profissao',
          'endereco', 'bairro', 'cidade', 'estado', 'cep', 'telefone', 'email',
          'beneficio_pretendido', 'ja_pediu_inss', 'nb', 'especie', 'der', 'dib', 'dcb',
          'data_indeferimento', 'data_ciencia', 'motivo_indeferimento', 'recurso_crps',
          'cnis_pendencias', 'vinculos', 'periodos_especiais', 'atividade_habitual',
          'ppp_responsavel', 'dii', 'did', 'cid', 'laudos', 'incapaz_atividade',
          'bpc_condicao', 'impedimento_longo_prazo', 'cadunico', 'grupo_familiar', 'renda_familiar',
          'data_obito', 'qualidade_instituidor', 'dependentes', 'dependencia_economica', 'uniao_estavel',
          'primeiro_pagamento', 'ponto_revisao', 'carta_concessao',
          'pontos_a_validar', 'pontos_atencao', 'documentos_faltantes',
          'prazo_fatal', 'resumo_caso', 'origem', 'indicante', 'area', 'tipo_acao']

PROMPT = """Você é o analista de triagem previdenciária da Faya Barreiros Advocacia (Salvador/BA).
O escritório atua em Direito Previdenciário: concessão de benefícios do INSS (aposentadorias, auxílio por
incapacidade, BPC/LOAS, pensão por morte), revisões, recursos ao CRPS, processo judicial previdenciário,
descontos indevidos e restituições ligados ao benefício, análise, cálculo e planejamento.
O cliente é o SEGURADO (pessoa física) ou o dependente. A parte contrária é o INSS (ou a União, em ação
judicial previdenciária, pelo INSS).

Leia a transcrição/ficha da reunião e os documentos e devolva SÓ um JSON com as chaves:
{CAMPOS}

Como preencher:
- "nome" e "cpf" (formato 000.000.000-00) vêm da CNH ou do RG. "nit" vem do CNIS ou da carta do INSS.
- "beneficio_pretendido": UM de: %BENEFICIOS%.
- "ja_pediu_inss": se já houve requerimento; "nb", "der" (DD/MM/AAAA) e "especie" vêm da carta ou do Meu INSS.
- "data_indeferimento" e "data_ciencia" (DD/MM/AAAA): a ciência é a data em que o segurado tomou conhecimento do ato.
- "motivo_indeferimento": o motivo como está na carta, em frases curtas, cada uma terminando com [CONFERIR].
- "vinculos": um item por vínculo, no formato "Empregador ou contribuinte | início | fim | tipo (CTPS, contribuinte individual, facultativo, MEI, benefício)".
- "periodos_especiais": um item por período de atividade especial, no formato "Empresa | período | agente nocivo | intensidade | PPP ou LTCAT [CONFERIR]".
- "dii" e "did" (DD/MM/AAAA): DII é a data de início da incapacidade, DID a data de início da doença, ambas do laudo.
  Se o laudo não traz data, deixe "" e registre em "pontos_a_validar".
- "laudos": um item por laudo, com data, CID e o que afirma (incapacidade para a atividade habitual ou não).
- "bpc_condicao" (idoso ou pessoa com deficiência), "grupo_familiar" e "renda_familiar" (R$) para o BPC/LOAS.
- "dependentes" e "data_obito" para pensão por morte.
- "ponto_revisao": o que se quer revisar (tempo especial, RMI, teto, acréscimo de 25%, outro).
- "primeiro_pagamento": data do primeiro pagamento, para a contagem da decadência de 10 anos.
- "area": UMA destas: %AREAS%.
- "tipo_acao": o serviço ou a ação (ex.: requerimento administrativo, recurso ao CRPS, ação de concessão de aposentadoria por tempo, ação de auxílio por incapacidade, ação de revisão).
- "pontos_a_validar": teses e hipóteses a conferir, cada uma terminando com [CONFERIR].

Regras:
- Nunca invente NB, DER, DIB, DII, CID, período, salário, valor, data, número de processo ou jurisprudência.
  O que não estiver no material fica "" (string vazia).
- Nunca estime tempo de contribuição, carência, pontos, RMI, atrasados ou renda per capita de memória: escreva [CONFERIR: cálculo].
- Prazos (recurso ao CRPS, prazo de ação, decadência) e limites de renda do BPC são conferidos no dia: escreva [CONFERIR].
- Decadência de 10 anos (revisão) só se conta do primeiro dia do mês seguinte ao primeiro pagamento. Sem essa data não se conclua pela decadência.
- Perda da qualidade de segurado só se afirma com o CNIS e a DII (ou o óbito) no material; caso contrário, "período de graça a conferir".
- "pontos_a_validar", "pontos_atencao", "documentos_faltantes", "vinculos", "periodos_especiais", "laudos", "grupo_familiar",
  "dependentes" e "motivo_indeferimento" são listas de frases curtas.
- Datas DD/MM/AAAA; valores em R$ com vírgula decimal.
- Responda somente o JSON, sem texto antes ou depois.""".replace('{CAMPOS}', ', '.join(CAMPOS)).replace(
    '%AREAS%', '; '.join(AREAS)).replace(
    '%BENEFICIOS%', 'aposentadoria por tempo, idade, especial, pontos ou pessoa com deficiência; auxílio por '
                    'incapacidade; aposentadoria por incapacidade permanente; auxílio-acidente; BPC/LOAS; pensão por '
                    'morte; revisão; descontos indevidos ou RMC; outro; não sabe')


# ------------------------------------------------------------------ leitura
def extrair_texto(caminho):
    p = Path(caminho)
    ext = p.suffix.lower()
    try:
        if ext == '.pdf':
            try:
                from pypdf import PdfReader
                return '\n'.join((pg.extract_text() or '') for pg in PdfReader(str(p)).pages)
            except Exception:
                import subprocess
                return subprocess.run(['pdftotext', '-layout', str(p), '-'], capture_output=True,
                                      text=True, timeout=120).stdout
        if ext == '.docx':
            from docx import Document
            return '\n'.join(par.text for par in Document(str(p)).paragraphs)
        if ext in ('.jpg', '.jpeg', '.png', '.webp'):
            try:
                import pytesseract
                from PIL import Image
                return pytesseract.image_to_string(Image.open(str(p)), lang='por')
            except Exception:
                return '(imagem sem OCR disponível: %s)' % p.name
        return p.read_text(encoding='utf-8', errors='ignore')
    except Exception as e:
        return '(erro lendo %s: %s)' % (p.name, e)


# ------------------------------------------------------------------ IA
def analisar(texto, docs_texto):
    from .peca_engine import _chave_anthropic
    msg = 'TRANSCRIÇÃO/FICHA:\n%s\n\nDOCUMENTOS:\n%s' % (texto[:60000], docs_texto[:40000])
    bruto = ''
    chave = _chave_anthropic()
    if chave:
        import anthropic
        r = anthropic.Anthropic(api_key=chave).messages.create(
            model=MODELO_IA, max_tokens=8000, system=PROMPT, messages=[{'role': 'user', 'content': msg}])
        bruto = ''.join(b.text for b in r.content if getattr(b, 'type', '') == 'text')
    else:
        from .. import ia_reserva
        bruto = ia_reserva.texto(PROMPT, [{'role': 'user', 'content': msg}], max_tokens=8000)
    return ler_json(bruto)


def ler_json(bruto):
    m = re.search(r'\{.*\}', bruto or '', re.S)
    dados = json.loads(m.group(0)) if m else {}
    for c in CAMPOS:
        dados.setdefault(c, [] if c in LISTAS else '')
    return dados


# ------------------------------------------------------------------ documentos
def _data_extenso(d=None):
    d = d or datetime.now()
    return '%d de %s de %d' % (d.day, MESES[d.month - 1], d.year)


def _cpf(valor):
    """Formata CPF (000.000.000-00). Se nao tiver 11 digitos, devolve o texto como veio."""
    d = re.sub(r'\D', '', valor or '')
    if len(d) == 11:
        return '%s.%s.%s-%s' % (d[:3], d[3:6], d[6:9], d[9:])
    return (valor or '').strip()


def _endereco(d):
    """Endereco completo (rua, bairro, cidade/UF, CEP). Campo ausente vira [PREENCHER: endereco]."""
    end = ', '.join(x for x in [(d.get('endereco') or '').strip(), (d.get('bairro') or '').strip(),
                                (d.get('cidade') or '').strip(), (d.get('estado') or '').strip()] if x) \
        or PREENCHER % 'endereco'
    cep = (d.get('cep') or '').strip()
    return end + ((', CEP %s' % cep) if cep else '')


def qualificacao_texto(d):
    def v(c, rot=None):
        return (d.get(c) or '').strip() or PREENCHER % (rot or c)
    return ('%s, %s, %s, %s, portador(a) do RG nº %s, inscrito(a) no CPF sob o nº %s, residente e domiciliado(a) '
            'na %s' % (
                v('nome').upper(), v('nacionalidade'), v('estado_civil'), v('profissao'), v('rg'),
                _cpf(d.get('cpf')) or PREENCHER % 'cpf', _endereco(d)))


def _trocas(d):
    """Tokens {{...}} dos modelos de documento. Campo vazio vira [PREENCHER: campo] (trava da assinatura)."""
    def v(c):
        return (d.get(c) or '').strip() or PREENCHER % c
    data = '%s, %s.' % (CIDADE, _data_extenso())
    return [
        ('{{cliente_nome}}', (d.get('nome') or PREENCHER % 'nome').strip().upper()),
        ('{{cliente_nacionalidade}}', v('nacionalidade')),
        ('{{cliente_estado_civil}}', v('estado_civil')),
        ('{{cliente_profissao}}', v('profissao')),
        ('{{cliente_rg}}', v('rg')),
        ('{{cliente_cpf}}', _cpf(d.get('cpf')) or PREENCHER % 'cpf'),
        ('{{cliente_data_nascimento}}', v('data_nascimento')),
        ('{{cliente_endereco}}', _endereco(d)),
        ('{{qualificacao}}', qualificacao_texto(d)),
        ('{{objeto}}', (d.get('tipo_acao') or d.get('beneficio_pretendido') or PREENCHER % 'objeto').strip()),
        ('{{data_extenso}}', data),
        ('{{cidade_data}}', data),
    ]


def _trocar_no_docx(origem, destino, trocas):
    """Troca texto nos paragrafos (inclusive tabelas) preservando o estilo do primeiro run."""
    from docx import Document
    doc = Document(str(origem))

    def pars(d):
        for p in d.paragraphs:
            yield p
        for t in d.tables:
            for row in t.rows:
                for cell in row.cells:
                    yield from pars(cell)

    for p in pars(doc):
        txt = p.text
        novo = txt
        for a, b in trocas:
            novo = novo.replace(a, b)
        if novo != txt and p.runs:
            p.runs[0].text = novo
            for r in p.runs[1:]:
                r.text = ''
    doc.save(str(destino))
    return str(destino)


def gerar_documentos(dados, pasta_local):
    """Contrato, procuracao e declaracao a partir dos modelos + ficha do segurado. Devolve [(rotulo, caminho)]."""
    nome = (dados.get('nome') or 'SEGURADO').strip()
    trocas = _trocas(dados)
    saida = []
    for rot, arq, sufixo in TEMPLATES:
        if (MODELOS / arq).exists():
            dst = Path(pasta_local) / ('%s - %s.docx' % (nome, sufixo))
            saida.append((rot, _trocar_no_docx(MODELOS / arq, dst, trocas)))
        else:
            print('   Aviso: modelo %s não encontrado em juridico/modelos/' % arq)
    saida.append(('Ficha Cliente', gerar_ficha(dados, Path(pasta_local) / (
        '%s - Ficha Cliente - %s.docx' % (nome, datetime.now().strftime('%d-%m-%Y'))))))
    return saida


def _lista(itens, vazio='-'):
    return ['- %s' % x for x in (itens or [vazio])]


def gerar_ficha(dados, destino):
    g = dados.get
    linhas = ['FICHA DO SEGURADO (TRIAGEM PREVIDENCIÁRIA)', '', 'QUALIFICAÇÃO', qualificacao_texto(dados), '',
              'CONTATO', 'Telefone: %s | E-mail: %s' % (g('telefone') or '-', g('email') or '-'),
              'Nacionalidade: %s | Estado civil: %s | Profissão habitual: %s' % (
                  g('nacionalidade') or '-', g('estado_civil') or '-', g('profissao') or '-'), '',
              'BENEFÍCIO E PEDIDO NO INSS',
              'Benefício: %s | Já pediu no INSS: %s' % (g('beneficio_pretendido') or PREENCHER % 'beneficio_pretendido',
                                                      g('ja_pediu_inss') or '-'),
              'NB: %s | Espécie: %s | DER: %s | DIB: %s' % (g('nb') or '-', g('especie') or '-',
                                                          g('der') or '-', g('dib') or '-'),
              'Indeferimento/cessação: %s | Ciência: %s [CONFERIR prazo do recurso ao CRPS] | Recurso: %s' % (
                  g('data_indeferimento') or '-', g('data_ciencia') or PREENCHER % 'data_ciencia',
                  g('recurso_crps') or '-'),
              'Motivo na carta do INSS:']
    linhas += _lista(g('motivo_indeferimento'), PREENCHER % 'motivo_indeferimento')
    linhas += ['', 'CNIS, VÍNCULOS E ATIVIDADE ESPECIAL', 'Vínculos:']
    linhas += _lista(g('vinculos'), PREENCHER % 'vinculos')
    linhas += ['Pendências do CNIS: %s' % (g('cnis_pendencias') or '-'),
               'Atividade habitual: %s' % (g('atividade_habitual') or PREENCHER % 'atividade_habitual'),
               'Atividade especial (PPP/LTCAT):']
    linhas += _lista(g('periodos_especiais'))
    linhas += ['PPP com responsável técnico: %s [CONFERIR com o documento]' % (g('ppp_responsavel') or '-'), '',
               'INCAPACIDADE', 'DID: %s | DII: %s | CID: %s' % (g('did') or '-', g('dii') or '-', g('cid') or '-'),
               'Laudos (data, CID e conteúdo):']
    linhas += _lista(g('laudos'))
    linhas += ['Incapacidade para a atividade habitual: %s' % (g('incapaz_atividade') or '-'), '',
               'BPC/LOAS E PENSÃO', 'Condição: %s | Impedimento de longo prazo: %s | CadÚnico: %s' % (
                   g('bpc_condicao') or '-', g('impedimento_longo_prazo') or '-', g('cadunico') or '-'),
               'Grupo familiar:']
    linhas += _lista(g('grupo_familiar'))
    linhas += ['Renda familiar: %s [CONFERIR limite no dia]' % (g('renda_familiar') or '-'),
               'Óbito: %s | Qualidade de segurado do instituidor: %s | União estável: %s' % (
                   g('data_obito') or '-', g('qualidade_instituidor') or '-', g('uniao_estavel') or '-'),
               'Dependentes:']
    linhas += _lista(g('dependentes'))
    linhas += ['', 'REVISÃO', 'Ponto a revisar: %s | Primeiro pagamento: %s (decadência de 10 anos, art. 103 da Lei '
               '8.213/1991 [CONFERIR])' % (g('ponto_revisao') or '-', g('primeiro_pagamento') or '-'),
               'Carta de concessão: %s' % (g('carta_concessao') or '-'), '',
               'RESUMO DO CASO', g('resumo_caso') or '-', '',
               'PONTOS A VALIDAR (cada um depende de conferência antes de entrar em peça)']
    linhas += _lista(g('pontos_a_validar'))
    linhas += ['', 'PONTOS DE ATENÇÃO']
    linhas += _lista(g('pontos_atencao'))
    linhas += ['', 'DOCUMENTOS QUE FALTAM']
    linhas += _lista(g('documentos_faltantes'))
    linhas += ['', 'Área: %s | Serviço: %s' % (g('area') or PREENCHER % 'area', g('tipo_acao') or '-'),
               'Origem: %s | Indicação: %s' % (g('origem') or '-', g('indicante') or '-')]
    from .peca_engine import formatar_no_timbrado
    return formatar_no_timbrado('\n'.join(l for l in linhas if l is not None), destino)


def pendencias(docs):
    """Lista os [PREENCHER: ...] e os {{tokens}} ainda abertos em cada documento (trava da assinatura)."""
    from docx import Document
    out = {}
    for rot, cam in docs:
        txt = '\n'.join(p.text for p in Document(cam).paragraphs)
        achados = set(re.findall(r'\[PREENCHER: ([^\]]+)\]', txt))
        achados |= {'token %s' % t for t in re.findall(r'\{\{([^}]+)\}\}', txt)}
        if achados:
            out[rot] = sorted(achados)
    return out


# ------------------------------------------------------------------ Drive e banco
def subir_no_drive(drive, pasta_id, caminho):
    from googleapiclient.http import MediaFileUpload
    meta = {'name': Path(caminho).name, 'parents': [pasta_id]}
    media = MediaFileUpload(str(caminho), resumable=False)
    return drive.files().create(body=meta, media_body=media, fields='id,webViewLink',
                                supportsAllDrives=True).execute()


def _subpasta(drive, pai, nome):
    q = "'%s' in parents and name='%s' and mimeType='application/vnd.google-apps.folder' and trashed=false" % (
        pai, nome.replace("'", "\\'"))
    r = drive.files().list(q=q, fields='files(id)', supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
    return (r.get('files') or [{}])[0].get('id')


def gravar_no_sistema(dados, pasta_link, origem='', db=DB):
    """Cliente (por CPF) + processo em FASE DE CONTRATACAO. Rodar de novo para a mesma pasta nao duplica."""
    if not Path(db).exists():
        print('   (banco do sistema não encontrado: %s)' % db)
        return None
    agora = datetime.now().isoformat(sep=' ', timespec='microseconds')
    con = sqlite3.connect(str(db), timeout=30)
    con.row_factory = sqlite3.Row
    try:
        cpf = re.sub(r'\D', '', dados.get('cpf') or '')
        cli = None
        if cpf:
            for r in con.execute('SELECT * FROM jur_clientes WHERE documento IS NOT NULL'):
                if re.sub(r'\D', '', r['documento'] or '') == cpf:
                    cli = r
                    break
        if cli:
            cid = cli['id']
        else:
            cur = con.execute(
                'INSERT INTO jur_clientes (nome, documento, email, telefone, celular, origem, nascimento, estado_civil, '
                'profissao, logradouro, cidade, estado, cep, notas, criado_em, atualizado_em) '
                'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                ((dados.get('nome') or '').upper()[:250], _cpf(dados.get('cpf'))[:40],
                 (dados.get('email') or '')[:200], '',
                 re.sub(r'\D', '', dados.get('telefone') or '')[:40], (origem or '')[:80],
                 (dados.get('data_nascimento') or '')[:20], (dados.get('estado_civil') or '')[:40],
                 (dados.get('profissao') or '')[:120], (dados.get('endereco') or '')[:250],
                 (dados.get('cidade') or '')[:120], (dados.get('estado') or '')[:40], (dados.get('cep') or '')[:20],
                 '', agora, agora))
            cid = cur.lastrowid
        ja = con.execute('SELECT id FROM jur_processos WHERE notas LIKE ?', ('%' + pasta_link + '%',)).fetchone()
        if ja:
            pid = ja['id']
        else:
            notas = 'PASTA DO CASO: %s' % pasta_link + (('\nORIGEM DO LEAD: %s' % origem) if origem else '')
            cur = con.execute(
                'INSERT INTO jur_processos (numero, protocolo, area, tipo, fase, etapa, responsavel, encerrado, '
                'status_encerramento, data_processo, pasta, valor_expectativa, valor_honorarios, contingencia, notas, '
                'criado_em, atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                ('', '', (dados.get('area') or 'A DEFINIR').upper()[:60], (dados.get('tipo_acao') or 'A DEFINIR')[:120],
                 'FASE DE CONTRATAÇÃO', 'NEGOCIAÇÃO', RESPONSAVEL, 0, '', '', '', 0.0, 0.0, 0.0, notas, agora, agora))
            pid = cur.lastrowid
            cl = con.execute('SELECT nome, documento FROM jur_clientes WHERE id=?', (cid,)).fetchone()
            con.execute('INSERT INTO jur_processo_partes (processo_id, cliente_id, nome, documento, papel) '
                        'VALUES (?,?,?,?,?)', (pid, cid, cl['nome'], cl['documento'], (origem or '')[:80]))
        con.commit()
        return {'cliente_id': cid, 'processo_id': pid}
    finally:
        con.close()


# ------------------------------------------------------------------ orquestracao
def run_intake(pdf_path, docs_extras=None, modo_teste=False, dados_crm=None, qualificacao=None, numero_contrato=None,
               dados_prontos=None):
    print('\n--- INICIANDO INTAKE DO ESCRITÓRIO (PREVIDENCIÁRIO) ---')
    print('1. Lendo a transcrição/ficha: %s' % pdf_path)
    texto = extrair_texto(pdf_path) if pdf_path else ''
    docs_texto = ''
    for d in docs_extras or []:
        print('   Lendo documento: %s' % Path(d).name)
        docs_texto += '\n--- DOCUMENTO: %s ---\n%s' % (Path(d).name, extrair_texto(d))

    print('\n2. Ficha do segurado pela IA...')
    dados = dict(dados_prontos) if dados_prontos else analisar(texto, docs_texto)
    for c in CAMPOS:
        dados.setdefault(c, [] if c in LISTAS else '')
    for c in ('telefone', 'email', 'origem', 'indicante'):
        if not dados.get(c) and (dados_crm or {}).get(c):
            dados[c] = dados_crm[c]
    if qualificacao:  # documento vence conversa
        trocados = [c for c, v in qualificacao.items() if v and c in CAMPOS and v != dados.get(c)]
        for c in trocados:
            dados[c] = qualificacao[c]
        if trocados:
            print('   Qualificação vinda dos DOCUMENTOS: %s' % ', '.join(trocados))
    nome = (dados.get('nome') or '').strip() or 'SEGURADO SEM NOME'
    print('   Segurado: %s | CPF: %s | NB: %s | Benefício: %s' % (
        nome, _cpf(dados.get('cpf')) or '(não identificado)', dados.get('nb') or '(não identificado)',
        dados.get('beneficio_pretendido') or '(não identificado)'))

    pasta_local = Path(tempfile.mkdtemp(prefix='intake_'))
    print('\n3. Gerando Ficha, Contrato, Procuração e Declaração...')
    docs = gerar_documentos(dados, pasta_local)
    abertos = pendencias(docs)
    for rot, campos in abertos.items():
        print('   %s com campo em aberto: %s' % (rot, ', '.join(campos)))

    resultado = {'nome': nome, 'dados': dados, 'documentos': [c for _, c in docs], 'pendencias': abertos,
                 'pasta_local': str(pasta_local)}
    if modo_teste:
        print('\n[MODO TESTE] Nada foi enviado ao Drive nem ao banco. Arquivos em: %s' % pasta_local)
        return resultado

    print('\n4. Criando a pasta do segurado no Google Drive...')
    import sys
    raiz = Path(__file__).resolve().parents[4]
    sys.path.insert(0, str(raiz / 'INTEGRACOES'))
    from google_integration import autenticar_google, criar_pasta_cliente
    drive, _docs = autenticar_google()
    pasta_id = criar_pasta_cliente(drive, nome)
    link = 'https://drive.google.com/drive/folders/%s' % pasta_id
    atos = _subpasta(drive, pasta_id, 'ATOS INTERNOS') or pasta_id
    docs_cli = _subpasta(drive, pasta_id, 'DOCUMENTOS DO CLIENTE') or pasta_id
    for rot, cam in docs:
        f = subir_no_drive(drive, atos, cam)
        print('   %s: %s' % (rot, f.get('webViewLink')))
    for d in docs_extras or []:
        subir_no_drive(drive, docs_cli, d)
    resultado.update(pasta_id=pasta_id, pasta_link=link)

    print('\n5. Gravando cliente e processo no sistema...')
    try:
        r = gravar_no_sistema(dados, link, dados.get('origem') or (dados_crm or {}).get('origem') or '')
        if r:
            print('   cliente #%(cliente_id)s / processo #%(processo_id)s' % r)
            resultado.update(r)
    except Exception as e:
        print('   Aviso: falha ao gravar no sistema: %s' % e)

    if os.getenv('ESC_INTAKE_ZAPSIGN', '0') == '1':
        if abertos:
            print('\n*** ASSINATURA BARRADA: há campo em aberto. Corrija na pasta do segurado e envie a mão. ***')
        else:
            print('\n6. Enviando para assinatura (ZapSign)...')
            try:
                import base64
                import subprocess
                from zapsign_integration import criar_documento, criar_signatario
                signers = [criar_signatario(dados.get('nome') or nome, dados.get('email') or None,
                                            dados.get('telefone') or None)]
                for rot, cam in docs:
                    if rot == 'Ficha Cliente':
                        continue
                    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', str(pasta_local), cam],
                                   capture_output=True, timeout=180)
                    pdf = Path(cam).with_suffix('.pdf')
                    if not pdf.exists():
                        print('   %s: sem PDF (instale o LibreOffice no servidor); envie a mão' % rot)
                        continue
                    r = criar_documento('%s - %s' % (nome, rot), base64.b64encode(pdf.read_bytes()).decode(), signers)
                    print('   %s: %s' % (rot, ((r or {}).get('signers') or [{}])[0].get('sign_url') or r))
            except Exception as e:
                print('   Aviso: ZapSign não enviou: %s' % e)
    print('\n--- INTAKE FINALIZADO ---\nPasta do segurado: %s\n%s' % (nome.upper(), link))
    return resultado


if __name__ == '__main__':  # teste offline, sem IA, sem Drive, sem banco. Dados fictícios (exemplo).
    exemplo = {'nome': 'SEGURADO EXEMPLO DA SILVA', 'cpf': '000.000.000-00', 'rg': '00.000.000-0 SSP/BA',
               'nacionalidade': 'brasileiro', 'estado_civil': 'casado', 'profissao': 'aposentado (exemplo)',
               'endereco': 'Rua Exemplo, 100', 'bairro': 'Centro', 'cidade': 'Salvador', 'estado': 'BA',
               'cep': '40000-000', 'beneficio_pretendido': 'Auxílio por incapacidade (auxílio-doença)',
               'ja_pediu_inss': 'Sim, foi negado', 'nb': '000.000.000-0', 'der': '01/01/2026',
               'motivo_indeferimento': ['falta de qualidade de segurado [CONFERIR]'],
               'vinculos': ['Empresa Exemplo Ltda | 01/2015 | 12/2020 | CTPS'],
               'dii': '', 'pontos_a_validar': ['verificar período de graça [CONFERIR]']}
    r = run_intake('', modo_teste=True, dados_prontos=exemplo)
    assert r['documentos'] and 'cpf' not in ' '.join(sum(r['pendencias'].values(), [])), r['pendencias']
    sem_cpf = dict(exemplo, cpf='')
    r2 = run_intake('', modo_teste=True, dados_prontos=sem_cpf)
    assert 'cpf' in ' '.join(sum(r2['pendencias'].values(), [])), r2['pendencias']
    assert _cpf('12345678909') == '123.456.789-09'
    print('ok')
