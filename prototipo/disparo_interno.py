"""Item 13: execucoes de robo sem espera humana.

Julgamento e integracao disparados por dentro do ciclo, por
workflow_dispatch ou repository_dispatch, nunca por evento de envio
de robo que cai em espera de aprovacao. A decisao de disparo nomeia a
rota interna e recusa a rota que espera humano.

Encaixe: kernel/watchdog.py e prototipo/governanta_github.py usam
rota_de_disparo() ao acordar julgamento e integracao; os fluxos
escutam workflow_dispatch e repository_dispatch.
"""
from __future__ import annotations

ROTAS_INTERNAS = ("workflow_dispatch", "repository_dispatch")


def rota_de_disparo(evento):
    """Devolve a rota interna para o evento, ou recusa nomeada.

    Eventos de envio (push, pull_request de robo) nao disparam
    julgamento nem integracao: eles sao substituidos pelo disparo
    interno do ciclo.
    """
    if evento in ROTAS_INTERNAS:
        return {"rota": evento, "espera_humana": False}
    if evento in ("push", "pull_request", "synchronize"):
        return {"rota": "repository_dispatch", "espera_humana": False,
                "motivo": f"evento_{evento}_substituido_por_disparo_interno"}
    return {"rota": None, "espera_humana": True,
            "motivo": f"evento_sem_rota_interna:{evento}"}


def conferir_sem_espera(execucoes):
    """execucoes: lista com 'rota' e 'esperou_humano'. Prova do item."""
    com_espera = [e for e in execucoes if e.get("esperou_humano")]
    return {
        "total": len(execucoes),
        "sem_espera_humana": len(execucoes) - len(com_espera),
        "com_espera_humana": len(com_espera),
        "provado": bool(execucoes) and not com_espera,
    }
