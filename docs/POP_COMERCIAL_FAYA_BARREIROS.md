# POP comercial: Faya Barreiros Advocacia (previdenciário)

Fonte: pacote previdenciário (POP-ATD-02 lead previdenciário, POP-PREV-01 triagem, POP-PREV-05 planejamento) e o
funil de `SISTEMA/backend/app/whatsapp/funis.py` e `areas.py`. Este documento é o que o sistema executa e o que a
equipe segue. Valores não estão aqui: o escritório define o valor da análise e dos honorários.

## O produto
- **Para quem:** segurado ou dependente com problema no INSS: benefício negado, cessado, com valor errado, descontos
  indevidos, ou que quer saber quando pode se aposentar. Atuação em todo o Brasil, com atendimento presencial em
  Salvador e online.
- **Áreas (tags do CRM, não quadros separados):** Incapacidade, Aposentadoria, Planejamento, BPC/LOAS, Pensão por
  morte, Revisão de benefício, Descontos no benefício e "Tema a identificar" (quando ainda não se sabe).
- **O que se entrega:**
  1. conversa de triagem gratuita, com as perguntas da área (o robô faz uma por vez);
  2. análise previdenciária ou planejamento, em relatório pago (valor definido pelo escritório);
  3. requerimento administrativo, recurso ao CRPS ou ação judicial, conforme o caso;
  4. acompanhamento até a implantação do benefício.
- **Preço:** definido pelo escritório. Sem valor configurado (`CONSULTA_ESPECIALISTA_VALOR`), o robô nunca cita preço.
- **Nunca** prometer resultado, valor de atrasados ou prazo do INSS.

## Entrada de leads
- Origens: WhatsApp, Telefone, Presencial (`funis.py`: ORIGENS). Todo lead nasce na **Caixa de Entrada** do funil comercial.
- Anúncios (clique para o WhatsApp) entram pela frase pré-preenchida e levam à área certa:

| Campanha (origem) | Frase do anúncio (uma delas) | Área |
| --- | --- | --- |
| Campanha Aposentadoria | "quero me aposentar" | Aposentadoria |
| Campanha Auxílio por Incapacidade | "estou afastado do trabalho" | Incapacidade |
| Campanha BPC/LOAS | "quero o bpc" | BPC/LOAS |
| Campanha Revisão de Benefício | "quero revisar meu benefício" | Revisão |
| Campanha Pensão por Morte | "quero a pensão por morte" | Pensão por morte |
| Campanha Descontos no Benefício | "descontos no meu benefício" | Descontos |
| Campanha Geral | "vim pelo instagram" | Tema a identificar |

## Funil no sistema (quadro 10, "Funil comercial")
Caixa de Entrada > Em qualificação > Análise / planejamento vendido > Documentos > Proposta > Fechou! Contrato enviado
> Protocolo administrativo (INSS) > Judicial > Perícia > Implantado > Perdidos > Desqualificado.

Depois do contrato, o card segue para a **Contratação** (Fechou! Boas-vindas e Documentos > Fase de Contratação >
Contrato para Assinatura > Assinado > lembrete de documentos) e para a **Produção** (Aguardando Documentos > Produção do
Requerimento > Revisão > Protocolo > Protocolado). Quando o benefício está em andamento, o card vai para **Clientes**
(Novo Cliente > Em Atendimento > Em execução > Aguardando INSS ou Judiciário > Resolvido).

O robô só avança o card até a coluna de documentos (ou ao contrato, quando o fluxo permitir). Quem move o card para
frente depois disso é a equipe. O sistema **nunca move o card para trás** e o card nunca é apagado.

## Quem faz o quê

| Frente | Papel | Faz | Não faz |
| --- | --- | --- | --- |
| Comercial | Robô de atendimento | primeiro toque, perguntas da área, pede documentos, move o card até a qualificação | falar de valor, de chance ou de prazo |
| Comercial | Dra. Faya (titular) | reunião, classificação, venda da análise, proposta e fechamento | prometer valor de atrasados ou prazo do INSS |
| Comercial | João Vitor (operacional) | cadência, documentos, agenda e confirmação da reunião, pastas e protocolo | dar parecer, negociar honorário |
| Técnica | Dra. Faya | análise, cálculo, tese, peça | |

Honorário e condições fora da tabela são decisão da titular. Nenhum robô negocia preço.

## Passo a passo

### 1. Primeiro contato (até 2 horas úteis)
- Primeira resposta com a abordagem do escritório (MSG-05). Nunca começar pelo preço.
- Seis perguntas de qualificação, uma por vez:
  1. Qual benefício quer ou perdeu? (aposentadoria, auxílio, BPC, pensão, revisão, desconto)
  2. Já pediu no INSS? Número do pedido (NB) e data?
  3. Foi negado ou cessado? O que diz a carta?
  4. Tem acesso ao Meu INSS e ao CNIS?
  5. Tem advogado ou processo em andamento?
  6. Idade e cidade.
- Pedir o CNIS antes da reunião (pelo Meu INSS): com o CNIS em mãos a reunião rende mais.

### 2. Classificação
| Situação | Caminho |
| --- | --- |
| Pedido negado, benefício cessado ou desconto indevido | Reunião com a Dra. Faya |
| Quer saber "quando posso me aposentar" | Oferecer **planejamento previdenciário** (relatório pago) |
| Já aposentado querendo revisão | Reunião só depois de saber a **data do primeiro pagamento** (decadência de 10 anos, art. 103 da Lei 8.213/91) |
| Advogado pedindo cálculo | Não é lead de cliente: vai para demanda externa de cálculo (POP-PREV-06, painel de parcerias) |
| Fora da área previdenciária | Agradecer e dizer que não é a área do escritório |

**Desqualificar só se:** fora do perfil, sem tempo de contribuição, sem CNIS ou já tem advogado no caso. Desqualificado
vai para a coluna própria, com o motivo na nota do card.

### 3. Reunião (presencial em Salvador ou online)
- Marcar com data e hora confirmadas; lembrar na véspera e de 1 a 2 horas antes.
- No-show: recuperar no mesmo dia, perguntando "qual o melhor dia e período?".
- Na reunião, a titular faz a triagem do caso (POP-PREV-01): benefício, requisitos, provas e lacunas, e a carta
  do INSS. Quem fala de honorário é a titular.
- Fechar o dia: registrar o caso e o motivo da carta, pedir os documentos da lista da área e mover o card para a
  coluna de documentos ou de proposta.

### 4. Análise, proposta e fechamento
- Análise ou planejamento vendido: o card vai para "Análise / planejamento vendido" e a titular produz o relatório.
- Proposta: apresentar o caso (tese, o que falta, caminho recomendado e honorários por escrito). Não prometer
  resultado.
- Objeções comuns:
  - "É caro": mostrar o que o relatório entrega e o que acontece se nada for feito;
  - "Vou pensar": descobrir a objeção real antes de encerrar;
  - "Já fiz com outro advogado": pedir a carta e o CNIS para conferir a tese;
  - "Isso é golpe?": canais oficiais; nada é pago a intermediário nem por Pix fora da conta do escritório.
- Se aceitar, o contrato vai para assinatura eletrônica na hora (Fechou! Contrato enviado). Assinado, segue para a
  esteira pós-venda: `docs/ONBOARDING.md`.

## Metas iniciais (calibrar no primeiro mês)
| Indicador | Meta |
| --- | --- |
| Tempo até o primeiro contato | até 2 horas úteis |
| Registro no CRM | 100% dos contatos |
| Comparecimento à reunião | medir desde o mês 1 |
| Contrato sobre reunião realizada | medir desde o mês 1 |

## O que o comercial não diz
- Porcentagem de sucesso, valor de atrasados ou prazo do INSS.
- Valor de honorário antes da reunião (a não ser o valor da análise, já definido pelo escritório).
- "Tudo bem?" sozinho como abertura.
- Qualquer coisa que faça o segurado achar que o caso está ganho.

## Decisões antes de ir a campo
- [ ] Valor da análise e do planejamento (`CONSULTA_ESPECIALISTA_VALOR`) e a tabela de honorários.
- [ ] Quem atende e fecha além da titular, se houver.
- [ ] Texto da abordagem inicial (MSG-05) e da boas-vindas (MSG-04), com os canais oficiais.
- [ ] Anúncios: textos e frases aprovados pela titular (sem captação indevida, Código de Ética da OAB).
