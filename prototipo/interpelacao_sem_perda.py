"""Item 11: interpelacao sem perda.

A gravacao da interpelacao do Gemini nao se perde quando o ramo muda
durante a entrada: grava conferindo a cabeca; cabeca mudou, tenta de
novo sobre a cabeca nova, com a tentativa declarada; esgotadas as
tentativas, a ausencia entra declarada no veredito, nunca em silencio.

Encaixe: prototipo/interpelacao_gemini.py chama gravar_sem_perda()
com a funcao de gravacao real; o veredito le o registro devolvido.
"""
from __future__ import annotations

MAX_TENTATIVAS = 3


def gravar_sem_perda(interpelacao, cabeca_esperada, ler_cabeca, gravar,
                     max_tentativas=MAX_TENTATIVAS):
    """gravar(interpelacao, cabeca) grava e devolve True se gravou.

    Devolve o registro da gravacao: gravada, tentativas declaradas e,
    se nao gravou, ausencia declarada com motivo.
    """
    tentativas = []
    cabeca = cabeca_esperada
    for numero in range(1, max_tentativas + 1):
        atual = ler_cabeca()
        if atual != cabeca:
            tentativas.append({
                "tentativa": numero,
                "resultado": "cabeca_mudou",
                "de": cabeca,
                "para": atual,
            })
            cabeca = atual
            continue
        if gravar(interpelacao, cabeca):
            tentativas.append({"tentativa": numero, "resultado": "gravada",
                               "cabeca": cabeca})
            return {"gravada": True, "cabeca": cabeca,
                    "tentativas": tentativas, "ausencia": None}
        tentativas.append({"tentativa": numero, "resultado": "gravacao_recusada",
                           "cabeca": cabeca})
    return {
        "gravada": False,
        "cabeca": cabeca,
        "tentativas": tentativas,
        "ausencia": {
            "declarada": True,
            "motivo": "gravacao_nao_concluida_apos_tentativas",
            "tentativas": len(tentativas),
        },
    }
