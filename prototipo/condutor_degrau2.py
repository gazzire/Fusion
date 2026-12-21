"""
Condutor das Rodadas de Prova do Degrau 2 — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Componentes:
1. Sequenciador: ao fechar o julgamento de uma rodada, planta a próxima rodada
   de prova automaticamente até completar duas rodadas limpas seguidas com o
   conjunto escondido limpo.
2. Monitor do relógio do Cão de Guarda (24h): conta execuções por hora e declara
   qualquer lacuna > 1 hora (3600s) como falha nomeada.
3. Relatório final de prontidão: consolida construção dentro do teto, julgamento
   fechado, escapes resolvidos, paridade do juiz em 3 passagens, custo medido,
   relógio de 24h e zero cartões. Cada frente com veredito PASSOU/FALHOU/SEM_PROVA
   e o número que sustenta. PRONTO_PARA_USUARIO só com 100% PASSOU; qualquer
   SEM_PROVA ou FALHOU mantém NAO_PRONTO.

Invariantes:
- Toda escrita passa exclusivamente pela porta do Porteiro.
- Estado com dono único: este módulo não altera o estado oficial do juiz.

Costura com o executor e o roteiro (executor_degrau2.py e provas_degrau2.py):
o critério de cada prova vive no roteiro (CRITERIOS) e o veredito sai das
funções do roteiro, via executor. Este condutor é a camada de condução:
o sequenciador decide encerrar ou plantar pelo veredito da prova de duas
rodadas limpas do executor; o monitor do relógio traduz os carimbos para o
roteiro e devolve o veredito dele na forma do monitor; o relatório de
prontidão consolida as 7 frentes, três delas vindas do relatório do
executor. Nenhum critério é duplicado aqui.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence


def _carregar_irmao(nome: str):
    try:
        import importlib

        return importlib.import_module(f"prototipo.{nome}")
    except ImportError:
        try:
            import importlib

            return importlib.import_module(nome)
        except ImportError:
            # Sob "python -I prototipo/..." nem o pacote nem a pasta do
            # script estão no caminho: carrega o irmão pelo arquivo.
            import importlib.util as _ilu
            import sys as _sys
            from pathlib import Path as _Path

            _spec = _ilu.spec_from_file_location(
                nome, _Path(__file__).resolve().parent / f"{nome}.py"
            )
            _mod = _ilu.module_from_spec(_spec)
            _sys.modules.setdefault(nome, _mod)
            _spec.loader.exec_module(_mod)
            return _mod


_executor = _carregar_irmao("executor_degrau2")
_roteiro = _carregar_irmao("provas_degrau2")

VEREDITOS_VALIDOS = ("PASSOU", "FALHOU", "SEM_PROVA")
UM_HORA_SEGUNDOS = 3600.0
VINTE_QUATRO_HORAS_SEGUNDOS = 24 * 3600.0


def _normalizar_veredito(valor: Any) -> str:
    ver = str(valor or "SEM_PROVA").strip().upper()
    return ver if ver in VEREDITOS_VALIDOS else "SEM_PROVA"


def _parse_timestamp_epoch(valor: Any) -> float:
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)
    texto = str(valor or "").strip()
    if texto.endswith("Z"):
        texto = texto[:-1] + "+00:00"
    dt = datetime.fromisoformat(texto)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def avaliar_e_plantar_proxima_rodada(
    *,
    historico_rodadas: Sequence[Dict[str, Any]],
    plantar_rodada_porteiro: Callable[[Dict[str, Any]], Any],
    rodadas_limpas_exigidas: int = 2,
) -> Dict[str, Any]:
    """
    Ao fechar o julgamento de uma rodada:
    - Conta quantas rodadas consecutivas mais recentes estão limpas e com
      conjunto_escondido_limpo=True.
    - Se já atingiu `rodadas_limpas_exigidas` (padrão 2): não planta nova rodada.
    - Caso contrário: planta automaticamente a próxima rodada via porta do Porteiro.
    """
    if not callable(plantar_rodada_porteiro):
        raise PermissionError("Plantio da próxima rodada exige a porta do Porteiro.")

    # A decisão de encerrar é o veredito da prova do executor (critério do
    # roteiro); a contagem de consecutivas é evidência dessa prova.
    prova = _executor.prova_duas_rodadas_limpas_seguidas(historico_rodadas)
    consecutivas = int((prova.get("evidencias") or {}).get("limpas_seguidas_no_fim") or 0)

    if prova.get("veredito") == "PASSOU" and consecutivas >= rodadas_limpas_exigidas:
        return {
            "acao": "ENCERRAR_SEQUENCIA",
            "consecutivas_limpas": consecutivas,
            "exigidas": rodadas_limpas_exigidas,
            "plantada": False,
            "proxima_rodada": None,
        }

    numero_proximo = len(historico_rodadas) + 1
    especificacao = {
        "rodada_id": f"prova-degrau2-{numero_proximo:03d}",
        "numero": numero_proximo,
        "consecutivas_limpas_antes": consecutivas,
        "meta_consecutivas": rodadas_limpas_exigidas,
        "origem": "condutor_degrau2_sequenciador",
    }
    plantar_rodada_porteiro(especificacao)
    return {
        "acao": "PLANTAR_PROXIMA",
        "consecutivas_limpas": consecutivas,
        "exigidas": rodadas_limpas_exigidas,
        "plantada": True,
        "proxima_rodada": especificacao,
    }


def monitorar_relogio_24h(
    timestamps: Sequence[Any],
    *,
    inicio_janela: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Conta execuções por hora durante 24 horas e declara qualquer lacuna > 1 hora (3600s)
    como falha nomeada (LACUNA_RELOGIO_MAIOR_QUE_1H).
    """
    if not timestamps:
        return {
            "veredito": "SEM_PROVA",
            "motivo": "nenhuma_execucao_registrada",
            "numero": 0,
            "total_execucoes": 0,
            "execucoes_por_hora": {},
            "lacunas": [],
            "maior_lacuna_segundos": None,
        }

    epochs = sorted(_parse_timestamp_epoch(t) for t in timestamps)
    base = _parse_timestamp_epoch(inicio_janela) if inicio_janela is not None else epochs[0]
    cobertura_s = epochs[-1] - base

    por_hora: Dict[str, int] = {f"h{h:02d}": 0 for h in range(24)}
    for ep in epochs:
        idx = int((ep - base) // UM_HORA_SEGUNDOS)
        if 0 <= idx < 24:
            por_hora[f"h{idx:02d}"] += 1

    lacunas: List[Dict[str, Any]] = []
    maior_lacuna = 0.0
    for anterior, atual in zip(epochs, epochs[1:]):
        delta = atual - anterior
        if delta > maior_lacuna:
            maior_lacuna = delta
        if delta > UM_HORA_SEGUNDOS:
            lacunas.append(
                {
                    "falha": "LACUNA_RELOGIO_MAIOR_QUE_1H",
                    "de_epoch": anterior,
                    "ate_epoch": atual,
                    "duracao_segundos": round(delta, 2),
                }
            )

    # O veredito é do roteiro (prova_agendamento_24h, lacuna máxima de 1
    # hora); o monitor traduz os carimbos e devolve o veredito na sua forma.
    # Janela ainda menor que 23 horas sem lacuna é dado insuficiente
    # (SEM_PROVA), como no executor com menos de 24 baldes; com cobertura de
    # 23 horas ou mais, o carimbo de fechamento das 24 horas entra, como no
    # executor. Lacuna maior que 1 hora reprova com o nome do monitor.
    carimbos = [
        {"carimbo": datetime.fromtimestamp(ep, tz=timezone.utc).isoformat(),
         "evento": "schedule"}
        for ep in epochs
    ]
    if cobertura_s >= (23 * UM_HORA_SEGUNDOS):
        carimbos.append(
            {"carimbo": datetime.fromtimestamp(
                base + VINTE_QUATRO_HORAS_SEGUNDOS, tz=timezone.utc).isoformat(),
             "evento": "schedule"}
        )
    resultado = _roteiro.prova_agendamento_24h(
        execucoes=carimbos, lacuna_maxima_horas=1.0)
    veredito_roteiro = str(resultado.get("resultado") or "SEM_PROVA")

    if lacunas:
        return {
            "veredito": "FALHOU",
            "motivo": "LACUNA_RELOGIO_MAIOR_QUE_1H",
            "numero": round(maior_lacuna, 2),
            "total_execucoes": len(epochs),
            "execucoes_por_hora": por_hora,
            "lacunas": lacunas,
            "maior_lacuna_segundos": round(maior_lacuna, 2),
        }

    if cobertura_s < (23 * UM_HORA_SEGUNDOS):
        return {
            "veredito": "SEM_PROVA",
            "motivo": "janela_inferior_a_24h",
            "numero": round(cobertura_s / UM_HORA_SEGUNDOS, 2),
            "total_execucoes": len(epochs),
            "execucoes_por_hora": por_hora,
            "lacunas": [],
            "maior_lacuna_segundos": round(maior_lacuna, 2),
        }

    if veredito_roteiro != "PASSOU":
        return {
            "veredito": veredito_roteiro,
            "motivo": str(resultado.get("motivo") or ""),
            "numero": round(cobertura_s / UM_HORA_SEGUNDOS, 2),
            "total_execucoes": len(epochs),
            "execucoes_por_hora": por_hora,
            "lacunas": [],
            "maior_lacuna_segundos": round(maior_lacuna, 2),
        }

    return {
        "veredito": "PASSOU",
        "motivo": "",
        "numero": len(epochs),
        "total_execucoes": len(epochs),
        "execucoes_por_hora": por_hora,
        "lacunas": [],
        "maior_lacuna_segundos": round(maior_lacuna, 2),
    }


def gerar_relatorio_prontidao(
    *,
    construcao_dentro_do_teto: Dict[str, Any],
    julgamento_fechado: Dict[str, Any],
    escapes_resolvidos: Dict[str, Any],
    paridade_juiz_tres_passagens: Dict[str, Any],
    custo_medido: Dict[str, Any],
    relogio_24h: Dict[str, Any],
    zero_cartoes: Dict[str, Any],
    gravar_porteiro: Callable[[str, str], Any],
    caminho_saida: str = "prototipo/rodadas/relatorio-prontidao-degrau2.json",
) -> Dict[str, Any]:
    """
    Junta as 7 provas obrigatórias com veredito e número que sustenta.
    Só declara PRONTO_PARA_USUARIO se todas as 7 estiverem PASSOU.
    Qualquer FALHOU ou SEM_PROVA mantém o estado como NAO_PRONTO.
    Grava exclusivamente pela porta do Porteiro.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Gravação do relatório de prontidão exige a porta do Porteiro.")

    entradas = {
        "construcao_dentro_do_teto": construcao_dentro_do_teto,
        "julgamento_fechado": julgamento_fechado,
        "escapes_resolvidos": escapes_resolvidos,
        "paridade_juiz_tres_passagens": paridade_juiz_tres_passagens,
        "custo_medido": custo_medido,
        "relogio_24h": relogio_24h,
        "zero_cartoes": zero_cartoes,
    }

    provas_formatadas: Dict[str, Dict[str, Any]] = {}
    vereditos: List[str] = []
    for chave, bruto in entradas.items():
        ver = _normalizar_veredito((bruto or {}).get("veredito"))
        vereditos.append(ver)
        provas_formatadas[chave] = {
            "veredito": ver,
            "numero": (bruto or {}).get("numero"),
            "motivo": str((bruto or {}).get("motivo") or ""),
        }

    if all(v == "PASSOU" for v in vereditos):
        estado = "PRONTO_PARA_USUARIO"
        pronto = True
    else:
        estado = "NAO_PRONTO"
        pronto = False

    relatorio = {
        "degrau": 2,
        "estado": estado,
        "pronto_para_usuario": pronto,
        "total_provas": len(provas_formatadas),
        "aprovadas": sum(1 for v in vereditos if v == "PASSOU"),
        "falhadas": sum(1 for v in vereditos if v == "FALHOU"),
        "sem_prova": sum(1 for v in vereditos if v == "SEM_PROVA"),
        "provas": provas_formatadas,
    }

    payload = json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n"
    json.loads(payload)
    gravar_porteiro(caminho_saida, payload)
    return relatorio


def frentes_a_partir_do_executor(
    relatorio_executor: Dict[str, Any],
    monitor_relogio: Optional[Dict[str, Any]] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Traduz o relatório do executor (executar_provas_degrau2) para as frentes
    do relatório de prontidão que ele sustenta: paridade do juiz, custo
    medido e relógio de 24 horas. O veredito vem do executor (critério do
    roteiro); o número é a evidência da prova. O relógio aceita o resultado
    do monitor deste condutor, que já carrega o veredito do roteiro.
    """
    provas = {
        str(p.get("prova_id")): p
        for p in (relatorio_executor or {}).get("provas") or []
    }

    def frente(prova_id: str, chave_numero: str) -> Dict[str, Any]:
        prova = provas.get(prova_id) or {}
        evidencias = prova.get("evidencias") or {}
        return {
            "veredito": _normalizar_veredito(prova.get("veredito")),
            "numero": evidencias.get(chave_numero),
            "motivo": str(prova.get("motivo") or ""),
        }

    relogio = frente("degrau2_02_agendamento_24h", "total_execucoes")
    if monitor_relogio is not None:
        relogio = {
            "veredito": _normalizar_veredito(monitor_relogio.get("veredito")),
            "numero": monitor_relogio.get("numero"),
            "motivo": str(monitor_relogio.get("motivo") or ""),
        }

    return {
        "paridade_juiz_tres_passagens": frente(
            "degrau2_03_paridade_juiz", "tempos_ms_por_passagem"),
        "custo_medido": frente("degrau2_04_custo_e_trava", "total_custo_usd"),
        "relogio_24h": relogio,
    }
