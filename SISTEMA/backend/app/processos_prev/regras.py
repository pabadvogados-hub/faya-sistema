"""Regras do modulo Processos e RPVs: numero CNJ, listas fixas, previsao e honorario."""
import re
import unicodedata
from datetime import date, datetime, timedelta

TRIBUNAIS = ['TJBA', 'TRF1', 'TRF3', 'TRT5', 'TJRJ', 'TJSP', 'STJ', 'STF', 'TNU', 'CRPS']
OUTRO = 'Outro'

TIPOS = ['RPV', 'Precatório', 'Alvará', 'RPV/Precatório', 'Precatório + RPV',
         'RPV + Alvará', 'Requisitório', 'Alvará/Requisitório']

ETAPAS = [
    ('g1', 'Requisição expedida'),
    ('g2', 'Depositado, falta alvará'),
    ('g3', 'Cálculos aceitos, falta expedir'),
    ('g4', 'Fase anterior'),
    ('pago', 'Pago'),
]
NOME_ETAPA = dict(ETAPAS)
PASTAS = ['Em andamento', 'Arquivado']

# Dias do deposito/requisicao ate o pagamento. Ponto de partida: ajustar com a Dra. Faya.
PREVISAO_PADRAO = {
    'RPV': 60, 'Requisitório': 60, 'RPV + Alvará': 60, 'Alvará': 30, 'Alvará/Requisitório': 60,
    'Precatório': 365, 'RPV/Precatório': 365, 'Precatório + RPV': 365,
}

UF_TJ = ['', 'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB',
         'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SE', 'SP', 'TO']

_RX_CNJ = re.compile(r'^(\d{7})-?(\d{2})\.?(\d{4})\.?(\d)\.?(\d{2})\.?(\d{4})$')


def so_digitos(v) -> str:
    return re.sub(r'\D', '', str(v or ''))


def formatar_cnj(v) -> str:
    """Aplica a mascara NNNNNNN-DD.AAAA.J.TR.OOOO quando houver 20 digitos; senao devolve o texto limpo."""
    texto = str(v or '').strip()
    d = so_digitos(texto)
    if len(d) != 20:
        return texto
    return f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}'


def dv_cnj(sequencial: str, ano: str, segmento: str, tribunal: str, origem: str) -> str:
    """Digitos verificadores (ISO 7064 MOD 97-2), como na Resolucao CNJ 65/2008."""
    base = f'{sequencial}{ano}{segmento}{tribunal}{origem}00'
    return f'{98 - int(base) % 97:02d}'


def cnj_dv_valido(numero: str) -> bool:
    m = _RX_CNJ.match(str(numero or '').strip())
    if not m:
        return False
    seq, dv, ano, seg, tr, orig = m.groups()
    return dv_cnj(seq, ano, seg, tr, orig) == dv


def tribunal_do_cnj(numero: str) -> str:
    """Tribunal pelo segmento (J) e tribunal (TR) do numero CNJ. Vazio se nao der para saber."""
    m = _RX_CNJ.match(str(numero or '').strip())
    if not m:
        return ''
    _, _, _, j, tr, _ = m.groups()
    t = int(tr)
    if j == '4' and 1 <= t <= 6:
        return f'TRF{t}'
    if j == '5' and 1 <= t <= 24:
        return f'TRT{t}'
    if j == '8' and 1 <= t <= 27:
        return f'TJ{UF_TJ[t]}'
    if j == '3':
        return 'STJ'
    if j == '1':
        return 'STF'
    return ''


def checar_numero(numero: str) -> str | None:
    """Erro de validacao do numero, ou None. So numeros de 20 digitos sao conferidos pelo DV."""
    d = so_digitos(numero)
    if len(d) == 20 and not cnj_dv_valido(formatar_cnj(numero)):
        return 'Dígito verificador não confere. Confira o número do processo.'
    return None


def parse_data(v) -> date | None:
    """Aceita DD/MM/AAAA ou AAAA-MM-DD. Vazio vira None; formato invalido levanta ValueError."""
    s = str(v or '').strip()
    if not s:
        return None
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d/%m/%y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f'data invalida: {s}')


def parse_valor(v) -> float | None:
    """Aceita 12.345,67 (BR) ou 12345.67. Vazio vira None; texto invalido levanta ValueError."""
    s = str(v or '').strip().replace('R$', '').replace(' ', '')
    if not s:
        return None
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    n = float(s)
    if n < 0:
        raise ValueError('valor negativo')
    return round(n, 2)


def chave(texto: str) -> str:
    """Normaliza cabecalho de planilha: minusculo, sem acento, so letras e digitos."""
    s = unicodedata.normalize('NFKD', str(texto or '').lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s)


def etapa_por_nome(v: str) -> str | None:
    """Aceita a chave (g1..pago) ou o nome da etapa, sem diferenca de maiusculas/acento."""
    alvo = chave(v)
    for k, nome in ETAPAS:
        if alvo in (chave(k), chave(nome)):
            return k
    return None


def tipo_por_nome(v: str) -> str | None:
    alvo = chave(v)
    for t in TIPOS:
        if alvo == chave(t):
            return t
    return None


def previsao(tipo: str, base: date | None, dias: dict) -> date | None:
    """Data estimada de pagamento = data base (conferido em, senao do documento) + prazo do tipo."""
    if not base:
        return None
    return base + timedelta(days=int(dias.get(tipo, PREVISAO_PADRAO.get(tipo, 60))))


def dias_previsao(config: dict | None) -> dict:
    """Prazos em dias por tipo: padrao, sobrescrito pelo que foi salvo na tela."""
    dias = dict(PREVISAO_PADRAO)
    for t, n in (config or {}).items():
        if t in TIPOS and isinstance(n, int) and 0 <= n <= 3650:
            dias[t] = n
    return dias


def link_valido(v: str) -> bool:
    return not v or bool(re.match(r'^https?://\S+$', v))
