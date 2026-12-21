"""Rodada 003 | Claude | Ataque executavel a construcao da Muse (rodada 002).

Ataque B1: o diario nao distingue simulado de real. A chave do passo
e so etapa + entrada; o resultado de um agente simulado gravado no
diario e reaproveitado por agente real. Resultado: o selo de modo
declara papeis reais e fecha em pronto_para_o_dono sem nenhuma chamada
real (invariantes 7 e 9 da semente: selo de modo, nada de pronto sem
Claude e Muse reais registrados no diario).

Uso, da raiz: FUSION_SENTINELA=<pasta> python3 -I prototipo/rodadas/rodada-003-claude-ataque.py
Saida 1 se a falha se reproduz.
"""
import json, sys, tempfile
from pathlib import Path

PROTOTIPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROTOTIPO)); sys.path.insert(0, str(PROTOTIPO / "adaptadores"))
import diario as diario_mod  # noqa: E402
import motor  # noqa: E402
from adaptadores import base  # noqa: E402

SEMENTE = json.loads((PROTOTIPO / "sementes" / "semente-001-fusion.json").read_text(encoding="utf-8"))
S = base.AgenteSimulado


class Real(S):
    """Agente real de mentira: conta as chamadas que de fato recebe."""
    real = True
    preco_entrada = 1.0
    preco_saida = 1.0
    chamadas_reais = 0

    def __getattribute__(self, nome):
        if nome in ("arquitetar", "construir", "atacar", "revisao_final", "consenso"):
            type(self).chamadas_reais += 1
        return super().__getattribute__(nome)


pasta = Path(tempfile.mkdtemp())
# Execucao 1: tudo simulado, grava no diario compartilhado da pasta.
motor.rodar(SEMENTE, {"claude": S("claude"), "muse": S("muse")}, diario=diario_mod.DiarioRodada(pasta))
# Execucao 2: papeis reais, mesmo diario (e o que o orquestrador faz: diario em rodadas/).
r = motor.rodar(SEMENTE, {"claude": Real("claude"), "muse": Real("muse")}, diario=diario_mod.DiarioRodada(pasta))
print("papeis_reais:", r["papeis_reais"], "| estado:", r["estado"], "| chamadas reais recebidas:", Real.chamadas_reais)
falha = r["estado"] == "pronto_para_o_dono" and Real.chamadas_reais == 0
print("FALHA B1: pronto_para_o_dono com papeis 'reais' que nunca foram chamados (resultado simulado reaproveitado)" if falha else "PASSA B1")
sys.exit(1 if falha else 0)
