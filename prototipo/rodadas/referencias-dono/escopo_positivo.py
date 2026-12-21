"""
Validação de escopo positivo para o Porteiro.
Toda escrita da Governanta precisa estar listada em 'arquivos_permitidos'
e acompanhada de 'criterio_de_aceitacao' não vazio.
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any, Dict, Iterable, List, Tuple


def _normalizar_caminho(caminho: str) -> str:
    limpo = caminho.replace("\\", "/").strip()
    if not limpo or limpo.startswith("/") or ".." in PurePosixPath(limpo).parts:
        raise ValueError(f"caminho inseguro ou inválido: {caminho!r}")
    return str(PurePosixPath(limpo))


def validar_pacote_escopo(pacote: Dict[str, Any]) -> Tuple[bool, List[str]]:
    erros: List[str] = []
    permitidos = pacote.get("arquivos_permitidos")
    criterio = pacote.get("criterio_de_aceitacao")

    if not isinstance(permitidos, list) or not permitidos:
        erros.append("arquivos_permitidos ausente ou vazio")
    else:
        for arq in permitidos:
            try:
                _normalizar_caminho(str(arq))
            except ValueError as exc:
                erros.append(str(exc))

    if not isinstance(criterio, str) or not criterio.strip():
        erros.append("criterio_de_aceitacao ausente ou vazio")

    return (len(erros) == 0), erros


def validar_escritas_no_escopo(
    pacote: Dict[str, Any],
    arquivos_alterados: Iterable[str],
) -> Tuple[bool, List[str]]:
    ok_pacote, erros = validar_pacote_escopo(pacote)
    if not ok_pacote:
        return False, erros

    permitidos = {_normalizar_caminho(str(a)) for a in pacote["arquivos_permitidos"]}
    alterados = list(arquivos_alterados)

    if not alterados:
        return False, ["nenhum arquivo alterado (construção vazia)"]

    fora: List[str] = []
    for arq in alterados:
        try:
            norm = _normalizar_caminho(str(arq))
        except ValueError as exc:
            fora.append(str(exc))
            continue
        if norm not in permitidos:
            fora.append(f"fora do escopo positivo: {norm}")

    return (len(fora) == 0), fora
