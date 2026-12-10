"""Seed da equipe inicial do Faya Barreiros Advocacia (escritorio previdenciario, equipe pequena).

Equipe prevista (ordem de criacao, com o banco VAZIO os ids saem assim):
  1 = titular (admin, financeiro)            Dra. Faya Milla M. M. Barreiros
  2 = automacao (usuario do motor de tarefas) Assistente IA (automacao)
  3 = operacional (prazos e tarefas)         Joao Vitor
  4 = estagiario (opcional)                  a definir
Parceiro externo NAO tem login aqui: entra pelo link de pedido (frente Parcerias).

Nenhuma senha fica no codigo: cada uma e gerada na hora e impressa UMA vez.
Tudo vem de variaveis de ambiente (config/.env) ou dos argumentos; nao ha e-mail real no codigo:

    EQUIPE_EMAIL_TITULAR        obrigatorio (ou argumento 1)
    EQUIPE_NOME_TITULAR         opcional (padrao: Dra. Faya Milla M. M. Barreiros)
    EQUIPE_EMAIL_AUTOMACAO      opcional (padrao: automacao@sistema.local)
    EQUIPE_EMAIL_OPERACIONAL    opcional (argumento 2); nome: EQUIPE_NOME_OPERACIONAL (padrao: Joao Vitor)
    EQUIPE_EMAIL_ESTAGIARIO     opcional (argumento 3); nome: EQUIPE_NOME_ESTAGIARIO (padrao: Estagiario(a) a definir)

Uso:
    python seed_equipe.py
    python seed_equipe.py titular@dominio operacional@dominio
    python seed_equipe.py titular@dominio operacional@dominio estagiario@dominio

Se a pessoa ja existir, o seed so reseta a senha e atualiza o papel (ver seed_admin.criar_ou_atualizar).
"""
import asyncio
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from dotenv import load_dotenv  # noqa: E402

from app.config import ENV_CENTRAL, ENV_LOCAL  # noqa: E402
from seed_admin import criar_ou_atualizar  # noqa: E402

for _env in (ENV_CENTRAL, ENV_LOCAL):
    if _env.exists():
        load_dotenv(_env, override=False)


def _argumento(n, env):
    return sys.argv[n] if len(sys.argv) > n else os.getenv(env, '')


def main():
    email_titular = _argumento(1, 'EQUIPE_EMAIL_TITULAR')
    email_operacional = _argumento(2, 'EQUIPE_EMAIL_OPERACIONAL')
    email_estagiario = _argumento(3, 'EQUIPE_EMAIL_ESTAGIARIO')
    if not email_titular:
        print('Informe o e-mail da titular (argumento ou EQUIPE_EMAIL_TITULAR no config/.env).')
        sys.exit(1)
    equipe = [
        # (nome, e-mail, papel no login, acesso ao financeiro)
        (os.getenv('EQUIPE_NOME_TITULAR') or 'Dra. Faya Milla M. M. Barreiros', email_titular, 'admin', True),
        # usuario da automacao: o motor de tarefas assina como ele (app/juridico/equipe.json, id 2)
        (os.getenv('EQUIPE_NOME_AUTOMACAO') or 'Assistente IA (automacao)',
         os.getenv('EQUIPE_EMAIL_AUTOMACAO') or 'automacao@sistema.local', 'usuario', False),
    ]
    if email_operacional:
        equipe.append((os.getenv('EQUIPE_NOME_OPERACIONAL') or 'João Vitor', email_operacional, 'usuario', False))
    if email_estagiario:
        equipe.append((os.getenv('EQUIPE_NOME_ESTAGIARIO') or 'Estagiário(a) (a definir)', email_estagiario,
                       'usuario', False))
    print('Guarde as senhas abaixo. Elas NAO ficam salvas em lugar nenhum.\n')
    for nome, email, papel, fin in equipe:
        senha = secrets.token_urlsafe(12)
        acao = asyncio.run(criar_ou_atualizar(nome, email, senha, papel=papel, financeiro=fin))
        print(f'{acao:10} {papel:9} {email:40} senha: {senha}')


if __name__ == '__main__':
    main()
