"""
Executor das Provas do Degrau 2 — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Provas implementadas:
1. Duas rodadas limpas seguidas com o conjunto escondido limpo.
2. 24 horas de agendamento do Cão de Guarda com contagem de execuções por hora.
3. Paridade do juiz em três passagens com o mesmo veredito, falhas e tempos.
4. Custo medido da rodada com a trava no teto provada.

Invariantes:
- Cada prova possui critério de aprovação escrito, tempo medido (elapsed_ms) e
  veredito explícito: PASSOU, FALHOU ou SEM_PROVA (nunca pronto sem prova).
- Toda escrita de relatório/registro passa exclusivamente pela porta do Porteiro.
- Estado com dono único: este executor não altera o estado oficial do juiz;
  apenas devolve o relatório consolidado e emite o registro via callback do Porteiro.

Costura com o roteiro (provas_degrau2.py): o critério de cada prova vive no
roteiro (CRITERIOS) e o veredito sai das funções do roteiro. Este executor é a
camada de execução: recebe os dados vivos do ciclo (rodadas, execuções por
hora, callback do juiz, resumo de custo), traduz para a forma do roteiro,
mede o tempo e grava o relatório consolidado pelo Porteiro. Nenhum critério
é duplicado aqui.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

try:
    from prototipo import provas_degrau2 as _roteiro
except ImportError:
    try:
        import provas_degrau2 as _roteiro  # type: ignore[no-redef]
    except ImportError:
        # Sob "python -I prototipo/..." nem o pacote nem a pasta do script
        # estão no caminho: carrega o irmão pelo arquivo.
        import importlib.util as _ilu
        import sys as _sys
        from pathlib import Path as _Path

        _spec = _ilu.spec_from_file_location(
            "provas_degrau2", _Path(__file__).resolve().parent / "provas_degrau2.py"
        )
        _roteiro = _ilu.module_from_spec(_spec)  # type: ignore[assignment]
        _sys.modules.setdefault("provas_degrau2", _roteiro)
        _spec.loader.exec_module(_roteiro)

VEREDITOS_VALIDOS = ("PASSOU", "FALHOU", "SEM_PROVA")


def _resultado_prova(
    *,
    prova_id: str,
    nome: str,
    criterio_aprovacao: str,
    veredito: str,
    motivo: str,
    elapsed_ms: int,
    evidencias: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    ver = str(veredito or "SEM_PROVA").strip().upper()
    if ver not in VEREDITOS_VALIDOS:
        ver = "SEM_PROVA"
    return {
        "prova_id": prova_id,
        "nome": nome,
        "criterio_aprovacao": criterio_aprovacao,
        "veredito": ver,
        "motivo": str(motivo or ""),
        "elapsed_ms": int(max(0, elapsed_ms)),
        "evidencias": dict(evidencias or {}),
    }


def _do_roteiro(resultado: Dict[str, Any], *, prova_id: str, nome: str,
                chave_criterio: str, t0: float,
                evidencias_extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Traduz o resultado do roteiro para a forma do executor, sem tocar no veredito."""
    evidencias = dict(resultado.get("evidencia") or {})
    if evidencias_extra:
        evidencias.update(evidencias_extra)
    return _resultado_prova(
        prova_id=prova_id,
        nome=nome,
        criterio_aprovacao=_roteiro.CRITERIOS[chave_criterio],
        veredito=str(resultado.get("resultado") or "SEM_PROVA"),
        motivo=str(resultado.get("motivo") or ""),
        elapsed_ms=int((time.perf_counter() - t0) * 1000),
        evidencias=evidencias,
    )


def _rodada_para_roteiro(rodada: Dict[str, Any]) -> Dict[str, Any]:
    limpa = bool(rodada.get("limpa", False))
    conjunto_limpo = bool(rodada.get("conjunto_escondido_limpo", False))
    return {
        "numero": rodada.get("rodada_id"),
        "veredito": "aprovado" if limpa else "reprovado",
        "limpa": limpa,
        "conjunto_escondido": {
            "veredito": "aprovado" if conjunto_limpo else "reprovado",
            "total": 1,
            "aprovados": 1 if conjunto_limpo else 0,
            "falhas": [] if conjunto_limpo else ["conjunto_escondido_nao_limpo"],
        },
    }


def prova_duas_rodadas_limpas_seguidas(rodadas: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Prova 1: exige ao menos duas rodadas consecutivas mais recentes com:
    - rodada limpa (limpa == True)
    - conjunto escondido executado e limpo (conjunto_escondido_limpo == True)
    Veredito do roteiro (prova_duas_rodadas_limpas).
    """
    t0 = time.perf_counter()
    traduzidas = [_rodada_para_roteiro(r) for r in rodadas]
    resultado = _roteiro.prova_duas_rodadas_limpas(rodadas=traduzidas)
    return _do_roteiro(
        resultado,
        prova_id="degrau2_01_rodadas_limpas",
        nome="Duas rodadas limpas seguidas com conjunto escondido limpo",
        chave_criterio="duas_rodadas_limpas",
        t0=t0,
        evidencias_extra={"rodadas_recebidas": len(rodadas)},
    )


def _hora_do_baldes(chave: Any) -> Optional[int]:
    texto = str(chave or "").strip()
    parte = texto.split(":", 1)[0]
    try:
        hora = int(parte)
    except ValueError:
        return None
    return hora if 0 <= hora <= 23 else None


def prova_24h_agendamento_cao_de_guarda(execucoes_por_hora: Dict[str, int]) -> Dict[str, Any]:
    """
    Prova 2: 24 horas distintas de agendamento do Cão de Guarda, cada hora com >= 1 execução.
    Os baldes por hora viram carimbos para o roteiro: um carimbo no início de
    cada hora com execução e o carimbo de fechamento das 24 horas; a lacuna
    máxima de 1 hora traduz "nenhuma hora vazia" no critério do roteiro.
    Menos de 24 baldes é dado insuficiente (SEM_PROVA), como no desenho original.
    """
    t0 = time.perf_counter()
    if not execucoes_por_hora or len(execucoes_por_hora) < 24:
        qtd = len(execucoes_por_hora or {})
        return _resultado_prova(
            prova_id="degrau2_02_agendamento_24h",
            nome="24h de agendamento do Cão de Guarda (execuções por hora)",
            criterio_aprovacao=_roteiro.CRITERIOS["agendamento_24h"],
            veredito="SEM_PROVA",
            motivo=f"Apenas {qtd} hora(s) registrada(s); exigido 24 horas.",
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
            evidencias={"horas_registradas": qtd},
        )

    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    carimbos: List[Dict[str, Any]] = []
    horas_com_execucao = set()
    for chave, contagem in execucoes_por_hora.items():
        hora = _hora_do_baldes(chave)
        if hora is None or not isinstance(contagem, int) or isinstance(contagem, bool) or contagem <= 0:
            continue
        horas_com_execucao.add(hora)
        carimbos.append({"carimbo": (base + timedelta(hours=hora)).isoformat(), "evento": "schedule"})
    if 23 in horas_com_execucao:
        carimbos.append({"carimbo": (base + timedelta(hours=24)).isoformat(), "evento": "schedule"})

    resultado = _roteiro.prova_agendamento_24h(
        execucoes=carimbos, lacuna_maxima_horas=1.0)
    total_execucoes = sum(
        c for c in execucoes_por_hora.values()
        if isinstance(c, int) and not isinstance(c, bool) and c > 0)
    return _do_roteiro(
        resultado,
        prova_id="degrau2_02_agendamento_24h",
        nome="24h de agendamento do Cão de Guarda (execuções por hora)",
        chave_criterio="agendamento_24h",
        t0=t0,
        evidencias_extra={
            "horas_registradas": len(execucoes_por_hora),
            "total_execucoes": total_execucoes,
            "execucoes_por_hora": dict(sorted(execucoes_por_hora.items())),
        },
    )


def _avaliar_paridade_juiz(passagens):
    """Item 8: paridade serial contra paralelo via paridade_juiz.

    Cada passagem do juiz vira o lado serial; o lado paralelo e a
    mesma construcao julgada em paralelo quando a passagem o declara,
    senao a primeira passagem serve de referencia serial.
    """
    try:
        from prototipo import paridade_juiz as _par
    except ImportError:
        import paridade_juiz as _par  # type: ignore[no-redef]
    def _lado(p):
        return {
            "construcao": p.get("construcao") or p.get("build_id") or "",
            "veredito": p.get("veredito") or p.get("estado") or "",
            "falhas_confirmadas": list(p.get("falhas_confirmadas") or p.get("falhas") or []),
            "tempo_ms": p.get("tempo_ms") or p.get("elapsed_ms") or 0,
        }
    if not passagens:
        return {"paridade_provada": False, "teto_recomendado": _par.TETO_ATUAL,
                "passagens": []}
    referencia = _lado(passagens[0])
    pares = [(referencia, _lado(p.get("paralelo") or p)) for p in passagens]
    return _par.avaliar_paridade(pares)


def prova_paridade_juiz_tres_passagens(
    executar_juiz: Callable[[], Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Prova 3: executa o juiz três vezes e verifica paridade de:
    - veredito
    - lista de falhas (ordenada)
    E registra o tempo (elapsed_ms) de cada uma das três passagens.
    A comparação de paridade é do roteiro (prova_paridade_juiz_3_passagens).
    """
    t0 = time.perf_counter()
    if not callable(executar_juiz):
        return _resultado_prova(
            prova_id="degrau2_03_paridade_juiz",
            nome="Paridade do juiz em três passagens",
            criterio_aprovacao=_roteiro.CRITERIOS["paridade_juiz_3_passagens"],
            veredito="SEM_PROVA",
            motivo="Callback executar_juiz ausente.",
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
        )

    passagens: List[Dict[str, Any]] = []
    tempos: List[int] = []
    for _ in range(3):
        tp = time.perf_counter()
        saida = executar_juiz() or {}
        ms = int((time.perf_counter() - tp) * 1000)
        tempos.append(ms)
        passagens.append({
            "veredito": str(saida.get("veredito") or "").strip(),
            "falhas": sorted(str(f) for f in (saida.get("falhas") or [])),
            "tempo_ms": ms,
        })

    resultado = _roteiro.prova_paridade_juiz_3_passagens(passagens=passagens)
    resultado = dict(resultado)
    resultado["paridade_avaliada"] = _avaliar_paridade_juiz(passagens)
    return _do_roteiro(
        resultado,
        prova_id="degrau2_03_paridade_juiz",
        nome="Paridade do juiz em três passagens",
        chave_criterio="paridade_juiz_3_passagens",
        t0=t0,
        evidencias_extra={"tempos_ms_por_passagem": tempos},
    )


def prova_custo_medido_e_trava_teto(
    resumo_custo: Optional[Dict[str, Any]],
    trava_teto_provada: Optional[bool],
) -> Dict[str, Any]:
    """
    Prova 4: custo medido completo (sem medição ausente) e trava no teto efetivamente provada.
    A conferência de medição e tetos é do roteiro (prova_custo_medido_com_trava):
    os totais do resumo são conferidos contra os tetos declarados no resumo
    (ou, sem teto declarado, contra os próprios totais quando a trava foi
    provada). Trava não provada reprova mesmo com medição completa.
    """
    t0 = time.perf_counter()

    if not resumo_custo or trava_teto_provada is None:
        return _resultado_prova(
            prova_id="degrau2_04_custo_e_trava",
            nome="Custo medido da rodada com trava no teto provada",
            criterio_aprovacao=_roteiro.CRITERIOS["custo_medido_com_trava"],
            veredito="SEM_PROVA",
            motivo="Resumo de custo ou evidência da trava no teto ausente.",
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
        )

    total_fichas = resumo_custo.get("total_fichas")
    total_custo = resumo_custo.get("total_custo_usd", resumo_custo.get("total_custo"))
    medidor = {
        "medicao_completa": bool(resumo_custo.get("medicao_completa", False)),
        "total_fichas": total_fichas if total_fichas is not None else 0,
        "total_custo_usd": total_custo if total_custo is not None else 0,
        "alertas": resumo_custo.get("alertas") or [],
    }
    teto_fichas = resumo_custo.get("teto_fichas")
    teto_custo = resumo_custo.get("teto_custo_usd", resumo_custo.get("teto_custo"))
    if teto_fichas is None:
        teto_fichas = medidor["total_fichas"]
    if teto_custo is None:
        teto_custo = medidor["total_custo_usd"]

    resultado = _roteiro.prova_custo_medido_com_trava(
        medidor=medidor, teto_fichas=teto_fichas, teto_custo_usd=teto_custo)
    veredito = str(resultado.get("resultado") or "SEM_PROVA")
    motivo = str(resultado.get("motivo") or "")
    if veredito == "PASSOU" and not bool(trava_teto_provada):
        veredito = "FALHOU"
        motivo = "Trava de parada no teto não foi provada."
    return _resultado_prova(
        prova_id="degrau2_04_custo_e_trava",
        nome="Custo medido da rodada com trava no teto provada",
        criterio_aprovacao=_roteiro.CRITERIOS["custo_medido_com_trava"],
        veredito=veredito,
        motivo=motivo,
        elapsed_ms=int((time.perf_counter() - t0) * 1000),
        evidencias={
            **dict(resultado.get("evidencia") or {}),
            "resumo_custo": resumo_custo,
            "trava_teto_provada": bool(trava_teto_provada),
        },
    )


def executar_provas_degrau2(
    *,
    rodadas: Sequence[Dict[str, Any]],
    execucoes_por_hora: Dict[str, int],
    executar_juiz: Callable[[], Dict[str, Any]],
    resumo_custo: Optional[Dict[str, Any]],
    trava_teto_provada: Optional[bool],
    gravar_porteiro: Callable[[str, str], Any],
    caminho_relatorio: str = "prototipo/rodadas/relatorio-degrau2.json",
) -> Dict[str, Any]:
    """
    Executa todas as 4 provas do Degrau 2, consolida o veredito global e
    grava o relatório exclusivamente pela porta do Porteiro.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita do relatório exige a porta do Porteiro.")

    t0 = time.perf_counter()
    resultados = [
        prova_duas_rodadas_limpas_seguidas(rodadas),
        prova_24h_agendamento_cao_de_guarda(execucoes_por_hora),
        prova_paridade_juiz_tres_passagens(executar_juiz),
        prova_custo_medido_e_trava_teto(resumo_custo, trava_teto_provada),
    ]

    vereditos = [r["veredito"] for r in resultados]
    if "FALHOU" in vereditos:
        veredito_global = "FALHOU"
    elif "SEM_PROVA" in vereditos:
        veredito_global = "SEM_PROVA"
    else:
        veredito_global = "PASSOU"

    relatorio = {
        "degrau": 2,
        "veredito_global": veredito_global,
        "elapsed_ms_total": int((time.perf_counter() - t0) * 1000),
        "provas": resultados,
    }

    payload = json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n"
    json.loads(payload)  # valida antes de enviar ao Porteiro
    gravar_porteiro(caminho_relatorio, payload)
    return relatorio
