"""Validacao das 3 primeiras sementes da FUSION, com tempo medido.

Biblioteca padrao somente. Cada semente e validada por funcao injetavel que
recebe o identificador da semente. O registro de cada semente carrega o
tempo medido por relogio monotonico em elapsed_ms e o status PASSOU, FALHOU
ou SEM_PROVA. Semente sem prova executavel fecha SEM_PROVA, nunca PASSOU:
ausencia de prova nao aprova.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

STATUS_PASSOU = "PASSOU"
STATUS_FALHOU = "FALHOU"
STATUS_SEM_PROVA = "SEM_PROVA"

MOTIVO_SEM_PROVA_EXECUTAVEL = "sem_prova_executavel"
MOTIVO_VEREDITO_AUSENTE = "veredito_ausente"
MOTIVO_VALIDACAO_FALHOU = "validacao_falhou"
MOTIVO_EXCECAO_VALIDACAO = "excecao_validacao"
MOTIVO_SEMENTE_AUSENTE = "semente_ausente"

SEMENTES_PADRAO = ("semente-001", "semente-002", "semente-003")
QUANTIDADE_SOB_VALIDACAO = 3


def _elapsed_ms(inicio: float, fim: float) -> int:
    return max(0, int(round((fim - inicio) * 1000)))


def _interpretar_veredito(bruto: Any) -> tuple[str, str | None]:
    """Traduz o retorno da funcao de validacao em status nomeado.

    Verdadeiro booleano passa; falso booleano falha. Dicionario com chave
    passou ou ok booleana, ou com status explicito, vale pelo declarado.
    Qualquer outro retorno, inclusive None, nao e prova: fecha SEM_PROVA.
    """
    if bruto is True:
        return STATUS_PASSOU, None
    if bruto is False:
        return STATUS_FALHOU, MOTIVO_VALIDACAO_FALHOU
    if isinstance(bruto, Mapping):
        status = bruto.get("status")
        if isinstance(status, str) and status.strip().upper() in {
            STATUS_PASSOU,
            STATUS_FALHOU,
            STATUS_SEM_PROVA,
        }:
            nomeado = status.strip().upper()
            if nomeado == STATUS_PASSOU:
                return STATUS_PASSOU, None
            if nomeado == STATUS_FALHOU:
                return STATUS_FALHOU, str(bruto.get("motivo") or MOTIVO_VALIDACAO_FALHOU)
            return STATUS_SEM_PROVA, str(bruto.get("motivo") or MOTIVO_VEREDITO_AUSENTE)
        for chave in ("passou", "ok"):
            if isinstance(bruto.get(chave), bool):
                if bruto[chave]:
                    return STATUS_PASSOU, None
                return STATUS_FALHOU, str(bruto.get("motivo") or MOTIVO_VALIDACAO_FALHOU)
        return STATUS_SEM_PROVA, MOTIVO_VEREDITO_AUSENTE
    return STATUS_SEM_PROVA, MOTIVO_VEREDITO_AUSENTE


def validar_semente(
    semente: Any,
    funcao_validacao: Any = None,
    relogio: Callable[[], float] = time.monotonic,
) -> dict:
    """Valida uma semente e devolve o registro com tempo medido.

    Sem funcao executavel, fecha SEM_PROVA com sem_prova_executavel. Excecao
    da funcao fecha FALHOU com excecao_validacao, sem propagar. O tempo e
    medido pelo relogio monotonico em todos os desfechos.
    """
    identificador = str(semente).strip() if semente is not None else ""
    inicio = relogio()
    if not identificador:
        return {
            "semente": identificador,
            "status": STATUS_SEM_PROVA,
            "elapsed_ms": _elapsed_ms(inicio, relogio()),
            "motivo": MOTIVO_SEMENTE_AUSENTE,
            "detalhe": None,
        }
    if not callable(funcao_validacao):
        return {
            "semente": identificador,
            "status": STATUS_SEM_PROVA,
            "elapsed_ms": _elapsed_ms(inicio, relogio()),
            "motivo": MOTIVO_SEM_PROVA_EXECUTAVEL,
            "detalhe": None,
        }
    try:
        bruto = funcao_validacao(identificador)
    except Exception as exc:  # a falha da prova vira registro, nao interrupcao
        return {
            "semente": identificador,
            "status": STATUS_FALHOU,
            "elapsed_ms": _elapsed_ms(inicio, relogio()),
            "motivo": MOTIVO_EXCECAO_VALIDACAO,
            "detalhe": f"{type(exc).__name__}: {exc}"[:200],
        }
    status, motivo = _interpretar_veredito(bruto)
    detalhe = None
    if isinstance(bruto, Mapping) and bruto.get("detalhe") is not None:
        detalhe = str(bruto["detalhe"])[:200]
    return {
        "semente": identificador,
        "status": status,
        "elapsed_ms": _elapsed_ms(inicio, relogio()),
        "motivo": motivo,
        "detalhe": detalhe,
    }


def _funcao_da_semente(validadores: Any, semente: str) -> Any:
    if validadores is None:
        return None
    if isinstance(validadores, Mapping):
        return validadores.get(semente)
    if callable(validadores):
        return validadores
    return None


def validar_tres_primeiras_sementes(
    validadores: Any = None,
    sementes: Sequence[Any] | None = None,
    relogio: Callable[[], float] = time.monotonic,
) -> dict:
    """Valida as 3 primeiras sementes e devolve registros e resumo.

    validadores aceita dicionario de semente para funcao, uma unica funcao
    para todas, ou None. Semente sem funcao fecha SEM_PROVA. Lista com mais
    de 3 sementes valida somente as 3 primeiras. Lista com menos de 3 fecha
    as posicoes faltantes em SEM_PROVA com semente_ausente. O status geral e
    PASSOU somente com as 3 aprovadas; FALHOU se alguma falhar; nos demais
    casos, SEM_PROVA.
    """
    lista = list(sementes) if sementes is not None else list(SEMENTES_PADRAO)
    primeiras = lista[:QUANTIDADE_SOB_VALIDACAO]
    registros: list[dict] = []
    for semente in primeiras:
        identificador = str(semente).strip() if semente is not None else ""
        registros.append(
            validar_semente(identificador, _funcao_da_semente(validadores, identificador), relogio)
        )
    while len(registros) < QUANTIDADE_SOB_VALIDACAO:
        registros.append(validar_semente("", None, relogio))
    contagem = {
        STATUS_PASSOU: sum(1 for r in registros if r["status"] == STATUS_PASSOU),
        STATUS_FALHOU: sum(1 for r in registros if r["status"] == STATUS_FALHOU),
        STATUS_SEM_PROVA: sum(1 for r in registros if r["status"] == STATUS_SEM_PROVA),
    }
    if contagem[STATUS_FALHOU]:
        geral = STATUS_FALHOU
    elif contagem[STATUS_PASSOU] == QUANTIDADE_SOB_VALIDACAO:
        geral = STATUS_PASSOU
    else:
        geral = STATUS_SEM_PROVA
    return {
        "status_geral": geral,
        "registros": registros,
        "resumo": contagem,
        "elapsed_ms_total": sum(int(r["elapsed_ms"]) for r in registros),
    }


def salvar_registro(caminho: Any, resultado: Mapping[str, Any]) -> Path:
    """Grava o registro da validacao em JSON, de forma atomica."""
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_name(destino.name + ".tmp")
    temporario.write_text(
        json.dumps(dict(resultado), ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporario, destino)
    return destino


def validar_e_gravar(
    caminho_registro: Any,
    validadores: Any = None,
    sementes: Sequence[Any] | None = None,
    relogio: Callable[[], float] = time.monotonic,
) -> dict:
    """Valida as 3 primeiras sementes, grava o registro e devolve o resultado."""
    resultado = validar_tres_primeiras_sementes(validadores, sementes, relogio)
    salvar_registro(caminho_registro, resultado)
    return resultado
