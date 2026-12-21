"""Item 9: furos da descoberta fechados.

Conferencia deterministica mais julgamento, nunca automacao sozinha:
- inferido nunca nasce confirmado: a transicao para CONFIRMADO exige
  confirmacao explicita do usuario registrada;
- contradicao entre dois valores confirmados da mesma chave pausa a
  descoberta com as duas versoes lado a lado (estado CONFLITO);
- aprovacao da especificacao exige zero CONFLITO e pendencias
  nomeadas uma a uma.

Encaixe: a conversa de descoberta conduzida pela Muse grava cada
requisito por registrar() e so monta a especificacao quando
pode_aprovar() devolve verdadeiro.
"""
from __future__ import annotations

CONFIRMADO = "CONFIRMADO"
INFERIDO = "INFERIDO"
PENDENTE = "PENDENTE"
CONFLITO = "CONFLITO"


class DescobertaRecusada(Exception):
    pass


class RegistroDescoberta:
    def __init__(self):
        self._requisitos = {}

    def registrar(self, chave, valor, origem):
        """origem: 'usuario' confirma; 'inferencia' nasce INFERIDO."""
        if origem not in ("usuario", "inferencia"):
            raise DescobertaRecusada(f"origem_desconhecida:{origem}")
        atual = self._requisitos.get(chave)
        if origem == "inferencia":
            if atual and atual["estado"] == CONFIRMADO:
                return atual
            self._requisitos[chave] = {"valor": valor, "estado": INFERIDO}
            return self._requisitos[chave]
        if atual and atual["estado"] == CONFIRMADO and atual["valor"] != valor:
            self._requisitos[chave] = {
                "estado": CONFLITO,
                "versoes": [atual["valor"], valor],
            }
            return self._requisitos[chave]
        self._requisitos[chave] = {"valor": valor, "estado": CONFIRMADO}
        return self._requisitos[chave]

    def confirmar(self, chave):
        """So confirmacao explicita promove INFERIDO a CONFIRMADO."""
        atual = self._requisitos.get(chave)
        if atual is None:
            raise DescobertaRecusada(f"requisito_inexistente:{chave}")
        if atual["estado"] == CONFLITO:
            raise DescobertaRecusada(f"conflito_sem_resolucao:{chave}")
        atual["estado"] = CONFIRMADO
        return atual

    def resolver_conflito(self, chave, valor_escolhido):
        atual = self._requisitos.get(chave)
        if atual is None or atual["estado"] != CONFLITO:
            raise DescobertaRecusada(f"sem_conflito_para_resolver:{chave}")
        if valor_escolhido not in atual["versoes"]:
            raise DescobertaRecusada(f"valor_fora_das_versoes:{chave}")
        self._requisitos[chave] = {"valor": valor_escolhido, "estado": CONFIRMADO}
        return self._requisitos[chave]

    def estado(self, chave):
        atual = self._requisitos.get(chave)
        return atual["estado"] if atual else PENDENTE

    def pode_aprovar(self):
        """(pode, pendencias nomeadas). CONFLITO bloqueia sempre."""
        pendencias = []
        for chave, req in sorted(self._requisitos.items()):
            if req["estado"] == CONFLITO:
                pendencias.append(f"conflito:{chave}")
            elif req["estado"] == INFERIDO:
                pendencias.append(f"inferido_sem_confirmacao:{chave}")
        return (not pendencias), pendencias
