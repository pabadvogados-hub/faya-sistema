# Implantação: Faya Barreiros Advocacia (previdenciário)

Sistema do escritório previdenciário de Salvador/BA. Este documento lista o que já está definido, o que
falta e quem decide cada item.

## Dados confirmados

| Item | Valor | Onde está |
|---|---|---|
| Nome | Faya Barreiros Advocacia | `ESCRITORIO_NOME` |
| CNPJ | 67.928.823/0001-52 | `ESCRITORIO_CNPJ` |
| Endereço | Av. Tancredo Neves, 1283, Edif. Empresarial Ômega, Sala 1001, Caminho das Árvores, Salvador/BA, CEP 41830-021 | `ESCRITORIO_ENDERECO` |
| Titular | Dra. Faya Milla M. M. Barreiros, OAB/BA 64.723 e OAB/SP 308.385 | `ADVOGADO_TITULAR_*`, `PRAZOS_OABS` |
| Equipe (prazos) | Faya Barreiros e João Vitor | `EQUIPE_EMAIL_*` (e-mails reais só no servidor) |
| Atuação | Previdenciário e cálculos (EC 103/2019) | módulos em `docs/MODULOS_PREVIDENCIARIO.md` |

## Pendências da Dra. Faya (decisão dela)

1. **Domínio e VPS.** Escolher o domínio e preencher `ESCRITORIO_DOMINIO`. Passo a passo em
   `docs/PASSO_A_PASSO_VPS_E_DOMINIO.md`.
2. **WhatsApp do escritório.** Número oficial para a linha própria (D-API, `DAPI_*`) e se o atendimento atual em
   outra ferramenta continua ou sai. Também o e-mail de atendimento.
3. **Tokens e contas** (nada disso é versionado; fica só no `config/.env` do servidor):
   - Asaas (cobrança e régua de honorários);
   - ZapSign (assinatura);
   - chave da IA (Anthropic) ou plano da equipe;
   - Google OAuth (Drive, Agenda, Gmail);
   - LegalMail (intimações diárias às 9h);
   - Tramitação Inteligente (se tiver API; hoje a assinatura é manual);
   - Notion (token e as bases de clientes, processos, prazos e financeiro, com as colunas).
4. **Estado civil da titular.** Vai na procuração e no contrato.
5. **OABs a confirmar.** OAB/BA 64.723 e OAB/SP 308.385 da titular estão no `.env.example`. O número OAB do João
   Vitor ainda não está; entra em `PRAZOS_OABS` quando confirmado. Também conferir qual OAB sai embaixo das peças
   (`ESC_ADVOGADA_OAB`).
6. **Preço das demandas externas de cálculo** e prazo-padrão dos relatórios (POP-PREV-05 e POP-PREV-06). Sem tabela,
   o sistema não cita valor a nenhum parceiro.
7. **Valor do parecer e da consulta** (`CONSULTA_ESPECIALISTA_VALOR`). Vazio = o robô nunca cita preço.
8. **Razão social** completa (a do cartão CNPJ). `ESCRITORIO_RAZAO_SOCIAL` está como "A DEFINIR".
9. **E-mail geral** do escritório (`ESCRITORIO_EMAIL`).
10. **Modelos de peça no timbrado do escritório.** Conferir os `[CONFERIR]` dos modelos (lista em
    `FAYA_BARREIROS_PREV/previdenciario/pecas/00_INDICE.md`). Algumas leis citadas nos originais estavam erradas.
11. **Software de cálculo que ela usa** e três cálculos reais, para calibrar a calculadora de apoio.
12. **Estagiário(a)**: nome, para os POPs.

## Como importar os dados dos artefatos dela

Os artefatos (agenda, processos, financeiro, RPVs de 2027, cálculos EC 103) não são importados por script
automático. A entrada é por **CSV, em cada tela**:

1. Exporte a planilha ou a tabela do artefato dela em CSV (separador `;`, UTF-8).
2. Abra a tela correspondente no sistema (Agenda, Processos e RPVs, Financeiro, Parcerias).
3. Use o botão de importação CSV da tela. Confira a prévia antes de confirmar.
4. Dados de cliente (CPF, NB, número de processo) entram só pela tela. Nunca copiar esses arquivos para o
   repositório.

Observação: o botão de importação CSV em cada tela é parte da implantação e deve ser confirmado em teste com um
arquivo de exemplo antes de usar com dados reais.

## Pendências técnicas (código)

- **Painel comercial** (`routers/comercial_kpi.py`) ainda tem o motor de contratos e comissão de outro produto.
  Reescrever com as regras do escritório antes de usar; enquanto isso, esconder o menu.
- **Rotinas de audiências e prazos judiciais** (DJEN por processo, juntada no PJe, vigia de prazos,
  `audiencias_vigia.py`, `relatorio_audiencias_semana.py`). Foram escritas para outra área e não cobrem o
  escritório previdenciário: ficam comentadas em `deploy/crontab.txt`. Não ligar até existir a versão
  previdenciária (perícias do INSS, prazos de recurso ao CRPS e audiências do JEF e da Vara Federal).
- **Feriados locais** (`controladoria_motor/feriados_locais.json`) são de TJSP, TRT2 e TRF3. Para Bahia precisam
  ser TJBA, TRT5, TRF1 e feriados de Salvador (conferir o ano).
- **Textos de robôs** com linguagem de peça de outra área em `SYNC/` e `INTEGRACOES/google_integration.py`
  (modelo de contrato de ação de outra área e estrutura de pasta de cliente não previdenciária). Revisar antes de ligar.
- **Tela de tema**: o visual ainda usa Merriweather; a identidade da Faya é serifa para títulos (Newsreader/Spectral)
  e Public Sans/Inter para texto. Mudança visual só com aprovação da titular.

## Subir (resumo)

1. Clonar o repositório na VPS e copiar `config/.env.example` para `config/.env`. Preencher só o que estiver
   resolvido. Não subir o `.env`.
2. Instalar: `bash deploy/instalar_vps.sh <domínio> <e-mail>`.
3. Criar a equipe inicial com `seed_equipe.py` (banco vazio).
4. Ligar as rotinas do `deploy/crontab.txt` uma a uma, depois de testar cada uma sem `--enviar`.
5. Conferir: login dos sócios, funil de captação, módulos previdenciários com dados de teste, um lead de ponta a ponta.
