# Módulo jurídico e de peças (previdenciário)

## O que está pronto
- **Peças e relatórios previdenciários** (`SISTEMA/backend/app/modelos_prev/`): modelos de inicial e de relatório em
  `modelos_prev/modelos/` (iniciais e relatórios), gerados no papel timbrado do escritório pelo router
  `routers/modelos_prev.py` (prefixo `/api/modelos_prev`). A geração recusa campo vazio ou `[A CONFIRMAR]`.
- **Base de leis** (`modelos_prev/leis/banco_leis.db` e `leis/textos/`): consultada pelo agente previdenciário para
  citar o artigo de lei. Vai para o repositório (liberado no `.gitignore`).
- **Calculadora EC 103/2019** e **demandas externas de cálculo** (parcerias): ver `routers/previdenciario.py` e
  `routers/parcerias.py`. O cálculo final é conferido pela titular.
- **Agentes e POPs previdenciários** no pacote previdenciário (POP-PREV-01 a 07): triagem, cálculo, recurso ao CRPS,
  petição inicial e perícia, planejamento, cálculos de parceiros e cumprimento de sentença/RPV.

## Quando for usar
- Os modelos de peça e o timbrado do escritório ficam fora do git (pasta de modelos instalada no servidor, ou o Drive
  do escritório). Não versionar arquivos de cliente nem o timbrado.
- Toda peça passa pela revisão da titular antes de sair. O agente não decide o caso.
- Peças e minutas são do escritório: sem dado de outro escritório, sem cabeçalho de outro advogado.

## O que é da base e não se aplica ao escritório
- Agentes de peça em `SISTEMA/backend/app/juridico/agentes/` (um prompt por área) e `juridico/agentes_pecas.json`
  (**v3.0**, previdenciário): **5 áreas e 24 peças** em lista fechada. Áreas: concessão de benefícios (5 peças),
  revisões de benefício (4), outras ações previdenciárias (5), recursos e processo (5) e análise, cálculo e
  planejamento (5). Pedido fora da lista não é produzido pelo agente. Para trocar a composição, edite só o
  `agentes_pecas.json`; depois rode `python -m app.juridico.agentes --conferir`.
- `controladoria_motor/`: motor de prazos com regras de tribunais de outras áreas. Os prazos do escritório vêm do
  DJEN/Notion/LegalMail e são conferidos pelo operacional (ver `docs/ENV_JURIDICO.md`).

## Regras
- Nada de "Dra. ..." ou cidade de outro escritório em modelo ou texto publicado.
- Nada de promessa de resultado, de valor de atrasados ou de prazo do INSS (Código de Ética da OAB).
- Citação de jurisprudência só com fonte verificada; a titular confere antes do protocolo.
