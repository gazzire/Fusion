#!/usr/bin/env python3
"""FUSION: motor de rodadas divergentes entre tres IAs, com a
Auditoria Sentinela de juiza embutida.

Prototipo local. O motor roda uma semente pelas fases do desenho
oficial: arquitetura, interpelacao, construcao, ataque cruzado,
conjunto escondido, revisao final e consenso. Cada fase chama um
adaptador de IA; o juiz e a Sentinela, consumida como dependencia
em versao fixada, somente leitura.

Uso: python3 motor.py sementes/<semente>.json
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "adaptadores"))
sys.path.insert(0, str(RAIZ))

import juiz  # noqa: E402
from adaptadores import base  # noqa: E402


def carregar_semente(caminho: Path) -> dict:
    semente = json.loads(caminho.read_text(encoding="utf-8"))
    for campo in ("ideia", "invariantes", "criterio_de_pronto"):
        if not semente.get(campo):
            raise ValueError(f"semente sem {campo}: o motor nao parte")
    return semente


def rodar(semente: dict, agentes: dict, max_rodadas: int = 100) -> dict:
    registro = {"semente": semente["ideia"], "rodadas": []}
    desenho = agentes["claude"].arquitetar(semente)
    interpelacao = agentes["gemini"].interpelar(semente, desenho)
    construcao = agentes["muse"].construir(semente, desenho, interpelacao)

    limpas = 0
    for numero in range(1, max_rodadas + 1):
        ataques = {
            "claude": agentes["claude"].atacar(construcao),
            "gemini": agentes["gemini"].atacar(construcao),
            "muse": agentes["muse"].atacar(desenho),
        }
        escapes = [a for a in ataques.values() if a.get("reproducao")]
        veredito = juiz.julgar(construcao)
        registro["rodadas"].append({
            "numero": numero,
            "escapes": len(escapes),
            "juiz": veredito["estado"],
        })
        if escapes or veredito["estado"] != "OK":
            construcao = agentes["muse"].corrigir(construcao, escapes)
            limpas = 0
            continue
        limpas += 1
        if limpas >= 2:
            break

    escondido = juiz.conjunto_escondido(construcao)
    revisao = agentes["claude"].revisao_final(construcao)
    consenso = {
        nome: agente.consenso(construcao, revisao)
        for nome, agente in agentes.items()
    }
    registro["conjunto_escondido"] = escondido
    registro["revisao_final"] = revisao
    registro["consenso"] = consenso
    registro["pronto_para_o_dono"] = (
        escondido["escapes"] == 0
        and all(c.get("concorda") for c in consenso.values())
    )
    return registro


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    semente = carregar_semente(Path(sys.argv[1]))
    agentes = {
        "claude": base.AgenteSimulado("claude"),
        "gemini": base.AgenteSimulado("gemini"),
        "muse": base.AgenteSimulado("muse"),
    }
    variaveis = semente.get("variaveis") or {}
    resultado = rodar(semente, agentes, max_rodadas=int(variaveis.get("max_rodadas", 100)))
    destino = RAIZ / "rodadas" / "ultima-rodada.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
