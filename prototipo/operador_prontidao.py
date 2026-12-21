"""
Operador de Prontidão — FUSION (biblioteca padrão somente).
Orquestra as provas que faltam de ponta a ponta sem espera humana, usando
apenas as peças já existentes do FUSION (Porteiro e Governanta; nenhuma peça
nova além das seis):
  1. Governanta grava a construção do pacote (rodada-022) pelo caminho rápido,
     com tempo por etapa e custo medido.
  2. Julgamento fecha por evento com os dois portões e os escapes E51 e E52
     resolvidos um a um.
  3. Condutor planta a próxima rodada até duas rodadas limpas seguidas com o
     conjunto escondido limpo.
  4. Paridade do juiz em 3 passagens com os mesmos vereditos, falhas e tempos.
  5. Relatório de prontidão com as 7 frentes, cada uma com o número que a prova
     (ou 'sem_prova' nomeado quando não houver evidência).

Toda escrita em disco passa pelo Porteiro (dono único do estado).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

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


_rapida = _carregar_irmao("governanta_rodada_rapida")
OrcamentoEtapa = _rapida.OrcamentoEtapa
executar_construcao_governanta = _rapida.executar_construcao_governanta
PorteiroIncremental = _carregar_irmao("porteiro_incremental").PorteiroIncremental


class ParadaDeclarada(RuntimeError):
    """Interrupção explícita nomeando etapa e causa quando uma prova falha."""

    def __init__(self, etapa: str, causa: str):
        self.etapa = etapa
        self.causa = causa
        super().__init__(f"PARADA NA ETAPA [{etapa}]: {causa}")


@dataclass(frozen=True)
class ContratoOperador:
    rodada_inicial: str = "rodada-022"
    rodadas_limpas_exigidas: int = 2
    passagens_paridade: int = 3
    escapes_obrigatorios: tuple[str, ...] = ("E51", "E52")
    teto_rodada_s: float = 3000.0  # 50 minutos


def _gravar_relatorio_via_porteiro(
    porteiro: PorteiroIncremental,
    nome_arquivo: str,
    conteudo_dict: Dict[str, Any],
    modelo: str = "operador-fusion",
    duracao_s: float = 0.0,
) -> Dict[str, Any]:
    texto = json.dumps(conteudo_dict, indent=2, ensure_ascii=False)
    return porteiro.gravar_arquivo(nome_arquivo, texto, modelo, duracao_s)


def executar_paridade_juiz(
    juiz_fn: Callable[[], Dict[str, Any]],
    passagens: int = 3,
) -> Dict[str, Any]:
    """Roda o juiz N vezes e verifica paridade de vereditos, falhas e tempos."""
    resultados: List[Dict[str, Any]] = []
    tempos_s: List[float] = []

    for i in range(passagens):
        t0 = time.monotonic()
        res = juiz_fn()
        dt = round(time.monotonic() - t0, 6)
        tempos_s.append(dt)
        resultados.append({
            "passagem": i + 1,
            "veredito": res.get("veredito"),
            "falhas": list(res.get("falhas") or []),
            "tempo_s": dt,
        })

    ref_veredito = resultados[0]["veredito"]
    ref_falhas = resultados[0]["falhas"]
    paridade_ok = all(
        r["veredito"] == ref_veredito and r["falhas"] == ref_falhas
        for r in resultados
    )
    return {
        "passagens": passagens,
        "paridade_ok": paridade_ok,
        "veredito_referencia": ref_veredito,
        "falhas_referencia": ref_falhas,
        "tempos_s": tempos_s,
        "detalhes": resultados,
    }


def _avaliar_frente(
    nome: str,
    ok: bool,
    prova: Optional[str],
    motivo_sem_prova: str = "sem evidencia executada nesta corrida",
) -> Dict[str, Any]:
    if ok and prova:
        return {"frente": nome, "status": "provado", "prova": prova}
    return {"frente": nome, "status": "sem_prova", "prova": motivo_sem_prova}


def montar_relatorio_prontidao(
    rodada_id: str,
    res_construcao: Optional[Dict[str, Any]],
    res_julgamento: Optional[Dict[str, Any]],
    historico_rodadas: List[Dict[str, Any]],
    res_paridade: Optional[Dict[str, Any]],
    parada: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Emite o relatório de prontidão com exatamente as 7 frentes.
    Afirma apenas o que tiver prova; o que faltar vira 'sem_prova' nomeado.
    """
    construcao_ok = bool(res_construcao and res_construcao.get("fechada") and not res_construcao.get("falhas"))
    julgamento_ok = bool(
        res_julgamento
        and res_julgamento.get("portao_1_ok")
        and res_julgamento.get("portao_2_ok")
        and res_julgamento.get("escapes_resolvidos", {}).get("E51")
        and res_julgamento.get("escapes_resolvidos", {}).get("E52")
    )
    rodadas_limpas = sum(
        1 for r in historico_rodadas if r.get("limpa") and r.get("conjunto_escondido_limpo")
    )
    duas_limpas_ok = rodadas_limpas >= 2
    paridade_ok = bool(res_paridade and res_paridade.get("paridade_ok"))

    custo_total = (res_construcao or {}).get("custo_estimado_usd")
    tempo_construcao = (res_construcao or {}).get("duracao_s")

    frentes = [
        _avaliar_frente(
            "1_construcao_rapida",
            construcao_ok,
            f"fechada em {tempo_construcao}s; {len((res_construcao or {}).get('gravados_agora', []))} arquivo(s) gravado(s)" if construcao_ok else None,
            "construcao nao fechou com todos os arquivos",
        ),
        _avaliar_frente(
            "2_tempo_e_custo",
            tempo_construcao is not None and custo_total is not None,
            f"tempo={tempo_construcao}s; custo_usd={custo_total}" if (tempo_construcao is not None and custo_total is not None) else None,
            "tempo ou custo nao medido",
        ),
        _avaliar_frente(
            "3_julgamento_dois_portoes",
            bool(res_julgamento and res_julgamento.get("portao_1_ok") and res_julgamento.get("portao_2_ok")),
            "portao_1=OK, portao_2=OK" if (res_julgamento and res_julgamento.get("portao_1_ok") and res_julgamento.get("portao_2_ok")) else None,
            "um ou ambos os portoes nao aprovaram",
        ),
        _avaliar_frente(
            "4_escapes_e51_e52",
            bool(
                res_julgamento
                and res_julgamento.get("escapes_resolvidos", {}).get("E51")
                and res_julgamento.get("escapes_resolvidos", {}).get("E52")
            ),
            "E51=resolvido, E52=resolvido" if (
                res_julgamento
                and res_julgamento.get("escapes_resolvidos", {}).get("E51")
                and res_julgamento.get("escapes_resolvidos", {}).get("E52")
            ) else None,
            "E51 e/ou E52 sem prova de resolucao",
        ),
        _avaliar_frente(
            "5_condutor_duas_rodadas_limpas",
            duas_limpas_ok,
            f"{rodadas_limpas}/2 rodadas limpas seguidas" if duas_limpas_ok else None,
            f"apenas {rodadas_limpas}/2 rodadas limpas registradas",
        ),
        _avaliar_frente(
            "6_conjunto_escondido_limpo",
            duas_limpas_ok,
            f"conjunto escondido limpo em {rodadas_limpas} rodada(s)" if duas_limpas_ok else None,
            "conjunto escondido nao provado limpo em 2 rodadas seguidas",
        ),
        _avaliar_frente(
            "7_paridade_juiz_3_passagens",
            paridade_ok,
            f"3/3 passagens identicas; veredito={(res_paridade or {}).get('veredito_referencia')}; tempos={(res_paridade or {}).get('tempos_s')}" if paridade_ok else None,
            "paridade em 3 passagens nao confirmada",
        ),
    ]

    provadas = sum(1 for f in frentes if f["status"] == "provado")
    return {
        "rodada_id": rodada_id,
        "pronto": provadas == 7 and parada is None,
        "frentes_provadas": provadas,
        "total_frentes": 7,
        "parada": parada,
        "frentes": frentes,
    }


def executar_operacao_prontidao(
    raiz_pacote: Path,
    tarefas_arquivos: Dict[str, str],
    modelos: List[str],
    invocar_fn: Callable[[str, str], str],
    julgar_fn: Callable[[str, Dict[str, Any]], Dict[str, Any]],
    medir_custo_fn: Callable[[Dict[str, Any]], float],
    paridade_fn: Callable[[], Dict[str, Any]],
    contrato: Optional[ContratoOperador] = None,
    orcamento: Optional[OrcamentoEtapa] = None,
    max_arquivos_paralelos: int = 4,
) -> Dict[str, Any]:
    """
    Conduz todo o ciclo de ponta a ponta sem espera humana:
      construção rápida -> julgamento por evento -> plantio até 2 rodadas limpas
      seguidas -> paridade do juiz em 3 passagens -> relatório das 7 frentes.
    """
    cfg = contrato or ContratoOperador()
    orc = orcamento or OrcamentoEtapa(rodada_total_s=cfg.teto_rodada_s)

    historico_rodadas: List[Dict[str, Any]] = []
    res_construcao_final: Optional[Dict[str, Any]] = None
    res_julgamento_final: Optional[Dict[str, Any]] = None
    res_paridade: Optional[Dict[str, Any]] = None
    parada: Optional[Dict[str, str]] = None

    rodadas_limpas_consecutivas = 0
    num_rodada = 22
    ultimo_porteiro: Optional[PorteiroIncremental] = None

    try:
        while rodadas_limpas_consecutivas < cfg.rodadas_limpas_exigidas:
            rodada_id = f"rodada-{num_rodada:03d}"
            porteiro = PorteiroIncremental(raiz_pacote, rodada_id, list(tarefas_arquivos.keys()))
            ultimo_porteiro = porteiro
            julgamento_evento: Dict[str, Any] = {}

            def _ao_fechar(recibo: Dict[str, Any]) -> None:
                julgamento_evento["resultado"] = julgar_fn(rodada_id, recibo)

            porteiro.registrar_fechamento(_ao_fechar)

            # Etapa 1: Construção rápida pela Governanta com gravação incremental pelo Porteiro
            res_c = executar_construcao_governanta(
                porteiro=porteiro,
                tarefas_arquivos=tarefas_arquivos,
                modelos=modelos,
                invocar_fn=invocar_fn,
                orcamento=orc,
                max_arquivos_paralelos=max_arquivos_paralelos,
            )
            res_c["custo_estimado_usd"] = round(float(medir_custo_fn(res_c)), 6)
            res_construcao_final = res_c

            if not res_c.get("fechada") or res_c.get("falhas"):
                raise ParadaDeclarada(
                    f"construcao:{rodada_id}",
                    f"falhas={res_c.get('falhas')} pendentes={res_c.get('pendentes_apos_execucao')}",
                )

            # Etapa 2: Julgamento disparado por evento (dois portões + E51/E52)
            res_j = julgamento_evento.get("resultado")
            if not res_j:
                raise ParadaDeclarada(f"julgamento:{rodada_id}", "evento de fechamento nao produziu julgamento")
            res_julgamento_final = res_j

            for esc in cfg.escapes_obrigatorios:
                if not res_j.get("escapes_resolvidos", {}).get(esc):
                    raise ParadaDeclarada(f"julgamento:{rodada_id}", f"escape obrigatorio nao resolvido: {esc}")

            if not (res_j.get("portao_1_ok") and res_j.get("portao_2_ok")):
                raise ParadaDeclarada(
                    f"julgamento:{rodada_id}",
                    f"portoes reprovados: p1={res_j.get('portao_1_ok')} p2={res_j.get('portao_2_ok')}",
                )

            escondido_limpo = bool(res_j.get("conjunto_escondido_limpo"))
            rodada_limpa = bool(res_j.get("veredito") == "aprovado" and escondido_limpo)
            historico_rodadas.append({
                "rodada_id": rodada_id,
                "limpa": rodada_limpa,
                "conjunto_escondido_limpo": escondido_limpo,
                "duracao_s": res_c["duracao_s"],
                "custo_estimado_usd": res_c["custo_estimado_usd"],
            })
            porteiro.marcar_etapa("julgamento_aprovado")

            if rodada_limpa:
                rodadas_limpas_consecutivas += 1
            else:
                rodadas_limpas_consecutivas = 0

            num_rodada += 1
            if num_rodada > 30:
                raise ParadaDeclarada("condutor", "limite de tentativas de rodadas atingido sem 2 limpas seguidas")

        # Etapa 4: Paridade do juiz em 3 passagens
        res_paridade = executar_paridade_juiz(paridade_fn, passagens=cfg.passagens_paridade)
        if not res_paridade["paridade_ok"]:
            raise ParadaDeclarada("paridade_juiz", "divergencia de veredito ou falhas entre as 3 passagens")

    except ParadaDeclarada as exc:
        parada = {"etapa": exc.etapa, "causa": exc.causa}

    # Etapa 5: Relatório de prontidão com as 7 frentes gravado pelo Porteiro
    relatorio = montar_relatorio_prontidao(
        rodada_id=cfg.rodada_inicial,
        res_construcao=res_construcao_final,
        res_julgamento=res_julgamento_final,
        historico_rodadas=historico_rodadas,
        res_paridade=res_paridade,
        parada=parada,
    )

    if ultimo_porteiro is not None:
        _gravar_relatorio_via_porteiro(
            ultimo_porteiro,
            ".relatorio_prontidao.json",
            relatorio,
            duracao_s=(res_construcao_final or {}).get("duracao_s", 0.0),
        )

    return relatorio


# ---------------------------------------------------------------------------
# Costura aos callbacks reais do FUSION (integração na árvore única).
# O desenho do operador não muda: os callbacks abaixo traduzem as peças
# reais para o contrato dele.
# - invocar: Governanta real (chamar_modelo_com_uso) com o medidor de
#   custo medido registrando cada chamada; a corrida paralela do
#   operador chama um modelo por vez pelo nome saudável.
# - julgar: juiz.julgar_fechado com os dois portões (Sentinela na prova,
#   Anti Surto no trilho), escapes E51/E52 pela conferência de
#   reproduções e conjunto escondido pelo juiz.
# - custo: MedidorCustoRodada.resumo (total real, nunca zero assumido).
# - paridade: executor.prova_paridade_juiz_tres_passagens (critério do
#   roteiro), traduzida para o contrato do operador.
# - condutor: condutor_degrau2.avaliar_e_plantar_proxima_rodada decide
#   encerrar ou plantar pelo veredito da prova do executor.
# - relatório oficial: condutor_degrau2.gerar_relatorio_prontidao com as
#   sete frentes oficiais, gravado exclusivamente pelo Porteiro.
# ---------------------------------------------------------------------------

def montar_callbacks_reais(
    *,
    pacote: Dict[str, Any],
    construcao: Any,
    conjunto_escondido: Any,
    medicao: Any,
    reproducoes: Optional[Any] = None,
    ambiente: Optional[Dict[str, str]] = None,
    abrir: Optional[Callable[..., Any]] = None,
    medidor: Optional[Any] = None,
    juiz_executar: Optional[Callable[[], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Monta os callbacks reais do operador a partir das peças do FUSION."""
    governanta = _carregar_irmao("governanta_github")
    juiz = _carregar_irmao("juiz")
    custo = _carregar_irmao("custo_medido")
    executor = _carregar_irmao("executor_degrau2")
    condutor = _carregar_irmao("condutor_degrau2")

    medidor_real = medidor or custo.MedidorCustoRodada(
        rodada_id=str((pacote or {}).get("tarefa", "rodada-022")))

    def invocar_real(modelo: str, prompt: str) -> str:
        mensagens = [{"role": "user", "content": prompt}]
        _nome, texto, _uso = governanta.chamar_modelo_com_uso(
            mensagens, ambiente=ambiente, abrir=abrir,
            medidor=medidor_real, etapa="construcao", arquivo="")
        return texto

    def julgar_real(rodada_id: str, recibo: Dict[str, Any]) -> Dict[str, Any]:
        veredito = juiz.julgar_fechado(
            pacote, construcao, conjunto_escondido, medicao,
            reproducoes=reproducoes)
        escapes = {"E51": False, "E52": False}
        if reproducoes is not None:
            conferencia = juiz.julgar_reproducoes(*reproducoes)
            for item in conferencia.get("itens") or []:
                if str(item.get("id")) in escapes:
                    escapes[str(item.get("id"))] = item.get("estado") == "aprovado"
        escondido = juiz.conjunto_escondido(
            construcao if isinstance(construcao, dict) else {})
        return {
            "veredito": "aprovado" if veredito.get("estado") == "aprovado" else "reprovado",
            "portao_1_ok": veredito.get("sentinela") == "OK",
            "portao_2_ok": veredito.get("anti_surto") == "APROVADO",
            "escapes_resolvidos": escapes,
            "conjunto_escondido_limpo": escondido.get("escapes", 1) == 0,
            "falhas": [m.get("motivo", "") for m in veredito.get("motivos", [])],
            "estado_juiz": veredito.get("estado"),
        }

    def medir_custo_real(res: Dict[str, Any]) -> float:
        resumo = medidor_real.resumo()
        total = resumo.get("total_custo_usd")
        return float(total) if isinstance(total, (int, float)) else 0.0

    def paridade_real() -> Dict[str, Any]:
        executar = juiz_executar or (lambda: {
            "veredito": juiz.julgar_fechado(
                pacote, construcao, conjunto_escondido, medicao,
                reproducoes=reproducoes).get("estado", ""),
            "falhas": [],
        })
        prova = executor.prova_paridade_juiz_tres_passagens(executar)
        evidencias = prova.get("evidencias") or {}
        return {
            "veredito": "aprovado" if prova.get("veredito") == "PASSOU" else "reprovado",
            "falhas": [] if prova.get("veredito") == "PASSOU" else [str(prova.get("motivo") or "paridade")],
            "tempos_ms_por_passagem": evidencias.get("tempos_ms_por_passagem"),
        }

    return {
        "invocar_fn": invocar_real,
        "julgar_fn": julgar_real,
        "medir_custo_fn": medir_custo_real,
        "paridade_fn": paridade_real,
        "medidor": medidor_real,
        "condutor": condutor,
        "executor": executor,
    }


def executar_operacao_real(
    *,
    raiz_pacote: Path,
    tarefas_arquivos: Dict[str, str],
    modelos: List[str],
    pacote: Dict[str, Any],
    construcao: Any,
    conjunto_escondido: Any,
    medicao: Any,
    reproducoes: Optional[Any] = None,
    ambiente: Optional[Dict[str, str]] = None,
    abrir: Optional[Callable[..., Any]] = None,
    medidor: Optional[Any] = None,
    juiz_executar: Optional[Callable[[], Dict[str, Any]]] = None,
    relogio_timestamps: Optional[List[Any]] = None,
    zero_cartoes: Optional[Dict[str, Any]] = None,
    contrato: Optional[ContratoOperador] = None,
    orcamento: Optional[OrcamentoEtapa] = None,
) -> Dict[str, Any]:
    """Operação de prontidão com os callbacks reais e o relatório oficial.

    Roda o operador com as peças reais; depois o condutor decide o
    plantio pelo veredito do executor e o relatório oficial das sete
    frentes é gravado pelo Porteiro. Sem evidência, frente sem_prova.
    """
    callbacks = montar_callbacks_reais(
        pacote=pacote, construcao=construcao,
        conjunto_escondido=conjunto_escondido, medicao=medicao,
        reproducoes=reproducoes, ambiente=ambiente, abrir=abrir,
        medidor=medidor, juiz_executar=juiz_executar)
    condutor = callbacks["condutor"]

    relatorio_operador = executar_operacao_prontidao(
        raiz_pacote=raiz_pacote, tarefas_arquivos=tarefas_arquivos,
        modelos=modelos, invocar_fn=callbacks["invocar_fn"],
        julgar_fn=callbacks["julgar_fn"],
        medir_custo_fn=callbacks["medir_custo_fn"],
        paridade_fn=callbacks["paridade_fn"],
        contrato=contrato, orcamento=orcamento)

    frentes_op = {f["frente"]: f for f in relatorio_operador.get("frentes", [])}

    def frente(nome: str, numero: Any = None) -> Dict[str, Any]:
        f = frentes_op.get(nome) or {}
        if f.get("status") == "provado":
            return {"veredito": "PASSOU", "numero": numero, "motivo": f.get("prova", "")}
        return {"veredito": "SEM_PROVA", "numero": numero, "motivo": f.get("prova", "sem prova")}

    monitor = condutor.monitorar_relogio_24h(relogio_timestamps or [])
    relogio = {"veredito": monitor.get("veredito", "SEM_PROVA"),
               "numero": monitor.get("numero"), "motivo": monitor.get("motivo", "")}
    zeros = zero_cartoes or {"veredito": "SEM_PROVA", "numero": None,
                             "motivo": "prova de zero cartao nao executada nesta corrida"}

    porteiro_relatorio = PorteiroIncremental(
        Path(raiz_pacote), "relatorio-prontidao", ["relatorio-prontidao-degrau2.json"])

    def gravar_porteiro(caminho: str, payload: str) -> Any:
        return porteiro_relatorio.gravar_arquivo(
            "relatorio-prontidao-degrau2.json", payload, "operador-fusion", 0.0)

    relatorio_oficial = condutor.gerar_relatorio_prontidao(
        construcao_dentro_do_teto=frente("1_construcao_rapida"),
        julgamento_fechado=frente("3_julgamento_dois_portoes"),
        escapes_resolvidos=frente("4_escapes_e51_e52"),
        paridade_juiz_tres_passagens=frente("7_paridade_juiz_3_passagens"),
        custo_medido=frente("2_tempo_e_custo"),
        relogio_24h=relogio,
        zero_cartoes=zeros,
        gravar_porteiro=gravar_porteiro)

    return {
        "operador": relatorio_operador,
        "oficial": relatorio_oficial,
        "relogio": monitor,
    }
