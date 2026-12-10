"""Importacao CSV das abas Processos e RPVs. So interpreta e valida: quem grava e o router.

Aceita ; ou , como separador e cabecalhos com ou sem acento/maiuscula (ex.: "Protocolado em",
"Nº do processo"). Linha com erro nao entra; o relatorio diz o motivo de cada uma.
"""
import csv
import io

from .regras import (
    PASTAS, chave, checar_numero, etapa_por_nome, formatar_cnj, link_valido,
    parse_data, parse_valor, tipo_por_nome,
)

MODELO_PROCESSOS = 'Cliente;Número do processo;Tribunal;Protocolado em;Parceiro;Benefício/assunto;Fase;Link dos autos'
MODELO_RPVS = ('Cliente;Nº do processo;Origem;Tipo;Etapa;Valor (R$);Pasta;Último documento;Situação;'
               'Andamento conferido em;Próximo passo / responsável;A conferir')

_ALIAS_PROCESSO = {
    'cliente': ['cliente', 'nomedocliente'],
    'numero': ['numerodoprocesso', 'numero', 'nprocesso', 'processo'],
    'tribunal': ['tribunal'],
    'protocolado_em': ['protocoladoem', 'protocolado', 'dataprotocolo'],
    'parceiro': ['parceiro'],
    'beneficio': ['beneficioassunto', 'beneficio', 'assunto'],
    'fase': ['fase'],
    'link_autos': ['linkdosautos', 'linkautos', 'link'],
}
_ALIAS_RPV = {
    'cliente': ['cliente', 'nomedocliente'],
    'numero': ['nodoprocesso', 'numerodoprocesso', 'numero', 'nprocesso', 'processo'],
    'origem': ['origem'],
    'tipo': ['tipo'],
    'etapa': ['etapa'],
    'valor': ['valorr', 'valorrs', 'valor'],
    'pasta': ['pasta'],
    'data_doc': ['ultimodocumento', 'ultimodoc', 'datadoc'],
    'situacao': ['situacao'],
    'conferido_em': ['andamentoconferidoem', 'conferidoem'],
    'proximo': ['proximopassoresponsavel', 'proximopasso', 'proximo'],
    'conferir': ['aconferir', 'conferir'],
}


def _separador(texto: str) -> str:
    primeira = texto.splitlines()[0] if texto.strip() else ''
    return ';' if primeira.count(';') >= primeira.count(',') else ','


def _ler(texto: str, alias: dict):
    """Devolve (mapa campo -> indice da coluna, linhas com numero da linha). Erro se faltar coluna obrigatoria."""
    texto = (texto or '').lstrip('\ufeff')
    if not texto.strip():
        raise ValueError('O arquivo está vazio.')
    leitor = list(csv.reader(io.StringIO(texto), delimiter=_separador(texto)))
    cab = [chave(c) for c in leitor[0]]
    mapa = {}
    for campo, nomes in alias.items():
        for n in nomes:
            if n in cab:
                mapa[campo] = cab.index(n)
                break
    if 'cliente' not in mapa:
        raise ValueError('Não encontrei a coluna "Cliente" no cabeçalho.')
    linhas = [(i + 1, row) for i, row in enumerate(leitor[1:], start=2) if any(c.strip() for c in row)]
    return mapa, linhas


def _celula(row, mapa, campo) -> str:
    i = mapa.get(campo)
    if i is None or i >= len(row):
        return ''
    return row[i].strip()


def importar_processos(texto: str) -> dict:
    """Valida cada linha. Devolve {'validas': [dict], 'erros': [{linha, motivo, cliente}]}.
    Duplicados dentro do proprio arquivo viram erro; duplicados do banco quem barra e o router."""
    mapa, linhas = _ler(texto, _ALIAS_PROCESSO)
    validas, erros, vistos = [], [], set()
    for n, row in linhas:
        cliente = _celula(row, mapa, 'cliente')
        erro = None
        numero = formatar_cnj(_celula(row, mapa, 'numero'))
        tribunal = _celula(row, mapa, 'tribunal').upper()
        try:
            protocolado = parse_data(_celula(row, mapa, 'protocolado_em'))
        except ValueError:
            protocolado = None
            erro = 'Data de protocolo inválida (use DD/MM/AAAA).'
        link = _celula(row, mapa, 'link_autos')
        if not cliente:
            erro = 'Cliente em branco.'
        elif not numero:
            erro = 'Número do processo em branco.'
        elif not tribunal:
            erro = 'Tribunal em branco.'
        elif checar_numero(numero):
            erro = checar_numero(numero)
        elif numero in vistos:
            erro = 'Número repetido no próprio arquivo.'
        elif not link_valido(link):
            erro = 'Link dos autos precisa começar com http:// ou https://.'
        if erro:
            erros.append({'linha': n, 'cliente': cliente, 'motivo': erro})
            continue
        vistos.add(numero)
        validas.append({
            'cliente': cliente, 'numero': numero, 'tribunal': tribunal,
            'protocolado_em': protocolado, 'parceiro': _celula(row, mapa, 'parceiro'),
            'beneficio': _celula(row, mapa, 'beneficio'), 'fase': _celula(row, mapa, 'fase'),
            'link_autos': link,
        })
    return {'validas': validas, 'erros': erros}


def importar_rpvs(texto: str) -> dict:
    """Valida cada linha de RPV/precatorio. Numero em branco entra como [CONFERIR], marcado para conferir."""
    mapa, linhas = _ler(texto, _ALIAS_RPV)
    validas, erros = [], []
    for n, row in linhas:
        cliente = _celula(row, mapa, 'cliente')
        numero = formatar_cnj(_celula(row, mapa, 'numero'))
        erro = None
        tipo = tipo_por_nome(_celula(row, mapa, 'tipo'))
        etapa = etapa_por_nome(_celula(row, mapa, 'etapa') or 'g3')
        pasta = _celula(row, mapa, 'pasta') or 'Em andamento'
        valor = data_doc = conferido = None
        try:
            valor = parse_valor(_celula(row, mapa, 'valor'))
        except ValueError:
            erro = 'Valor inválido (use 12.345,67).'
        try:
            data_doc = parse_data(_celula(row, mapa, 'data_doc'))
            conferido = parse_data(_celula(row, mapa, 'conferido_em'))
        except ValueError:
            erro = erro or 'Data inválida (use DD/MM/AAAA).'
        if not cliente:
            erro = 'Cliente em branco.'
        elif not tipo:
            erro = f'Tipo desconhecido: "{_celula(row, mapa, "tipo")}".'
        elif not etapa:
            erro = f'Etapa desconhecida: "{_celula(row, mapa, "etapa")}".'
        elif pasta not in PASTAS:
            erro = 'Pasta deve ser "Em andamento" ou "Arquivado".'
        elif checar_numero(numero):
            erro = checar_numero(numero)
        if erro:
            erros.append({'linha': n, 'cliente': cliente, 'motivo': erro})
            continue
        marca = _celula(row, mapa, 'conferir').lower() in ('sim', 's', 'x', '1', 'true', 'yes')
        if not numero:
            numero = '[CONFERIR]'
        validas.append({
            'cliente': cliente, 'numero': numero, 'origem': _celula(row, mapa, 'origem'),
            'tipo': tipo, 'etapa': etapa, 'valor': valor, 'pasta': pasta,
            'data_doc': data_doc, 'situacao': _celula(row, mapa, 'situacao'),
            'conferido_em': conferido, 'proximo': _celula(row, mapa, 'proximo'),
            'conferir': marca or numero == '[CONFERIR]',
        })
    return {'validas': validas, 'erros': erros}
