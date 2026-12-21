"""Item 14: autorreparo de infraestrutura.

Falha de infraestrutura vira pacote de correcao automaticamente:
estouro de teto, agendamento sem disparo, modelo esgotado e gravacao
perdida geram pacote para o ciclo. O disjuntor impede laco: no maximo
um pacote por assinatura de falha dentro da janela; repeticao apos o
pacote julgado e falha nova, nao laco.

Encaixe: kernel/watchdog.py chama pacote_de_falha() ao registrar a
falha; o pacote entra na fila normal da Governanta.
"""
from __future__ import annotations

FALHAS_CONHECIDAS = (
    "teto_estourado",
    "agendamento_sem_disparo",
    "modelo_esgotado",
    "gravacao_perdida",
)
JANELA_DISJUNTOR_SEGUNDOS = 86400


def assinatura(falha, detalhe):
    return f"{falha}:{detalhe}"


def pacote_de_falha(falha, detalhe, instante, pacotes_gerados):
    """Devolve (pacote ou None, motivo).

    pacotes_gerados: lista de (assinatura, instante) ja gerados.
    """
    if falha not in FALHAS_CONHECIDAS:
        return None, f"falha_desconhecida:{falha}"
    sig = assinatura(falha, detalhe)
    for sig_antiga, instante_antigo in pacotes_gerados:
        if sig_antiga == sig and instante - instante_antigo < JANELA_DISJUNTOR_SEGUNDOS:
            return None, f"disjuntor_pacote_ja_gerado_na_janela:{sig}"
    pacote = {
        "tarefa": f"autorreparo-{falha}",
        "assinatura": sig,
        "falha": falha,
        "detalhe": detalhe,
        "origem": "autorreparo_de_infraestrutura",
        "escopo": "somente_arquivos_da_falha_nomeada",
    }
    return pacote, "pacote_gerado"
