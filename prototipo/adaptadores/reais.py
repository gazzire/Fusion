"""Montagem do trio do FUSION: Claude, Muse e Gemini.

Modos:
- simulado: os tres agentes de prova, sem chamar IA nenhuma.
- real: Claude pela API da Anthropic, Gemini pela API do Google
  AI Studio, Muse pela ponte de estado. Falha fechado se faltar
  credencial.
- auto: real quando as duas credenciais existem no ambiente;
  simulado quando falta alguma, dizendo exatamente o que falta.
"""

import os
from pathlib import Path

import base
import claude_api
import gemini_api
import muse_estado


def credenciais_faltantes() -> list[str]:
    faltantes = []
    if not os.environ.get("ANTHROPIC_API_KEY"):
        faltantes.append("ANTHROPIC_API_KEY (credencial do Claude)")
    if not os.environ.get("GEMINI_API_KEY"):
        faltantes.append("GEMINI_API_KEY (chave gratuita do Gemini)")
    return faltantes


def montar_agentes(modo: str, pasta_rodadas: Path) -> tuple[dict, list[str]]:
    """Devolve (agentes, avisos). Avisos nomeiam o que falta para
    a interligacao real, sem travar a prova em modo simulado."""
    if modo == "simulado":
        return {
            "claude": base.AgenteSimulado("claude"),
            "gemini": base.AgenteSimulado("gemini"),
            "muse": base.AgenteSimulado("muse"),
        }, []
    faltantes = credenciais_faltantes()
    if modo == "real" and faltantes:
        raise base.ErroAdaptador(
            "modo real sem credencial: falta " + "; ".join(faltantes)
        )
    if modo == "auto" and faltantes:
        agentes, _ = montar_agentes("simulado", pasta_rodadas)
        return agentes, [
            "interligacao real aguardando credencial: falta " + "; ".join(faltantes)
        ]
    return {
        "claude": claude_api.AgenteClaude(),
        "gemini": gemini_api.AgenteGemini(),
        "muse": muse_estado.AgenteMuseEstado(pasta_rodadas),
    }, []
