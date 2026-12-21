"""
Porteira do vazio: recusa qualquer construção ou conjunto de prova vazio.
"""
from __future__ import annotations

from typing import Any, Collection, Dict, Tuple


def recusar_construcao_vazia(
    arquivos_alterados: Collection[str],
    diff_texto: str,
) -> Tuple[bool, str]:
    if not arquivos_alterados:
        return False, "recusado: nenhum arquivo alterado"
    if not diff_texto or not diff_texto.strip():
        return False, "recusado: diff vazio"
    return True, "ok"


def recusar_conjunto_escondido_vazio(casos: Collection[Dict[str, Any]]) -> Tuple[bool, str]:
    if not casos:
        return False, "recusado: conjunto escondido vazio"
    for i, caso in enumerate(casos):
        if not isinstance(caso, dict) or "entrada" not in caso or "esperado" not in caso:
            return False, f"recusado: caso {i} incompleto no conjunto escondido"
    return True, "ok"
