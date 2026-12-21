"""Roteiro de provas do Degrau 2 da FUSION. Biblioteca padrão somente, sem rede.

Cada prova tem o critério de aprovação escrito no código (CRITERIOS) e fecha
com PASSOU, FALHOU ou SEM_PROVA, sempre com evidência nomeada:

1. duas rodadas limpas seguidas com conjunto escondido limpo;
2. 24 horas de agendamento com carimbos cobrindo a janela;
3. paridade do juiz em 3 passagens (vereditos, falhas e tempos);
4. custo medido com trava (totais do medidor contra tetos declarados).

SEM_PROVA significa prova ainda não produzida (dado ausente ou insuficiente,
nomeando o que falta); FALHOU significa dado suficiente que reprova no
critério, nomeando a divergência. Nenhuma prova inventa dado: caminho
declarado ausente fecha SEM_PROVA.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PASSOU = "PASSOU"
FALHOU = "FALHOU"
SEM_PROVA = "SEM_PROVA"

RODADAS_LIMPAS_EXIGIDAS = 2
JANELA_AGENDAMENTO_HORAS = 24.0
LACUNA_MAXIMA_PADRAO_HORAS = 2.0
PASSAGENS_EXIGIDAS = 3

CRITERIOS = {
    "duas_rodadas_limpas": (
        "PASSOU somente se as 2 últimas rodadas registradas forem consecutivas e limpas: "
        "veredito aprovado em cada uma e conjunto escondido limpo em cada uma "
        "(veredito aprovado do conjunto, sem falhas, aprovados igual ao total). "
        "FALHOU se houver pelo menos 2 rodadas avaliáveis e uma das 2 últimas estiver "
        "reprovada ou com o conjunto escondido falho, nomeando a rodada. "
        "SEM_PROVA se houver menos de 2 rodadas avaliáveis ou rodadas sem conjunto "
        "escondido conferível, nomeando quantas rodadas limpas faltam."
    ),
    "agendamento_24h": (
        "PASSOU somente se as execuções agendadas tiverem carimbos válidos cobrindo "
        "pelo menos 24 horas do primeiro ao último, com a maior lacuna entre "
        "execuções consecutivas de no máximo a lacuna máxima declarada "
        "(padrão: 2 horas). FALHOU se a cobertura for menor que 24 horas ou se "
        "alguma lacuna passar da máxima, nomeando a lacuna e entre quais carimbos. "
        "SEM_PROVA se não houver execuções ou menos de 2 carimbos válidos."
    ),
    "paridade_juiz_3_passagens": (
        "PASSOU somente se as 3 passagens do juiz estiverem completas e em paridade: em cada "
        "passagem o veredito e as falhas confirmadas coincidem entre serial e "
        "paralelo (ou entre as 3 passagens, na forma simples) e os tempos estão "
        "medidos e presentes. FALHOU se veredito ou falhas divergirem, nomeando "
        "a passagem e o campo. SEM_PROVA se houver menos de 3 passagens ou se "
        "alguma passagem estiver incompleta (veredito, falhas ou tempo ausentes)."
    ),
    "custo_medido_com_trava": (
        "PASSOU somente se a medição estiver completa (sem alerta de medição "
        "ausente e sem registro sem fichas ou sem custo) e os totais medidos "
        "ficarem dentro dos tetos declarados: total de fichas menor ou igual ao "
        "teto de fichas e custo total menor ou igual ao teto de custo. FALHOU se "
        "algum total passar do teto, nomeando o teto, o acumulado e o excesso. "
        "SEM_PROVA se faltar medição, registro ou teto declarado."
    ),
}

_CAMPOS_CARIMBO = ("carimbo", "timestamp", "executado_em", "inicio", "created_at",
                   "createdAt", "started_at", "data", "quando", "instante")
_EVENTOS_AGENDADOS = {"schedule", "agendamento", "agendada", "agendado", "cron"}


def _resultado(prova: str, resultado: str, evidencia: dict, motivo: str) -> dict:
    return {"prova": prova, "resultado": resultado, "criterio": CRITERIOS[prova],
            "motivo": motivo, "evidencia": evidencia}


def _ler_json_caminho(caminho: Any) -> tuple[Any, str | None]:
    """Lê JSON ou JSONL do caminho declarado. Devolve (dados, erro_nomeado)."""
    if caminho is None or not str(caminho).strip():
        return None, "caminho_nao_declarado"
    p = Path(caminho)
    if not p.is_file():
        return None, f"arquivo_ausente:{p.name}"
    try:
        texto = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, f"arquivo_ilegivel:{p.name}"
    if p.suffix == ".jsonl":
        dados = []
        for linha in texto.splitlines():
            if linha.strip():
                try:
                    dados.append(json.loads(linha))
                except ValueError:
                    return None, f"jsonl_ilegivel:{p.name}"
        return dados, None
    try:
        return json.loads(texto), None
    except ValueError:
        return None, f"json_ilegivel:{p.name}"


def _numero(valor: Any) -> float | None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    numero = float(valor)
    return numero if math.isfinite(numero) else None


# ---------------------------------------------------------------- prova 1

def _extrair_rodadas(dados: Any) -> tuple[list, dict]:
    """Aceita lista de rodadas, estado do motor (rodadas lista) e estado do
    ciclo (rodadas contador, ultima_rodada e rodadas_limpas_seguidas)."""
    extra: dict = {}
    if isinstance(dados, list):
        return [r for r in dados if isinstance(r, dict)], extra
    if not isinstance(dados, dict):
        return [], extra
    rodadas = dados.get("rodadas")
    if isinstance(rodadas, list):
        return [r for r in rodadas if isinstance(r, dict)], extra
    if isinstance(rodadas, int) and not isinstance(rodadas, bool):
        extra["total_declarado"] = rodadas
    limpas = dados.get("rodadas_limpas_seguidas", dados.get("limpas_seguidas"))
    if isinstance(limpas, int) and not isinstance(limpas, bool):
        extra["limpas_seguidas_declaradas"] = limpas
    ultima = dados.get("ultima_rodada")
    if isinstance(ultima, dict):
        return [ultima], extra
    return [], extra


def _conjunto_limpo(rodada: dict) -> bool | None:
    """True limpo, False falho, None sem conjunto conferível."""
    conjunto = rodada.get("conjunto_escondido")
    if isinstance(conjunto, dict):
        veredito = str(conjunto.get("veredito") or "").strip().lower()
        falhas = conjunto.get("falhas")
        if veredito in ("reprovado", "falhou", "reprovada"):
            return False
        if isinstance(falhas, list) and falhas:
            return False
        total, aprovados = _numero(conjunto.get("total")), _numero(conjunto.get("aprovados"))
        if total is not None and aprovados is not None:
            if total <= 0:
                return None
            return aprovados == total
        if veredito in ("aprovado", "passou", "aprovada"):
            return True
        if veredito in ("sem_prova", "sem prova"):
            return None
        return None
    if isinstance(conjunto, str):
        texto = conjunto.strip().lower()
        if any(trecho in texto for trecho in ("nao rodado", "não rodado", "ausente", "sem_prova", "sem prova")):
            return None
        if texto in ("aprovado", "limpo", "passou"):
            return True
        if texto in ("reprovado", "falhou"):
            return False
        return None
    if isinstance(conjunto, list):
        return True if conjunto else None
    return None


def _avaliar_rodada(rodada: dict) -> tuple[bool | None, dict]:
    """True limpa, False reprovada, None inconclusiva (sem_prova ou sem conjunto)."""
    veredito = str(rodada.get("veredito") or "").strip().lower()
    limpa = rodada.get("limpa")
    escapes = _numero(rodada.get("escapes"))
    conjunto = _conjunto_limpo(rodada)
    detalhe = {"numero": rodada.get("numero"), "veredito": veredito or None,
               "limpa": limpa if isinstance(limpa, bool) else None,
               "conjunto_limpo": conjunto, "escapes": escapes}
    if veredito in ("sem_prova", "sem prova"):
        return None, detalhe
    if escapes is not None and escapes > 0:
        return False, detalhe
    if veredito in ("reprovado", "falhou", "reprovada") or limpa is False:
        return False, detalhe
    if conjunto is False:
        return False, detalhe
    if veredito in ("aprovado", "passou", "aprovada") and conjunto is True:
        return True, detalhe
    if limpa is True and conjunto is True:
        return True, detalhe
    return None, detalhe


def prova_duas_rodadas_limpas(rodadas: Any = None, caminho_estado: Any = None) -> dict:
    prova = "duas_rodadas_limpas"
    dados, erro = (rodadas, None) if rodadas is not None else _ler_json_caminho(caminho_estado)
    if erro is not None:
        return _resultado(prova, SEM_PROVA,
                          {"total_rodadas": 0, "faltam": RODADAS_LIMPAS_EXIGIDAS, "fonte": str(caminho_estado)},
                          f"sem rodadas reais para conferir ({erro}); faltam {RODADAS_LIMPAS_EXIGIDAS} rodadas limpas seguidas")
    lista, extra = _extrair_rodadas(dados)
    avaliadas = [_avaliar_rodada(r) for r in lista]
    avaliaveis = [a for a, _ in avaliadas if a is not None]
    limpas_no_fim = 0
    for avaliacao, _ in reversed(avaliadas):
        if avaliacao is True:
            limpas_no_fim += 1
        else:
            break
    faltam = max(0, RODADAS_LIMPAS_EXIGIDAS - limpas_no_fim)
    evidencia = {"total_rodadas": extra.get("total_declarado", len(lista)),
                 "rodadas_registradas": len(lista), "avaliaveis": len(avaliaveis),
                 "limpas_seguidas_no_fim": limpas_no_fim, "faltam": faltam,
                 "ultimas_duas": [d for _, d in avaliadas[-2:]], **extra}
    if len(lista) >= RODADAS_LIMPAS_EXIGIDAS and all(a is True for a, _ in avaliadas[-2:]):
        return _resultado(prova, PASSOU, evidencia,
                          "as 2 últimas rodadas fecharam limpas seguidas, com conjunto escondido limpo nas duas")
    if len(avaliaveis) >= RODADAS_LIMPAS_EXIGIDAS:
        culpadas = [d for a, d in avaliadas[-2:] if a is False]
        if culpadas:
            nomes = ", ".join(f"rodada {d['numero']}" for d in culpadas)
            return _resultado(prova, FALHOU, evidencia,
                              f"as 2 últimas rodadas não estão limpas: {nomes} reprovada(s) ou com conjunto falho; faltam {faltam} limpa(s) seguida(s)")
    return _resultado(prova, SEM_PROVA, evidencia,
                      f"rodadas reais suficientes ainda não existem: {len(avaliaveis)} avaliável(is) de {len(lista)} registrada(s); faltam {faltam} rodada(s) limpa(s) seguida(s)")


# ---------------------------------------------------------------- prova 2

def _carimbo_de(item: Any) -> datetime | None:
    bruto: Any = None
    if isinstance(item, str):
        bruto = item
    elif isinstance(item, (int, float)) and not isinstance(item, bool):
        bruto = item
    elif isinstance(item, dict):
        for campo in _CAMPOS_CARIMBO:
            if item.get(campo) is not None:
                bruto = item[campo]
                break
    if isinstance(bruto, (int, float)) and not isinstance(bruto, bool):
        try:
            return datetime.fromtimestamp(float(bruto), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(bruto, str) or not bruto.strip():
        return None
    texto = bruto.strip().replace("Z", "+00:00")
    try:
        instante = datetime.fromisoformat(texto)
    except ValueError:
        return None
    return instante if instante.tzinfo is not None else instante.replace(tzinfo=timezone.utc)


def _eh_agendada(item: Any) -> bool:
    if not isinstance(item, dict):
        return True
    for campo in ("evento", "event", "gatilho", "origem", "tipo"):
        valor = item.get(campo)
        if isinstance(valor, str) and valor.strip():
            return valor.strip().lower() in _EVENTOS_AGENDADOS
    return True


def prova_agendamento_24h(execucoes: Any = None, caminho: Any = None,
                          lacuna_maxima_horas: float = LACUNA_MAXIMA_PADRAO_HORAS) -> dict:
    prova = "agendamento_24h"
    dados, erro = (execucoes, None) if execucoes is not None else _ler_json_caminho(caminho)
    if erro is not None:
        return _resultado(prova, SEM_PROVA, {"total_execucoes": 0, "fonte": str(caminho)},
                          f"sem dados de agendamento para conferir ({erro})")
    if isinstance(dados, dict):
        for chave in ("execucoes", "runs", "agendamentos", "registros"):
            if isinstance(dados.get(chave), list):
                dados = dados[chave]
                break
    itens = dados if isinstance(dados, list) else []
    agendadas = [i for i in itens if _eh_agendada(i)]
    carimbos = sorted(c for c in (_carimbo_de(i) for i in agendadas) if c is not None)
    evidencia = {"total_execucoes": len(itens), "agendadas": len(agendadas),
                 "carimbos_validos": len(carimbos), "lacuna_maxima_horas": lacuna_maxima_horas}
    if len(carimbos) < 2:
        return _resultado(prova, SEM_PROVA, evidencia,
                          f"carimbos válidos insuficientes para provar 24 horas: {len(carimbos)} de pelo menos 2")
    cobertura = (carimbos[-1] - carimbos[0]).total_seconds() / 3600.0
    lacunas = [((b - a).total_seconds() / 3600.0, a, b) for a, b in zip(carimbos, carimbos[1:])]
    maior, de, ate = max(lacunas, key=lambda x: x[0])
    evidencia.update({"inicio": carimbos[0].isoformat(), "fim": carimbos[-1].isoformat(),
                      "cobertura_horas": round(cobertura, 3), "maior_lacuna_horas": round(maior, 3),
                      "lacuna_entre": [de.isoformat(), ate.isoformat()],
                      "faltam_horas": round(max(0.0, JANELA_AGENDAMENTO_HORAS - cobertura), 3)})
    if cobertura < JANELA_AGENDAMENTO_HORAS:
        return _resultado(prova, FALHOU, evidencia,
                          f"cobertura de {cobertura:.2f} horas, menor que as 24 horas exigidas; faltam {evidencia['faltam_horas']} horas")
    if maior > lacuna_maxima_horas:
        return _resultado(prova, FALHOU, evidencia,
                          f"lacuna de {maior:.2f} horas entre {de.isoformat()} e {ate.isoformat()}, acima da máxima de {lacuna_maxima_horas} horas")
    return _resultado(prova, PASSOU, evidencia,
                      f"agendamento cobriu {cobertura:.2f} horas com maior lacuna de {maior:.2f} horas")


# ---------------------------------------------------------------- prova 3

def _lado(valor: Any) -> dict | None:
    if not isinstance(valor, dict):
        return None
    veredito = valor.get("veredito")
    falhas = valor.get("falhas_confirmadas", valor.get("falhas"))
    tempo = _numero(valor.get("tempo_ms", valor.get("tempo")))
    if not isinstance(veredito, str) or not veredito.strip():
        return None
    if not isinstance(falhas, list) or not all(isinstance(f, str) for f in falhas):
        return None
    if tempo is None or tempo < 0:
        return None
    return {"veredito": veredito.strip().lower(), "falhas": sorted(falhas),
            "tempo_ms": tempo, "construcao": valor.get("construcao")}


def prova_paridade_juiz_3_passagens(passagens: Any = None, caminho: Any = None) -> dict:
    prova = "paridade_juiz_3_passagens"
    dados, erro = (passagens, None) if passagens is not None else _ler_json_caminho(caminho)
    if erro is not None:
        return _resultado(prova, SEM_PROVA, {"passagens": 0, "fonte": str(caminho)},
                          f"sem passagens do juiz para conferir ({erro}); faltam {PASSAGENS_EXIGIDAS} passagens")
    if isinstance(dados, dict) and isinstance(dados.get("passagens"), list):
        dados = dados["passagens"]
    lista = dados if isinstance(dados, list) else []
    comparadas, divergencias, incompletas = [], [], []
    simples: list[dict] = []
    for indice, passagem in enumerate(lista, start=1):
        serial = paralelo = None
        if isinstance(passagem, dict) and ("serial" in passagem or "paralelo" in passagem):
            serial, paralelo = _lado(passagem.get("serial")), _lado(passagem.get("paralelo"))
        elif isinstance(passagem, (list, tuple)) and len(passagem) == 2:
            serial, paralelo = _lado(passagem[0]), _lado(passagem[1])
        elif isinstance(passagem, dict):
            lado = _lado(passagem)
            if lado is None:
                incompletas.append(indice)
            else:
                simples.append(lado)
                comparadas.append({"passagem": indice, "forma": "simples", **lado})
            continue
        else:
            incompletas.append(indice)
            continue
        if serial is None or paralelo is None:
            incompletas.append(indice)
            continue
        divs = []
        if serial["construcao"] is not None and paralelo["construcao"] is not None \
                and serial["construcao"] != paralelo["construcao"]:
            divs.append("construcao_diferente")
        if serial["veredito"] != paralelo["veredito"]:
            divs.append(f"veredito_diferente:{serial['veredito']}!={paralelo['veredito']}")
        if serial["falhas"] != paralelo["falhas"]:
            divs.append(f"falhas_diferentes:{serial['falhas']}!={paralelo['falhas']}")
        comparadas.append({"passagem": indice, "forma": "serial_paralelo", "paridade": not divs,
                           "divergencias": divs, "tempo_serial_ms": serial["tempo_ms"],
                           "tempo_paralelo_ms": paralelo["tempo_ms"],
                           "veredito": serial["veredito"], "falhas": serial["falhas"]})
        divergencias.extend(f"passagem {indice}: {d}" for d in divs)
    if simples and len(simples) == len(lista):
        base = simples[0]
        for indice, lado in enumerate(simples[1:], start=2):
            if lado["veredito"] != base["veredito"]:
                divergencias.append(f"passagem {indice}: veredito_diferente:{lado['veredito']}!={base['veredito']}")
            if lado["falhas"] != base["falhas"]:
                divergencias.append(f"passagem {indice}: falhas_diferentes:{lado['falhas']}!={base['falhas']}")
            if base["construcao"] is not None and lado["construcao"] is not None \
                    and lado["construcao"] != base["construcao"]:
                divergencias.append(f"passagem {indice}: construcao_diferente")
    completas = len(comparadas)
    evidencia = {"passagens_declaradas": len(lista), "passagens_completas": completas,
                 "passagens_incompletas": incompletas, "comparadas": comparadas,
                 "divergencias": divergencias,
                 "tempos_ms": [c.get("tempo_ms", c.get("tempo_paralelo_ms")) for c in comparadas]}
    if completas < PASSAGENS_EXIGIDAS or incompletas:
        faltam = max(0, PASSAGENS_EXIGIDAS - completas)
        detalhe = f" passagens incompletas: {incompletas}." if incompletas else ""
        return _resultado(prova, SEM_PROVA, evidencia,
                          f"passagens completas insuficientes: {completas} de {PASSAGENS_EXIGIDAS}; faltam {faltam}.{detalhe}")
    if divergencias:
        return _resultado(prova, FALHOU, evidencia,
                          "paridade reprovada: " + "; ".join(divergencias))
    return _resultado(prova, PASSOU, evidencia,
                      "3 passagens em paridade: mesmos vereditos e mesmas falhas, tempos medidos nas três")


# ---------------------------------------------------------------- prova 4

def prova_custo_medido_com_trava(medidor: Any = None, caminho: Any = None,
                                 teto_fichas: Any = None, teto_custo_usd: Any = None) -> dict:
    prova = "custo_medido_com_trava"
    dados, erro = (medidor, None) if medidor is not None else _ler_json_caminho(caminho)
    if erro is not None:
        return _resultado(prova, SEM_PROVA, {"fonte": str(caminho)},
                          f"sem medição de custo para conferir ({erro})")
    if isinstance(dados, dict) and isinstance(dados.get("resumo"), dict):
        dados = dados["resumo"]
    if not isinstance(dados, dict):
        return _resultado(prova, SEM_PROVA, {}, "medidor ausente ou em forma não interpretável")
    registros = dados.get("registros") if isinstance(dados.get("registros"), list) else []
    total_fichas = _numero(dados.get("total_fichas"))
    total_custo = _numero(dados.get("total_custo_usd", dados.get("total_custo")))
    if total_fichas is None and registros:
        partes = [_numero(r.get("fichas_total")) for r in registros if isinstance(r, dict)]
        total_fichas = sum(p for p in partes if p is not None) if partes and all(p is not None for p in partes) else None
    if total_custo is None and registros:
        partes = [_numero(r.get("custo_usd")) for r in registros if isinstance(r, dict)]
        total_custo = sum(p for p in partes if p is not None) if partes and all(p is not None for p in partes) else None
    teto_f = _numero(teto_fichas) if teto_fichas is not None else _numero(dados.get("teto_fichas"))
    teto_c = _numero(teto_custo_usd) if teto_custo_usd is not None else _numero(dados.get("teto_custo_usd", dados.get("teto_custo")))
    alertas = dados.get("alertas") if isinstance(dados.get("alertas"), list) else []
    sem_medicao = [r for r in registros if isinstance(r, dict) and (
        r.get("status") == "medicao_ausente" or _numero(r.get("fichas_total")) is None
        or _numero(r.get("custo_usd")) is None)]
    completa = dados.get("medicao_completa")
    if completa is None:
        completa = not alertas and not sem_medicao and bool(registros or total_fichas is not None)
    evidencia = {"total_fichas": total_fichas, "total_custo_usd": total_custo,
                 "teto_fichas": teto_f, "teto_custo_usd": teto_c,
                 "total_chamadas": dados.get("total_chamadas", len(registros)),
                 "medicao_completa": bool(completa), "alertas": alertas,
                 "registros_sem_medicao": len(sem_medicao)}
    if total_fichas is None or total_custo is None:
        return _resultado(prova, SEM_PROVA, evidencia,
                          "medição ausente: totais de fichas ou de custo não medidos")
    if not completa or alertas or sem_medicao:
        return _resultado(prova, SEM_PROVA, evidencia,
                          f"medição incompleta: {len(alertas)} alerta(s) e {len(sem_medicao)} registro(s) sem medição")
    if teto_f is None or teto_c is None:
        faltantes = [n for n, v in (("teto_fichas", teto_f), ("teto_custo_usd", teto_c)) if v is None]
        return _resultado(prova, SEM_PROVA, evidencia,
                          f"trava sem teto declarado: falta {', '.join(faltantes)}")
    estouros = []
    if total_fichas > teto_f:
        estouros.append(f"fichas: acumulado {total_fichas:g} acima do teto {teto_f:g} (excesso {total_fichas - teto_f:g})")
    if total_custo > teto_c:
        estouros.append(f"custo_usd: acumulado {total_custo:g} acima do teto {teto_c:g} (excesso {total_custo - teto_c:g})")
    if estouros:
        return _resultado(prova, FALHOU, evidencia,
                          "teto excedido, a trava deveria ter parado: " + "; ".join(estouros))
    return _resultado(prova, PASSOU, evidencia,
                      f"custo medido dentro da trava: {total_fichas:g} fichas de {teto_f:g} e custo {total_custo:g} de {teto_c:g}")


# ---------------------------------------------------------------- roteiro

def _padrao(nome: str) -> Path:
    return Path(__file__).resolve().parent / "rodadas" / nome


def executar_provas_degrau2(rodadas: Any = None, caminho_estado: Any = None,
                            execucoes: Any = None, caminho_agendamento: Any = None,
                            passagens: Any = None, caminho_paridade: Any = None,
                            medidor: Any = None, caminho_custo: Any = None,
                            teto_fichas: Any = None, teto_custo_usd: Any = None,
                            lacuna_maxima_horas: float = LACUNA_MAXIMA_PADRAO_HORAS) -> dict:
    provas = [
        prova_duas_rodadas_limpas(rodadas, caminho_estado if caminho_estado is not None else _padrao("estado.json")),
        prova_agendamento_24h(execucoes, caminho_agendamento if caminho_agendamento is not None else _padrao("agendamento-24h.json"),
                              lacuna_maxima_horas=lacuna_maxima_horas),
        prova_paridade_juiz_3_passagens(passagens, caminho_paridade if caminho_paridade is not None else _padrao("paridade-juiz.json")),
        prova_custo_medido_com_trava(medidor, caminho_custo if caminho_custo is not None else _padrao("custo-medido.json"),
                                     teto_fichas=teto_fichas, teto_custo_usd=teto_custo_usd),
    ]
    contagem = {r: sum(1 for p in provas if p["resultado"] == r) for r in (PASSOU, FALHOU, SEM_PROVA)}
    degrau2 = PASSOU if contagem[PASSOU] == len(provas) else FALHOU if contagem[FALHOU] else SEM_PROVA
    return {"degrau2": degrau2, "contagem": contagem, "provas": provas}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Roteiro de provas do Degrau 2 da FUSION")
    parser.add_argument("--estado", default=None, help="caminho do estado ou registro de rodadas")
    parser.add_argument("--agendamento", default=None, help="caminho das execuções agendadas (JSON)")
    parser.add_argument("--paridade", default=None, help="caminho das 3 passagens do juiz (JSON)")
    parser.add_argument("--custo", default=None, help="caminho do resumo do medidor de custo (JSON)")
    parser.add_argument("--teto-fichas", type=float, default=None)
    parser.add_argument("--teto-custo-usd", type=float, default=None)
    parser.add_argument("--lacuna-maxima-horas", type=float, default=LACUNA_MAXIMA_PADRAO_HORAS)
    parser.add_argument("--json", action="store_true", help="imprime o resultado completo em JSON")
    args = parser.parse_args(argv)
    resultado = executar_provas_degrau2(
        caminho_estado=args.estado, caminho_agendamento=args.agendamento,
        caminho_paridade=args.paridade, caminho_custo=args.custo,
        teto_fichas=args.teto_fichas, teto_custo_usd=args.teto_custo_usd,
        lacuna_maxima_horas=args.lacuna_maxima_horas)
    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        for p in resultado["provas"]:
            print(f"{p['resultado']}: {p['prova']} | {p['motivo']}")
        print(f"Degrau 2: {resultado['degrau2']} | {resultado['contagem']}")
    return 0 if resultado["degrau2"] == PASSOU else 1 if resultado["degrau2"] == FALHOU else 2


if __name__ == "__main__":
    sys.exit(main())
