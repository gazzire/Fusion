"""Adaptador real do Claude para o FUSION.

Papel no trio: pensar e atacar com raciocinio. Arquitetura,
ataque logico profundo e revisao final passam por aqui.

Rota: API de mensagens da Anthropic (POST /v1/messages). A chave
vive somente na variavel de ambiente ANTHROPIC_API_KEY, colocada
pelo dono nos segredos do repositorio. Nada de chave no codigo.

Toda resposta e pedida em JSON fechado e validada antes de entrar
na rodada. Uso de tokens e custo estimado ficam registrados em
self.uso para o motor aplicar o teto da semente.
"""

import json
import os
import urllib.request

try:
    from adaptadores.base import (
        ErroAdaptador,
        extrair_json,
        forma_consenso,
        forma_revisao,
    )
except ImportError:  # execucao direta dentro da pasta adaptadores
    from base import ErroAdaptador, extrair_json, forma_consenso, forma_revisao

ENDERECO = "https://api.anthropic.com/v1/messages"
MODELO_PADRAO = "claude-sonnet-5-5"


def _transporte_real(payload: dict, chave: str) -> dict:
    pedido = urllib.request.Request(
        ENDERECO,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": chave,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=300) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


class AgenteClaude:
    nome = "claude"
    real = True

    def __init__(self, transporte=None, modelo: str | None = None):
        self.chave = os.environ.get("ANTHROPIC_API_KEY", "")
        self.modelo = modelo or os.environ.get("FUSION_CLAUDE_MODELO", MODELO_PADRAO)
        self.transporte = transporte or _transporte_real
        self.preco_entrada = float(os.environ.get("FUSION_CLAUDE_PRECO_ENTRADA", "0"))
        self.preco_saida = float(os.environ.get("FUSION_CLAUDE_PRECO_SAIDA", "0"))
        self.uso = {"tokens_entrada": 0, "tokens_saida": 0, "custo_usd": 0.0, "chamadas": 0}

    def _chamar(self, sistema: str, pedido: str) -> dict:
        if not self.chave:
            raise ErroAdaptador("ANTHROPIC_API_KEY ausente: o dono ainda nao colocou a credencial do Claude nos segredos do repositorio")
        payload = {
            "model": self.modelo,
            "max_tokens": 8000,
            "system": sistema,
            "messages": [{"role": "user", "content": pedido}],
        }
        resposta = self.transporte(payload, self.chave)
        uso = resposta.get("usage") or {}
        entrada = int(uso.get("input_tokens", 0))
        saida = int(uso.get("output_tokens", 0))
        self.uso["tokens_entrada"] += entrada
        self.uso["tokens_saida"] += saida
        self.uso["chamadas"] += 1
        self.uso["custo_usd"] += (entrada * self.preco_entrada + saida * self.preco_saida) / 1_000_000
        texto = "".join(
            bloco.get("text", "")
            for bloco in resposta.get("content", [])
            if bloco.get("type") == "text"
        )
        return extrair_json(texto, "claude")

    def arquitetar(self, semente: dict) -> dict:
        sistema = (
            "Voce e o Claude no FUSION: pensa e ataca com raciocinio. "
            "Responda somente JSON valido, sem texto fora do JSON."
        )
        pedido = (
            "Desenhe a arquitetura em fatias com interfaces para esta semente. "
            "Respeite cada invariante. Formato: "
            '{"fatias": ["..."], "interfaces": ["..."], "riscos": ["..."]}\n\n'
            + json.dumps(semente, ensure_ascii=False)
        )
        return self._chamar(sistema, pedido)

    def atacar(self, alvo: dict) -> dict:
        sistema = (
            "Voce e o Claude no FUSION: ataca com raciocinio e logica profunda. "
            "Comece pelas invariantes. Falha so vale com reproducao concreta. "
            "Responda somente JSON valido."
        )
        pedido = (
            "Ataque o alvo abaixo. Formato: "
            '{"invariantes_conferidas": ["..."], "reproducao": "passo a passo que reproduz a falha, ou null", '
            '"declaracao": "o que voce conferiu e o que nao encontrou"}\n\n'
            + json.dumps(alvo, ensure_ascii=False)
        )
        resultado = self._chamar(sistema, pedido)
        resultado.setdefault("reproducao", None)
        resultado.setdefault("declaracao", "")
        return resultado

    def revisao_final(self, construcao: dict) -> dict:
        sistema = (
            "Voce e o Claude no FUSION: revisor final e divisor de mares. "
            "A construcao passou pelas maos de todos. Proponha a melhoria que "
            "muda o nivel, sem decretar: ela volta para a rodada. "
            "Responda somente JSON valido."
        )
        pedido = (
            'Revise a construcao. Formato: {"de_pe": true, "melhorias": ["..."], '
            '"limites_declarados": ["..."]}\n\n'
            + json.dumps(construcao, ensure_ascii=False)
        )
        resultado = self._chamar(sistema, pedido)
        # Forma da revisao final na entrada (escapes E15 e E16,
        # rodada 009): 'melhorias' fora de lista levanta
        # ErroAdaptador aqui, antes de o diario registrar, e
        # 'de_pe' so vale como booleano True.
        return forma_revisao(resultado)

    def consenso(self, construcao: dict, revisao: dict) -> dict:
        sistema = (
            "Voce e o Claude no FUSION, no ponto de equidade: todos precisam "
            "concordar com o que foi feito. Responda somente JSON valido."
        )
        pedido = (
            'Voce concorda com a construcao e a revisao final? Formato: '
            '{"concorda": true, "divergencia": "divergencia com reproducao, ou null"}\n\n'
            + json.dumps({"construcao": construcao, "revisao": revisao}, ensure_ascii=False)
        )
        resultado = self._chamar(sistema, pedido)
        return forma_consenso(resultado)
