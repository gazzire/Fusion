"""
ITEM 7 — Custo medido de verdade (extensão leve do Cão de Guarda).
Biblioteca padrão somente.

Invariantes:
- Fichas e custo por chamada de modelo gravados no registro da rodada.
- Medição ausente ou inválida vira alerta nomeado com a etapa, nunca zero assumido.
- Tetos de fichas e de custo viram trava provada (TetoExcedidoError), com parada declarada no teto.
- Protegido com threading.Lock para escritas seguras durante construção paralela por arquivo.
"""
from __future__ import annotations

import math
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class TetoExcedidoError(RuntimeError):
    """Parada declarada quando o teto de fichas ou de custo é atingido."""

    def __init__(self, tipo: str, etapa: str, acumulado: float, teto: float) -> None:
        self.tipo = tipo
        self.etapa = etapa
        self.acumulado = acumulado
        self.teto = teto
        super().__init__(
            f"[custo_medido:{etapa}] Teto de {tipo} excedido: "
            f"acumulado={acumulado} > teto={teto}."
        )


def _numero_finito_nao_negativo(valor: Any) -> Optional[float]:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    val = float(valor)
    if not math.isfinite(val) or val < 0:
        return None
    return val


@dataclass
class MedidorCustoRodada:
    """Acumulador thread-safe de escritor único por rodada para fichas e custo real de chamadas LLM."""

    rodada_id: str
    teto_fichas: Optional[int] = None
    teto_custo_usd: Optional[float] = None
    registros: List[Dict[str, Any]] = field(default_factory=list)
    alertas: List[Dict[str, Any]] = field(default_factory=list)
    _total_fichas: int = 0
    _total_custo_usd: float = 0.0
    _tem_medicao_ausente: bool = False
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not str(self.rodada_id or "").strip():
            raise ValueError("rodada_id obrigatório e não vazio.")
        if self.teto_fichas is not None and (isinstance(self.teto_fichas, bool) or self.teto_fichas <= 0):
            raise ValueError(f"teto_fichas inválido: {self.teto_fichas!r}")
        if self.teto_custo_usd is not None:
            teto = _numero_finito_nao_negativo(self.teto_custo_usd)
            if teto is None or teto <= 0:
                raise ValueError(f"teto_custo_usd inválido: {self.teto_custo_usd!r}")
            self.teto_custo_usd = teto

    def registrar_chamada(
        self,
        *,
        etapa: str,
        modelo: str,
        arquivo: str = "",
        fichas_entrada: Any = None,
        fichas_saida: Any = None,
        custo_usd: Any = None,
    ) -> Dict[str, Any]:
        """
        Registra uma chamada de modelo de forma thread-safe.
        - Nunca assume zero quando faltar medição: gera alerta nomeado com a etapa.
        - Soma ao acumulado (nunca sobrescreve) e dispara TetoExcedidoError se ultrapassar o teto.
        """
        etapa_limpa = str(etapa or "").strip() or "etapa_desconhecida"
        modelo_limpo = str(modelo or "").strip() or "modelo_desconhecido"

        fe = _numero_finito_nao_negativo(fichas_entrada)
        fs = _numero_finito_nao_negativo(fichas_saida)
        cu = _numero_finito_nao_negativo(custo_usd)

        faltando: List[str] = []
        if fe is None:
            faltando.append("fichas_entrada")
        if fs is None:
            faltando.append("fichas_saida")
        if cu is None:
            faltando.append("custo_usd")

        status = "medido" if not faltando else "medicao_ausente"
        fichas_chamada: Optional[int] = (int(fe) + int(fs)) if (fe is not None and fs is not None) else None

        with self._lock:
            if faltando:
                self._tem_medicao_ausente = True
                self.alertas.append(
                    {
                        "alerta": "MEDICAO_AUSENTE",
                        "etapa": etapa_limpa,
                        "modelo": modelo_limpo,
                        "arquivo": arquivo,
                        "campos_ausentes": faltando,
                    }
                )

            if fichas_chamada is not None:
                self._total_fichas += fichas_chamada

            if cu is not None:
                self._total_custo_usd = round(self._total_custo_usd + cu, 8)

            registro: Dict[str, Any] = {
                "etapa": etapa_limpa,
                "modelo": modelo_limpo,
                "arquivo": arquivo,
                "fichas_entrada": int(fe) if fe is not None else None,
                "fichas_saida": int(fs) if fs is not None else None,
                "fichas_total": fichas_chamada,
                "custo_usd": cu,
                "status": status,
            }
            self.registros.append(registro)

            if self.teto_fichas is not None and self._total_fichas > self.teto_fichas:
                raise TetoExcedidoError(
                    tipo="fichas",
                    etapa=etapa_limpa,
                    acumulado=self._total_fichas,
                    teto=self.teto_fichas,
                )
            if self.teto_custo_usd is not None and self._total_custo_usd > self.teto_custo_usd:
                raise TetoExcedidoError(
                    tipo="custo_usd",
                    etapa=etapa_limpa,
                    acumulado=self._total_custo_usd,
                    teto=self.teto_custo_usd,
                )

            return dict(registro)

    def resumo(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "rodada_id": self.rodada_id,
                "total_chamadas": len(self.registros),
                "total_fichas": self._total_fichas,
                "total_custo_usd": self._total_custo_usd,
                "teto_fichas": self.teto_fichas,
                "teto_custo_usd": self.teto_custo_usd,
                "medicao_completa": not self._tem_medicao_ausente,
                "alertas": list(self.alertas),
                "registros": list(self.registros),
            }
