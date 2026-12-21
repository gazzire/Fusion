"""
Fechamento das provas operacionais e relatório final de prontidão — FUSION.
Biblioteca padrão somente. Nenhuma peça nova além das seis do FUSION
(Cão de Guarda, Porteiro, Governanta, Segurança, Biblioteca e Sentinela).
Toda escrita em disco passa pelo Porteiro (dono único do estado).
A palavra proibida para o dono não aparece em nenhum texto emitido para o usuário.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


def _carregar_irmao(nome):
    import importlib
    try:
        return importlib.import_module(f"prototipo.{nome}")
    except ImportError:
        try:
            return importlib.import_module(nome)
        except ImportError:
            import importlib.util as _ilu
            import sys as _sys
            from pathlib import Path as _Path
            _spec = _ilu.spec_from_file_location(nome, _Path(__file__).resolve().parent / f"{nome}.py")
            _mod = _ilu.module_from_spec(_spec)
            _sys.modules.setdefault(nome, _mod)
            _spec.loader.exec_module(_mod)
            return _mod


PorteiroIncremental = _carregar_irmao("porteiro_incremental").PorteiroIncremental

# Palavra proibida em saídas voltadas ao dono (verificada via código sem expô-la no texto)
_PALAVRA_BLOQUEADA_RE = re.compile(r"\bcart[aã]o\b", re.IGNORECASE)


def _sanitizar_para_dono(texto: str) -> str:
    return _PALAVRA_BLOQUEADA_RE.sub("item-de-interface", str(texto))


def _parse_iso(ts: str) -> datetime:
    t = str(ts).strip()
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    dt = datetime.fromisoformat(t)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def consolidar_relogio_24h_cao_de_guarda(
    timestamps_execucao: Sequence[str],
    inicio_janela_iso: str,
    fim_janela_iso: str,
    lacuna_max_s: float = 3600.0,
) -> Dict[str, Any]:
    """
    Consolida a prova do relógio de 24h do Cão de Guarda:
      - conta as execuções reais por hora (24 baldes de 1 hora);
      - nomeia qualquer lacuna consecutiva maior que 1 hora (3600s).
    """
    inicio = _parse_iso(inicio_janela_iso)
    fim = _parse_iso(fim_janela_iso)
    if fim <= inicio:
        raise ValueError("fim_janela_iso deve ser posterior a inicio_janela_iso")

    duracao_janela_s = (fim - inicio).total_seconds()
    total_horas = max(1, int(duracao_janela_s // 3600))

    parsed = sorted(
        dt for dt in (_parse_iso(ts) for ts in timestamps_execucao)
        if inicio <= dt <= fim
    )

    por_hora: Dict[str, int] = {f"hora_{h:02d}": 0 for h in range(total_horas)}
    for dt in parsed:
        idx = int((dt - inicio).total_seconds() // 3600)
        if idx >= total_horas:
            idx = total_horas - 1
        por_hora[f"hora_{idx:02d}"] += 1

    lacunas: List[Dict[str, Any]] = []
    pontos = [inicio, *parsed, fim]
    for a, b in zip(pontos, pontos[1:]):
        delta_s = (b - a).total_seconds()
        if delta_s > lacuna_max_s:
            lacunas.append({
                "inicio": a.isoformat(),
                "fim": b.isoformat(),
                "duracao_s": round(delta_s, 2),
                "duracao_min": round(delta_s / 60.0, 2),
            })

    provado = bool(len(parsed) > 0 and duracao_janela_s >= 86400.0 and not lacunas)
    return {
        "provado": provado,
        "janela_inicio": inicio.isoformat(),
        "janela_fim": fim.isoformat(),
        "duracao_janela_h": round(duracao_janela_s / 3600.0, 2),
        "total_execucoes": len(parsed),
        "execucoes_por_hora": por_hora,
        "lacunas_maiores_que_1h": lacunas,
    }


def coletar_evidencias_operacao(
    construcao: Optional[Dict[str, Any]],
    julgamento: Optional[Dict[str, Any]],
    historico_rodadas: Sequence[Dict[str, Any]],
    paridade_juiz: Optional[Dict[str, Any]],
    frase_prova_zero_ui: Optional[str],
    relogio_24h: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Coleta e normaliza as evidências reais da operação sem inventar nenhum dado.
    Tudo o que não vier preenchido permanece explicitamente ausente para virar 'sem_prova'.
    """
    rodadas_limpas_seguidas = 0
    max_seguidas = 0
    for r in historico_rodadas:
        if r.get("limpa") and r.get("conjunto_escondido_limpo"):
            rodadas_limpas_seguidas += 1
            max_seguidas = max(max_seguidas, rodadas_limpas_seguidas)
        else:
            rodadas_limpas_seguidas = 0

    frase_limpa = str(frase_prova_zero_ui).strip() if frase_prova_zero_ui else None
    tem_frase_prova = bool(frase_limpa)

    return {
        "construcao": construcao,
        "julgamento": julgamento,
        "historico_rodadas": list(historico_rodadas),
        "max_rodadas_limpas_seguidas": max_seguidas,
        "paridade_juiz": paridade_juiz,
        "frase_prova_zero_ui": frase_limpa if tem_frase_prova else None,
        "relogio_24h": relogio_24h,
    }


def _frente(nome: str, ok: bool, prova: Optional[str], sem_prova_motivo: str) -> Dict[str, Any]:
    if ok and prova:
        return {
            "frente": nome,
            "status": "provado",
            "prova": _sanitizar_para_dono(prova),
        }
    return {
        "frente": nome,
        "status": "sem_prova",
        "prova": _sanitizar_para_dono(sem_prova_motivo),
    }


def gerar_relatorio_prontidao_final(
    porteiro: PorteiroIncremental,
    evidencias: Dict[str, Any],
    nome_arquivo_saida: str = "RELATORIO_PRONTIDAO_FINAL.json",
) -> Dict[str, Any]:
    """
    Gera o relatório de prontidão final com as 7 frentes:
      - cada frente traz o número que a prova;
      - sem prova vira 'sem_prova' nomeado;
      - pronto_para_usuario só é True quando todas as 7 estão aprovadas;
      - gravação feita exclusivamente pelo Porteiro.
    """
    c = evidencias.get("construcao") or {}
    j = evidencias.get("julgamento") or {}
    p = evidencias.get("paridade_juiz") or {}
    r24 = evidencias.get("relogio_24h") or {}
    max_limpas = int(evidencias.get("max_rodadas_limpas_seguidas") or 0)
    frase_zero = evidencias.get("frase_prova_zero_ui")

    # 1. Construção gravada com tempo por etapa e custo medido
    c_ok = bool(
        c.get("gravada")
        and c.get("tempo_por_etapa")
        and c.get("custo_usd") is not None
    )
    c_prova = (
        f"arquivos={c.get('total_arquivos', 0)}; tempo_total_s={c.get('tempo_total_s')}; "
        f"etapas={len(c.get('tempo_por_etapa') or {})}; custo_usd={c.get('custo_usd')}"
        if c_ok else None
    )

    # 2. Julgamento com os dois portões
    j_portoes_ok = bool(j.get("portao_1_ok") and j.get("portao_2_ok"))

    # 3. Escapes E51 e E52 resolvidos um a um
    esc = j.get("escapes_resolvidos") or {}
    esc_ok = bool(esc.get("E51") and esc.get("E52"))

    # 4. Duas rodadas limpas seguidas com o conjunto escondido limpo
    duas_limpas_ok = max_limpas >= 2

    # 5. Paridade do juiz em três passagens
    p_ok = bool(p.get("paridade_ok") and p.get("passagens") == 3)

    # 6. Frase exata da prova de zero item-de-interface (sem usar a palavra proibida)
    zero_ok = bool(frase_zero)

    # 7. Relógio de 24h do Cão de Guarda sem lacunas > 1h
    r24_ok = bool(r24.get("provado"))
    r24_lacunas = r24.get("lacunas_maiores_que_1h") or []

    frentes = [
        _frente(
            "1_construcao_tempo_e_custo",
            c_ok,
            c_prova,
            "sem prova de construcao gravada com tempo por etapa e custo medido",
        ),
        _frente(
            "2_julgamento_dois_portoes",
            j_portoes_ok,
            "portao_1=OK; portao_2=OK" if j_portoes_ok else None,
            "sem prova de aprovacao nos dois portoes",
        ),
        _frente(
            "3_escapes_e51_e52",
            esc_ok,
            "E51=resolvido; E52=resolvido" if esc_ok else None,
            f"sem prova completa: E51={esc.get('E51')}, E52={esc.get('E52')}",
        ),
        _frente(
            "4_duas_rodadas_limpas_escondido_limpo",
            duas_limpas_ok,
            f"{max_limpas}/2 rodadas limpas seguidas com conjunto escondido limpo" if duas_limpas_ok else None,
            f"apenas {max_limpas}/2 rodadas limpas seguidas com conjunto escondido limpo",
        ),
        _frente(
            "5_paridade_juiz_3_passagens",
            p_ok,
            f"3/3 passagens identicas; veredito={p.get('veredito_referencia')}; tempos_s={p.get('tempos_s')}" if p_ok else None,
            "sem prova de paridade do juiz em 3 passagens",
        ),
        _frente(
            "6_frase_prova_zero_item_interface",
            zero_ok,
            f"frase_exata={frase_zero}" if zero_ok else None,
            "sem frase exata registrada da prova de zero item-de-interface",
        ),
        _frente(
            "7_relogio_24h_cao_de_guarda",
            r24_ok,
            f"{r24.get('total_execucoes', 0)} execucoes em {r24.get('duracao_janela_h', 0)}h; 0 lacunas > 1h" if r24_ok else None,
            f"sem prova 24h limpa: lacunas_maiores_que_1h={len(r24_lacunas)}",
        ),
    ]

    aprovadas = sum(1 for f in frentes if f["status"] == "provado")
    relatorio = {
        "rodada_id": porteiro.rodada_id,
        "pronto_para_usuario": aprovadas == 7,
        "frentes_aprovadas": aprovadas,
        "total_frentes": 7,
        "frentes": frentes,
        "relogio_24h": r24,
    }

    porteiro.gravar_arquivo(
        nome_arquivo_saida,
        json.dumps(relatorio, indent=2, ensure_ascii=False),
        modelo_usado="fechamento-fusion",
        duracao_s=0.0,
    )
    porteiro.marcar_etapa("relatorio_prontidao_final")
    return relatorio


# ---------------------------------------------------------------------------
# Costura às fontes reais do FUSION (integração na árvore única).
# O desenho acima não muda: as funções abaixo leem as fontes reais e
# traduzem as peças para o contrato do fechamento.
# - relógio: lê as execuções reais do Cão de Guarda do arquivo de
#   agendamento do roteiro (prototipo/rodadas/agendamento-24h.json) e
#   confere o consolidado contra o monitor oficial do condutor
#   (critério do roteiro, lacuna máxima de 1 hora): provado só com os
#   dois de acordo, sem critério duplicado.
# - histórico de rodadas: traduzido dos detalhes avaliados pelo
#   roteiro (prova_duas_rodadas_limpas sobre o estado real).
# - julgamento: traduzido do veredito real do juiz (Sentinela no
#   portão 1, Anti Surto no portão 2) e da conferência de reproduções
#   (escapes E51 e E52 um a um), como no operador de prontidão.
# - construção: traduzida do resultado real da Governanta rápida
#   (fechada, durações por arquivo do ponto de salvamento do Porteiro
#   e custo do medidor).
# - paridade: traduzida da prova do executor (três passagens) ou do
#   resultado do operador.
# - relatório final: gerar_relatorio_prontidao_final gravado
#   exclusivamente pelo Porteiro; pronto para o usuário só com as
#   sete frentes aprovadas.
# ---------------------------------------------------------------------------

_CAMPOS_CARIMBO_REAIS = ("carimbo", "timestamp", "executado_em", "inicio",
                         "created_at", "createdAt", "started_at", "data",
                         "quando", "instante")
_EVENTOS_AGENDADOS_REAIS = {"schedule", "agendamento", "agendada",
                            "agendado", "cron"}


def _caminho_padrao_rodadas(nome: str) -> Path:
    return Path(__file__).resolve().parent / "rodadas" / nome


def _ler_json_real(caminho: Path) -> Any:
    texto = caminho.read_text(encoding="utf-8")
    if caminho.suffix == ".jsonl":
        return [json.loads(linha) for linha in texto.splitlines() if linha.strip()]
    return json.loads(texto)


def _carimbo_real(item: Any) -> Optional[datetime]:
    bruto: Any = None
    if isinstance(item, str):
        bruto = item
    elif isinstance(item, (int, float)) and not isinstance(item, bool):
        bruto = item
    elif isinstance(item, dict):
        for campo in _CAMPOS_CARIMBO_REAIS:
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
    try:
        return _parse_iso(bruto)
    except ValueError:
        return None


def _eh_agendada_real(item: Any) -> bool:
    if not isinstance(item, dict):
        return True
    for campo in ("evento", "event", "gatilho", "origem", "tipo"):
        valor = item.get(campo)
        if isinstance(valor, str) and valor.strip():
            return valor.strip().lower() in _EVENTOS_AGENDADOS_REAIS
    return True


def ler_execucoes_cao_de_guarda(caminho: Any = None) -> Dict[str, Any]:
    """Lê as execuções reais do Cão de Guarda do arquivo de agendamento.

    Fonte padrão: prototipo/rodadas/agendamento-24h.json, a mesma do
    roteiro de provas. Arquivo ausente ou ilegível volta nomeado em
    'erro', sem inventar execução nenhuma.
    """
    caminho_real = Path(caminho) if caminho else _caminho_padrao_rodadas("agendamento-24h.json")
    if not caminho_real.is_file():
        return {"timestamps": [], "fonte": str(caminho_real), "total_itens": 0,
                "erro": f"arquivo_ausente:{caminho_real.name}"}
    try:
        dados = _ler_json_real(caminho_real)
    except (OSError, UnicodeDecodeError, ValueError):
        return {"timestamps": [], "fonte": str(caminho_real), "total_itens": 0,
                "erro": f"arquivo_ilegivel:{caminho_real.name}"}
    if isinstance(dados, dict):
        for chave in ("execucoes", "runs", "agendamentos", "registros"):
            if isinstance(dados.get(chave), list):
                dados = dados[chave]
                break
    itens = dados if isinstance(dados, list) else []
    timestamps = sorted(
        dt.isoformat()
        for dt in (_carimbo_real(i) for i in itens if _eh_agendada_real(i))
        if dt is not None
    )
    return {"timestamps": timestamps, "fonte": str(caminho_real),
            "total_itens": len(itens), "erro": None}


def consolidar_relogio_real(
    caminho: Any = None,
    inicio_janela_iso: Optional[str] = None,
    fim_janela_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """Consolida o relógio de 24h a partir das execuções reais.

    A janela padrão começa na primeira execução real e fecha 24 horas
    depois. O consolidado só marca provado com o monitor oficial do
    condutor também em PASSOU (critério do roteiro).
    """
    leitura = ler_execucoes_cao_de_guarda(caminho)
    timestamps = leitura["timestamps"]
    if leitura["erro"] is not None or not timestamps:
        return {
            "provado": False,
            "status": "sem_prova",
            "motivo": leitura["erro"] or "nenhuma_execucao_registrada",
            "fonte": leitura["fonte"],
            "total_execucoes": 0,
            "execucoes_por_hora": {},
            "lacunas_maiores_que_1h": [],
        }
    inicio = inicio_janela_iso or timestamps[0]
    fim = fim_janela_iso or (_parse_iso(inicio) + timedelta(hours=24)).isoformat()
    consolidado = consolidar_relogio_24h_cao_de_guarda(timestamps, inicio, fim)
    condutor = _carregar_irmao("condutor_degrau2")
    monitor = condutor.monitorar_relogio_24h(timestamps, inicio_janela=inicio)
    consolidado["fonte"] = leitura["fonte"]
    consolidado["monitor_condutor"] = {
        "veredito": monitor.get("veredito"),
        "motivo": monitor.get("motivo", ""),
        "numero": monitor.get("numero"),
    }
    consolidado["provado"] = bool(
        consolidado["provado"] and monitor.get("veredito") == "PASSOU")
    if not consolidado["provado"]:
        consolidado["status"] = "sem_prova" if monitor.get("veredito") == "SEM_PROVA" else "falhou"
        consolidado["motivo"] = monitor.get("motivo", "")
    return consolidado


def _historico_do_estado_real(caminho_estado: Any = None) -> Dict[str, Any]:
    """Traduz o histórico de rodadas dos detalhes avaliados pelo roteiro."""
    roteiro = _carregar_irmao("provas_degrau2")
    caminho_real = caminho_estado if caminho_estado is not None else _caminho_padrao_rodadas("estado.json")
    prova = roteiro.prova_duas_rodadas_limpas(caminho_estado=caminho_real)
    evidencias = prova.get("evidencia") or {}
    historico = []
    for detalhe in evidencias.get("ultimas_duas") or []:
        historico.append({
            "rodada_id": f"rodada-{detalhe.get('numero')}",
            "limpa": detalhe.get("limpa") is True,
            "conjunto_escondido_limpo": detalhe.get("conjunto_limpo") is True,
        })
    return {
        "historico_rodadas": historico,
        "prova_duas_rodadas": {
            "resultado": prova.get("resultado"),
            "motivo": prova.get("motivo", ""),
            "limpas_seguidas_no_fim": evidencias.get("limpas_seguidas_no_fim"),
            "faltam": evidencias.get("faltam"),
            "fonte": str(caminho_real),
        },
    }


def traduzir_julgamento_real(
    veredito_juiz: Optional[Dict[str, Any]],
    conferencia_reproducoes: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Traduz o veredito real do juiz para o contrato do fechamento."""
    if not veredito_juiz:
        return None
    escapes = {"E51": False, "E52": False}
    if conferencia_reproducoes is not None:
        for item in conferencia_reproducoes.get("itens") or []:
            if str(item.get("id")) in escapes:
                escapes[str(item.get("id"))] = item.get("estado") == "aprovado"
    return {
        "portao_1_ok": veredito_juiz.get("sentinela") == "OK",
        "portao_2_ok": veredito_juiz.get("anti_surto") == "APROVADO",
        "escapes_resolvidos": escapes,
        "estado_juiz": veredito_juiz.get("estado"),
    }


def traduzir_construcao_real(
    res_construcao: Optional[Dict[str, Any]],
    porteiro_snapshot: Optional[Dict[str, Any]] = None,
    custo_usd: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """Traduz o resultado real da Governanta rápida para o fechamento."""
    if not res_construcao:
        return None
    gravados = (porteiro_snapshot or {}).get("arquivos_gravados") or {}
    tempo_por_etapa = {
        f"arquivo:{nome}": info.get("duracao_s")
        for nome, info in gravados.items()
        if isinstance(info, dict) and info.get("duracao_s") is not None
    }
    if not tempo_por_etapa and res_construcao.get("duracao_s") is not None:
        tempo_por_etapa = {"construcao": res_construcao.get("duracao_s")}
    total_arquivos = len(gravados) or (
        len(res_construcao.get("gravados_agora") or [])
        + len(res_construcao.get("pulados_por_checkpoint") or []))
    custo = custo_usd
    if custo is None:
        custo = res_construcao.get("custo_estimado_usd", res_construcao.get("custo_usd"))
    return {
        "gravada": bool(res_construcao.get("fechada") and not res_construcao.get("falhas")),
        "total_arquivos": total_arquivos,
        "tempo_total_s": res_construcao.get("duracao_s"),
        "tempo_por_etapa": tempo_por_etapa,
        "custo_usd": custo,
    }


def traduzir_paridade_real(paridade: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Traduz a paridade real (executor ou operador) para o fechamento."""
    if not paridade:
        return None
    if "paridade_ok" in paridade:
        tempos = paridade.get("tempos_s")
        if tempos is None and paridade.get("tempos_ms_por_passagem"):
            tempos = [round(float(ms) / 1000.0, 6) for ms in paridade["tempos_ms_por_passagem"]]
        return {
            "passagens": paridade.get("passagens", 3),
            "paridade_ok": bool(paridade.get("paridade_ok")),
            "veredito_referencia": paridade.get("veredito_referencia"),
            "tempos_s": tempos,
        }
    evidencias = paridade.get("evidencias") or {}
    tempos_ms = evidencias.get("tempos_ms_por_passagem") or []
    return {
        "passagens": len(tempos_ms) if tempos_ms else 3,
        "paridade_ok": paridade.get("veredito") == "PASSOU",
        "veredito_referencia": evidencias.get("veredito_referencia", paridade.get("veredito")),
        "tempos_s": [round(float(ms) / 1000.0, 6) for ms in tempos_ms] or None,
    }


def coletar_evidencias_reais(
    *,
    construcao: Optional[Dict[str, Any]] = None,
    porteiro_snapshot: Optional[Dict[str, Any]] = None,
    custo_usd: Optional[float] = None,
    julgamento: Optional[Dict[str, Any]] = None,
    veredito_juiz: Optional[Dict[str, Any]] = None,
    conferencia_reproducoes: Optional[Dict[str, Any]] = None,
    historico_rodadas: Optional[Sequence[Dict[str, Any]]] = None,
    caminho_estado: Any = None,
    paridade_juiz: Optional[Dict[str, Any]] = None,
    frase_prova_zero_ui: Optional[str] = None,
    relogio_24h: Optional[Dict[str, Any]] = None,
    caminho_agendamento: Any = None,
    inicio_janela_iso: Optional[str] = None,
    fim_janela_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """Reúne as evidências reais da operação para o fechamento.

    Sem fonte real, a evidência fica ausente e a frente vira sem_prova
    nomeado no relatório final; nada é inventado.
    """
    if relogio_24h is None:
        relogio_24h = consolidar_relogio_real(
            caminho_agendamento, inicio_janela_iso, fim_janela_iso)
    prova_duas = None
    if historico_rodadas is None:
        do_estado = _historico_do_estado_real(caminho_estado)
        historico_rodadas = do_estado["historico_rodadas"]
        prova_duas = do_estado["prova_duas_rodadas"]
    if julgamento is None and veredito_juiz is not None:
        julgamento = traduzir_julgamento_real(veredito_juiz, conferencia_reproducoes)
    if construcao is not None and "gravada" not in construcao:
        construcao = traduzir_construcao_real(construcao, porteiro_snapshot, custo_usd)
    evidencias = coletar_evidencias_operacao(
        construcao=construcao,
        julgamento=julgamento,
        historico_rodadas=list(historico_rodadas or []),
        paridade_juiz=traduzir_paridade_real(paridade_juiz),
        frase_prova_zero_ui=frase_prova_zero_ui,
        relogio_24h=relogio_24h,
    )
    if prova_duas is not None:
        evidencias["prova_duas_rodadas_roteiro"] = prova_duas
    return evidencias


def executar_fechamento_real(
    porteiro: PorteiroIncremental,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Fecha as provas operacionais com as fontes reais e grava o
    relatório final das sete frentes pelo Porteiro."""
    evidencias = coletar_evidencias_reais(**kwargs)
    return gerar_relatorio_prontidao_final(porteiro, evidencias)
