"""Juiz do FUSION: a Auditoria Sentinela, consumida como dependencia
em versao fixada, somente leitura. O repositorio da Sentinela nao e
alterado pelo FUSION.

Localizacao da Sentinela, nesta ordem:
1. variavel de ambiente FUSION_SENTINELA apontando para a pasta que
   contem sentinela.py;
2. pasta irma ../auditoria-sentinela;
3. pacote instalado no ambiente Python.
"""

import os
import sys
from pathlib import Path

VERSAO_FIXADA = "2.3"
COMMIT_FIXADO = "c143fe7a5218dae7ecba7943617f8678d93538e2"
RAIZ = Path(__file__).resolve().parent


def _candidatos() -> list[Path]:
    candidatos = []
    env = os.environ.get("FUSION_SENTINELA")
    if env:
        candidatos.append(Path(env))
    candidatos.extend([
        RAIZ.parent.parent / "auditoria-sentinela",
        RAIZ.parent / "auditoria-sentinela",
    ])
    return candidatos


def _sentinela():
    for caminho in _candidatos():
        if (caminho / "sentinela.py").exists():
            if str(caminho) not in sys.path:
                sys.path.insert(0, str(caminho))
            break
    try:
        import sentinela
    except ImportError as exc:
        raise RuntimeError(
            "Auditoria Sentinela nao encontrada. Defina FUSION_SENTINELA "
            "para a pasta que contem sentinela.py ou instale o pacote."
        ) from exc
    return sentinela


def julgar(construcao: dict) -> dict:
    """Audita o pacote da construcao em modo fechado."""
    os.environ["SENTINELA_MODO"] = "fechado"
    pacote = construcao.get("pacote") or {
        "pergunta": construcao.get("pergunta", ""),
        "rascunho": construcao.get("texto", ""),
    }
    resultado = _sentinela().auditar(pacote)
    return {"estado": resultado["estado"], "falhas": resultado["falhas"]}


def conjunto_escondido(construcao: dict) -> dict:
    """Roda os ataques guardados contra a construcao final. No
    prototipo, o conjunto vem da semente; em producao, cada
    atacante deposita os seus sem mostrar aos outros."""
    casos = construcao.get("casos_escondidos", [])
    escapes = 0
    for caso in casos:
        if julgar({"pacote": caso})["estado"] == "OK" and caso.get("esperado") == "RETRY":
            escapes += 1
    return {"casos": len(casos), "escapes": escapes}
