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

try:
    from adaptadores import base, claude_api, gemini_api, muse_estado
except ImportError:  # execucao direta dentro da pasta adaptadores
    import base
    import claude_api
    import gemini_api
    import muse_estado


def credenciais_faltantes() -> list[str]:
    # Gemini fora por decisao do dono (18/12/2026): a unica
    # credencial do modo real local e a do Claude. No ciclo
    # automatico, o Claude entra pelo codigo da assinatura nos
    # segredos do repositorio, nome exato CLAUDE_CODE_OAUTH_TOKEN.
    faltantes = []
    if not os.environ.get("ANTHROPIC_API_KEY"):
        faltantes.append("ANTHROPIC_API_KEY (credencial do Claude)")
    return faltantes


def montar_agentes(modo: str, pasta_rodadas: Path) -> tuple[dict, list[str]]:
    """Devolve (agentes, avisos). Avisos nomeiam o que falta para
    a interligacao real, sem travar a prova em modo simulado."""
    if modo == "simulado":
        return {
            "claude": base.AgenteSimulado("claude"),
            "muse": base.AgenteSimulado("muse"),
        }, []
    faltantes = credenciais_faltantes()
    if modo == "real" and faltantes:
        raise base.ErroAdaptador(
            "modo real sem credencial: falta " + "; ".join(faltantes)
        )
    # Trava de preco (falha cinco da rodada 001): papel real pago
    # sem preco declarado nao monta, porque o teto de custo nao
    # protege com preco zero.
    preco_entrada = float(os.environ.get("FUSION_CLAUDE_PRECO_ENTRADA", "0") or 0)
    preco_saida = float(os.environ.get("FUSION_CLAUDE_PRECO_SAIDA", "0") or 0)
    sem_preco = preco_entrada == 0 and preco_saida == 0
    if modo == "real" and sem_preco:
        raise base.ErroAdaptador(
            "modo real sem preco declarado do Claude: declare "
            "FUSION_CLAUDE_PRECO_ENTRADA e FUSION_CLAUDE_PRECO_SAIDA "
            "antes da rodada real"
        )
    if modo == "auto" and (faltantes or sem_preco):
        agentes, _ = montar_agentes("simulado", pasta_rodadas)
        motivos = list(faltantes)
        if sem_preco:
            motivos.append("preco do Claude nao declarado")
        return agentes, [
            "interligacao real aguardando: falta " + "; ".join(motivos)
        ]
    return {
        "claude": claude_api.AgenteClaude(),
        "muse": muse_estado.AgenteMuseEstado(pasta_rodadas),
    }, []
