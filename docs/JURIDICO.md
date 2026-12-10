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
- `SISTEMA/backend/app/juridico/agentes/` e `juridico/agentes_pecas.json`: peças trabalhistas e cíveis da base. Ficam
  parados. Não ligar sem reescrever com a linguagem previdenciária e os modelos do escritório.
- `controladoria_motor/`: motor de prazos com regras de tribunais de outras áreas. Os prazos do escritório vêm do
  DJEN/Notion/LegalMail e são conferidos pelo operacional (ver `docs/ENV_JURIDICO.md`).

## Regras
- Nada de "Dra. ..." ou cidade de outro escritório em modelo ou texto publicado.
- Nada de promessa de resultado, de valor de atrasados ou de prazo do INSS (Código de Ética da OAB).
- Citação de jurisprudência só com fonte verificada; a titular confere antes do protocolo.
