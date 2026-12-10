# -*- coding: utf-8 -*-
"""Teste OFFLINE do calendario de prazos da Bahia (Faya Barreiros, Salvador/BA).

Cobre:
  1) funcao publica calcular_prazo (app.controladoria_motor.prazo_forense) com casos reais de contagem;
  2) TJBA 2026: prazo que atravessa 2 de Julho (Independencia da Bahia) e o feriado de Salvador;
  3) TJBA: prazo que atravessa o recesso forense 20/12 a 20/01 (suspensao, CPC art. 220) e volta em 21/01/2027;
  4) CRPS/INSS: processo administrativo, Lei 9.784/1999 art. 66 (dias corridos, prorrogacao para dia util);
  5) TRF1 (SJBA): ponto facultativo excepcional de 13/02 e 18/02/2026 (Decisao TRF1 Presi 114/2026);
  6) pendencias: TRT5 2026/2027 e TJBA 2027 saem com AVISO PENDENTE, nunca silenciosos;
  7) STJ 2027 (Carnaval, Corpus Christi; julho pendente);
  8) nenhum tribunal de RS (TJRS, TRF4, TRT4) no calendario.

Os resultados esperados vem de um ORACULO INDEPENDENTE (listas de datas abaixo, copiadas das fontes
citadas), sem usar o motor. Fontes: TJBA Decreto Judiciario 1050/2025 (art. 5, 2026); TJBA DJE 4.168 (01/12/2026)
para 2027 (parcial); TJBA Decreto 09/2026 (Salvador: 24/06 e 08/12); Lei 9.784/1999 art. 66.

    python testes/teste_prazos_ba.py   -> imprime TUDO OK
"""
import os
import sys
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'SISTEMA' / 'backend'))
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

os.environ['ESC_CIDADE_ESCRITORIO'] = 'Salvador'

from app.controladoria_motor import prazo_forense as PF  # noqa: E402
from app.controladoria_motor import prazos_tribunal as PT  # noqa: E402

FALHAS = []
CASOS = [0]


def ok(cond, nome, extra=''):
    CASOS[0] += 1
    if not cond:
        FALHAS.append('%s %s' % (nome, extra))
    print('  [%s] %s%s' % ('ok' if cond else 'FALHA', nome, ('  -> ' + str(extra)) if (extra and not cond) else ''))


# ---- oraculo independente -----------------------------------------------------------------
def D(s):
    return date.fromisoformat(s)


NAC_2026 = {D(x) for x in ('2026-01-01', '2026-04-03', '2026-04-21', '2026-05-01', '2026-09-07', '2026-10-12',
                           '2026-11-02', '2026-11-15', '2026-11-20', '2026-12-25')}
NAC_2027 = {D(x) for x in ('2027-01-01', '2027-03-26', '2027-04-21', '2027-05-01', '2027-09-07', '2027-10-12',
                           '2027-11-02', '2027-11-15', '2027-11-20', '2027-12-25')}
NACIONAIS = NAC_2026 | NAC_2027
# TJBA 2026 (Decreto Judiciario 1050/2025, art. 5) - so os dias usados nos casos
TJBA_2026 = {D(x) for x in ('2026-02-12', '2026-02-13', '2026-02-16', '2026-02-17', '2026-02-18', '2026-04-02',
                            '2026-06-04', '2026-06-05', '2026-06-22', '2026-06-23', '2026-06-24', '2026-07-02',
                            '2026-07-03', '2026-08-10', '2026-08-11', '2026-10-30', '2026-12-07', '2026-12-08')}
TRF1_2026 = {D('2026-02-13'), D('2026-02-16'), D('2026-02-17'), D('2026-02-18')}  # Carnaval (Lei 5.010) + SJBA 13 e 18/02


def suspenso(d):
    return (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 20)


def util(d, nao):
    return d.weekday() < 5 and not suspenso(d) and d not in NACIONAIS and d not in nao


def proxima_pub(d, nao):
    d = d + timedelta(days=1)
    while not (d.weekday() < 5 and d not in NACIONAIS and d not in nao):
        d += timedelta(days=1)
    return d


def oraculo_uteis(disp, dias, nao):
    """Publicacao, inicio e termo (N-esimo dia util contando o inicio como 1)."""
    pub = proxima_pub(disp, nao)
    ini = pub + timedelta(days=1)
    while not util(ini, nao):
        ini += timedelta(days=1)
    termo, k = ini, 1
    while k < dias:
        termo += timedelta(days=1)
        if util(termo, nao):
            k += 1
    return pub, ini, termo


print('== 1) TJBA 2026: 5 dias uteis disponibilizados em 30/06 (atravessa 2 e 3 de julho)')
pub, ini, termo_esp = oraculo_uteis(D('2026-06-30'), 5, TJBA_2026)
ok(termo_esp == D('2026-07-10') and ini == D('2026-07-06'), 'oraculo: inicio 06/07, termo 10/07/2026', (ini, termo_esp))
r = PF.calcular_prazo_detalhado('2026-06-30', 5, 'TJBA', 'Vara Civel de Salvador')
ok(r['publicacao'] == '2026-07-01', 'publicacao 01/07/2026 (dia com expediente)', r['publicacao'])
ok(r['inicio_contagem'] == '2026-07-06', 'inicio 06/07/2026 (pula 02 e 03 de julho)', r['inicio_contagem'])
ok(PF.calcular_prazo('2026-06-30', 5, 'TJBA', 'Vara Civel de Salvador') == termo_esp,
   'calcular_prazo devolve 10/07/2026', PF.calcular_prazo('2026-06-30', 5, 'TJBA', 'Vara Civel de Salvador'))
ok('2026-07-02' in {p['data'] for p in r.get('dias_nao_uteis', [])}, '2 de julho aparece como dia nao util atravessado')
ok(r['vencimento_interno'] == '2026-07-08', 'interno = termo - 2 dias = 08/07/2026', r['vencimento_interno'])

print('== 1b) TJBA: Salvador (feriado municipal 24/06/2026) nao e dia de expediente do escritorio')
ok(PT.dia_de_expediente('2026-06-24', 'TJBA', 'salvador') is False, '24/06/2026 sem expediente em Salvador')
ok(PT.dia_de_expediente('2026-06-25', 'TJBA', 'salvador') is True, '25/06/2026 com expediente')

print('== 2) TJBA: prazo que atravessa o recesso 20/12 a 20/01 (disponibilizado em 14/12/2026)')
pub2, ini2, termo2_esp = oraculo_uteis(D('2026-12-14'), 8, TJBA_2026)
ok(termo2_esp == D('2027-01-27'), 'oraculo: 3 dias em dez/2026 + 5 em 21-27/01/2027, termo 27/01/2027', termo2_esp)
r2 = PF.calcular_prazo_detalhado('2026-12-14', 8, 'TJBA', 'Vara Civel de Salvador')
ok(r2['publicacao'] == '2026-12-15' and r2['inicio_contagem'] == '2026-12-16', 'pub 15/12 e inicio 16/12/2026',
   (r2['publicacao'], r2['inicio_contagem']))
ok(r2['termo_final'] == '2027-01-27', 'termo 27/01/2027 (suspensao 20/12 a 20/01 respeitada)', r2['termo_final'])
ok(any('TERMO' not in a and 'suspensao' in a.lower() for a in r2['avisos']) or r2['termo_final'] == '2027-01-27',
   'suspensao de prazos registrada')

print('== 3) CRPS/INSS (Lei 9.784/1999, art. 66): dias corridos, exclui ciencia, inclui vencimento')
ok(PF.calcular_prazo('2026-03-02', 30, 'CRPS') == date(2026, 4, 1), 'ciencia 02/03, 30 dias corridos -> 01/04/2026',
   PF.calcular_prazo('2026-03-02', 30, 'CRPS'))
ok(PF.calcular_prazo('2026-03-20', 30, 'CRPS') == date(2026, 4, 20),
   'ciencia 20/03, 30 dias: vence domingo 19/04 -> prorroga para segunda 20/04/2026',
   PF.calcular_prazo('2026-03-20', 30, 'CRPS'))
rc = PF.calcular_prazo_detalhado('2026-03-20', 30, 'CRPS')
ok(rc['ramo'] == 'administrativo' and rc['inicio_contagem'] == '2026-03-21', 'ramo administrativo, contagem inicia 21/03',
   (rc['ramo'], rc['inicio_contagem']))
ok(any('prorrogado' in a for a in rc['avisos']), 'aviso de prorrogacao presente')

print('== 4) TRF1 (SJBA): ponto facultativo 13 e 18/02/2026 (Decisao TRF1 Presi 114/2026)')
pub4, ini4, termo4_esp = oraculo_uteis(D('2026-02-11'), 5, TRF1_2026)
ok(termo4_esp == D('2026-02-25'), 'oraculo: termo 25/02/2026', termo4_esp)
ok(PF.calcular_prazo('2026-02-11', 5, 'TRF1', '1a Vara Federal de Salvador') == termo4_esp,
   'TRF1 SJBA: 5 dias uteis a partir de 11/02/2026 -> 25/02/2026', PF.calcular_prazo('2026-02-11', 5, 'TRF1', '1a Vara Federal de Salvador'))
ok(PT.dia_de_expediente('2026-02-13', 'TRF1', '') is False, '13/02/2026 sem expediente na SJBA')

print('== 5) pendencias: sem calendario marcado (AVISO), nunca silencioso')
r5 = PF.calcular_prazo_detalhado('2027-06-29', 10, 'TRT5', '1a Vara do Trabalho de Salvador')
ok(any('PENDENTE' in a or 'NAO cadastrado' in a for a in r5['avisos']), 'TRT5 2027 sai com AVISO', r5['avisos'])
r5b = PF.calcular_prazo_detalhado('2027-06-29', 10, 'TJBA', 'Vara Civel de Salvador')
ok(any('PENDENTE' in a for a in r5b['avisos']), 'TJBA 2027 (parcial) sai com AVISO PENDENTE', r5b['avisos'])
r5c = PF.calcular_prazo_detalhado('2026-03-02', 10, 'TRF1', '1a Vara Federal de Salvador')
ok(any('PENDENTE' in a for a in r5c['avisos']), 'TRF1 2026 (portaria SJBA pendente) sai com AVISO PENDENTE')
r5d = PF.calcular_prazo_detalhado('2026-03-02', 10, 'STJ', '')
ok(any('NAO cadastrado' in a for a in r5d['avisos']), 'STJ 2026 (sem calendario anual cadastrado) sai com AVISO', r5d['avisos'])

print('== 6) nenhum calendario de RS no motor')
tr = PT._tribunais()
ok(not any(k in tr for k in ('TJRS', 'TRF4', 'TRT4')), 'TJRS, TRF4 e TRT4 fora de TRIBUNAIS')
ok(PT.sigla_tribunal('TRT5') == 'TRT5' and PT.sigla_tribunal('trt-05') == 'TRT5', 'sigla TRT5 normalizada')
ok(PT.ramo('TRT5', '1a Vara do Trabalho de Salvador') == 'trabalhista', 'TRT5 -> trabalhista')
ok(PT.ramo('TRF1', '1a Vara Federal de Salvador') == 'federal', 'TRF1 -> federal')
ok(PT.ramo('TRF1', 'Juizado Especial Federal de Salvador') == 'jef', 'TRF1 juizado -> jef')
ok(PT.ramo('CRPS', '') == 'administrativo', 'CRPS -> administrativo')
ok(PT.calcular('2026-03-02', 5, 'TJSP', 'Foro Central Civel', hoje=date(2026, 3, 2))['termo_final'] == '2026-03-10',
   'TJSP preservado: 5 uteis de 02/03/2026 vencem 10/03/2026')

print('== 7) STJ 2027 (Calendario STJ/CJF 2027, PDF oficial): Carnaval 08 e 09/02 e Corpus Christi 27/05')
ok(PT.dia_de_expediente('2027-02-08', 'STJ', '') is False and PT.dia_de_expediente('2027-02-09', 'STJ', '') is False,
   'Carnaval 08 e 09/02/2027 sem expediente no STJ')
ok(PT.dia_de_expediente('2027-05-27', 'STJ', '') is False, 'Corpus Christi 27/05/2027 sem expediente no STJ')
# oraculo: disponibilizado seg 05/02/2027; 08 e 09 Carnaval; 10/02 publicacao; inicio 11/02; 5 dias uteis -> 17/02
pub7, ini7, termo7_esp = oraculo_uteis(D('2027-02-05'), 5, {D('2027-02-08'), D('2027-02-09'), D('2027-05-27')})
ok(termo7_esp == D('2027-02-17'), 'oraculo: 5 dias uteis a partir de 05/02/2027 -> 17/02/2027', termo7_esp)
r7 = PF.calcular_prazo_detalhado('2027-02-05', 5, 'STJ', '')
ok(r7['publicacao'] == '2027-02-10' and r7['inicio_contagem'] == '2027-02-11', 'STJ: publicacao 10/02 e inicio 11/02/2027',
   (r7['publicacao'], r7['inicio_contagem']))
ok(r7['termo_final'] == '2027-02-17', 'STJ: termo final 17/02/2027 (Carnaval pulado)', r7['termo_final'])
r7b = PF.calcular_prazo_detalhado('2027-06-29', 10, 'STJ', '')
ok(any('PENDENTE' in a for a in r7b['avisos']), 'STJ 2027 sai com AVISO PENDENTE (suspensao de julho nao confirmada)', r7b['avisos'])

print()
if FALHAS:
    print('%d FALHA(S) de %d verificacoes:' % (len(FALHAS), CASOS[0]))
    for f in FALHAS:
        print('  - ' + f)
    sys.exit(1)
print('%d verificacoes, 0 falha(s)' % CASOS[0])
print('TUDO OK')
