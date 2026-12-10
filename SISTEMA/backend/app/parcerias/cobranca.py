"""PARCERIAS - cobranca da demanda no Asaas, pelo integrador do sistema (INTEGRACOES/asaas_cobranca.py).

Modo:
- 'real': ASAAS_API_TOKEN configurada E PARCERIAS_PERMITE_COBRANCA=1. Emite o boleto/Pix de verdade.
- 'simulado': qualquer outro caso. Nao chama o Asaas; devolve o payload que seria enviado.
Idempotencia: o externalReference e o protocolo CE-AAAA-NNNN (o integrador ja procura antes de criar).
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path


def modo() -> str:
    if (os.getenv('ASAAS_API_TOKEN') or '').strip() and os.getenv('PARCERIAS_PERMITE_COBRANCA') == '1':
        return 'real'
    return 'simulado'


def _integrador():
    # <repo>/SISTEMA/backend/app/parcerias/cobranca.py -> <repo>/INTEGRACOES
    raiz = Path(__file__).resolve().parents[4] / 'INTEGRACOES'
    if raiz.is_dir() and str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    import asaas_cobranca  # noqa: WPS433 (import tardio: so quando o modo real for usado)
    return asaas_cobranca


def emitir(protocolo: str, tipo: str, valor: float, parceiro: dict, hoje: date) -> dict:
    """Devolve {'modo', 'cobranca' | 'payload', 'erros', 'aviso'}. Nao grava nada: quem grava e o router."""
    descricao = f'Cálculo previdenciário {protocolo} - {tipo}'[:500]
    vencimento = (hoje + timedelta(days=5)).isoformat()
    doc = ''.join(ch for ch in str(parceiro.get('documento') or '') if ch.isdigit())
    payload = {
        'billingType': 'UNDEFINED', 'value': round(float(valor), 2), 'dueDate': vencimento,
        'description': descricao, 'externalReference': protocolo,
    }
    if modo() != 'real':
        return {
            'modo': 'simulado', 'payload': payload, 'erros': [],
            'aviso': 'Modo simulado: nada foi emitido no Asaas. Para emitir de verdade, configure '
                     'ASAAS_API_TOKEN e PARCERIAS_PERMITE_COBRANCA=1 em config/.env.',
        }
    try:
        ac = _integrador()
    except Exception as e:  # integrador ausente nesta instalacao: nao derruba a tela
        return {'modo': 'real', 'cobranca': None, 'erros': [f'integrador Asaas indisponível: {e!r}'[:200]]}
    cliente, _criado, erros = ac.garantir_cliente(
        parceiro.get('nome') or 'Parceiro', doc, email=parceiro.get('email') or None,
        telefone=parceiro.get('whatsapp') or None, executar=True)
    if not cliente:
        return {'modo': 'real', 'cobranca': None, 'erros': erros or ['cliente não encontrado no Asaas']}
    cob, ja_existia, erros = ac.criar_cobranca(
        cliente.get('id'), valor, vencimento, descricao, protocolo, tipo='UNDEFINED', executar=True)
    if not cob:
        return {'modo': 'real', 'cobranca': None, 'erros': erros or ['falha ao emitir cobrança']}
    resumo = {k: cob.get(k) for k in ('id', 'value', 'dueDate', 'status', 'invoiceUrl', 'bankSlipUrl') if cob.get(k)}
    resumo['ja_existia'] = bool(ja_existia)
    return {'modo': 'real', 'cobranca': resumo, 'erros': []}
