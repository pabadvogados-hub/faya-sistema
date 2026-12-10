"""Calculo EC 103 para a API (sem markdown).

Junta a calculadora do pacote (tempo.py, periodo_graca.py, regras_ec103.py) e devolve um dicionario
pronto para JSON: tempo, carencia, qualidade de segurado, uma linha por regra (cumpre hoje? em que data
cumpre? coeficiente? RMI de referencia) e a melhor regra.

Apoio, nao oficial: o numero que vai para a peca e o do calculo da advogada (POP-PREV-02).
"""
from __future__ import annotations

from datetime import date

from .periodo_graca import analisar_qualidade
from .regras_ec103 import CONFERIR, Opcoes, Segurado, idade_amd, melhores_regras, simular_regras
from .tempo import (DATA_EC103, Convencao, LinhaDoTempo, Periodo, calcular_tempo,
                    formatar_amd, para_data)

AVISO = ("Simulação de apoio. Não substitui o cálculo oficial do escritório nem a conferência da "
         "advogada responsável. Não garante resultado.")


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _fmt_idade(nascimento: date, ate: date) -> str:
    a, m, d = idade_amd(nascimento, ate)
    return f"{a} anos, {m} meses e {d} dias"


def _pct(c: float | None) -> float | None:
    return None if c is None else round(c * 100, 2)


def _montar_periodos(caso_periodos: list, data_base: date) -> list[Periodo]:
    periodos = []
    for i, p in enumerate(caso_periodos, 1):
        p = dict(p)
        if not p.get("inicio"):
            raise ValueError(f"Período {i}: informe a data de início.")
        if not p.get("fim"):
            p["fim"] = data_base  # vínculo em aberto: vai até a data-base
        try:
            periodos.append(Periodo.de_dict(p))
        except (ValueError, TypeError) as e:
            raise ValueError(f"Período {i}: {e}") from e
    return periodos


def calcular_caso(caso: dict) -> dict:
    """caso = {sexo, nascimento, data_base, periodos[], media_salarial?, projetar_contribuicao?,
    opcoes?{metodo_pontos, professor_pontos_tempo, tempo_convertido_nas_regras_idade, horizonte_anos},
    categoria?, desemprego?, criterio_120?}. Datas em AAAA-MM-DD ou DD/MM/AAAA."""
    if not caso.get("nascimento"):
        raise ValueError("Informe a data de nascimento.")
    if not caso.get("sexo"):
        raise ValueError("Informe o sexo (M ou F).")
    segurado = Segurado(nascimento=para_data(caso["nascimento"]), sexo=caso["sexo"],
                        nome=caso.get("nome", ""))
    data_base = para_data(caso["data_base"]) if caso.get("data_base") else date.today()
    if data_base <= segurado.nascimento:
        raise ValueError("A data-base precisa ser posterior ao nascimento.")

    periodos = _montar_periodos(caso.get("periodos") or [], data_base)
    op_d = caso.get("opcoes") or {}
    conv = Convencao(365, 30)
    opcoes = Opcoes(
        convencao=conv,
        metodo_pontos=op_d.get("metodo_pontos", "amd"),
        professor_pontos_tempo=op_d.get("professor_pontos_tempo", "magisterio"),
        tempo_convertido_nas_regras_idade=bool(op_d.get("tempo_convertido_nas_regras_idade", True)),
        horizonte_anos=int(op_d.get("horizonte_anos", 45)),
    )
    projetar = bool(caso.get("projetar_contribuicao", False))
    media = caso.get("media_salarial")
    media = float(media) if media not in (None, "") else None

    t = calcular_tempo(periodos, segurado.sexo, ate=data_base, conv=conv) if periodos else None
    lt_real = LinhaDoTempo(periodos, segurado.sexo) if periodos else None

    resultado = {
        "aviso": AVISO,
        "segurado": {"nome": segurado.nome, "sexo": segurado.sexo,
                     "nascimento": _iso(segurado.nascimento),
                     "idade_na_data_base": _fmt_idade(segurado.nascimento, data_base)},
        "data_base": _iso(data_base),
        "projetar_contribuicao": projetar,
        "media_salarial": media,
        "convencao": "dias corridos; ano = 365 dias; mês = 30 dias",
        "periodos": [],
        "tempo": None,
        "qualidade": None,
        "regras": [],
        "melhores": {"por_data": None, "por_coeficiente": None},
        "conferir": list(CONFERIR),
    }
    if t is None:
        resultado["regras"] = []
        resultado["aviso_sem_periodos"] = "Sem períodos de contribuição: nenhuma regra foi apurada."
        return resultado

    resultado["periodos"] = [{
        "inicio": _iso(l["inicio"]), "fim": _iso(l["fim"]), "tipo": l["tipo"],
        "descricao": l["descricao"], "dias": l["dias"], "fator": l["fator"],
        "dias_convertidos": formatar_amd(l["dias_convertidos"], conv),
        "concomitante": l["concomitante"],
    } for l in t["periodos"]]

    resultado["tempo"] = {
        "tempo_bruto": formatar_amd(t["tempo_bruto_dias"], conv),
        "acrescimo_conversao": formatar_amd(t["acrescimo_conversao_dias"], conv),
        "tempo_contribuicao": formatar_amd(t["tempo_contribuicao_dias"], conv),
        "tempo_contribuicao_dias": round(t["tempo_contribuicao_dias"], 2),
        "tempo_ate_13_11_2019": formatar_amd(t["tempo_ate_ec103_dias"], conv),
        "tempo_magisterio": formatar_amd(t["tempo_magisterio_dias"], conv) if t["tempo_magisterio_dias"] else None,
        "carencia_meses": t["carencia_meses"],
    }

    q = analisar_qualidade(
        lt_real.intervalos_contribuicao(), data_base,
        categoria=caso.get("categoria", "obrigatorio"),
        desemprego=bool(caso.get("desemprego", False)),
        criterio_120=caso.get("criterio_120", "qualquer_sequencia"),
    )
    resultado["qualidade"] = {
        "situacao": q["situacao"],
        "segurado": bool(q.get("segurado")),
        "perde_em": _iso(q.get("perde_em")),
        "mantem_ate": _iso(q.get("mantem_ate")),
        "meses_graca": q.get("meses_graca"),
        "mais_de_120_sem_perda": q.get("mais_de_120_sem_perda"),
        "perdas": [{"ultima_contribuicao": _iso(p["ultima_contribuicao"]),
                    "perdeu_em": _iso(p["perdeu_em"]), "voltou_em": _iso(p["voltou_em"])}
                   for p in q.get("perdas", [])],
    }

    res = simular_regras(periodos, segurado, data_base, projetar=projetar, opcoes=opcoes)
    linhas = []
    for r in res:
        item = {
            "codigo": r.codigo, "nome": r.nome, "fundamento": r.fundamento,
            "aplicavel": r.aplicavel, "motivo_inaplicavel": r.motivo_inaplicavel,
            "cumpre_na_data_base": r.cumpre, "data_cumprimento": _iso(r.data_cumprimento),
            "faltantes": r.faltantes, "observacoes": r.observacoes,
            "coeficiente_pct": _pct(r.coeficiente), "com_fator": r.com_fator,
            "rmi_estimada": None, "rmi_antes_do_fator": None,
        }
        if media is not None and r.aplicavel and r.coeficiente is not None:
            valor = round(media * r.coeficiente, 2)
            if r.com_fator:
                item["rmi_antes_do_fator"] = valor
            else:
                item["rmi_estimada"] = valor
        linhas.append(item)
    resultado["regras"] = linhas

    m = melhores_regras(res)
    resultado["melhores"] = {
        "por_data": m["por_data"].codigo if m["por_data"] else None,
        "por_coeficiente": m["por_coeficiente"].codigo if m["por_coeficiente"] else None,
    }
    return resultado
