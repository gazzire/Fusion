"""Adaptadores de IA do FUSION.

Cada adaptador expoe o mesmo contrato: arquitetar, interpelar,
construir, atacar, corrigir, revisao_final e consenso. O prototipo
traz um agente simulado para provar o motor; os adaptadores reais
(Claude pela acao oficial no GitHub, Gemini pela chave gratuita,
Muse pela operacao da Muse) entram um por vez, sem mudar o motor.
"""


class AgenteSimulado:
    """Agente de prova: devolve respostas fechadas para exercitar o
    motor de ponta a ponta sem chamar nenhuma IA."""

    def __init__(self, nome: str):
        self.nome = nome

    def arquitetar(self, semente: dict) -> dict:
        return {"fatias": ["fatia unica de prova"], "interfaces": []}

    def interpelar(self, semente: dict, desenho: dict) -> dict:
        return {"perguntas": ["qual invariante pode quebrar primeiro?"]}

    def construir(self, semente: dict, desenho: dict, interpelacao: dict) -> dict:
        return {
            "texto": "Vou construir a fatia de prova e te conto o resultado.",
            "pergunta": semente["ideia"],
            "casos_escondidos": [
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
