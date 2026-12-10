# Guia de uso: Faya Barreiros Advocacia

Este guia é para a Dra. Faya e para o João Vitor. Cada tela tem um passo a passo curto.
Os nomes dos botões e dos menus são os que aparecem na tela.

Os exemplos de planilha são fictícios. Não use dados de cliente real nos testes.

---

## Antes de começar

- Entre pelo endereço do sistema e use o seu login. Para sair, use o botão **Sair** no menu.
- O menu fica na lateral esquerda. Passe o mouse sobre um ícone para ver o nome da tela.
- A **Dra. Faya** (admin) vê e altera tudo.
- O **João Vitor** vê só os prazos dele. Ele não vê honorários e pode marcar prazos como concluídos e editar as observações.
- Algumas ações são só do admin: importar planilha na Agenda, importar LegalMail e abrir **Integrações**. Se a tela não aparecer para você, peça ao admin.

---

## 1. Central (menu "Início")

É a primeira tela. Mostra o que precisa de ação hoje.

1. Leia o bloco **O que precisa de você agora**. Ele tem os prazos fatais, as exigências do INSS e as demandas de cálculo atrasadas.
2. Clique no botão do item, por exemplo **Abrir agenda**, **Abrir INSS** ou **Abrir parcerias**.
3. Para buscar um cliente ou abrir uma tela, use a busca no topo ("Buscar ou comando...", atalho Ctrl K).

Atalhos que aparecem na Central: **Agenda previdenciária**, **Processos e RPVs**, **Parcerias de cálculo**, **INSS administrativo**, **Produzir peça**, **Tarefas** e **Financeiro Faya**.

---

## 2. Previdenciário (menu "Previdenciário")

Tem três abas: **Cálculo EC 103**, **Análise do caso** e **Benefícios**.

**Cálculo EC 103**
1. Escolha o sexo e a data de nascimento.
2. Em **Data-base**, deixe vazio para usar a data de hoje.
3. Preencha a **Média dos salários de contribuição (R$)**.
4. Para cada período de contribuição, clique em **Adicionar período**. Informe início e fim. Deixe o fim vazio se o vínculo está em aberto.
5. Clique em **Calcular regras**. A tela mostra, regra por regra, se o cliente cumpre, em que data e com qual coeficiente.

Importante: esta calculadora é de apoio. Confira o resultado no seu software de cálculo antes de usar num processo.

**Análise do caso**
1. Clique em **Nova análise** e preencha a ficha do caso.
2. Se tiver o CNIS, cole o texto no campo **CNIS colado (opcional)** e clique em **Interpretar e preencher períodos**.
3. Preencha o checklist de documentos e as observações.
4. Clique em **Salvar análise**. As análises salvas ficam na lista abaixo.
5. Para imprimir o resumo, abra a análise e clique em **Imprimir / PDF**.

**Benefícios**
- Mostra a referência rápida de cada benefício. Use para conferir requisitos antes de montar a análise.

---

## 3. Modelos e leis (menu "Modelos e leis")

Tem três abas: **Biblioteca**, **Gerar peça** e **Leis**.

**Biblioteca**
- Procure o modelo pelo nome ou pelo benefício.
- Os modelos mostram a quantidade de campos e de marcas **[CONFERIR]**. Antes de usar, revise cada trecho marcado.

**Gerar peça**
1. Escolha o modelo e clique em **Gerar peça com este modelo**.
2. Preencha os campos. Se faltar algum, a tela avisa em **Faltam campos**.
3. Clique em **Gerar DOCX no timbrado**. O arquivo sai no timbrado do escritório.
4. O sistema não gera o documento enquanto faltar campo.

**Leis**
1. Escolha a norma (ou **Todas as normas**).
2. Digite a palavra ou o número do artigo.
3. Clique em **Ver artigo** para ler o texto.

---

## 4. Agenda do escritório (menu "Agenda do escritório")

Mostra os prazos, audiências, perícias e compromissos.

**Ver a agenda**
- Use **Anterior**, **Próximo** e **Hoje** para mudar a data.
- Escolha **Calendário** ou **Listas por responsável**.
- Os filtros são **Situação** (Todas, Pendentes, Vencidas, Concluídas) e **Responsável**.
- No topo aparecem os prazos de hoje e de amanhã.

**Criar um prazo**
1. Clique em **Novo prazo**.
2. Preencha título, cliente, serviço, data e tipo.
3. Horário vazio quer dizer o dia inteiro.
4. Escolha o responsável (Faya Barreiros ou João Vitor).
5. Clique em **Salvar**.

**Mudar um prazo**
- Clique no item para abrir a edição.
- No calendário, arraste o item para outro dia para remarcar.
- **Excluir** é só do admin.

**Relatório mensal**
- Clique em **Relatório mensal**, escolha o mês e o contratante.
- Use **Imprimir / PDF** ou **Copiar relatório**.

**Importar prazos**
- Clique em **Importar** e escolha:
  - **Importar LegalMail**: cole o texto das intimações (ou o CSV exportado). O sistema calcula o prazo final.
  - **Importar planilha**: envie um CSV com os prazos em lote. Veja a seção "Como trazer o que você já tem".
- Repetir a mesma importação não duplica os prazos.

---

## 5. Processos e RPVs (menu "Processos e RPVs")

Tem duas abas: **Processos** e **RPVs e precatórios**.

**Processos**
1. Clique em **Novo processo**.
2. Preencha cliente, número do processo, tribunal, data de protocolo e parceiro (se houver).
3. Clique em **Salvar processo**.
- Use **Editar** e **Excluir** na linha do processo.
- **Autos** abre o link dos autos.
- Filtre por tribunal e por parceiro.

**RPVs e precatórios**
1. Clique em **Novo caso**.
2. Escolha o tipo (RPV, Precatório, Alvará etc.) e a etapa:
   - Requisição expedida
   - Depositado, falta alvará
   - Cálculos aceitos, falta expedir
   - Fase anterior
   - Pago
3. Informe o valor e a pasta (Em andamento ou Arquivado).
4. Clique em **Salvar caso**.
- Na linha, clique em **Marcar pago** quando receber. O sistema guarda a data.
- A seção **Previsão de pagamento** mostra quantos dias, em média, cada tipo leva para pagar. Você pode ajustar esses dias.

**Importar CSV** (nas duas abas)
1. Clique em **Baixar modelo CSV**. Ele traz o cabeçalho certo.
2. Preencha a planilha e salve como CSV.
3. Clique em **Importar CSV**, escolha o arquivo em **Escolher arquivo CSV** (ou cole o conteúdo).
4. Clique em **Conferir prévia**. A tela mostra as linhas válidas e os erros, com o motivo de cada um.
5. Se estiver certo, confirme em **Importar processos** ou **Importar RPVs e precatórios**.

---

## 6. INSS administrativo (menu "INSS")

Tem três abas: **Requerimentos**, **Perícias da semana** e **Importar CSV**.

**Requerimentos**
1. Clique em **Novo requerimento** e preencha o cliente. Depois preencha os demais campos: **Espécie (código)**, **Protocolo**, **DER**, **NB**, **Canal** (Meu INSS, 135 ou APS), **Status** e **Responsável**. CPF é opcional.
2. Use os filtros de situação: Em análise, Com exigência, Perícia agendada, Deferido, Indeferido, Recurso ao CRPS.
3. Clique em **Abrir** para ver as exigências, as perícias e o recurso.
4. Ao registrar uma exigência, informe o prazo. A tela avisa quando faltam 7 dias ou menos.

**Perícias da semana**
- Mostra as perícias agendadas. Clique em **Copiar mensagem ao cliente** para copiar o texto de orientação.
- O sistema não envia nada ao cliente. Quem envia é a equipe.

**Virar processo judicial**
- Dentro do requerimento, o botão **Virar processo judicial** abre a tela de Processos e RPVs com os dados preenchidos. Confira e salve lá.

**Importar CSV**
- Use a aba **Importar CSV**. Veja a seção "Como trazer o que você já tem".

---

## 7. Parcerias (menu "Parcerias")

Tem quatro abas: **Resumo**, **Fila de demandas**, **Parceiros** e **Como funciona a parceria**.

**Nova demanda**
1. Clique em **Nova demanda**.
2. Escolha o parceiro e descreva o caso.
3. Informe o prazo que o parceiro pediu. O sistema calcula o prazo interno, com 2 dias úteis de folga.

**Fila de demandas**
- Os status são: Recebida, Em cálculo, Revisão, Entregue, Faturada e Paga.
- Abra a demanda para ver valor, prazo e anexos. Use **Escolher anexos** e **Enviar anexos** para juntar os arquivos.
- **Cobrar no Asaas** cria a cobrança. Sem a chave do Asaas, a cobrança fica só simulada.
- **Exportar CSV** baixa a lista.

**Parceiros**
1. Clique em **Novo parceiro** e preencha nome, OAB, contato e CPF ou CNPJ.
2. Clique em **Salvar parceiro**.
3. Use **Copiar link** para mandar ao parceiro o link de pedido. Por esse link, ele manda o pedido sem precisar de login.
4. **Gerar novo link** invalida o link antigo. Os dados do parceiro não mudam.

---

## 8. Financeiro do escritório (menu "Financeiro do escritório")

Tem dez abas. As principais são:

- **Visão geral**: entradas do mês, caixa de 12%, total líquido e despesas.
- **Entradas**: o que entrou (honorários). O caixa de 12% é calculado sobre cada entrada. O total líquido é os 88% restantes.
- **Status**: marque lançamentos como pagos em lote, ou use **Marcar pago** na linha.
- **Saídas**: despesas do escritório.
- **Despesas mensais**: só você vê.
- **Implantação**: gastos da implantação do escritório.
- **Novo lançamento**: cadastre uma entrada ou uma saída. Clique em **Salvar lançamento**.
- **Relatório**: escolha o mês e clique em **Gerar relatório mensal**. Depois use **Imprimir / salvar PDF** ou **Baixar planilha (CSV)**.
- **Importar CSV**: veja a seção "Como trazer o que você já tem".

Se a tela mostrar "Sem acesso ao financeiro", peça ao admin para liberar o acesso.

---

## 9. Materiais e POPs (menu "Materiais e POPs")

Reúne os POPs, os materiais para clientes e a identidade do escritório.

1. Escolha a seção: **POPs e fluxos**, **Clientes e materiais** ou **Institucional**.
2. Use o filtro de tipo (Todos, Slides, Página, Design) ou a busca **Buscar por título**.
3. Clique no cartão para abrir o material em outra aba.

**Adicionar um cartão**
1. Clique em **Adicionar cartão**.
2. Preencha título, tipo, descrição e o link.
3. Atenção: os cartões novos ficam salvos só neste navegador. Para não perder, clique em **Exportar JSON** de vez em quando.
4. Para trazer o arquivo de volta, use **Importar JSON**.

---

## 10. Integrações (menu "Integrações", só admin)

Liga o sistema ao Notion, à Tramitação Inteligente e ao LegalMail.

1. Na parte de status, veja cada conector e clique em **Testar**.
2. **Notion**: clique em **Importar do Notion** para trazer prazos ou processos. Confira o mapeamento das colunas antes.
3. **LegalMail**: clique em **Ler caixa de e-mail** (se a caixa estiver configurada) ou em **Enviar arquivo** para subir as intimações.
4. **Tramitação Inteligente**: traz os andamentos dos processos.
5. Em **Histórico de importações**, baixe o CSV com **Baixar CSV para importar**, ou envie direto com **Enviar para a Agenda / Processos**.
6. Nada é gravado até você clicar em **Confirmar gravação**.

Sem as chaves de acesso, o Notion roda em modo de teste: mostra o que seria importado, mas não grava nada.

---

## 11. Portal do Segurado (endereço /portal/)

É a página em que o cliente acompanha o próprio processo. Ela não fica no menu interno.

1. O cliente entra com o CPF.
2. Clique em **Receber código**. O código chega pelo WhatsApp.
3. O cliente digita o código e clica em **Entrar**.
4. Ele vê o acompanhamento do pedido no INSS e do processo, com as fases em linguagem simples.

Regra: o portal não promete resultado nem valor de benefício. Mantenha esse cuidado também nas mensagens que você enviar.

O endereço final depende do domínio, que ainda não foi escolhido (veja o final deste guia).

---

## 12. CRM e atendimento (menus CRM, Contatos, Chat ao Vivo, Aguardando aprovação e Intimações)

- **CRM**: o funil dos contatos novos. Use **+ Novo cliente** para cadastrar. Use **+ Novo pipeline** para criar outro funil.
- **Contatos**: a lista de pessoas. Use a busca para achar uma pessoa.
- **Chat ao Vivo**: as conversas do WhatsApp do escritório. Filtre por **Todas** ou **Não lidas**, e por responsável.
- **Aguardando aprovação**: o que espera a sua aprovação antes de sair.
- **Intimações**: as intimações por dia, no calendário. Use **Atualizar** para buscar as novas.

---

## Como trazer o que você já tem

Regras para todas as planilhas:
- Salve como **CSV**. No Excel, escolha a opção de CSV que separa as colunas com ponto e vírgula.
- A primeira linha é o cabeçalho. Os nomes podem ter ou não acento e maiúsculas.
- Datas: `10/12/2026` ou `2026-12-10`.
- Valores: `1.500,00`.
- Antes de gravar, sempre clique na prévia e confira os erros.

### 1. Agenda (prazos, audiências, perícias)

- **Onde exportar**: a base de prazos no Notion (opção de exportar em CSV) ou a sua planilha de prazos.
- **Onde importar**: menu **Agenda do escritório**, botão **Importar**, depois **Importar planilha**. Só admin.
- **Colunas**: `Título` e `Data` são obrigatórias. As outras são opcionais: `Hora`, `Cliente`, `Contratante`, `Serviço`, `Tipo`, `Responsável`, `Processo`, `Tribunal`, `Honorários`, `Observações`, `Concluído`.
- **Tipo**: Prazo, Audiência, Compromisso, Tarefa, Reunião, Despacho, Perícia, Cálculo Previdenciário ou Protocolo. Se ficar vazio, entra como Prazo.
- **Responsável**: escreva exatamente `Faya Barreiros` ou `João Vitor`. Se ficar vazio, o prazo entra sem responsável.
- **Concluído**: escreva `sim` ou `não`.

Exemplo de cabeçalho:

```
Título;Data;Hora;Cliente;Contratante;Serviço;Tipo;Responsável;Processo;Tribunal;Honorários;Observações;Concluído
Exemplo de prazo;10/12/2026;14:00;Cliente Exemplo;Escritório Exemplo;Petição;Prazo;Faya Barreiros;;TJBA;;Exemplo;não
```

### 2. LegalMail (intimações)

- **Onde exportar**: copie o texto do e-mail do LegalMail, ou exporte o CSV dele.
- **Onde importar**: **Agenda do escritório**, **Importar**, **Importar LegalMail** (só admin). Também em **Integrações**, pelo botão **Enviar arquivo**.
- O sistema lê o número do processo, a data da disponibilização e os dias do prazo. Calcula o prazo final.
- Intimação sem data ou sem dias não entra. Ela aparece como pendente para você conferir.

### 3. Processos

- **Onde exportar**: o artefato de Processos não tem botão de exportar. Copie os dados para a planilha.
- **Onde importar**: **Processos e RPVs**, aba **Processos**, botão **Importar CSV**.
- **Como fazer**: clique em **Baixar modelo CSV** e cole os dados no modelo.
- **Colunas**: `Cliente` é obrigatória. Use `Número do processo`, `Tribunal`, `Protocolado em`, `Parceiro`, `Benefício/assunto`, `Fase`, `Link dos autos`.
- O número do processo tem a conferência do dígito verificador. Se der erro, confira o número.

Exemplo de cabeçalho (número fictício, com dígito válido):

```
Cliente;Número do processo;Tribunal;Protocolado em;Parceiro;Benefício/assunto;Fase;Link dos autos
Cliente Exemplo;0000002-91.2026.4.01.0000;TRF1;01/02/2026;;Aposentadoria;Inicial;https://exemplo.com
```

### 4. RPVs 2027 (RPVs e precatórios)

- **Onde exportar**: o artefato RPVs 2027 também não tem botão de exportar. Copie os dados para a planilha.
- **Onde importar**: **Processos e RPVs**, aba **RPVs e precatórios**, botão **Importar CSV**.
- **Como fazer**: clique em **Baixar modelo CSV** e use o modelo.
- **Colunas** (use este cabeçalho, igual ao modelo): `Cliente`, `Nº do processo`, `Origem`, `Tipo`, `Etapa`, `Valor (R$)`, `Pasta`, `Último documento`, `Situação`, `Andamento conferido em`, `Próximo passo / responsável`, `A conferir`.
- **Etapa**: pode escrever `g1` a `g4` ou `pago`, ou o nome da etapa (ex.: `Requisição expedida`).
- **Pasta**: `Em andamento` ou `Arquivado`.
- Se o número estiver em branco, a linha entra como **[CONFERIR]**. Se você marcar `A conferir` como `sim`, a linha também fica marcada.

Exemplo de cabeçalho:

```
Cliente;Nº do processo;Origem;Tipo;Etapa;Valor (R$);Pasta;Último documento;Situação;Andamento conferido em;Próximo passo / responsável;A conferir
Cliente Exemplo;;TRF1;RPV;Requisição expedida;12.345,67;Em andamento;;;;;sim
```

### 5. FINANCEIRO (sua planilha de entradas)

- **Onde exportar**: no seu artefato FINANCEIRO, abra o **Relatório mensal de entradas** e clique em **Baixar planilha (CSV)**. Faça isso mês a mês.
- **Onde importar**: **Financeiro do escritório**, aba **Importar CSV**. Escolha o arquivo ou cole o texto. Em **Tipo padrão das linhas**, escolha **Entrada**. Clique em **Conferir (prévia)** e depois confirme.
- O CSV do seu artefato já tem as colunas certas: `Data`, `Cliente`, `Contratante`, `Serviço`, `Valor`, `Status`, `Pago em`. As linhas de total são ignoradas.
- **Status**: escreva `Pago` ou `Pendente`.
- Lançamento com a mesma data, cliente e valor de outro já cadastrado não é gravado de novo.
- **Saídas** (despesas): podem entrar no mesmo arquivo com a coluna `Tipo` igual a `Saída`. Ou use um arquivo separado com **Tipo padrão das linhas** em **Saída**.

Exemplo de cabeçalho de entradas:

```
Data;Cliente;Contratante;Serviço;Valor;Status;Pago em
10/12/2026;Cliente Exemplo A;Escritório Exemplo;Cálculo de RMI;1.500,00;Pago;12/12/2026
11/12/2026;Cliente Exemplo B;;Petição inicial;800,00;Pendente;
```

Exemplo de cabeçalho de saídas:

```
Data;Descrição;Valor;Tipo;Classificação;Tipo despesa;Recorrência;Observação
05/12/2026;Exemplo de despesa;2.000,00;Saída;Escritório;Fixa;Mensal;exemplo
```

### 6. Implantação

- O artefato de Implantação está privado e não temos o conteúdo. Não há o que importar daqui.
- Lance os gastos na aba **Implantação** do Financeiro do escritório, um por um, com **Salvar**.

### 7. INSS (opcional)

- **Onde importar**: **INSS administrativo**, aba **Importar CSV**.
- **Colunas**: `cliente` é obrigatória. Use também `cpf`, `beneficio`, `protocolo`, `der`, `nb`, `canal`, `status`, `ciencia_indeferimento`, `responsavel` e `observacoes`.
- Canal: Meu INSS, 135 ou APS. Status: Em análise, Exigência, Perícia agendada, Deferido, Indeferido ou Recurso CRPS.

---

## O que ainda depende de você

A lista completa está em `docs/IMPLANTACAO_FAYA_BARREIROS.md`. Resumo:

1. **Domínio e servidor**: escolher o domínio do sistema. Passo a passo em `docs/PASSO_A_PASSO_VPS_E_DOMINIO.md`.
2. **WhatsApp e e-mail do escritório**: qual número fica na linha oficial e qual e-mail de atendimento.
3. **Contas e chaves** (ficam só no servidor, não no sistema): Asaas, ZapSign, Google, LegalMail, Tramitação Inteligente, Notion e a chave de IA.
4. **Dados da titular**: estado civil, razão social completa e e-mail geral do escritório.
5. **OAB do João Vitor**: ainda não está cadastrada.
6. **Preços**: valor das demandas externas de cálculo e valor da consulta. Sem esses valores, o sistema não cita preço.
7. **Modelos de peça**: revisar os trechos marcados **[CONFERIR]** antes de usar.
8. **Calculadora**: enviar três cálculos reais e dizer qual software de cálculo você usa, para calibrar a calculadora.
9. **Estagiário**: nome, para os procedimentos (POPs).
