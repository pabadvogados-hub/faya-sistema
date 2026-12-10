---
name: timbrado
description: Coloca qualquer texto de peça no papel timbrado da FAYA BARREIROS ADVOCACIA (Salvador/BA), com logo no cabeçalho, rodapé da sede e títulos "I. DA ..." em negrito.
---

# timbrado (Faya Barreiros Advocacia)

Use SEMPRE no último passo de qualquer peça. Nunca recrie o cabeçalho nem o rodapé: o modelo oficial é
`SISTEMA/backend/app/juridico/modelos/TIMBRADO.docx` (logo da Faya Barreiros no cabeçalho e rodapé com a
sede em Salvador/BA). O motor lê esse arquivo; se ele não existir, a peça sai sem timbrado e com aviso
destacado, e não deve ser protocolada assim.

Como usar (a partir da raiz do repositório):
```
python .claude/skills/timbrado/montar_peca.py --texto PECA.txt --saida "PECA.docx"
```
O texto vai com um parágrafo por linha e sem markdown. O script reconhece sozinho:
- endereçamento e "Processo nº": negrito, sem recuo; "Origem:", "Agravante:", "Agravado:": sem recuo;
- título "I. DA ..." e subtítulo "IV.I - ...": negrito, com o recuo da 1ª linha;
- linha toda em caixa alta (nome da peça): centralizada em negrito;
- parágrafo entre aspas: citação recuada e em itálico;
- "Termos em que," / "Pede deferimento.": com recuo; "Salvador, data do protocolo eletrônico.":
  centralizado; nome do sócio responsável e "OAB/RS" (ver abaixo): centralizados em negrito;
- o restante: justificado, entrelinha 1,5, recuo na primeira linha conforme o motor.

Assinatura: a peça é assinada pelo sócio responsável, com o número de OAB/RS dele. Dados fixos:
- Dra. Faya Milla M. M. Barreiros, OAB/BA 64.723;
- Colaboradora (a definir), OAB/SP 308.385.

Não use "Dra.", "OAB/SP", "São Paulo" nem nomes de outro escritório.

Padrão completo e origem de cada regra: `SISTEMA/backend/app/juridico/DNA_ESCRITORIO.md`.
Fonte, corpo e recuo estão definidos em `SISTEMA/backend/app/juridico/peca_engine.py`; se o padrão for
alterado pelos sócios, altere lá, não neste texto.
