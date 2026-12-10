# Atendimento por WhatsApp (Faya Barreiros)

## Canal
Linha própria do escritório pela D-API (`ATENDIMENTO_CANAL=dapi`). Um número, uma fila. O sistema recebe as
mensagens, o robô de triagem responde o que é operacional e a equipe assume quando quiser.

## O que o robô faz sozinho (operacional)
- Acolhe quem escreve e faz a triagem pela área previdenciária (`whatsapp/areas.py`): incapacidade, aposentadoria,
  planejamento, BPC/LOAS, pensão por morte, revisão, descontos ou tema a identificar.
- Faz as perguntas da área **uma por vez**, no fio da conversa.
- Responde perguntas padrão: horário, endereço, como funciona o atendimento, e que a primeira conversa é gratuita.
- Pede a lista curta de documentos da área e confirma quando recebe.
- Confirma a reunião quando é marcada, com lembretes na véspera e no dia.
- Move o card no funil: Caixa de Entrada > Em qualificação, e avança até a coluna de documentos quando o fluxo permite.
- Pela campanha (frase do anúncio), leva o card à área certa (`FRASES_CAMPANHA`, `AREA_DA_CAMPANHA`).

## O que o robô nunca manda sozinho
Qualquer texto com conteúdo jurídico: se a pessoa tem direito, chance, prazo, valor de atrasados, tese, o que deve fazer
ou previsão do INSS. Isso vai para a **fila de aprovação** (`whatsapp/aprovacao.py`). O robô nunca cita preço do
relatório nem do contrato, e nunca faz cálculo de benefício. Duas travas: o prompt separa o rascunho em
`<rascunho_dra>` e `guarda_juridica.py` relê o que iria ao cliente e segura o que escapar.

Todo atendimento inclui, quando cabe, o alerta de golpe: o escritório não cobra taxa para liberar benefício, não pede
selfie nem foto de documento por outro número e só recebe em conta no nome do escritório.

## Fila "Aguardando aprovação"
Quem aprova: administrador, a titular (papel titular em `juridico/equipe.json`, ver `docs/ENV_JURIDICO.md`) ou os
e-mails de `APROVACAO_EMAILS`. Rascunho com `[... complete ...]` não sai até ser editado. Rejeitar não envia nada.

## Variáveis principais (config/.env)
| Variável | Uso |
| --- | --- |
| `ESCRITORIO_NOME`, `ESCRITORIO_CIDADE`, `ESCRITORIO_UF` | como o robô se apresenta (Faya Barreiros Advocacia, Salvador/BA) |
| `ATENDIMENTO_IA_NOME` | nome do robô (exemplo no `.env.example`: "Clara") |
| `ATENDIMENTO_HORARIO` | horário que o robô informa (padrão do exemplo: seg a sex, 9h às 18h) |
| `SDR_ADVOGADA_RESPONSAVEL` | como o robô cita quem responde (vazio = "a equipe do escritório") |
| `SDR_MODELO`, `SDR_MODELO_RESERVA`, `SDR_MODELO_BRIEFING` | modelos de IA usados |
| `APROVACAO_ALERTA_TEL` | WhatsApp de quem recebe aviso de item novo na fila (vazio = não avisa) |
| `CONSULTA_ESPECIALISTA_VALOR` | valor da análise, só referência (vazio = o robô não cita valor) |

## Limites conhecidos
- Alguns apelidos de área herdados da base ainda existem no código (`routers/atendimento.py`, `agentes_fluxos.py`):
  ver `docs/AJUSTES_CRM_PENDENTES.md`.
- O robô não faz cálculo de benefício, nem simulação de valor. Cálculo e simulação são da titular (POP-PREV-02 e
  calculadora EC 103 do pacote previdenciário).
