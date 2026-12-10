# Variáveis de ambiente: Comercial e Atendimento (Faya Barreiros, previdenciário)

Tudo fica em `config/.env` (modelo sem valores: `config/.env.example`). **Nenhum telefone, e-mail, ID de pasta, voz ou
token tem valor padrão no código.** Variável vazia = o recurso fica desligado em silêncio (o robô registra e segue,
não quebra e não manda nada para endereço inventado).

Onde houver equivalente da frente jurídica (`ENV_JURIDICO.md`), os robôs daqui usam o dela como reserva:
`TEL_ALERTA_EQUIPE`, `REVISORA_EMAIL`, `SITE_URL`, `VENDEDORES_EMAILS`.

## 1. As linhas de WhatsApp

O `seed_pipelines` cria as linhas na primeira subida, a partir destas variáveis (só se ainda não existirem).
Os nomes `WA_RECLAMANTES_*` são legados da base: a linha do escritório é a de atendimento.

| Variável | Para quê |
|---|---|
| `WA_RECLAMANTES_TELEFONE` | Linha do WhatsApp do escritório (55DDDNUMERO). Nome legado da variável |
| `WA_RECLAMANTES_INSTANCIA` | Instância Z-API, ou `dapi:<sessao>` para a D-API |
| `WA_RECLAMANTES_TOKEN` / `WA_RECLAMANTES_CLIENT_TOKEN` | Credenciais da instância |
| `WA_RECLAMANTES_NOME` | Nome da linha na tela (padrão "Faya Barreiros") |
| `WA_EMPRESAS_TELEFONE` / `_INSTANCIA` / `_TOKEN` / `_CLIENT_TOKEN` / `_NOME` | Segunda linha, se o escritório tiver (ex.: número pessoal da titular) |
| `WA_EMPRESAS_IA` | `1` liga a recepção de IA na segunda linha. **Padrão: desligada** |
| `DAPI_TOKEN`, `DAPI_SESSION`, `DAPI_NUMERO_ID` | Saída dos robôs (`SYNC/wa_dapi.py`) e da IA que liga; `DAPI_NUMERO_ID` = id da linha em `wa_numeros` (padrão 1 = linha do atendimento) |
| `SAUDACAO_WHATSAPP_BUSINESS` | Início da saudação automática do WhatsApp Business do celular (para não desligar a IA) |
| `ASSINATURA_AUTOMACAO` | Nome que assina as mensagens automáticas (padrão "Equipe Faya Barreiros") |

## 2. IA de atendimento

| Variável | Padrão | Para quê |
|---|---|---|
| `ANTHROPIC_API_KEY` | (obrigatória) | Robô de atendimento, briefing, termômetro e mensagens |
| `SDR_RECLAMANTE_NOME` | (vazio) | Nome do robô na linha (nome legado; vazio = nome padrão) |
| `ATENDIMENTO_IA_NOME` | (exemplo: Clara) | Nome do robô de atendimento |
| `SDR_ADVOGADA_RESPONSAVEL` | (vazio) | Como o robô cita quem responde (vazio = "a equipe do escritório") |
| `RESPONSAVEL_EMPRESAS` | (vazio) | Para quem a segunda linha encaminha |
| `RECEPCAO_EMPRESAS_NOME` | Recepção | Nome da recepção da segunda linha |
| `SDR_MODELO`, `SDR_MODELO_RESERVA`, `SDR_MODELO_BRIEFING`, `RECEPCAO_EMPRESAS_MODELO` | modelos Claude | Troca de modelo sem mexer no código |
| `FLUXO_MODELO`, `FLUXO_MODELO_LEITURA` | | Mensagem personalizada dos fluxos de acompanhamento |
| `ESC_CLAUDE_BIN` | `~/.local/bin/claude` | Claude Code do servidor (opcional; sem ele, os robôs caem em palavra-chave/texto padrão) |
| `ESCRITORIO_NOME` | Faya Barreiros | |

## 3. Equipe comercial e avisos

| Variável | Formato | Para quê |
|---|---|---|
| `VENDEDORES` | `Nome:email:telefone:meta:9-18, ...` | Equipe de atendimento (só o nome é obrigatório). Dono do card, fila diária, painel. Vazio = sem responsável: as tarefas vão para `TAREFA_RESPONSAVEL_EMAIL` |
| `TEL_ALERTA_EQUIPE` | 55DDD... | Reserva de todos os avisos de WhatsApp abaixo |
| `QUENTES_AVISO_TEL` / `ALARME_DESTINO` | lista com vírgula | Quem recebe os leads quentes além do responsável |
| `FECHAMENTO_AVISO_TEL` | | Avisos da régua de fechamento |
| `FLUXO_SAIU_RESUMO` | | Resumo diário dos fluxos de acompanhamento |
| `FILA_LIGACAO_DESTINO` | lista | Quem recebe a fila de ligação |
| `COMERCIAL_PAINEL_TEL` | | Quem recebe o painel comercial |
| `TAREFA_RESPONSAVEL_EMAIL` | e-mail de usuário do sistema | Dono das tarefas de lead quente sem responsável (reserva: `REVISORA_EMAIL`) |
| `REVISORA_EMAIL` / `RESPONSAVEL_REVISAO_EMAIL` | | Entra na tarefa quando a troca de produto envolve contrato |
| `PRODUTO_CARD_VENDEDORAS` | e-mails | Quem, além do admin, troca o produto do card |
| `COMERCIAL_VENDEDOR_1/2`, `COMERCIAL_VENDEDOR_1/2_EMAIL` | | Reserva do painel comercial se `VENDEDORES` estiver vazio |
| `COMERCIAL_BLOCO` | 30 | Leads por dia na fila do comercial |
| `COMERCIAL_INICIO`, `MOEDAS_INICIO` | AAAA-MM-DD | Início da série do painel e do programa de moedas |
| `RH_MOEDAS_ATIVO` | vazio | `1` liga o programa de moedas de metas (RH). Desligado, as rotas respondem 404 |
| `COMERCIAL_TAREFA_PROTOCOLO`, `ADVBOX_TOKEN` | | Integração financeira opcional do painel (vazio = painel sem a parte financeira) |
| `STT_NOMES_EQUIPE` | nomes da titular e do operacional | Nomes que ajudam a transcrição de voz |

## 4. Valores (só referência)

| Variável | Para quê |
|---|---|
| `CONSULTA_ESPECIALISTA_VALOR` | Valor da análise/planejamento com a titular. Vazio = o robô nunca cita preço |
| `PRODUTO_VALOR_*` | Valor padrão do card por área (0 = definido no contrato) |
| `PARCERIAS_PERMITE_COBRANCA` | `1` permite a cobrança real de demandas de parceiros no Asaas (também exige `ASAAS_API_TOKEN`). Sem isso, a cobrança é só simulada |

## 5. Links e pastas (todos opcionais)

| Variável | Para quê |
|---|---|
| `PUBLIC_BASE_URL` | Endereço público do sistema (mídias, avatares, link do portal). Padrão provisório `https://sistema.escritorio.adv.br` |
| `MEDIA_DIR`, `ESC_MEDIA_DIR` | Pasta das mídias servida em `/media` |
| `GOOGLE_PASTA_PREVIDENCIARIO` | ID da pasta-mãe dos clientes no Drive do escritório (vazio = "subir no Drive" não acha a pasta do cliente) |
| `GOOGLE_PASTA_LEADS_DOCS_NOME` | Nome da pasta de documentos de leads |
| `FILA_LIGACAO_PASTA_DRIVE` | Pasta onde a fila de ligação em HTML é salva |
| `DEPOIMENTOS_LINK` | Pasta pública de depoimentos (toque da régua) |
| `SITE_URL` | Site do escritório, citado na régua de fechamento |
| `PLANILHA_MESA_LINK` | Planilha da mesa comercial, citada no painel |
| `ESC_CARROSSEL_TPL` | Modelo HTML do carrossel (identidade bordô e dourado) |

## 6. Meta Ads e campanhas

`META_ADS_TOKEN`, `META_ADS_ACCOUNT`, `META_PIXEL_ID`, `META_PAGE_ID`, `META_VALOR_CONTRATO`, `CAMPANHAS_NOSSAS`
(prefixos das campanhas criadas pela gestão, padrão `[ESC],[TESTE]`), `TETO_MIDIA_MES`.

As frases de cada anúncio e a área de cada campanha ficam em `app/whatsapp/funis.py` (`FRASES_CAMPANHA`,
`AREA_DA_CAMPANHA`). Ver `docs/POP_COMERCIAL_FAYA_BARREIROS.md`.

## 7. Telefonia e voz

| Variável | Para quê |
|---|---|
| `NVOIP_NUMERO_SAIDA` | Linha Nvoip do escritório (bina) |
| `NVOIP_TRONCO_PADRAO`, `NVOIP_TRONCO_<RAMAL>` | Tronco PJSIP por ramal (padrão `nvoip`) |
| `NVOIP_CANAIS`, `AMI_DISCADOR_USER`, `AMI_DISCADOR_SECRET`, `TELEFONIA_CHAVE` | Discador (Asterisk) |
| `SIP_DOMAIN`, `SIP_WSS_URL` | Softphone do navegador |
| `ELEVENLABS_API_KEY`, `GEMINI_API_KEY` | Voz dos agentes e da IA que liga |
| `ELEVENLABS_VOZ_ID` | **Sem padrão.** Voz da IA que liga. Clonar voz só com autorização da pessoa |
| `ELEVENLABS_AGENTE_NOME`, `VOZ_IA_QUEM_FALA` | Nome do agente e em nome de quem ele fala |

## 8. Outros

`ALARME_JANELA_DIAS`, `ALARME_MAX`, `FLUXO_REVISITA_DIAS`, `QUENTES_REVISAO_MANUAL`, `ESC_CONFIG_ENV`, `ESC_DB`,
`SISTEMA_DB`, `PRODUCAO_DIR`, `ESC_AVISOS_FILA`.

## Quadros (IDs fixos, `app/whatsapp/funis.py`)

| ID | Quadro |
|---|---|
| 10 | Funil comercial previdenciário (entrada: Caixa de Entrada; 12 colunas, ver `docs/POP_COMERCIAL_FAYA_BARREIROS.md`) |
| 20 | Contratação |
| 18 | Produção |
| 11 | Clientes |

Os IDs 30 (Empresas) e 31 (Palestra) e 40 a 44 (quadros de área) são legados: não são mais criados.
