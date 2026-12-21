"""Item 10: conjunto escondido forte por construcao.

O conjunto nasce junto da especificacao aprovada. Criterios de forca
conferidos um a um; conjunto fraco e recusado com motivo nomeado.
Rodada sem conjunto declarado fecha sem prova (conjunto_escondido.py),
nunca limpa: este modulo impede o conjunto fraco de nascer.
"""
from __future__ import annotations

MINIMO_CASOS_POR_CRITERIO = 1
MINIMO_CRITERIOS = 3


def conferir_forca(casos, criterios_da_especificacao):
    """(forte, motivos). casos: lista com 'id' e 'criterio'."""
    motivos = []
    criterios = list(criterios_da_especificacao)
    if len(criterios) < MINIMO_CRITERIOS:
        motivos.append(
            f"criterios_insuficientes:{len(criterios)}_de_{MINIMO_CRITERIOS}"
        )
    cobertos = {}
    ids = set()
    for caso in casos:
        if caso.get("id") in ids:
            motivos.append(f"caso_repetido:{caso.get('id')}")
        ids.add(caso.get("id"))
        cobertos[caso.get("criterio")] = cobertos.get(caso.get("criterio"), 0) + 1
    for criterio in criterios:
        if cobertos.get(criterio, 0) < MINIMO_CASOS_POR_CRITERIO:
            motivos.append(f"criterio_sem_caso:{criterio}")
    for criterio in cobertos:
        if criterio not in criterios:
            motivos.append(f"caso_fora_da_especificacao:{criterio}")
    return (not motivos), motivos


def nascer_conjunto(casos, criterios_da_especificacao):
    """Cria o conjunto so se forte; senao recusa nomeando os motivos."""
    forte, motivos = conferir_forca(casos, criterios_da_especificacao)
    if not forte:
        return None, motivos
    return {"casos": list(casos), "criterios": list(criterios_da_especificacao)}, []
