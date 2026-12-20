"""
Extensão leve de teto de custo e fichas para o Cão de Guarda.
- Declaração na origem (cada trabalho emite seu bloco "consumo").
- Escritor único no fechamento da rodada (soma ao estado acumulado).
- Corte simples no Cão de Guarda (if direto, sem ler logs).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

FONTES_VALIDAS = {"governanta", "gemini", "claude"}


@dataclass(frozen=True)
class VereditoOrcamento:
    parar: bool
    motivo: str
    status_medicao: str


def _numero_nao_negativo(valor: Any, nome: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{nome} inválido: esperado número, recebido {type(valor).__name__}")
    if valor != valor or valor < 0:  # rejeita NaN e negativos
        raise ValueError(f"{nome} inválido: {valor}")
    return float(valor)


def validar_declaracao_consumo(bloco: Any) -> Dict[str, Any]:
    """Valida e normaliza o bloco 'consumo' emitido por um trabalho."""
    if not isinstance(bloco, dict):
        raise ValueError("bloco de consumo ausente ou não é dict")

    fonte = bloco.get("fonte")
    if fonte not in FONTES_VALIDAS:
        raise ValueError(f"fonte inválida: {fonte!r}")

    fichas_entrada = int(_numero_nao_negativo(bloco.get("fichas_entrada"), "fichas_entrada"))
    fichas_saida = int(_numero_nao_negativo(bloco.get("fichas_saida"), "fichas_saida"))
    chamadas = int(_numero_nao_negativo(bloco.get("chamadas"), "chamadas"))
    tempo_segundos = _numero_nao_negativo(bloco.get("tempo_segundos"), "tempo_segundos")

    custo_raw = bloco.get("custo_usd", 0.0)
    custo_usd = 0.0 if custo_raw is None else _numero_nao_negativo(custo_raw, "custo_usd")

    return {
        "fonte": fonte,
        "fichas_entrada": fichas_entrada,
        "fichas_saida": fichas_saida,
        "fichas_total": fichas_entrada + fichas_saida,
        "chamadas": chamadas,
        "tempo_segundos": tempo_segundos,
        "custo_usd": custo_usd,
    }


def fechar_consumo_rodada(
    estado_atual: Dict[str, Any],
    declaracoes: Iterable[Optional[Dict[str, Any]]],
    fontes_esperadas: Optional[Iterable[str]] = None,
) -> Tuple[Dict[str, Any], List[str]]:
    """
    Escritor único no fechamento da rodada.
    Soma o consumo declarado ao acumulado do estado (nunca sobrescreve).
    Se alguma declaração faltar ou for inválida, marca 'medicao_ausente' em vez de assumir zero.
    """
    novo_estado = dict(estado_atual)
    alertas: List[str] = []

    fichas_rodada = 0
    custo_rodada = 0.0
    fontes_validas_vistas = set()
    teve_falha = False

    for item in declaracoes:
        if item is None:
            teve_falha = True
            alertas.append("declaracao_ausente")
            continue
        try:
            validado = validar_declaracao_consumo(item)
        except ValueError as exc:
            teve_falha = True
            alertas.append(f"declaracao_invalida: {exc}")
            continue

        fichas_rodada += validado["fichas_total"]
        custo_rodada += validado["custo_usd"]
        fontes_validas_vistas.add(validado["fonte"])

    if fontes_esperadas is not None:
        faltantes = sorted(set(fontes_esperadas) - fontes_validas_vistas)
        if faltantes:
            teve_falha = True
            alertas.append(f"fontes_sem_medicao: {','.join(faltantes)}")

    fichas_prev = int(_numero_nao_negativo(estado_atual.get("fichas_acumuladas", 0), "fichas_acumuladas"))
    custo_prev = _numero_nao_negativo(estado_atual.get("custo_acumulado_usd", 0.0), "custo_acumulado_usd")

    novo_estado["fichas_acumuladas"] = fichas_prev + fichas_rodada
    novo_estado["custo_acumulado_usd"] = round(custo_prev + custo_rodada, 6)
    novo_estado["status_medicao"] = "medicao_ausente" if teve_falha else "ok"
    return novo_estado, alertas


def checar_teto_orcamento(
    estado: Dict[str, Any],
    teto_fichas: Optional[int],
    teto_custo_usd: Optional[float] = None,
) -> VereditoOrcamento:
    """
    Corte leve para o Cão de Guarda.
    Nunca lança exceção por falha de medição para não derrubar a vigia de tempo.
    """
    status = str(estado.get("status_medicao", "medicao_ausente"))

    try:
        fichas_acum = _numero_nao_negativo(estado.get("fichas_acumuladas", 0), "fichas_acumuladas")
        custo_acum = _numero_nao_negativo(estado.get("custo_acumulado_usd", 0.0), "custo_acumulado_usd")
    except ValueError:
        return VereditoOrcamento(
            parar=False,
            motivo="alerta_medicao_invalida",
            status_medicao="medicao_ausente",
        )

    if teto_fichas is None or teto_fichas <= 0:
        return VereditoOrcamento(
            parar=False,
            motivo="alerta_teto_fichas_nao_declarado",
            status_medicao=status,
        )

    if fichas_acum >= teto_fichas:
        return VereditoOrcamento(
            parar=True,
            motivo=f"parada_teto_fichas ({int(fichas_acum)} >= {teto_fichas})",
            status_medicao=status,
        )

    if teto_custo_usd is not None and teto_custo_usd > 0 and custo_acum >= teto_custo_usd:
        return VereditoOrcamento(
            parar=True,
            motivo=f"parada_teto_custo ({custo_acum:.4f} >= {teto_custo_usd:.4f})",
            status_medicao=status,
        )

    motivo = "ok" if status == "ok" else "alerta_medicao_ausente"
    return VereditoOrcamento(parar=False, motivo=motivo, status_medicao=status)
