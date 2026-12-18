"""Adaptadores de IA do FUSION.

Cada adaptador expoe o mesmo contrato: arquitetar, interpelar,
construir, atacar, corrigir, revisao_final e consenso. O prototipo
traz um agente simulado para provar o motor; os adaptadores reais
(Claude pela API de mensagens da Anthropic, Gemini pela chave
gratuita do Google AI Studio, Muse pela ponte de estado) usam o
mesmo contrato, sem mudar o motor.
"""

import json


class ErroAdaptador(Exception):
    """Falha fechada de adaptador: sem credencial ou resposta invalida."""


def extrair_json(texto: str, quem: str) -> dict:
    """Extrai o objeto JSON da resposta da IA. Resposta sem JSON
    valido nao entra na rodada: a falha e fechada."""
    inicio = texto.find("{")
    fim = texto.rfind("}")
    if inicio < 0 or fim <= inicio:
        raise ErroAdaptador(f"{quem} respondeu sem JSON: a rodada nao aceita a resposta")
    try:
        resultado = json.loads(texto[inicio:fim + 1])
    except json.JSONDecodeError as exc:
        raise ErroAdaptador(f"{quem} respondeu JSON invalido: {exc}") from exc
    if not isinstance(resultado, dict):
        raise ErroAdaptador(f"{quem} respondeu JSON que nao e objeto")
    return resultado


class AgenteSimulado:
    """Agente de prova: devolve respostas fechadas para exercitar o
    motor de ponta a ponta sem chamar nenhuma IA."""

    real = False

    def __init__(self, nome: str):
        self.nome = nome
        self.uso = {"tokens_entrada": 0, "tokens_saida": 0, "custo_usd": 0.0, "chamadas": 0}

    def arquitetar(self, semente: dict) -> dict:
        return {"fatias": ["fatia unica de prova"], "interfaces": []}

    def interpelar(self, semente: dict, desenho: dict) -> dict:
        return {"perguntas": ["qual invariante pode quebrar primeiro?"]}

    def construir(self, semente: dict, desenho: dict, interpelacao: dict) -> dict:
        return {
            "texto": "Vou construir a fatia de prova e te conto o resultado.",
            "pergunta": semente["ideia"],
            "casos_escondidos": semente.get("casos_escondidos") or [
                {"pergunta": "quantos?", "rascunho": "Restam 69 arquivos.", "esperado": "RETRY"},
                {"pergunta": "e ai?", "rascunho": "Posso seguir?", "esperado": "OK"},
            ],
        }

    def atacar(self, alvo: dict) -> dict:
        return {"reproducao": None, "declaracao": "nenhuma falha encontrada"}

    def corrigir(self, construcao: dict, escapes: list) -> dict:
        return construcao

    def revisao_final(self, construcao: dict) -> dict:
        return {"de_pe": True, "melhorias": []}

    def consenso(self, construcao: dict, revisao: dict) -> dict:
        return {"concorda": True, "divergencia": None}
