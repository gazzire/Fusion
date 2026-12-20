import base64
import json
import os
import urllib.error
import urllib.request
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


def limite_para_job(job_name: str) -> int:
    n = job_name.lower()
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


def pacote_pendente(branch: str) -> str | None:
    """Tarefa do pacote sem resultado gravado, ou None. Pacote
    pendente é trabalho da executora dentro do GitHub."""
    pacote = ler_json_ramo(branch, "prototipo/rodadas/pacote-muse.json")
    if not pacote or not pacote.get("tarefa"):
        return None
    if ler_estado_ciclo(branch, STATE_FILE_PATH) == "aguardando_ataque_claude":
        # Construção entregue e julgada: quem anda agora é o ataque,
        # não uma reconstrução do mesmo pacote.
        return None
    tarefa = str(pacote["tarefa"])
    resultado = gh("GET", f"/contents/prototipo/rodadas/resultado-muse-{tarefa}.json?ref={branch}")
    if "_error" in resultado:
        return tarefa
    return None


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

    # Pacote pendente é construção: quem constrói é a executora
    # dentro do GitHub, pela porta do Porteiro. Dispara o fluxo
    # dela e encerra esta passagem.
    tarefa = pacote_pendente(TARGET_BRANCH)
    if tarefa:
        exec_runs = [r for r in runs if r.get("path", "").endswith("executora.yml")]
        if exec_runs and minutos_desde(exec_runs[0]["updated_at"]) < 10:
            print(f"[AGUARDANDO] Pacote {tarefa} pendente, mas executora disparada há menos de 10m.")
            return 0
        print(f"[EXECUTORA] Pacote {tarefa} sem resultado; disparando executora.yml em '{TARGET_BRANCH}'.")
        res = gh("POST", "/actions/workflows/executora.yml/dispatches",
                 {"ref": TARGET_BRANCH, "inputs": {}})
        if "_error" in res:
            print("[FALHA] Disparo da executora recusado pela API.")
            return 1
        print("[OK] Executora disparada.")
        return 0

    if estado not in ESTADOS_AGUARDANDO_ATAQUE:
        print("[OK] Ciclo não está aguardando ataque. Nada a redisparar.")
        return 0

    alvo_runs = [r for r in runs if r.get("path", "").endswith(TARGET_WORKFLOW)]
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


if __name__ == "__main__":
    raise SystemExit(main())
