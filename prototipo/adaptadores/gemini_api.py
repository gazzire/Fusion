"""Adaptador real do Gemini para o FUSION.

Papel no trio: interpelar de fora. Pergunta o que ninguem
perguntou, ataca premissas e traz a contraopiniao antes do codigo.

Rota: API do Google AI Studio (generateContent). A chave gratuita
vive somente na variavel de ambiente GEMINI_API_KEY, colocada
pelo dono nos segredos do repositorio. Nada de chave no codigo.

Toda resposta e pedida em JSON e validada antes de entrar na
rodada. Uso de tokens fica registrado em self.uso.
"""

import json
import os
import urllib.request

try:
    from adaptadores.base import ErroAdaptador, extrair_json, forma_consenso
except ImportError:  # execucao direta dentro da pasta adaptadores
    from base import ErroAdaptador, extrair_json, forma_consenso

MODELO_PADRAO = "gemini-2.5-flash"


def _transporte_real(modelo: str, payload: dict, chave: str) -> dict:
    endereco = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + modelo
        + ":generateContent"
    )
    pedido = urllib.request.Request(
        endereco,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-goog-api-key": chave,
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=300) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


class AgenteGemini:
    nome = "gemini"
    real = True

    def __init__(self, transporte=None, modelo: str | None = None):
        self.chave = os.environ.get("GEMINI_API_KEY", "")
        self.modelo = modelo or os.environ.get("FUSION_GEMINI_MODELO", MODELO_PADRAO)
        self.transporte = transporte or _transporte_real
        self.uso = {"tokens_entrada": 0, "tokens_saida": 0, "custo_usd": 0.0, "chamadas": 0}

    def _chamar(self, sistema: str, pedido: str) -> dict:
        if not self.chave:
            raise ErroAdaptador("GEMINI_API_KEY ausente: o dono ainda nao colocou a chave gratuita do Gemini nos segredos do repositorio")
        payload = {
            "systemInstruction": {"parts": [{"text": sistema}]},
            "contents": [{"role": "user", "parts": [{"text": pedido}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        resposta = self.transporte(self.modelo, payload, self.chave)
        uso = resposta.get("usageMetadata") or {}
        self.uso["tokens_entrada"] += int(uso.get("promptTokenCount", 0))
        self.uso["tokens_saida"] += int(uso.get("candidatesTokenCount", 0))
        self.uso["chamadas"] += 1
        texto = ""
        for candidato in resposta.get("candidates", []):
            for parte in (candidato.get("content") or {}).get("parts", []):
                texto += parte.get("text", "")
        return extrair_json(texto, "gemini")

    def interpelar(self, semente: dict, desenho: dict) -> dict:
        sistema = (
            "Voce e o Gemini no FUSION: interpela de fora. Pergunte o que "
            "ninguem perguntou e ataque as premissas do desenho antes de "
            "qualquer codigo. Responda somente JSON valido."
        )
        pedido = (
            "Interpele o desenho desta semente. Formato: "
            '{"perguntas": ["..."], "premissas_atacadas": ["..."], "contraopiniao": "..."}\n\n'
            + json.dumps({"semente": semente, "desenho": desenho}, ensure_ascii=False)
        )
        return self._chamar(sistema, pedido)

    def atacar(self, alvo: dict) -> dict:
        sistema = (
            "Voce e o Gemini no FUSION: ataca de fora, pelas premissas e "
            "pelas perguntas que ninguem fez. Falha so vale com reproducao "
            "concreta. Responda somente JSON valido."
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

    def consenso(self, construcao: dict, revisao: dict) -> dict:
        sistema = (
            "Voce e o Gemini no FUSION, no ponto de equidade: todos precisam "
            "concordar com o que foi feito. Responda somente JSON valido."
        )
        pedido = (
            'Voce concorda com a construcao e a revisao final? Formato: '
            '{"concorda": true, "divergencia": "divergencia com reproducao, ou null"}\n\n'
            + json.dumps({"construcao": construcao, "revisao": revisao}, ensure_ascii=False)
        )
        resultado = self._chamar(sistema, pedido)
        return forma_consenso(resultado)
