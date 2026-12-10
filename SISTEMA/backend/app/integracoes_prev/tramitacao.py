"""Conector Tramitacao Inteligente: ESQUELETO, sem integracao ativa.

Situacao apurada (12/2026): a busca na web nao encontrou documentacao de API publica do
produto "Tramitacao Inteligente". Sem contrato/documentacao do fornecedor nao ha endpoint,
autenticacao nem formato de resposta para implementar com seguranca.

O que esta pronto: a assinatura da funcao de andamentos, a variavel de token e o status.
Para ativar: obter a documentacao (ou o acesso de API) com o fornecedor, preencher
TRAMITACAO_BASE_URL e TRAMITACAO_TOKEN e implementar _chamar_api() abaixo.
"""
from .env import env


class NaoImplementado(Exception):
    pass


def status() -> dict:
    tem_token = bool(env('TRAMITACAO_TOKEN'))
    return {
        'conector': 'tramitacao',
        'nome': 'Tramitação Inteligente',
        'modo': 'esqueleto',
        'configurado': False,
        'faltando': [n for n in ('TRAMITACAO_BASE_URL', 'TRAMITACAO_TOKEN') if not env(n)],
        'token_preenchido': tem_token,
        'observacao': 'Sem API publica documentada: conector em esqueleto. Ver docs do modulo.',
    }


def testar() -> dict:
    return {'ok': False, 'modo': 'esqueleto',
            'mensagem': 'Conector em esqueleto: nao ha API publica documentada para testar.'}


def andamentos(numero_processo: str) -> list[dict]:
    """Contrato previsto: lista de {'data': 'DD/MM/YYYY', 'texto': str, 'processo': numero}."""
    return _chamar_api(numero_processo)


def _chamar_api(numero_processo: str) -> list[dict]:
    raise NaoImplementado(
        'Tramitacao Inteligente: sem API publica documentada. Implementar quando o fornecedor '
        'entregar a documentacao (ver docstring do modulo).')
