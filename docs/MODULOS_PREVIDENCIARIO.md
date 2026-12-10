# Módulos previdenciários: o que cada um faz

Esta é a lista dos módulos próprios do Faya Barreiros. Os nomes dos routers estão em `SISTEMA/backend/app/main_vps.py`
(lista `MODULOS`). Um módulo só aparece se o arquivo existir.

## Previdenciário (`previdenciario`)
- Cálculo de tempo de contribuição e renda pela EC 103/2019, com a regra que vale para cada segurado.
- Análise do caso (CNIS, vínculos, pendências) e planejamento previdenciário.
- Resultado é minuta para revisão da titular. Não é parecer final nem promessa de resultado.

## Modelos e leis (`modelos_prev`)
- Biblioteca de modelos de peça (iniciais e relatórios) com campos `{{campos}}` e estrutura pronta.
- Base de leis previdenciárias para citação. Conferir a redação vigente antes de citar.

## Agenda do escritório (`agenda_prev`)
- Prazos, perícias (INSS e social) e audiências.
- Intimações do LegalMail, varredura diária às 9h.

## Processos e RPVs (`processos_prev`)
- Carteira de processos e fases.
- RPVs e precatórios: valores, datas de requisição e pagamento, prestação de contas.

## Parcerias (`parcerias`)
- Demandas externas de cálculo de outros advogados: entrada, prazo (prazo do parceiro menos 2 dias úteis),
  pasta própria, entrega e cobrança.
- Link de pedido para o parceiro, com protocolo e anexos. Precisa de HTTPS na VPS.
- A tabela de preços ainda não está definida.

## Financeiro do escritório (`fin_faya`)
- Entradas (honorários, parcelas), despesas e saldo.
- Reserva de 12% do caixa, calculada sobre as entradas.

## INSS administrativo (`inss_adm`)
- Requerimentos, exigências e recursos administrativos.
- Perícias agendadas.

## Materiais e POPs
- Procedimentos em `pops/` (PREV-01 a PREV-07 e OP/ATD/ADM do pacote).
- Tela de materiais em `SISTEMA/frontend/dist/materiais/`.

## Integrações prévias (`integracoes_prev`)
- Importação de bases do Notion, da Tramitação Inteligente e do LegalMail.
- Cada importação é feita pela tela, com prévia antes de gravar.

## Importação por CSV

Dados dos artefatos da Dra. Faya entram pela tela de cada módulo (botão de importação CSV):

| Tela | Origem |
|---|---|
| Agenda | agenda da titular (artefato 01) |
| Processos e RPVs | processos (02) e RPVs de 2027 (04) |
| Financeiro | financeiro (03) |
| Parcerias | pedidos de demandas externas |

Dados de cliente (CPF, NB, número de processo) não vão para o repositório. Os exemplos do repositório são fictícios.
