"""Item 2: disparo por evento.

Pacote entrou, o disparo acontece na hora dentro do GitHub, por
repository_dispatch. O vigia por relogio vira so rede de seguranca:
ele so dispara quando o evento nao disparou dentro da janela.

Encaixe: kernel/watchdog.py chama evento_de_pacote() ao detectar pacote
pendente e emite o repository_dispatch; governanta.yml e claude-ataca.yml
escutam os tipos de evento nomeados aqui.
"""
from __future__ import annotations

EVENTO_PACOTE_ENTROU = "fusion-pacote-entrou"
EVENTO_CONSTRUCAO_GRAVADA = "fusion-construcao-gravada"
JANELA_REDE_SEGURANCA_MIN = 10


def evento_de_pacote(tarefa, cabeca):
    """Monta o evento que acorda a Governanta sem esperar o relogio."""
    if not tarefa or not cabeca:
        raise ValueError("evento exige tarefa e cabeca")
    return {
        "event_type": EVENTO_PACOTE_ENTROU,
        "client_payload": {"tarefa": tarefa, "cabeca": cabeca},
    }


def evento_de_construcao(tarefa, cabeca):
    """Monta o evento que acorda o julgamento apos a construcao gravada."""
    if not tarefa or not cabeca:
        raise ValueError("evento exige tarefa e cabeca")
    return {
        "event_type": EVENTO_CONSTRUCAO_GRAVADA,
        "client_payload": {"tarefa": tarefa, "cabeca": cabeca},
    }


def rede_de_seguranca_deve_disparar(minutos_desde_o_pacote, evento_disparado):
    """O relogio so dispara se o evento falhou dentro da janela."""
    if evento_disparado:
        return False
    return minutos_desde_o_pacote >= JANELA_REDE_SEGURANCA_MIN
