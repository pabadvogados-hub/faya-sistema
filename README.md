# Faya Barreiros Advocacia: Sistema e Automações

Sistema web do **Faya Barreiros Advocacia**, escritório **previdenciário** de Salvador/BA, com foco em
cálculos (EC 103/2019), análise e planejamento previdenciário.

- Sede: Av. Tancredo Neves, 1283, Edif. Empresarial Ômega, Sala 1001, Caminho das Árvores, Salvador/BA, CEP 41830-021.
- CNPJ: 67.928.823/0001-52.
- Titular: Dra. Faya Milla M. M. Barreiros (OAB/BA 64.723 e OAB/SP 308.385).
- Equipe que responde pelos prazos: Faya Barreiros e João Vitor.

> Não prometer resultado ao cliente. Não informar valor de honorário pelo robô (o valor do parecer e das
> demandas externas ainda não está definido e fica fora do código).

## O que o sistema faz

| Módulo | Para que serve | Router (`SISTEMA/backend/app/routers/`) |
| --- | --- | --- |
| Previdenciário | Cálculo de tempo e renda pela EC 103/2019 (com testes), análise do caso e planejamento previdenciário | `previdenciario.py` |
| Modelos e leis | Biblioteca de modelos de peça com campos preenchíveis e base de leis previdenciárias | `modelos_prev.py` |
| Agenda do escritório | Prazos, perícias e intimações (LegalMail, varredura diária às 9h) | `agenda_prev.py` |
| Processos e RPVs | Carteira de processos, requisitórios (RPV/precatório) e cumprimento de sentença | `processos_prev.py` |
| Parcerias | Demandas externas de cálculo recebidas de outros advogados: prazo, entrega e cobrança | `parcerias.py` |
| Financeiro do escritório | Entradas, despesas e caixa do escritório (reserva de 12% do caixa) | `fin_faya.py` |
| INSS administrativo | Requerimentos, exigências e perícias no INSS | `inss_adm.py` |
| Materiais e POPs | Procedimentos operacionais padrão e materiais do escritório (tela `dist/materiais`) | `dist/materiais` |
| Integrações prévias | Importação de dados do Notion, Tramitação Inteligente e LegalMail | `integracoes_prev.py` |

Módulos de atendimento e CRM (WhatsApp, funil de captação, contratação, portal do cliente) continuam no
sistema, adaptados ao atendimento previdenciário. Ver `docs/ATENDIMENTO_WHATSAPP.md` e `docs/POP_COMERCIAL_FAYA_BARREIROS.md`.

Os módulos ficam registrados em `SISTEMA/backend/app/main_vps.py` (lista `MODULOS`). Um módulo só sobe se o
arquivo existir; a lista do que carregou aparece em `GET /api/sistema/modulos` (admin).

## Estrutura

```
SISTEMA/backend/      API (FastAPI): atendimento, CRM, financeiro, previdenciário, processos, parcerias
SISTEMA/frontend/     telas (React no bundle dist/, telas novas em dist/<modulo>.js)
SYNC/                 robôs e rotinas (contratação, cobrança, relatórios, controladoria)
INTEGRACOES/          integrações: Google (Drive, Agenda, Gmail), ZapSign, Asaas, D-API (WhatsApp)
config/.env.example   modelo de configuração (copiar para config/.env; NUNCA versionar o .env)
deploy/               crontab, systemd, nginx e scripts de instalação na VPS
docs/                 implantação, POPs, módulos, variáveis de ambiente
voz_ia/               agente de voz (ElevenLabs), opcional
```

## Como subir

Local (desenvolvimento):

```
cp config/.env.example config/.env        # preencher os valores (ver docs/IMPLANTACAO_FAYA_BARREIROS.md)
pip install -r SISTEMA/backend/requirements.txt
cd SISTEMA/backend && uvicorn app.main_vps:app --reload
```

VPS (produção): `bash deploy/instalar_vps.sh <domínio> <e-mail>` e o serviço `deploy/systemd/esc-sistema.service`.
Rotinas automáticas: `deploy/crontab.txt` (a maior parte vem comentada; ligar uma a uma, depois de testar).

## Documentos de referência

- `docs/IMPLANTACAO_FAYA_BARREIROS.md`: o que falta para colocar no ar e quem decide cada item.
- `docs/MODULOS_PREVIDENCIARIO.md`: o que cada módulo faz e como importar os dados dos artefatos.
- `docs/COMECE_AQUI.md`: primeiros passos para os sócios e a equipe.
- `docs/MAPA_DO_SISTEMA.md`, `docs/ONBOARDING.md`, `docs/POP_COMERCIAL_FAYA_BARREIROS.md`.
- `docs/AJUSTES_CRM_PENDENTES.md`: o que ainda precisa ser ajustado no código e nos robôs.
- `docs/ENV_*.md`: variáveis de ambiente por grupo.

## Pacote de cálculos e peças

O pacote previdenciário (calculadora EC 103 com testes, modelos de peça anonimizados, base de leis, POPs
PREV-01 a PREV-07 e painel de demandas externas) fica no projeto `FAYA_BARREIROS_PREV`, fora deste repositório.
Os módulos acima reaproveitam esse código. Nenhum dado de cliente pode ser versionado aqui.

## Pendências antes de ir ao ar

Ver `docs/IMPLANTACAO_FAYA_BARREIROS.md`. Resumo: domínio e VPS, número de WhatsApp, tokens (Asaas, ZapSign, IA,
LegalMail, Tramitação Inteligente, Notion), estado civil da titular, OABs a confirmar, preço das demandas externas.
