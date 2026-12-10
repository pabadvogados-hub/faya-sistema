# Onboarding: depois da contratação (previdenciário)

Começa quando o card vai para "Fechou! Boas-vindas e Documentos" (coluna da Contratação) e o contrato está assinado.
Usado pelo kit de boas-vindas (`SYNC/kit_boasvindas_config.json`) e pela equipe. Base: POP-ATD-03 e MSG-04 do pacote
previdenciário.

## 1. O que o segurado recebe

### 1.1 Boas-vindas pelo WhatsApp (depois da assinatura)
- Primeiro nome, o benefício contratado e o próximo passo.
- **Canais oficiais** do escritório (WhatsApp e e-mail). `[A CONFIRMAR com a Dra. Faya]`
- Como vai funcionar: a lista de documentos, o cálculo feito pela titular e as novidades por este WhatsApp em horário
  comercial (9h às 18h).
- **Aviso de segurança**, sempre:
  - o escritório nunca pede taxa, custa ou "adiantamento" para liberar benefício, RPV ou alvará;
  - nunca pede selfie ou foto de documento por outro número;
  - só recebe pagamento em conta no nome do escritório (dados bancários oficiais, só os do documento de boas-vindas);
  - mensagem diferente disso, mesmo com foto e dados do processo, é golpe: não pagar e falar com o escritório;
  - pedido para não trocar a senha do Meu INSS sem avisar a equipe.

### 1.2 Kit de representação (mesmo dia da contratação)
Gerado a partir dos modelos do escritório, com os dados do caso:
1. procuração previdenciária (com o objeto da ação);
2. contrato de honorários (com a cláusula de honorários iniciais, se houver cobrança da análise);
3. declaração de hipossuficiência, se a inicial pedir gratuidade;
4. termo de renúncia ao JEF, **só** depois da conta do valor da causa (POP-PREV-02).

A geração recusa documento com campo vazio ou `[A CONFIRMAR]`: corrigir antes de enviar.
Assinatura eletrônica pelo sistema de assinatura do escritório. `[A CONFIRMAR]` se a Tramitação Inteligente terá API;
até lá, o envio é manual.

### 1.3 Cobrança de documentos (WhatsApp, uma mensagem por dia)
A lista é a do benefício contratado (ver seção 2). O robô não cobra valor.

## 2. O que o segurado envia
Lista curta por tipo de benefício (é a que o robô pede no WhatsApp; o checklist completo sai na análise, em
`CK-DIAG-PREV-01` a `06` do pacote previdenciário):

| Tipo de caso | Documentos |
| --- | --- |
| Incapacidade (auxílio ou aposentadoria por incapacidade, auxílio-acidente) | RG, CPF e comprovante de residência; CNIS e CTPS (todas as páginas com registro); laudos, exames e receitas com data; carta do INSS ou comunicado de cessação, se houver |
| Aposentadoria (tempo, idade, pontos, especial, PcD, professor) | RG, CPF e comprovante de residência; CNIS completo (com remunerações) e todas as CTPS; PPP de cada empresa com atividade especial, se houver; carta de indeferimento, se já pediu |
| Planejamento (quando posso me aposentar) | CNIS completo (com remunerações); todas as CTPS; carnês ou guias de contribuinte individual, se houver |
| BPC/LOAS | RG, CPF e comprovante de residência; comprovantes de renda de quem mora na casa (ou declaração de que não tem); laudos médicos, se for por deficiência; carta do INSS, se houver |
| Pensão por morte | certidão de óbito; RG e CPF de quem pede e do falecido; provas de união ou dependência; carta do INSS de negativa, se houver |
| Revisão de benefício | carta de concessão e extrato de pagamento; CNIS completo; carta do INSS de revisão negada, se houver |
| Descontos (empréstimo, RMC, IR, teto) | RG, CPF e comprovante de residência; extrato de empréstimos e descontos (Meu INSS); contratos, se tiver; carta de concessão ou extrato do benefício |
| Outro tema | RG, CPF e comprovante de residência; CNIS, se tiver; carta ou notificação do INSS, se houver |

Além da lista, a equipe pede o que faltar pelo WhatsApp. Se o segurado não tem acesso ao Meu INSS, a equipe orienta
a criação e marca a chamada de tela (se preciso).

## 3. Organização no sistema
- Card no Notion (cliente e caso): benefício, NB, DER, classificação da triagem e responsável.
- Pasta do cliente com as subpastas padrão (ATOS INTERNOS, DOCUMENTOS DO CLIENTE, PASTA DO CLIENTE).
  `[A CONFIRMAR]` se a pasta fica no OneDrive (como no POP) ou na pasta de clientes do sistema.
- Documentos assinados sincronizados para a pasta do cliente (`SYNC/sync_assinados.py`, 3 vezes por dia).
- Cobrança no Asaas só se houver honorário inicial ou parcelado. Honorário de implantação e de êxito só é cobrado
  quando o benefício sai (POP-PREV-07).

## 4. Tarefas geradas
| Tarefa | Responsável | Prazo |
| --- | --- | --- |
| Assinatura do kit | João Vitor | D+1 |
| Cobrar documentos | João Vitor | D+2, D+5, D+10 |
| Cálculo / análise do caso | Dra. Faya | 2 dias úteis depois do CNIS completo |

## 5. Primeiro retorno ao segurado
Depois de conferir os documentos e o CNIS, a titular marca a reunião de apresentação do caso (tese, o que falta,
requisitos do benefício e próximos passos). Honorários e prazos são confirmados por escrito. Nenhuma promessa de
resultado, de valor de atrasados ou de prazo do INSS.
