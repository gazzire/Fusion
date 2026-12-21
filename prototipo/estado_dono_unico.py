"""Item 6: estado com dono unico.

A gravacao do estado (prototipo/rodadas/estado.json) tem um unico
dono: o robo que fecha a rodada. Outro robo nao grava estado; ele
propoe a mudanca, e a proposta entra como registro nomeado para o
dono aplicar. Recusa sempre com motivo, nunca em silencio.

Encaixe: kernel/porteiro.py confere o dono antes de registrar a
escrita do estado; quem nao e dono grava a proposta em
prototipo/rodadas/propostas-estado.jsonl.
"""
from __future__ import annotations

DONO_DO_ESTADO = "juiz"
ROBOS_CONHECIDOS = ("juiz", "governanta", "cao-de-guarda", "porteiro", "biblioteca")


class EscritaDeEstadoRecusada(Exception):
    pass


def pode_gravar_estado(robo):
    return robo == DONO_DO_ESTADO


def gravar_estado(robo, estado_atual, novo_estado):
    """So o dono grava. Outro robo recebe recusa nomeada."""
    if robo not in ROBOS_CONHECIDOS:
        raise EscritaDeEstadoRecusada(f"robo_desconhecido:{robo}")
    if not pode_gravar_estado(robo):
        raise EscritaDeEstadoRecusada(
            f"estado_tem_dono_unico:{DONO_DO_ESTADO};{robo}_propoe_nao_grava"
        )
    return dict(novo_estado)


def propor_estado(robo, mudanca, motivo):
    """Proposta de quem nao e dono: registro nomeado, sem gravar estado."""
    if robo not in ROBOS_CONHECIDOS:
        raise EscritaDeEstadoRecusada(f"robo_desconhecido:{robo}")
    if not motivo:
        raise EscritaDeEstadoRecusada("proposta_sem_motivo")
    return {"proponente": robo, "mudanca": dict(mudanca), "motivo": motivo,
            "aplicada": False}


def aplicar_propostas(estado, propostas):
    """O dono aplica as propostas em ordem, marcando cada uma."""
    novo = dict(estado)
    aplicadas = []
    for proposta in propostas:
        novo.update(proposta["mudanca"])
        aplicadas.append({**proposta, "aplicada": True})
    return novo, aplicadas
