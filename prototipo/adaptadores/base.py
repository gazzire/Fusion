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


def normalizar_texto(texto: str) -> str:
    """Texto gravavel em utf-8: substituto isolado vira U+FFFD.

    Resposta de adaptador real pode trazer substituto isolado
    (\\ud800 em JSON valido), que o utf-8 estrito recusa ao
    gravar ou imprimir. Par substituto valido ja vem unido
    pelo json.loads em um so caractere gravavel e passa
    intacto (escape E9, rodada 007)."""
    try:
        texto.encode("utf-8")
        return texto
    except UnicodeEncodeError:
        return "".join(
            caractere if _gravavel(caractere) else "\ufffd"
            for caractere in texto
        )


def _gravavel(caractere: str) -> bool:
    try:
        caractere.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def normalizar_estrutura(valor):
    """Normaliza toda string da estrutura (valores, chaves e
    listas aninhadas) sem alterar tipo nem ordem: substituto
    isolado vira U+FFFD (escape E9, rodada 007)."""
    if isinstance(valor, str):
        return normalizar_texto(valor)
    if isinstance(valor, dict):
        return {
            normalizar_texto(chave) if isinstance(chave, str) else chave:
            normalizar_estrutura(item)
            for chave, item in valor.items()
        }
    if isinstance(valor, list):
        return [normalizar_estrutura(item) for item in valor]
    if isinstance(valor, tuple):
        return tuple(normalizar_estrutura(item) for item in valor)
    return valor


def extrair_json(texto: str, quem: str) -> dict:
    """Extrai o objeto JSON da resposta da IA. Resposta sem JSON
    valido nao entra na rodada: a falha e fechada. O objeto sai
    normalizado: substituto isolado vira U+FFFD em toda string,
    para a gravacao do diario nao levantar depois da chamada
    (escape E9, rodada 007)."""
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
    return normalizar_estrutura(resultado)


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
