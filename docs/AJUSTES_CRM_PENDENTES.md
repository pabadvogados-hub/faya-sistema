# Ajustes pendentes do CRM (Faya Barreiros, previdenciário)

## Já feito
- `whatsapp/funis.py`: um funil comercial só (quadro 10, colunas previdenciárias), com Contratação (20), Produção (18)
  e Clientes (11). Não há quadros por área: a área é etiqueta do card.
- `whatsapp/areas.py`: as sete áreas previdenciárias (incapacidade, aposentadoria, planejamento, BPC/LOAS, pensão,
  revisão, descontos) mais "tema a identificar", com perguntas e checklist de documentos.
- Campanhas e frases de anúncio mapeadas para as áreas.

## Nomes que ainda aparecem fora dessa pasta
Cada arquivo abaixo tem nomes do funil ou das áreas herdados da base (tributário, trabalhista, familiar, cível). Antes de
ligar o sistema para o escritório, trocar pelos nomes de `funis.py` e `areas.py`. Para achar, rodar a busca nas pastas
de `SISTEMA/backend/app` e `SISTEMA/frontend/dist`:

`grep -rn "R1 agendada\|Falta agendar R1\|Parecer vendido\|Aguardando a Dra\|Em Triagem\|Contrato / Assinatura\|Lead Quente\|Área a definir\|Fora das áreas" SISTEMA/`

| Arquivo | O que falta |
| --- | --- |
| `SISTEMA/backend/app/routers/atendimento.py` | seed dos quadros de área e textos de card; gatilho "Contrato / Assinatura"; apelidos de área (FAMILIA, IMOBILIARIO, CIVEL, TRABALHISTA, EMPRESA) |
| `SISTEMA/backend/app/whatsapp/coluna_lead.py` | nomes de coluna antigos ("R1 agendada" e similares) |
| `SISTEMA/backend/app/agentes_fluxos.py` | `COLUNAS_SEGURAS` e `FECHADAS` com os nomes antigos |
| `SISTEMA/backend/app/routers/campanhas_produto.py` | `COLUNA_DE_OURO` e as pastas de produto trabalhista e empresarial |
| `SISTEMA/backend/app/routers/comercial_kpi.py` | regras de comissão e contrato do produto tributário/trabalhista; reescrever com o modelo do escritório (honorários fixos, análise e êxito) |
| `SISTEMA/backend/app/whatsapp/atendente.py`, `recepcao_empresas.py`, `juridico/analise_documentos.py` | textos e regras de empresa/tributário (fora do escopo previdenciário) |
| `SISTEMA/backend/app/routers/infinitum_webhook.py` | apelidos de área; só importa se o Infinitum for usado |
| `SISTEMA/backend/app/routers/peca.py`, `protocolo_numero.py`, `fiscal.py`, `tarefas_atividade.py`, `portal/jornada.py`, `routers/base_fluxos.py` | nomes de coluna e de produto antigos |
| `SISTEMA/backend/seed_equipe.py`, `routers/agentes.py`, `ficha_entrevista.py` | equipe e papéis de peça da base (equipe atual: titular e operacional, ver `papeis.py`) |
| `SISTEMA/backend/app/juridico/` e `controladoria_motor/` | módulo de peças trabalhistas e controladoria de prazos da base (ver `docs/JURIDICO.md`) |

## Painel comercial (`routers/comercial_kpi.py`)
- Ainda calcula contratos e comissões de produto trabalhista e tributário (tipos de processo, moedas da equipe,
  "já saiu da empresa").
- Falta reescrever a regra de comissão e de contrato com o modelo do escritório (valor da análise, honorário fixo e
  êxito) e tirar a visão de produto. Enquanto isso, esconder o menu Comercial para o escritório.

## Robôs de SYNC
- Os nomes entre aspas usados pelos robôs da contratação e da produção já são os do funil novo (`Fechou! Boas-vindas e
  Documentos`, `Contrato para Assinatura`, `Assinado`, `Produção do Requerimento`, `Revisão`, `Protocolo`,
  `Protocolado`). Conferir antes de cada mudança de nome.
- Comentários e docstrings ainda falam de "advogada", "reclamante", "Producao da Inicial" e "Distribuição": são textos
  de documentação, não afetam a lógica. Revisar aos poucos.
- Robôs de contencioso trabalhista e judicial (`juntada_pje`, `varredura_provas`, `vigia_distribuicao`, `pecas_agente`,
  `producao_watcher`, `aviso_producao`, `checklist_documentos`) não se aplicam ao escritório. Ficam comentados no
  `deploy/crontab.txt`. Não ligar sem decisão da titular.
- `SYNC/kit_boasvindas_config.json`: valores em branco de propósito. Preencher: favorecido, chave Pix, agendas da
  titular e do operacional, ids de arquivo do Drive (MSG de boas-vindas), site e WhatsApp de alerta.

## Campos legados
- `wa_conversas.e_reclamante`, `TIPOS_RECLAMANTE`: nomes herdados da base; não há lógica de "reclamante" no escritório.
- Apelidos de área (FAMILIA, IMOBILIARIO, CIVEL, TRABALHISTA, EMPRESA) em `areas.py` e `produto_card.py` que ainda
  não foram trocados nos arquivos acima.
- `migrar_colunas_funil.py` serve para banco que já existe: acrescenta as colunas novas sem apagar nem mover card.
  Nomes antigos precisam ser movidos à mão para a coluna nova, sem apagar o card.

## Teste de aceite
1. Lead novo entra em Caixa de Entrada; o robô conversa; ao identificar a área, vai para Em qualificação.
2. Card avança para Análise / planejamento vendido, Documentos, Proposta, Fechou! Contrato enviado, Protocolo
   administrativo (INSS), Judicial, Perícia e Implantado, nessa ordem.
3. Nenhum card volta para trás sozinho.
4. Nenhuma tela ou mensagem cita valor da análise sem a titular ter preenchido `CONSULTA_ESPECIALISTA_VALOR`.
5. Nenhuma mensagem para o segurado sai com conteúdo jurídico sem passar pela fila de aprovação.
