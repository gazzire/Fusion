"""Orçamento com medição da FUSION.

Biblioteca padrão apenas. Cada chamada declara a própria medição na origem;
um único escritor de fechamento soma as declarações da rodada. Medição ausente
nunca vira zero silencioso: vira alerta, e nunca derruba a vigia de tempo.
"""
from __future__ import annotations

import copy
import math
from typing import Any

FONTES = ("governanta", "gemini", "claude")
GRATUIDADES = ("gratuito", "assinatura")
OK, MEDICAO_AUSENTE = "ok", "medicao_ausente"
APROVADO, CORTE, ALERTA = "aprovado", "corte", "alerta"


class CustoErro(Exception):
    """Base de todas as recusas deste módulo."""


class FonteInvalida(CustoErro):
    pass


class TipoErrado(CustoErro):
    pass


class NumeroNegativo(CustoErro):
    pass


class CustoSemGratuidade(CustoErro):
    pass


class GratuidadeInvalida(CustoErro):
    pass


class DeclaracaoInvalida(CustoErro):
    pass


class TetoInvalido(CustoErro):
    pass


class FechamentoInvalido(CustoErro):
    pass


class FechamentoJaRegistrado(CustoErro):
    pass


def _inteiro(valor: Any, nome: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise TipoErrado(f"{nome} deve ser inteiro (booleano e fração não valem)")
    if valor < 0:
        raise NumeroNegativo(f"{nome} negativo: {valor}")
    return valor


def _real(valor: Any, nome: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise TipoErrado(f"{nome} deve ser número (booleano não vale)")
    if not math.isfinite(valor):
        raise TipoErrado(f"{nome} deve ser finito")
    if valor < 0:
        raise NumeroNegativo(f"{nome} negativo: {valor}")
    return float(valor)


def declarar_medicao(fonte, fichas_entrada, fichas_saida, chamadas, tempo_segundos, custo_usd, gratuidade=None) -> dict:
    """Devolve a declaração validada. Custo zero ou nulo só com gratuidade/assinatura declarada."""
    if not isinstance(fonte, str) or fonte not in FONTES:
        raise FonteInvalida(f"fonte fora da lista {FONTES}: {fonte!r}")
    entrada = _inteiro(fichas_entrada, "fichas_entrada")
    saida = _inteiro(fichas_saida, "fichas_saida")
    n_chamadas = _inteiro(chamadas, "chamadas")
    if n_chamadas < 1:
        raise TipoErrado("chamadas deve ser pelo menos 1: declaração existe porque houve chamada")
    tempo = _real(tempo_segundos, "tempo_segundos")
    if gratuidade is not None and gratuidade not in GRATUIDADES:
        raise GratuidadeInvalida(f"gratuidade fora da lista {GRATUIDADES}: {gratuidade!r}")
    if custo_usd is None:
        custo = None
        if gratuidade is None:
            raise CustoSemGratuidade("custo ausente sem declaração de gratuidade ou assinatura")
    else:
        custo = _real(custo_usd, "custo_usd")
        if custo == 0 and gratuidade is None:
            raise CustoSemGratuidade("custo zero sem declaração de gratuidade ou assinatura")
        if custo > 0 and gratuidade is not None:
            raise GratuidadeInvalida("gratuidade declarada com custo positivo é contraditório")
    return {"fonte": fonte, "fichas_entrada": entrada, "fichas_saida": saida, "chamadas": n_chamadas,
            "tempo_segundos": tempo, "custo_usd": custo, "gratuidade": gratuidade}


def _revalidar(d: Any) -> dict:
    if not isinstance(d, dict):
        raise DeclaracaoInvalida("declaração deve ser dict produzido por declarar_medicao")
    try:
        return declarar_medicao(d["fonte"], d["fichas_entrada"], d["fichas_saida"], d["chamadas"],
                                d["tempo_segundos"], d["custo_usd"], d.get("gratuidade"))
    except KeyError as exc:
        raise DeclaracaoInvalida(f"declaração sem o campo {exc.args[0]}") from exc


def fechar_rodada(declaracoes: Any) -> dict:
    """Soma as declarações. Lista vazia ou declaração ausente dá medicao_ausente, nunca zero silencioso."""
    if not isinstance(declaracoes, (list, tuple)):
        raise TipoErrado("declaracoes deve ser lista")
    if not declaracoes:
        return {"estado_medicao": MEDICAO_AUSENTE, "motivo": "nenhuma declaração de medição na rodada",
                "fichas_entrada": None, "fichas_saida": None, "fichas_total": None, "chamadas": None,
                "tempo_segundos": None, "custo_usd": None, "fontes": [], "declaracoes": 0, "ausentes": 0}
    validas = [_revalidar(d) for d in declaracoes if d is not None]
    ausentes = len(declaracoes) - len(validas)
    if not validas:
        return fechar_rodada([]) | {"ausentes": ausentes}
    entrada = sum(d["fichas_entrada"] for d in validas)
    saida = sum(d["fichas_saida"] for d in validas)
    fechamento = {
        "estado_medicao": OK if ausentes == 0 else MEDICAO_AUSENTE,
        "motivo": None if ausentes == 0 else f"{ausentes} declaração(ões) de medição ausente(s); totais parciais",
        "fichas_entrada": entrada, "fichas_saida": saida, "fichas_total": entrada + saida,
        "chamadas": sum(d["chamadas"] for d in validas),
        "tempo_segundos": sum(d["tempo_segundos"] for d in validas),
        "custo_usd": sum(d["custo_usd"] or 0.0 for d in validas),
        "fontes": sorted({d["fonte"] for d in validas}),
        "declaracoes": len(validas), "ausentes": ausentes,
    }
    return fechamento


def _validar_fechamento(f: Any) -> dict:
    if not isinstance(f, dict) or f.get("estado_medicao") not in (OK, MEDICAO_AUSENTE):
        raise FechamentoInvalido("fechamento deve vir de fechar_rodada, com estado_medicao ok ou medicao_ausente")
    return f


def conferir_teto(fechamento: Any, teto_palavras: Any, teto_custo_usd: Any) -> dict:
    """aprovado, corte (com motivo) ou alerta. Nunca aprova medição ausente; nunca corta a vigia de tempo."""
    f = _validar_fechamento(fechamento)
    teto_p = _inteiro(teto_palavras, "teto_palavras") if teto_palavras is not None else None
    if teto_p is None or teto_p == 0:
        raise TetoInvalido("teto_palavras deve ser inteiro positivo")
    teto_c = None if teto_custo_usd is None else _real(teto_custo_usd, "teto_custo_usd")
    motivos = []
    if f["fichas_total"] is not None and f["fichas_total"] > teto_p:
        motivos.append({"motivo": "teto_palavras_estourado", "acumulado": f["fichas_total"], "teto": teto_p})
    if f["custo_usd"] is not None:
        if teto_c is None and f["custo_usd"] > 0:
            motivos.append({"motivo": "custo_sem_teto_declarado", "acumulado": f["custo_usd"], "teto": None})
        elif teto_c is not None and f["custo_usd"] > teto_c:
            motivos.append({"motivo": "teto_custo_estourado", "acumulado": f["custo_usd"], "teto": teto_c})
    if motivos:
        return {"decisao": CORTE, "motivos": motivos, "corta_vigia_tempo": False}
    if f["estado_medicao"] != OK:
        return {"decisao": ALERTA, "motivos": [{"motivo": "medicao_ausente", "detalhe": f.get("motivo")}],
                "corta_vigia_tempo": False}
    return {"decisao": APROVADO, "motivos": [], "corta_vigia_tempo": False}


def registrar_fechamento(estado: Any, fechamento: Any) -> dict:
    """Grava o fechamento no estado da rodada uma única vez."""
    if not isinstance(estado, dict):
        raise TipoErrado("estado deve ser dict")
    _validar_fechamento(fechamento)
    if "fechamento" in estado:
        raise FechamentoJaRegistrado("a rodada já tem fechamento: um único escritor por rodada")
    estado["fechamento"] = copy.deepcopy(fechamento)
    return estado
