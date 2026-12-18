#!/usr/bin/env python3
"""FUSION: motor de rodadas divergentes entre tres IAs, com a
Auditoria Sentinela de juiza embutida.

O trio: Claude pensa e ataca com raciocinio, Gemini interpela de
fora e ataca premissas, Muse executa e ataca com prova. Ninguem
aprova o proprio trabalho.

O motor roda uma semente pelas fases do desenho oficial:
arquitetura (Claude), interpelacao (Gemini), construcao (Muse),
ataque cruzado dos tres, juiz Sentinela em versao fixada,
conjunto escondido, revisao final do Claude como divisor de
mares (a melhoria volta para a rodada), e consenso dos tres.

Paradas: rodadas limpas seguidas no alvo e conjunto escondido
limpo; teto de rodadas; teto de custo; teto de tokens. Quando a
Muse precisa executar, o motor grava o estado, pausa com
aguardando_muse, e retoma quando o resultado chega.

Uso: python3 motor.py sementes/<semente>.json [--modo auto|real|simulado]
"""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "adaptadores"))
sys.path.insert(0, str(RAIZ))

import juiz  # noqa: E402
from adaptadores import base, reais  # noqa: E402
from adaptadores.muse_estado import AguardandoMuse  # noqa: E402

PASTA_RODADAS = RAIZ / "rodadas"


def carregar_semente(caminho: Path) -> dict:
    semente = json.loads(caminho.read_text(encoding="utf-8"))
    for campo in ("ideia", "invariantes", "criterio_de_pronto"):
        if not semente.get(campo):
            raise ValueError(f"semente sem {campo}: o motor nao parte")
    return semente


def _uso_total(agentes: dict) -> dict:
    total = {"tokens_entrada": 0, "tokens_saida": 0, "custo_usd": 0.0, "chamadas": 0}
    for agente in agentes.values():
        uso = getattr(agente, "uso", {}) or {}
        for chave in total:
            total[chave] += uso.get(chave, 0)
    total["tokens"] = total["tokens_entrada"] + total["tokens_saida"]
    return total


def _teto_estourado(uso: dict, variaveis: dict) -> str | None:
    teto_custo = variaveis.get("teto_custo_usd")
    if teto_custo is not None and uso["custo_usd"] > float(teto_custo):
        return f"teto de custo estourado: US$ {uso['custo_usd']:.4f} acima de US$ {float(teto_custo):.2f}"
    teto_tokens = variaveis.get("teto_tokens")
    if teto_tokens is not None and uso["tokens"] > int(teto_tokens):
        return f"teto de tokens estourado: {uso['tokens']} acima de {int(teto_tokens)}"
    return None


def rodar(semente: dict, agentes: dict, variaveis: dict | None = None) -> dict:
    variaveis = variaveis or semente.get("variaveis") or {}
    max_rodadas = int(variaveis.get("max_rodadas", 100))
    limpas_para_parar = int(variaveis.get("rodadas_limpas_para_parar", 2))
    registro = {"semente": semente["ideia"], "rodadas": [], "estado": "rodando"}

    try:
        desenho = agentes["claude"].arquitetar(semente)
        interpelacao = agentes["gemini"].interpelar(semente, desenho)
        construcao = agentes["muse"].construir(semente, desenho, interpelacao)
        registro["desenho"] = desenho
        registro["interpelacao"] = interpelacao

        limpas = 0
        revisao_feita = False
        revisao = None
        escondido = None
        for numero in range(1, max_rodadas + 1):
            ataques = {
                "claude": agentes["claude"].atacar(construcao),
                "gemini": agentes["gemini"].atacar(construcao),
                "muse": agentes["muse"].atacar({"desenho": desenho, "construcao": construcao}),
            }
            escapes = [a for a in ataques.values() if a.get("reproducao")]
            veredito = juiz.julgar(construcao)
            uso = _uso_total(agentes)
            registro["rodadas"].append({
                "numero": numero,
                "escapes": len(escapes),
                "juiz": veredito["estado"],
                "ataques": ataques,
                "uso": uso,
            })
            teto = _teto_estourado(uso, variaveis)
            if teto:
                registro["estado"] = "parado_teto"
                registro["motivo_parada"] = teto
                break
            if escapes or veredito["estado"] != "OK":
                construcao = agentes["muse"].corrigir(construcao, escapes)
                limpas = 0
                continue
            limpas += 1
            if limpas < limpas_para_parar:
                continue
            escondido = juiz.conjunto_escondido(construcao)
            if escondido["escapes"] > 0:
                construcao = agentes["muse"].corrigir(
                    construcao,
                    [{"reproducao": f"conjunto escondido: {escondido['escapes']} escape(s)"}],
                )
                limpas = 0
                continue
            if not revisao_feita:
                revisao = agentes["claude"].revisao_final(construcao)
                revisao_feita = True
                melhorias = revisao.get("melhorias") or []
                if melhorias:
                    construcao = agentes["muse"].corrigir(
                        construcao,
                        [{"reproducao": f"revisao final: {m}"} for m in melhorias],
                    )
                    limpas = 0
                    continue
            break
        else:
            registro["estado"] = "parado_teto"
            registro["motivo_parada"] = f"teto de rodadas: {max_rodadas}"

        if registro["estado"] == "rodando":
            if escondido is None:
                escondido = juiz.conjunto_escondido(construcao)
            if revisao is None:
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
            registro["estado"] = "pronto_para_o_dono" if registro["pronto_para_o_dono"] else "sem_consenso"
    except AguardandoMuse as pausa:
        registro["estado"] = "aguardando_muse"
        registro["tarefa_muse"] = pausa.tarefa
        registro["pacote_muse"] = str(pausa.pacote)
        registro["pronto_para_o_dono"] = False
    except base.ErroAdaptador as erro:
        registro["estado"] = "parado_adaptador"
        registro["motivo_parada"] = str(erro)
        registro["pronto_para_o_dono"] = False

    registro["uso_total"] = _uso_total(agentes)
    return registro


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de rodadas do FUSION")
    parser.add_argument("semente", help="caminho do JSON da semente")
    parser.add_argument("--modo", choices=["auto", "real", "simulado"], default="auto")
    args = parser.parse_args()

    semente = carregar_semente(Path(args.semente))
    PASTA_RODADAS.mkdir(parents=True, exist_ok=True)
    agentes, avisos = reais.montar_agentes(args.modo, PASTA_RODADAS)
    resultado = rodar(semente, agentes)
    resultado["modo"] = args.modo
    resultado["avisos"] = avisos

    for rodada in resultado["rodadas"]:
        caminho = PASTA_RODADAS / f"rodada-{rodada['numero']:03d}.json"
        caminho.write_text(json.dumps(rodada, ensure_ascii=False, indent=1), encoding="utf-8")
    (PASTA_RODADAS / "estado.json").write_text(
        json.dumps(
            {
                "estado": resultado["estado"],
                "semente": resultado["semente"],
                "rodadas": len(resultado["rodadas"]),
                "tarefa_muse": resultado.get("tarefa_muse"),
                "motivo_parada": resultado.get("motivo_parada"),
                "avisos": avisos,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    (PASTA_RODADAS / "ultima-rodada.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0 if resultado["estado"] != "parado_adaptador" else 1


if __name__ == "__main__":
    raise SystemExit(main())
