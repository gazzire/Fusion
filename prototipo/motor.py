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

import diario as diario_mod  # noqa: E402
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


def _papeis_reais(agentes: dict) -> dict:
    """Selo de modo (fatia 2 da rodada 002): papel real e quem
    trabalha de verdade. Agente simulado nao conta como real."""
    return {nome: bool(getattr(agente, "real", False)) for nome, agente in agentes.items()}


def rodar(semente: dict, agentes: dict, variaveis: dict | None = None, diario=None) -> dict:
    variaveis = variaveis or semente.get("variaveis") or {}
    max_rodadas = int(variaveis.get("max_rodadas", 100))
    limpas_para_parar = int(variaveis.get("rodadas_limpas_para_parar", 2))
    registro = {"semente": semente["ideia"], "rodadas": [], "estado": "rodando"}
    registro["papeis_reais"] = _papeis_reais(agentes)

    # Falha cinco da rodada 001: preco zero desliga o teto de
    # custo. Papel real pago sem preco declarado nao roda.
    claude = agentes.get("claude")
    if registro["papeis_reais"].get("claude") and claude is not None:
        preco_entrada = float(getattr(claude, "preco_entrada", 0) or 0)
        preco_saida = float(getattr(claude, "preco_saida", 0) or 0)
        if preco_entrada == 0 and preco_saida == 0:
            registro["estado"] = "parado_preco"
            registro["motivo_parada"] = (
                "preco do Claude nao declarado: teto de custo nao protege "
                "com preco zero; declare os precos antes da rodada real"
            )
            registro["pronto_para_o_dono"] = False
            registro["uso_total"] = _uso_total(agentes)
            return registro

    # Diario ligado por padrao na pasta da ponte de quem executa:
    # a retomada reaproveita o passo gravado sem chamar de novo.
    if diario is None:
        pasta_ponte = getattr(agentes.get("muse"), "pasta", None)
        if pasta_ponte is not None:
            diario = diario_mod.DiarioRodada(Path(pasta_ponte))

    # Correcao da rodada 003 (escape B1): cada passo passa ao
    # diario o papel e o modo do agente atual. Passo simulado
    # gravado nunca alimenta papel real, e a origem de cada passo
    # fica registrada para o selo de modo conferir o que rodou.
    origens: dict[str, dict] = {}

    def chamada(etapa, entrada, funcao, papel=None):
        modo = (
            diario_mod.MODO_REAL
            if papel is not None and registro["papeis_reais"].get(papel)
            else diario_mod.MODO_SIMULADO
        )

        def apagar_entrega_registrada(resultado):
            # Escape E14 (rodada 009): o arquivo de resultado da
            # Muse so e apagado depois que o passo esta
            # registrado no diario. O gancho e este retorno de
            # chamada_com_origem: com o registro ja gravado, o
            # motor chama o metodo do agente do papel, quando ele
            # o tiver, inclusive no passo reaproveitado (queda
            # depois do registro e antes do apagamento). Sem
            # diario, o apagamento acontece depois de a funcao
            # retornar. O contrato publico do diario nao muda.
            agente = agentes.get(papel) if papel is not None else None
            apagar = getattr(agente, "apagar_resultado_entregue", None)
            if apagar is not None:
                apagar(resultado)

        if diario is None:
            resultado = funcao()
            apagar_entrega_registrada(resultado)
            origens[etapa] = {
                "papel": papel,
                "modo": modo,
                "real": modo == diario_mod.MODO_REAL,
                "reaproveitado": False,
            }
            return resultado
        resultado, origem = diario.chamada_com_origem(
            etapa, entrada, funcao, modo=modo, papel=papel
        )
        apagar_entrega_registrada(resultado)
        origens[etapa] = origem
        return resultado

    def selo_de_modo_ok() -> bool:
        """Selo de modo (rodada 003): pronto para o dono exige que
        cada passo usado do consenso, da revisao final e dos
        ataques venha de registro real quando o papel e real.
        Passo com origem simulada para papel real bloqueia."""
        for etapa, origem in origens.items():
            papel = origem.get("papel")
            if papel is None or not registro["papeis_reais"].get(papel):
                continue
            if etapa == "revisao-final" or etapa.startswith(
                ("consenso-", "atacar-")
            ):
                if not origem.get("real"):
                    return False
        return True

    try:
        desenho = chamada(
            "arquitetar", semente,
            lambda: agentes["claude"].arquitetar(semente), papel="claude",
        )
        if "gemini" in agentes:
            interpelacao = chamada(
                "interpelar",
                {"semente": semente, "desenho": desenho},
                lambda: agentes["gemini"].interpelar(semente, desenho),
                papel="gemini",
            )
        else:
            # Sem o papel interpelador na montagem, a rodada segue
            # sem interpelacao em vez de quebrar: o ataque da
            # rodada 003 monta so Claude e Muse.
            interpelacao = {"perguntas": [], "papel_ausente": "gemini"}
        construcao = chamada(
            "construir",
            {"semente": semente, "desenho": desenho, "interpelacao": interpelacao},
            lambda: agentes["muse"].construir(semente, desenho, interpelacao),
            papel="muse",
        )
        registro["desenho"] = desenho
        registro["interpelacao"] = interpelacao

        limpas = 0
        revisao_feita = False
        revisao = None
        escondido = None
        for numero in range(1, max_rodadas + 1):
            ataques = {}
            if "claude" in agentes:
                ataques["claude"] = chamada(
                    f"atacar-claude-{numero}", construcao,
                    lambda: agentes["claude"].atacar(construcao),
                    papel="claude",
                )
            if "gemini" in agentes:
                ataques["gemini"] = chamada(
                    f"atacar-gemini-{numero}", construcao,
                    lambda: agentes["gemini"].atacar(construcao),
                    papel="gemini",
                )
            if "muse" in agentes:
                ataques["muse"] = chamada(
                    f"atacar-muse-{numero}", {"desenho": desenho, "construcao": construcao},
                    lambda: agentes["muse"].atacar({"desenho": desenho, "construcao": construcao}),
                    papel="muse",
                )
            # Forma antes de .get (escape E10, rodada 008): ataque
            # que nao e objeto vira falha fechada, nunca
            # AttributeError. Reproducao em texto nao vazio segue
            # contando como escape, no sentido seguro.
            for nome_ataque, ataque in ataques.items():
                base.exigir_objeto(ataque, nome_ataque, f"atacar-{nome_ataque}-{numero}")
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
                construcao = chamada(
                    f"corrigir-{numero}", {"construcao": construcao, "escapes": escapes},
                    lambda: agentes["muse"].corrigir(construcao, escapes),
                    papel="muse",
                )
                limpas = 0
                continue
            limpas += 1
            if limpas < limpas_para_parar:
                continue
            escondido = juiz.conjunto_escondido(construcao)
            if escondido["escapes"] > 0:
                correcoes = [{"reproducao": f"conjunto escondido: {escondido['escapes']} escape(s)"}]
                construcao = chamada(
                    f"corrigir-escondido-{numero}", {"construcao": construcao, "escapes": correcoes},
                    lambda: agentes["muse"].corrigir(construcao, correcoes),
                    papel="muse",
                )
                limpas = 0
                continue
            if not revisao_feita:
                # Forma da revisao final antes de ler 'melhorias'
                # (escapes E15 e E16, rodada 009): a mesma funcao
                # de forma do adaptador, aplicada dentro da
                # chamada para a forma invalida levantar
                # ErroAdaptador antes de o diario registrar,
                # tambem para agente que nao passou pelo adaptador
                # (simulado ou futuro). Nenhuma excecao crua sai
                # do motor por forma de revisao: ErroAdaptador
                # fecha em parado_adaptador.
                revisao = chamada(
                    "revisao-final", construcao,
                    lambda: base.forma_revisao(
                        agentes["claude"].revisao_final(construcao)
                    ),
                    papel="claude",
                )
                # Passo reaproveitado de diario antigo tambem passa
                # pela forma antes da leitura: forma invalida
                # gravada antes desta correcao fecha em
                # ErroAdaptador, nunca em excecao crua.
                revisao = base.forma_revisao(revisao)
                revisao_feita = True
                melhorias = revisao["melhorias"]
                if melhorias:
                    correcoes = [{"reproducao": f"revisao final: {m}"} for m in melhorias]
                    construcao = chamada(
                        f"corrigir-revisao-{numero}", {"construcao": construcao, "escapes": correcoes},
                        lambda: agentes["muse"].corrigir(construcao, correcoes),
                        papel="muse",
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
                # Ponto equivalente do caminho final (rodada 009):
                # a mesma forma antes de o portao ler 'de_pe' e
                # 'melhorias', levantando antes do registro.
                revisao = chamada(
                    "revisao-final", construcao,
                    lambda: base.forma_revisao(
                        agentes["claude"].revisao_final(construcao)
                    ),
                    papel="claude",
                )
                revisao = base.forma_revisao(revisao)
            consenso = {
                nome: chamada(
                    f"consenso-{nome}", {"construcao": construcao, "revisao": revisao},
                    lambda agente=agente: agente.consenso(construcao, revisao),
                    papel=nome,
                )
                for nome, agente in agentes.items()
            }
            registro["conjunto_escondido"] = escondido
            registro["revisao_final"] = revisao
            registro["consenso"] = consenso
            registro["origens"] = origens
            todos_reais = all(registro["papeis_reais"].values())
            selo_ok = selo_de_modo_ok()
            registro["selo_de_modo_ok"] = selo_ok
            # Portao do consenso (escape E10, rodada 008): forma
            # validada antes de .get e concorda so abre o portao
            # se for exatamente o booleano True. Texto como
            # 'false' ou 'nao', numero ou None contam como nao
            # concorda, mesmo com divergencia declarada.
            for nome_consenso, voto in consenso.items():
                base.exigir_objeto(voto, nome_consenso, f"consenso-{nome_consenso}")
            # Portao da revisao final (escape E16, rodada 009):
            # o voto do revisor decide. Revisao com 'de_pe'
            # diferente de True e sem melhorias nao abre o
            # portao, e revisao com melhorias pendentes tambem
            # nao. So 'de_pe' exatamente True e sem melhorias
            # segue como antes.
            revisao_de_pe = revisao.get("de_pe") is True
            revisao_sem_melhorias = not revisao.get("melhorias")
            registro["pronto_para_o_dono"] = bool(
                todos_reais
                and selo_ok
                and escondido["escapes"] == 0
                and revisao_de_pe
                and revisao_sem_melhorias
                and all(c.get("concorda") is True for c in consenso.values())
            )
            if registro["pronto_para_o_dono"]:
                registro["estado"] = "pronto_para_o_dono"
            elif todos_reais and not selo_ok:
                registro["estado"] = "bloqueado_selo_modo"
                registro["motivo_parada"] = (
                    "selo de modo: passo de consenso, revisao final ou "
                    "ataque com origem simulada para papel real; "
                    "pronto para o dono exige registro real de cada passo"
                )
            elif not todos_reais:
                registro["estado"] = "simulado_concluido"
                simulados = [n for n, r in registro["papeis_reais"].items() if not r]
                registro["motivo_parada"] = (
                    "selo de modo: papel simulado nao gera pronto para o dono: "
                    + ", ".join(simulados)
                )
            else:
                registro["estado"] = "sem_consenso"
                if not revisao_de_pe:
                    # Esclarecimento da rodada 010: de_pe diferente de
                    # True bloqueia o portao sempre, com ou sem
                    # melhorias, tambem depois de a correcao das
                    # melhorias rodar, porque a revisao nao e refeita
                    # e o caminho final reaproveita a mesma revisao.
                    # Com de_pe falso e melhorias, o caminho de
                    # correcao roda e o fechamento para aqui, com o
                    # mesmo motivo.
                    registro["motivo_parada"] = (
                        "revisao final: de_pe falso sem melhorias"
                    )
                elif not revisao_sem_melhorias:
                    registro["motivo_parada"] = (
                        "revisao final: melhorias pendentes sem correcao"
                    )
    except AguardandoMuse as pausa:
        registro["estado"] = "aguardando_muse"
        registro["tarefa_muse"] = pausa.tarefa
        registro["pacote_muse"] = str(pausa.pacote)
        registro["pronto_para_o_dono"] = False
    except base.ErroAdaptador as erro:
        registro["estado"] = "parado_adaptador"
        registro["motivo_parada"] = base.normalizar_texto(str(erro))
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
    diario = diario_mod.DiarioRodada(PASTA_RODADAS)
    resultado = rodar(semente, agentes, diario=diario)
    resultado["modo"] = args.modo
    resultado["avisos"] = avisos
    # Normaliza antes de gravar ou imprimir: substituto isolado
    # vindo de resposta de fora vira U+FFFD e nenhuma gravacao
    # levanta (escape E9, rodada 007).
    resultado = base.normalizar_estrutura(resultado)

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
