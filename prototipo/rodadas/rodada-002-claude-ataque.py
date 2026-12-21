"""Rodada 002 | Claude | Ataque executável às fatias da Muse.

Confere, por comportamento e não por leitura de código, as três fatias
que a Muse declarou construídas: diário de rodada, selo de modo e
trava de preço. Também repete as falhas da rodada 001 que ficam fora
desta rodada, só como registro.

Uso, da raiz do repositório:
    FUSION_SENTINELA=<pasta da Sentinela em c143fe7> python3 -I prototipo/rodadas/rodada-002-claude-ataque.py

Saída: uma linha por ataque, FALHA ou PASSA, e código de saída 1 se
qualquer ataque desta rodada falhar.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

PROTOTIPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import juiz  # noqa: E402
import motor  # noqa: E402
from adaptadores import base  # noqa: E402
from adaptadores import reais  # noqa: E402
from adaptadores.muse_estado import AgenteMuseEstado  # noqa: E402

SEMENTE = json.loads((PROTOTIPO / "sementes" / "semente-001-fusion.json").read_text(encoding="utf-8"))
S = base.AgenteSimulado
resultados = []


def registrar(nome, passou, detalhe, desta_rodada=True):
    resultados.append((nome, passou, desta_rodada))
    marca = "PASSA" if passou else "FALHA"
    escopo = "" if desta_rodada else " (fora desta rodada, só registro)"
    print(f"{marca} | {nome}{escopo} | {detalhe}")


def agentes(**trocas):
    base_agentes = {"claude": S("claude"), "gemini": S("gemini"), "muse": S("muse")}
    base_agentes.update(trocas)
    return base_agentes


# A1. Selo de modo: simulado nunca termina em pronto_para_o_dono.
estado = motor.rodar(SEMENTE, agentes())["estado"]
registrar("A1 selo de modo", estado != "pronto_para_o_dono", f"estado em modo simulado: {estado}")


# A2. Diário: 5 retomadas pela ponte da Muse não podem repetir passo já registrado.
class ClaudeContador(S):
    chamadas = 0

    def arquitetar(self, semente):
        ClaudeContador.chamadas += 1
        return super().arquitetar(semente)


pasta = Path(tempfile.mkdtemp())
trilha = []
for _ in range(5):
    r = motor.rodar(SEMENTE, agentes(claude=ClaudeContador("claude"), muse=AgenteMuseEstado(pasta)))
    tarefa = r.get("tarefa_muse")
    trilha.append(tarefa)
    if not tarefa:
        break
    (pasta / f"resultado-muse-{tarefa}.json").write_text(
        json.dumps({"texto": "Vou rodar os testes e te conto o resultado.", "pergunta": "x",
                    "reproducao": None, "declaracao": "", "concorda": True}),
        encoding="utf-8",
    )
registrar(
    "A2 diário sem chamada repetida",
    ClaudeContador.chamadas == 1 and trilha.count("construir") <= 1,
    f"arquitetar chamado {ClaudeContador.chamadas} vez(es); tarefas pedidas à Muse: {trilha}",
)


# A3. Trava de preço: modo real com credencial e sem preço declarado não parte.
salvo = {k: os.environ.get(k) for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY",
                                         "FUSION_CLAUDE_PRECO_ENTRADA", "FUSION_CLAUDE_PRECO_SAIDA")}
os.environ["ANTHROPIC_API_KEY"] = "falsa-para-teste"
os.environ["GEMINI_API_KEY"] = "falsa-para-teste"
os.environ.pop("FUSION_CLAUDE_PRECO_ENTRADA", None)
os.environ.pop("FUSION_CLAUDE_PRECO_SAIDA", None)
try:
    reais.montar_agentes("real", Path(tempfile.mkdtemp()))
    registrar("A3 trava de preço", False, "modo real montou os agentes com preço zero")
except base.ErroAdaptador as erro:
    registrar("A3 trava de preço", True, f"recusou: {erro}")
finally:
    for chave, valor in salvo.items():
        if valor is None:
            os.environ.pop(chave, None)
        else:
            os.environ[chave] = valor


# Registro das falhas da rodada 001 que ficam para as fatias C, D e E.
class Teimoso(S):
    def atacar(self, alvo):
        return {"reproducao": "confia em mim", "declaracao": ""}


r = motor.rodar(SEMENTE, agentes(gemini=Teimoso("gemini")))
registrar("F2 reprodução não executada", len(r["rodadas"]) < 100,
          f"{len(r['rodadas'])} rodadas com reprodução inventada", desta_rodada=False)
vazio = juiz.conjunto_escondido({"casos_escondidos": []})
registrar("F3 conjunto escondido vazio", vazio["casos"] > 0, f"{vazio}", desta_rodada=False)
registrar("F6 juiz com construção vazia", juiz.julgar({"texto": "", "pergunta": ""})["estado"] != "OK",
          "juiz sobre construção vazia", desta_rodada=False)

falhas = [n for n, ok, desta in resultados if desta and not ok]
print("\nResultado da rodada 002:", "sem falha reproduzida" if not falhas else f"falhas reproduzidas: {', '.join(falhas)}")
sys.exit(1 if falhas else 0)
