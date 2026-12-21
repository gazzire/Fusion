"""Item 8: paridade do juiz paralelo.

Tres passagens comparando o juiz em paralelo com o serial: mesmo
identificador de construcao, mesmos vereditos, mesmas falhas
confirmadas, tempos medidos lado a lado. O teto do juiz so baixa de
150 para 45 com paridade provada nas tres passagens.

Encaixe: kernel/watchdog.py, limite_para_job("julgar"), le a decisao
de teto_recomendado(); a prova das tres passagens roda sobre
construcoes reais no ciclo e grava o registro em
prototipo/rodadas/paridade-juiz.json.
"""
from __future__ import annotations

PASSAGENS_EXIGIDAS = 3
TETO_ATUAL = 150
TETO_APOS_PARIDADE = 45


def comparar_passagem(serial, paralelo):
    """Uma passagem: serial e paralelo sobre a mesma construcao."""
    divergencias = []
    if serial["construcao"] != paralelo["construcao"]:
        divergencias.append("construcao_diferente")
    if serial["veredito"] != paralelo["veredito"]:
        divergencias.append("veredito_diferente")
    if sorted(serial["falhas_confirmadas"]) != sorted(paralelo["falhas_confirmadas"]):
        divergencias.append("falhas_confirmadas_diferentes")
    return {
        "construcao": serial["construcao"],
        "paridade": not divergencias,
        "divergencias": divergencias,
        "tempo_serial_ms": serial["tempo_ms"],
        "tempo_paralelo_ms": paralelo["tempo_ms"],
    }


def avaliar_paridade(passagens):
    """Paridade provada: 3 passagens, todas com paridade."""
    comparadas = [comparar_passagem(s, p) for s, p in passagens]
    provada = (
        len(comparadas) >= PASSAGENS_EXIGIDAS
        and all(c["paridade"] for c in comparadas[:PASSAGENS_EXIGIDAS])
    )
    return {
        "passagens": comparadas,
        "paridade_provada": provada,
        "teto_recomendado": TETO_APOS_PARIDADE if provada else TETO_ATUAL,
    }
