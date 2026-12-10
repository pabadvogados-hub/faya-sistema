---
name: timbrado
description: Coloca o texto de uma peça ou relatório no papel timbrado da Faya Barreiros Advocacia (Salvador/BA), com logo e OABs no cabeçalho, telefone, e-mail e endereço no rodapé, títulos em bordô e corpo em Times New Roman 12.
---

# Timbrado (Faya Barreiros Advocacia)

Use no último passo de qualquer peça ou relatório. Nunca recrie cabeçalho nem rodapé.

**Timbrado oficial:** `SISTEMA/backend/app/juridico/modelos/TIMBRADO.docx`, cópia idêntica de
`SISTEMA/backend/app/modelos_prev/timbrado/timbrado_faya.docx` (e do original em
`FAYA_BARREIROS_PREV/previdenciario/timbrado/timbrado_faya.docx`). Cabeçalho com o logo Faya Barreiros,
"Advocacia e consultoria previdenciária" e OAB/SP 308.385 e OAB/BA 64.723. Rodapé com (71) 99981-1108,
fayabarreiros@gmail.com e Avenida Tancredo Neves, 1283, Sala 1001, Caminho das Árvores, Salvador/BA.
Margens do próprio arquivo (superior 3,8 cm, inferior 4,0 cm, esquerda 2,5 cm, direita 2,0 cm); o motor não as altera.

Se o TIMBRADO.docx não existir, o motor gera a peça sem papel e com aviso destacado no topo. Essa peça não deve ser protocolada.

## Como usar (a partir da raiz do repositório)

```
python .claude/skills/timbrado/montar_peca.py --texto PECA.txt --saida "PECA.docx"
```

Ou pelo gerador de modelos, para o Markdown de peça com pendências marcadas:
`cd SISTEMA/backend && python -m app.modelos_prev.gerador docx minuta.md --saida minuta.docx`.

O texto vai com um parágrafo por linha e sem markdown. O motor reconhece sozinho:
- endereçamento e "Processo nº": negrito, sem recuo;
- título "I. DOS ..." e subtítulo "IV.I - ...": negrito, na cor bordô 4E151C;
- linha toda em caixa alta (nome da peça): centralizada, negrito, bordô;
- parágrafo entre aspas: citação recuada 4 cm, 10 pt, itálico, entrelinha simples;
- "Termos em que," e "Pede deferimento.": com recuo; "Salvador, data do protocolo eletrônico.": centralizado;
- nome **FAYA MILLA M. M. BARREIROS** e "OAB/BA 64.723 e OAB/SP 308.385": centralizados, negrito;
- pendências (`{{campo}}`, `[CONFERIR]`, `[PREENCHER]`, `[A CONFIRMAR]`, `[NARRAR]`, `[INSERIR IMAGEM]`): negrito vermelho;
- o restante: justificado, Times New Roman 12, entrelinha 1,5, recuo de 1,25 cm na primeira linha.

Assinatura: a peça é assinada pela Dra. Faya Milla M. M. Barreiros, OAB/BA 64.723 e OAB/SP 308.385. Não use
"Dra." no corpo da peça nem dados de outro escritório.

Fonte e medidas: `SISTEMA/backend/app/juridico/peca_engine.py` (constantes no topo). Padrão de origem:
`FAYA_BARREIROS_PREV/previdenciario/pecas/gerar_peca.py`. Se a titular mudar o padrão, altere lá, não neste texto.
