# Variáveis de ambiente: jurídico, prazos, integrações e equipe (Faya Barreiros)

Todas ficam em `config/.env`. **Nenhuma tem valor padrão no código.** Quando uma variável fica vazia, o robô que
depende dela registra no log e segue em frente: não manda e-mail nem WhatsApp para lugar nenhum.

## Integrações previdenciárias (novas)

| Variável | Valor | Para que serve |
|---|---|---|
| `NOTION_TOKEN` | token de integração interna | Conector Notion (`integracoes_prev/notion.py`). Sem token, o conector roda em **modo simulado** com dados fictícios |
| `NOTION_BASE_PRAZOS_ID` | id da base de prazos | Base de prazos lida pelo conector. A base precisa estar compartilhada com a integração no Notion |
| `NOTION_BASE_PROCESSOS_ID` | id da base de processos | Base de processos lida pelo conector (mesma regra de compartilhamento) |
| `NOTION_VERSAO` | `2022-06-28` (padrão) | Versão da API do Notion enviada no cabeçalho. Só mude se a documentação da versão mudar |
| `TRAMITACAO_BASE_URL`, `TRAMITACAO_TOKEN` | — | Tramitação Inteligente (`integracoes_prev/tramitacao.py`). **Esqueleto: sem integração ativa.** O conector não tem API pública documentada; ao obter o acesso do fornecedor, preencher as duas variáveis e implementar `_chamar_api()` |
| `LEGALMAIL_IMAP_HOST` | ex.: servidor IMAP do e-mail que recebe o LegalMail | Leitura da caixa das intimações diárias (~9h) |
| `LEGALMAIL_IMAP_PORTA` | `993` (padrão) | Porta IMAP com SSL |
| `LEGALMAIL_IMAP_USUARIO`, `LEGALMAIL_IMAP_SENHA` | — | Login da caixa. A leitura é só de consulta: não marca nada como lido |
| `LEGALMAIL_IMAP_PASTA` | `INBOX` (padrão) | Pasta lida |
| `LEGALMAIL_REMETENTE` | — | Filtra só as mensagens desse remetente (vazio = todas) |
| `LEGALMAIL_IMAP_DIAS` | `2` (padrão) | Dias para trás lidos a cada rodada |
| `FAYA_CEREBRO_DB` | caminho do banco SQLite | Base de conhecimento do escritório (teses, modelos e POPs) para os agentes. Vazio = sem base carregada |

Para o conector do LegalMail sem IMAP configurado, a intimação pode ser enviada à mão (upload de .eml, .txt, .html,
.pdf ou .json) na tela de intimações.

## Responsáveis e equipe

| Variável | Padrão | Para que serve |
|---|---|---|
| `ESC_USUARIO_TITULAR_ID` | (vazio: usa `juridico/equipe.json`) | Id da tabela `usuarios` da **titular** (Dra. Faya). Assina, revisa e aprova |
| `ESC_USUARIO_OPERACIONAL_ID` | (vazio: usa `juridico/equipe.json`) | Id da tabela `usuarios` do **operacional** (João Vitor): prazos, pastas, protocolo |
| `FAYA_RESP_REVISORA` | `Faya Barreiros` | Nome exibido como responsável pela revisão e assinatura nas tarefas |
| `FAYA_RESP_OPERACIONAL` | `João Vitor` | Nome exibido como responsável operacional (prazos, pastas, protocolo) |
| `ESC_RESPONSAVEL_PROCESSO` | Dra. Faya Milla M. M. Barreiros | Responsável gravado no processo novo |
| `ESC_CIDADE_ESCRITORIO` | Salvador | Cidade da data no contrato e na procuração |
| `PRAZOS_OABS` | `64723/BA,308385/SP` | OABs lidas no DJEN (titular). A OAB do operacional entra quando confirmada |
| `PRAZOS_DIAS_JANELA` | `4` | Dias para trás lidos a cada rodada (folga para fim de semana e instabilidade) |

Os ids de usuário precisam bater com a tabela `usuarios` do servidor. Confira depois de criar os usuários. Papéis e
ids: `SISTEMA/backend/app/papeis.py`.

## Sistema jurídico externo e publicações

| Variável | Valor | Para que serve |
|---|---|---|
| `SISTEMA_JURIDICO` | `nenhum` (padrão) ou `astrea` | O banco do sistema é a fonte da verdade. `astrea` ainda é só esqueleto |
| `ESC_FONTE_PUBLICACOES` | `djen` (padrão), `snc` ou `djen,snc` | Origem das publicações e intimações |
| `SNC_API_URL`, `SNC_TOKEN` | — | SNC (publicações e autos). Esqueleto até haver credencial e a documentação da API |
| `TEL_ALERTA_EQUIPE` | `55DDDNUMERO` | WhatsApp que recebe os alertas dos robôs (prazos, intimações, documentos) |
| `TEL_REVISORA` | `55DDDNUMERO` | WhatsApp da titular (resumo diário de prazos e intimações) |

## Contatos e agenda (`INTEGRACOES/escritorio_config.py`)

| Variável | Exemplo de formato | Para que serve |
|---|---|---|
| `AGENDA_EMAIL_PRINCIPAL` | `agenda@exemplo.com.br` | Conta Google da agenda central (o token do Calendar é desta conta) |
| `AGENDA_CONVIDADOS` | `a@x,b@y` | Convidados de todo prazo fatal e de toda audiência ou perícia |
| `EQUIPE_EMAILS` | `Titular:email:Titular:,Operacional:email:Operacional:` | Equipe que pode ser convidada pela tela |
| `TITULAR_EMAIL` | `titular@exemplo.com.br` | E-mail da titular |
| `CAIXA_PECAS_EMAIL` | — | Caixa de Gmail que o assistente lê e usa para enviar. O token fica em `config/token_gmail_caixa_pecas.json` |
| `VENDEDORES_EMAILS` | `email:id_usuario:Nome,...` | Dono do card no comercial (contratação e assinatura) |
| `SENTINELA_DESTINO`, `ASSINATURA_ALERTA_TEL`, `DISTRIBUICAO_AVISO_TEL`, `DISTRIBUICAO_RESPONSAVEL` | — | Opcionais: sobrescrevem os gerais acima |

Os e-mails e telefones reais ficam só no `config/.env` do servidor. Os exemplos acima são fictícios.

## Google Drive

| Variável | Para que serve |
|---|---|
| `GOOGLE_PASTA_PREVIDENCIARIO` | Id da pasta-mãe dos clientes no Drive do escritório. Obrigatória para criar a pasta do cliente |
| `GOOGLE_SHEETS_CONTRATOS_ID` | Planilha de numeração de contratos (opcional) |
| `GOOGLE_TEMPLATE_CONTRATO`, `GOOGLE_TEMPLATE_PROCURACAO`, `GOOGLE_TEMPLATE_DECLARACAO` e `GOOGLE_PASTA_MODELOS_*` | Só para o gerador antigo (Google Docs). O intake novo usa os `.docx` de `app/juridico/modelos/` e os modelos de `app/modelos_prev/` |
| `ESC_SUBPASTAS_CLIENTE` | `ATOS INTERNOS,DOCUMENTOS DO CLIENTE,PASTA DO CLIENTE` | Subpastas criadas para cada cliente |
| `LUA_DRIVE_RAIZES`, `LUA_DRIVE_BLOQUEADOS` | ids das pastas | Pastas que o assistente pode ler (lista fechada) e as que ele não pode |

`SYNC/kit_boasvindas_config.json` e `SYNC/contratacao_config.json` estão zerados de propósito. Preencher com os ids de
arquivo do Drive do escritório, o site e o WhatsApp de alerta.

## Peças, timbrado e intake

| Variável | Padrão | Para que serve |
|---|---|---|
| `ESC_IA_PECA` | `api` se houver `ANTHROPIC_API_KEY`, senão `cli` | `cli` usa o Claude Code da assinatura (no servidor, o `CLAUDE_CODE_OAUTH_TOKEN`) |
| `ESC_MODELO_PECA` / `ESC_MODELO_PECA_CLI` / `ESC_MODELO_INTAKE` | modelo Claude de cada caminho | Modelo usado em cada caminho (troca sem mexer no código) |
| `ESC_CLAUDE_BIN`, `ESC_TIMEOUT_PECA` | `claude` no PATH, 900 s | — |
| `ESC_TIMBRADO_DOCX` | `app/juridico/modelos/TIMBRADO.docx` | Papel timbrado (arquivo fora do git) |
| `ESC_FONTE_PECA`, `ESC_TAMANHO_PECA`, `ESC_ENTRELINHA_PECA`, `ESC_RECUO_PECA_CM` | ver `.env.example` | Formatação das peças, conforme `DNA_ESCRITORIO.md` |
| `ESC_MARGEM_SUP_CM`, `ESC_MARGEM_INF_CM`, `ESC_MARGEM_ESQ_CM`, `ESC_MARGEM_DIR_CM`, `ESC_CABECALHO_CM` | | Margens do timbrado. Deixe vazias para usar o padrão |
| `ESC_INTAKE_ZAPSIGN` | `0` | `1` envia contrato e procuração ao ZapSign quando não há `[PREENCHER]`. Exige LibreOffice no servidor para gerar o PDF |
| `ZAPSIGN_ADVOGADA_EMAIL` | — | E-mail da titular no ZapSign (assinatura automática pela API) |
| `GEMINI_API_KEY` | — | IA de reserva para quando a Anthropic recusar |

## Arquivos de configuração (editáveis sem deploy)

- `app/juridico/equipe.json`: pessoas e papéis (titular e operacional).
- `app/juridico/DNA_ESCRITORIO.md`: o padrão das peças, que todo prompt de peça lê.
- `app/controladoria_motor/feriados_locais.json`: feriados locais (conferir com o escritório antes de usar nos prazos).
- `app/controladoria_motor/advogados_processos.json`: carteira dedicada e processos de parceiros.
