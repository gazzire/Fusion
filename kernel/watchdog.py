import base64
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]
API = f"https://api.github.com/repos/{REPO}"

# Alvo real da rodada de hoje (com override por env para a estrutura nova)
TARGET_WORKFLOW = os.environ.get("FUSION_TARGET_WORKFLOW", "claude-ataca.yml")
TARGET_BRANCH = os.environ.get("FUSION_TARGET_BRANCH", "semente-001")
STATE_FILE_PATH = os.environ.get("FUSION_STATE_PATH", "prototipo/rodadas/estado.json")
STATE_FIELD = os.environ.get("FUSION_STATE_FIELD", "estado")
ESTADOS_AGUARDANDO_ATAQUE = {
    v.strip().lower()
    for v in os.environ.get("FUSION_STATE_WAITING", "aguardando_ataque_claude").split(",")
    if v.strip()
}

# Tetos individuais por TRABALHO (job), em minutos
LIMITES_JOB_MIN = {
    "ataca": 65,       # casa com claude-ataca, ataque, atacar
    "interpela": 20,
    "guarda": 10,
    "juiz": 150,
    "julgar": 150,
    "sentinela": 20,
    # Fluxo da Governanta: 60 min. Medido: construcoes bem sucedidas de 1561, 2441 e
    # 2717 s (a maior passa dos 45 do padrao) e duas estouraram os 60 em 21/12. O Cao
    # fica 15 min acima do fluxo, para quem corta ser sempre o proprio fluxo.
    "governanta": 75,
}
DEFAULT_JOB_LIMITE_MIN = 45

# Guarda de laço: teto de redisparos seguidos e espera crescente (minutos)
MAX_REDISPAROS = 3
BACKOFF_MIN = [10, 30, 60]


def gh(method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "fusion-cao-de-guarda",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {"_ok": True}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", "ignore")
        print(f"[ERRO API] {method} {path} -> HTTP {e.code}: {err_body}")
        return {"_error": f"HTTP {e.code}", "_body": err_body}
    except Exception as e:
        print(f"[ERRO API] {method} {path} -> {type(e).__name__}: {e}")
        return {"_error": str(e)}


def minutos_desde(iso_ts: str) -> float:
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - dt).total_seconds() / 60.0


def _ler_json_local(caminho: str) -> dict | None:
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except Exception:
        return None


def limite_para_job(job_name: str) -> int:
    n = job_name.lower()
    if "julgar" in n or "juiz" in n:
        registro = _ler_json_local("prototipo/rodadas/paridade-juiz.json")
        if registro and registro.get("paridade_provada"):
            return 45
        return 150
    for chave, limite in LIMITES_JOB_MIN.items():
        if chave in n:
            return limite
    return DEFAULT_JOB_LIMITE_MIN


def ler_estado_ciclo(branch: str, path: str) -> str | None:
    res = gh("GET", f"/contents/{path}?ref={branch}")
    if "_error" in res or "content" not in res:
        print(f"[AVISO] Não foi possível ler estado em {branch}:{path}")
        return None
    try:
        raw = base64.b64decode(res["content"]).decode("utf-8")
        data = json.loads(raw)
        val = data.get(STATE_FIELD) or data.get("status") or data.get("state") or ""
        return str(val).strip().lower()
    except Exception as e:
        print(f"[ERRO ESTADO] Falha ao decodificar {path}: {e}")
        return None


def ler_json_ramo(branch: str, path: str) -> dict | None:
    res = gh("GET", f"/contents/{path}?ref={branch}")
    if "_error" in res or "content" not in res:
        return None
    try:
        return json.loads(base64.b64decode(res["content"]).decode("utf-8"))
    except Exception:
        return None


ARQUIVO_ORCAMENTO = os.environ.get("FUSION_ORCAMENTO_PATH", "prototipo/rodadas/orcamento.json")
ARQUIVO_SEMENTE = os.environ.get("FUSION_SEMENTE_PATH", "prototipo/sementes/semente-001-fusion.json")


def _custo_guardrail():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_custo_guardrail_do_vigia",
        Path(__file__).resolve().parents[1] / "prototipo" / "custo_guardrail.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _modulo_prototipo(nome: str):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        nome, Path("prototipo") / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _registrar_falha_infra(falha: str, detalhe: str) -> None:
    """Item 14: falha de infraestrutura vira pacote de autorreparo."""
    try:
        autorreparo = _modulo_prototipo("autorreparo_infra")
        import time as _time
        pacote, motivo = autorreparo.pacote_de_falha(
            falha, detalhe, _time.time(), [])
        print(f"[AUTORREPARO] {motivo}: {pacote}")
    except Exception as e:
        print(f"[AUTORREPARO] registro indisponivel: {e}")


def _rota_interna(evento: str = "workflow_dispatch") -> dict:
    """Item 13: disparo sempre pela rota interna, sem espera humana."""
    try:
        return _modulo_prototipo("disparo_interno").rota_de_disparo(evento)
    except Exception:
        return {"rota": evento, "espera_humana": False}


def avaliar_orcamento(orcamento: dict | None, semente: dict | None) -> dict:
    """Orcamento do ciclo contra os tetos da semente. Nunca derruba a vigia de tempo:
    corta so o redisparo seguinte; medicao ausente vira alerta, nao corte.
    Devolve {decisao: aprovado|corte|alerta, motivos: [...], corta_vigia_tempo: False}."""
    variaveis = (semente or {}).get("variaveis") or {}
    teto_fichas = variaveis.get("teto_tokens")
    teto_custo = variaveis.get("teto_custo_usd")
    if not isinstance(orcamento, dict) or not isinstance(orcamento.get("fechamento"), dict):
        return {"decisao": "alerta", "motivos": ["medicao_ausente: sem fechamento de orcamento gravado"],
                "corta_vigia_tempo": False}
    if isinstance(teto_fichas, bool) or not isinstance(teto_fichas, (int, float)):
        return {"decisao": "alerta", "motivos": ["teto_nao_declarado: semente sem teto_tokens"],
                "corta_vigia_tempo": False}
    guardrail = _custo_guardrail()
    try:
        decisao = guardrail.conferir_teto(orcamento["fechamento"], teto_fichas,
                                          teto_custo if isinstance(teto_custo, (int, float)) and not isinstance(teto_custo, bool) else None)
    except guardrail.CustoErro as exc:
        return {"decisao": "alerta", "motivos": ["fechamento_invalido:%s" % type(exc).__name__],
                "corta_vigia_tempo": False}
    return {"decisao": decisao["decisao"], "motivos": [m["motivo"] if isinstance(m, dict) else str(m) for m in decisao["motivos"]],
            "corta_vigia_tempo": False}


PASTA_RODADAS = "prototipo/rodadas"
MAX_RESULTADOS_LIDOS = 80
# Renomeacao executora -> governanta: o resultado novo e resultado-governanta-<tarefa>.json;
# resultado-muse-<tarefa>.json (nome antigo e ponte da Muse) segue legivel.
PREFIXOS_RESULTADO = ("resultado-governanta-", "resultado-muse-")
WORKFLOWS_GOVERNANTA = ("governanta.yml", "executora.yml")
ESTADOS_DECLARADOS = ("sem_tarefa", "tarefa_divergente", "ilegivel", "excesso",
                      "testes_reprovados", "testes_nao_declarados")


def _ler_resultado(branch: str, caminho: str):
    """Devolve (dict|None, motivo). motivo None = leitura boa."""
    res = gh("GET", f"/contents/{caminho}?ref={branch}")
    if "_error" in res:
        return None, "ausente"
    try:
        dados = json.loads(base64.b64decode(res["content"]).decode("utf-8"))
    except Exception:
        return None, "ilegivel"
    if not isinstance(dados, dict):
        return None, "ilegivel"
    return dados, None


def _chave_de_recencia(caminho: str, dados: dict):
    """E50: instante de gravacao (UTC) e, na falta dele em resultado antigo, o numero da
    rodada. Instante invalido ou ausente conta como o menor possivel."""
    menor = datetime.min.replace(tzinfo=timezone.utc)
    instante = menor
    valor = dados.get("gravado_em")
    if isinstance(valor, str) and valor:
        try:
            instante = datetime.fromisoformat(valor.replace("Z", "+00:00"))
            if instante.tzinfo is None:
                instante = instante.replace(tzinfo=timezone.utc)
        except ValueError:
            instante = menor
    numero = 0
    for texto in (caminho, str(dados.get("tarefa", ""))):
        achado = re.search(r"rodada-(\d+)", texto)
        if achado:
            numero = int(achado.group(1))
            break
    return (instante, numero, caminho)


def resolver_resultado(branch: str, tarefa: str) -> dict:
    """E36 + E49, a mesma metade: o resultado do pacote se resolve pelo campo tarefa
    gravado nele (nunca pelo nome do arquivo) e so fecha a pendencia com tarefa igual
    E testes aprovados (testes_ok true). Estados: resolvido; ausente (pacote sem resultado:
    dispara a Governanta); e pendencias declaradas com nome e arquivo: sem_tarefa,
    tarefa_divergente, ilegivel, excesso, testes_reprovados, testes_nao_declarados.
    Nada se resolve em silencio. Entre varios resultados da mesma tarefa vale o mais
    recente (instante, depois numero da rodada)."""
    declaracoes = []
    iguais = []  # (caminho, dados) com tarefa igual a do pacote
    canonicos = [f"{PASTA_RODADAS}/{p}{tarefa}.json" for p in PREFIXOS_RESULTADO]
    canonico = canonicos[0]

    def avaliar(caminho: str, e_canonico: bool) -> None:
        dados, motivo = _ler_resultado(branch, caminho)
        if motivo == "ausente":
            return
        if motivo == "ilegivel":
            if e_canonico:
                declaracoes.append({"estado": "ilegivel", "arquivo": caminho,
                                    "motivo": "resultado nao e JSON de objeto"})
            return
        campo = dados.get("tarefa")
        if not isinstance(campo, str) or not campo.strip():
            if e_canonico:
                declaracoes.append({"estado": "sem_tarefa", "arquivo": caminho,
                                    "motivo": "resultado nao fixa o campo tarefa"})
            return
        if campo != tarefa:
            if e_canonico:
                declaracoes.append({"estado": "tarefa_divergente", "arquivo": caminho,
                                    "motivo": f"resultado e da tarefa {campo!r}, o pacote e {tarefa!r}"})
            return
        iguais.append((caminho, dados))

    def fechar_se_aprovado():
        if not iguais:
            return None
        caminho, dados = max(iguais, key=lambda c: _chave_de_recencia(*c))
        if dados.get("testes_ok") is True:
            return {"estado": "resolvido", "arquivo": caminho,
                    "declaracoes": [d for d in declaracoes if d["arquivo"] in canonicos]}
        if dados.get("testes_ok") is False:
            declaracoes.append({"estado": "testes_reprovados", "arquivo": caminho,
                                "motivo": "resultado da tarefa com testes reprovados"})
        else:
            declaracoes.append({"estado": "testes_nao_declarados", "arquivo": caminho,
                                "motivo": "resultado da tarefa nao declara testes_ok verdadeiro"})
        return None

    for nome_canonico in canonicos:
        avaliar(nome_canonico, True)
    for caminho_ok, dados_ok in iguais:
        if dados_ok.get("testes_ok") is True:
            return {"estado": "resolvido", "arquivo": caminho_ok, "declaracoes": []}
    listagem = gh("GET", f"/contents/{PASTA_RODADAS}?ref={branch}")
    nomes = sorted(
        e.get("path", "") for e in (listagem if isinstance(listagem, list) else [])
        if isinstance(e, dict)
        and any(e.get("path", "").startswith(f"{PASTA_RODADAS}/{p}") for p in PREFIXOS_RESULTADO)
        and e.get("path", "").endswith(".json") and e.get("path") not in canonicos)
    if len(nomes) > MAX_RESULTADOS_LIDOS:
        declaracoes.append({"estado": "excesso", "arquivo": PASTA_RODADAS,
                            "motivo": f"{len(nomes)} resultados, leio no maximo {MAX_RESULTADOS_LIDOS}"})
        nomes = nomes[-MAX_RESULTADOS_LIDOS:]
    for caminho in nomes:
        avaliar(caminho, False)
    fechado = fechar_se_aprovado()
    if fechado:
        return fechado
    if declaracoes:
        # a declaracao mais especifica do pacote primeiro: testes, depois divergencia
        ordem = {"testes_reprovados": 0, "testes_nao_declarados": 1, "tarefa_divergente": 2,
                 "sem_tarefa": 3, "ilegivel": 4, "excesso": 5}
        declaracoes.sort(key=lambda d: ordem.get(d["estado"], 9))
        return {"estado": declaracoes[0]["estado"], "arquivo": declaracoes[0]["arquivo"],
                "declaracoes": declaracoes}
    return {"estado": "ausente", "arquivo": None, "declaracoes": []}


def situacao_do_pacote(branch: str) -> dict | None:
    pacote = ler_json_ramo(branch, f"{PASTA_RODADAS}/pacote-muse.json")
    if not pacote or not pacote.get("tarefa"):
        return None
    if ler_estado_ciclo(branch, STATE_FILE_PATH) == "aguardando_ataque_claude":
        # Construcao entregue e julgada: quem anda agora e o ataque,
        # nao uma reconstrucao do mesmo pacote.
        return None
    tarefa = str(pacote["tarefa"])
    return {"tarefa": tarefa, **resolver_resultado(branch, tarefa)}


def pacote_pendente(branch: str) -> str | None:
    """Tarefa do pacote ainda nao fechada, ou None. Fecha so com tarefa igual e testes
    aprovados. Sem resultado: pendente e dispara a Governanta. Com resultado
    divergente, sem tarefa, ilegivel ou com testes reprovados: continua pendente com
    motivo nomeado (situacao_do_pacote) e nao redispara."""
    situacao = situacao_do_pacote(branch)
    if situacao and situacao["estado"] != "resolvido":
        return situacao["tarefa"]
    return None


def _depois_do_start(run: dict) -> bool:
    """Falha de antes do start nao conta: cada start comeca com as tentativas zeradas."""
    inicio = os.environ.get("FUSION_INICIO", "")
    return not inicio or str(run.get("created_at") or "9") >= inicio


def _parada_vale(parada: dict) -> bool:
    """Parada gravada antes do start atual foi superada por ele."""
    inicio = os.environ.get("FUSION_INICIO", "")
    quando = str(parada.get("instante") or "")[:19] if isinstance(parada, dict) else ""
    return not (inicio and quando and quando < inicio[:19])


def redisparo_da_governanta(runs: list, cabeca: str | None) -> dict:
    """Disjuntor: ate MAX_REDISPAROS redisparos seguidos, esperando 10, 30 e 60 min."""
    nossas = [r for r in runs if r.get("path", "").endswith(WORKFLOWS_GOVERNANTA) and _depois_do_start(r)]
    falhas = 0
    for r in nossas:
        if r.get("conclusion") in ("failure", "cancelled", "timed_out"):
            falhas += 1
        else:
            break
    if falhas > MAX_REDISPAROS:
        return {"decisao": "parar", "falhas": falhas}
    espera = BACKOFF_MIN[min(falhas, len(BACKOFF_MIN)) - 1] if falhas else 10
    if nossas and minutos_desde(nossas[0]["updated_at"]) < espera:
        return {"decisao": "esperar", "falhas": falhas, "espera": espera}
    return {"decisao": "disparar", "falhas": falhas, "espera": espera}


def main() -> int:
    runs_resp = gh("GET", f"/actions/runs?branch={TARGET_BRANCH}&per_page=30")
    if "_error" in runs_resp:
        print("[FALHA] Cão de Guarda interrompido por erro ao listar execuções.")
        return 1

    runs = runs_resp.get("workflow_runs", [])
    vivas = [r for r in runs if r.get("status") in ("in_progress", "queued", "waiting")]

    # Preempção de fila: execução esperando cuja cabeça já foi substituída
    # por gravação mais nova sai da fila na hora. Quem já está julgando termina.
    cabeca_atual = None
    ref_resp = gh("GET", f"/git/ref/heads/{TARGET_BRANCH}")
    if "_error" not in ref_resp:
        cabeca_atual = (ref_resp.get("object") or {}).get("sha")

    canceladas = 0
    for r in vivas:
        if cabeca_atual and r.get("status") in ("queued", "waiting") and r.get("head_sha") and r["head_sha"] != cabeca_atual:
            print(
                f"[PREEMPCAO] run={r['id']} ({r.get('name','')}) na fila com cabeca substituida "
                f"({r['head_sha'][:7]} != {cabeca_atual[:7]}); cancelando."
            )
            atual = gh("GET", f"/actions/runs/{r['id']}")
            if atual.get("status") in ("queued", "waiting"):
                gh("POST", f"/actions/runs/{r['id']}/cancel")
                canceladas += 1
            else:
                print(f"[PREEMPCAO] run={r['id']} ja comecou ({atual.get('status')}); nao cancelando.")
    vivas = [r for r in vivas if not (cabeca_atual and r.get("status") in ("queued", "waiting") and r.get("head_sha") and r["head_sha"] != cabeca_atual)]

    for r in vivas:
        run_id = r["id"]
        run_name = r.get("name", "")
        if "watchdog" in run_name.lower() or "cão de guarda" in run_name.lower():
            continue

        jobs_resp = gh("GET", f"/actions/runs/{run_id}/jobs")
        if "_error" in jobs_resp:
            continue

        for job in jobs_resp.get("jobs", []):
            if job.get("status") != "in_progress":
                continue

            started_at = job.get("started_at")
            if not started_at:
                continue

            job_name = job.get("name", "")
            idade = minutos_desde(started_at)
            teto = limite_para_job(job_name)

            if idade > teto:
                print(
                    f"[CANCELAR] run={run_id} ({run_name}) | job='{job_name}' "
                    f"em andamento há {idade:.1f}m > teto={teto}m"
                )
                gh("POST", f"/actions/runs/{run_id}/cancel")
                canceladas += 1
                break

    ativas_validas = [
        r for r in vivas
        if "watchdog" not in r.get("name", "").lower() and "cão de guarda" not in r.get("name", "").lower() and r["id"]
    ]
    if ativas_validas and canceladas == 0:
        print(f"[OK] {len(ativas_validas)} execução(ões) ativa(s) dentro do teto por job. Nada a redisparar.")
        return 0

    estado = ler_estado_ciclo(TARGET_BRANCH, STATE_FILE_PATH)
    print(f"[ESTADO] {TARGET_BRANCH}:{STATE_FILE_PATH} [{STATE_FIELD}] -> {estado!r}")

    # Pacote pendente é construção: quem constrói é a governanta
    # dentro do GitHub, pela porta do Porteiro. Dispara o fluxo
    # dela e encerra esta passagem.
    situacao = situacao_do_pacote(TARGET_BRANCH)
    if situacao and situacao["estado"] in ESTADOS_DECLARADOS:
        for d in situacao["declaracoes"]:
            print(f"[DECLARADO] pendente_{d['estado']} em {d['arquivo']}: {d['motivo']}")
        print(f"[FALHA] Pacote {situacao['tarefa']} continua pendente ({situacao['estado']}); nao resolvido em silencio, nao redisparo.")
        return 1
    tarefa = situacao["tarefa"] if situacao and situacao["estado"] == "ausente" else None
    if tarefa:
        ponto = ler_json_ramo(TARGET_BRANCH, f"{PASTA_RODADAS}/ponto-{tarefa}.json")
        if isinstance(ponto, dict) and ponto.get("parada") and _parada_vale(ponto["parada"]):
            print(f"[PARADA DECLARADA] Pacote {tarefa}: {ponto['parada'].get('motivo')}")
            return 0
        disjuntor = redisparo_da_governanta(runs, cabeca_atual)
        if disjuntor["decisao"] == "esperar":
            print(f"[AGUARDANDO] Pacote {tarefa} pendente, {disjuntor['falhas']} falha(s) seguida(s): "
                  f"espera de {disjuntor['espera']}m.")
            return 0
        if disjuntor["decisao"] == "parar":
            motivo = (f"{disjuntor['falhas']} execucoes seguidas da Governanta sem construcao, "
                      f"{MAX_REDISPAROS} redisparos esgotados")
            print(f"[PARADA DECLARADA] Pacote {tarefa}: {motivo}.")
            res = gh("POST", "/actions/workflows/governanta.yml/dispatches",
                     {"ref": TARGET_BRANCH, "inputs": {"parada": motivo}})
            return 1 if "_error" in res else 0
        print(f"[GOVERNANTA] Pacote {tarefa} sem resultado; disparando governanta.yml em '{TARGET_BRANCH}'.")
        res = gh("POST", "/actions/workflows/governanta.yml/dispatches",
                 {"ref": TARGET_BRANCH, "inputs": {}})
        if "_error" in res:
            print("[FALHA] Disparo da governanta recusado pela API.")
            return 1
        print(f"[OK] Governanta disparada via {_rota_interna()['rota']}.")
        return 0

    if estado not in ESTADOS_AGUARDANDO_ATAQUE:
        print("[OK] Ciclo não está aguardando ataque. Nada a redisparar.")
        return 0

    alvo_runs = [r for r in runs if r.get("path", "").endswith(TARGET_WORKFLOW) and _depois_do_start(r)]
    falhas_seguidas = 0
    for r in alvo_runs:
        if cabeca_atual and r.get("conclusion") == "cancelled" and r.get("head_sha") and r["head_sha"] != cabeca_atual:
            continue
        if r.get("conclusion") in ("failure", "cancelled", "timed_out"):
            falhas_seguidas += 1
        else:
            break

    if falhas_seguidas >= MAX_REDISPAROS:
        ultima = alvo_runs[0]
        print(
            f"[PARADA DECLARADA] {falhas_seguidas}/{MAX_REDISPAROS} falhas seguidas no {TARGET_WORKFLOW} "
            f"(ramo={TARGET_BRANCH}). Última execução: run_id={ultima['id']} ({ultima.get('html_url')}). "
            "Cão de Guarda pausou redisparos para evitar laço."
        )
        _registrar_falha_infra(
            "agendamento_sem_disparo",
            f"{TARGET_WORKFLOW}:{falhas_seguidas}_falhas_seguidas")
        return 0

    if alvo_runs:
        ultima = alvo_runs[0]
        espera_min = BACKOFF_MIN[min(falhas_seguidas - 1, len(BACKOFF_MIN) - 1)] if falhas_seguidas > 0 else 10
        desde_ultima = minutos_desde(ultima["updated_at"])
        if desde_ultima < espera_min:
            print(
                f"[AGUARDANDO] Estado={estado!r}, mas backoff ativo "
                f"({desde_ultima:.1f}m < {espera_min}m). Próxima será {falhas_seguidas + 1}/{MAX_REDISPAROS}."
            )
            return 0

    orcamento = avaliar_orcamento(ler_json_ramo(TARGET_BRANCH, ARQUIVO_ORCAMENTO),
                                  ler_json_ramo(TARGET_BRANCH, ARQUIVO_SEMENTE))
    if orcamento["decisao"] == "corte":
        print(f"[CORTE] Orcamento estourado: {'; '.join(orcamento['motivos'])}. Redisparo cortado; vigia de tempo segue ativa.")
        return 0
    if orcamento["decisao"] == "alerta":
        print(f"[ALERTA] Orcamento: {'; '.join(orcamento['motivos'])}. Segue sem corte e sem derrubar a vigia de tempo.")

    print(
        f"[REDISPARO] Disparando {TARGET_WORKFLOW} em '{TARGET_BRANCH}' "
        f"(estado={estado!r}, forcar_ataque=true, tentativa={falhas_seguidas + 1}/{MAX_REDISPAROS})."
    )
    res = gh(
        "POST",
        f"/actions/workflows/{TARGET_WORKFLOW}/dispatches",
        {
            "ref": TARGET_BRANCH,
            "inputs": {"forcar_ataque": "true"},
        },
    )
    if "_error" in res:
        print("[FALHA] Redisparo recusado pela API.")
        return 1

    print("[OK] Redisparo aceito pelo GitHub Actions.")
    return 0


# Ligado so enquanto ha trabalho: estas marcas dizem que algo esta rodando ou
# com nova tentativa marcada. Qualquer outro desfecho desliga a corrente.
MARCAS_DE_TRABALHO = ("[AGUARDANDO]", "[GOVERNANTA]", "[REDISPARO]", "[CANCELAR]", "[PREEMPCAO]",
                      "execução(ões) ativa(s)", "interrompido por erro ao listar")
MAX_PASSAGENS = 24


def decidir_continuidade(saida: str, passagem: int) -> tuple[bool, str]:
    linhas = [l for l in saida.splitlines() if l.strip()]
    ultima = linhas[-1] if linhas else "sem saida"
    if not any(m in saida for m in MARCAS_DE_TRABALHO):
        paradas = [l for l in linhas if "[PARADA DECLARADA]" in l]
        return False, paradas[-1] if paradas else ultima
    if passagem >= MAX_PASSAGENS:
        return False, f"limite de {MAX_PASSAGENS} passagens por start; dê um novo start para seguir"
    return True, ultima


def vigiar() -> int:
    """Uma passagem da vigia. Diz ao fluxo se a proxima deve existir."""
    import contextlib
    import io

    copia = io.StringIO()
    try:
        with contextlib.redirect_stdout(copia):
            codigo = main()
    finally:
        print(copia.getvalue(), end="")
    passagem = os.environ.get("FUSION_PASSAGEM", "")
    seguir, motivo = decidir_continuidade(copia.getvalue(), int(passagem) if passagem.isdigit() else 1)
    recado = f"[LIGADO] {motivo}" if seguir else f"[DESLIGADO] {motivo}"
    print(recado)
    for nome, texto in (("GITHUB_OUTPUT", f"continuar={'sim' if seguir else 'nao'}\n"),
                        ("GITHUB_STEP_SUMMARY", recado + "\n")):
        if os.environ.get(nome):
            with open(os.environ[nome], "a", encoding="utf-8") as f:
                f.write(texto)
    return codigo


if __name__ == "__main__":
    raise SystemExit(vigiar())
