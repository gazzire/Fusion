import concurrent.futures
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from verifier import run_cmd, sha256_file, verify_worktree

ROOT = Path(__file__).resolve().parent.parent
KERNEL_DIR = ROOT / "kernel"
RUNS_DIR = ROOT / "runs"
LEDGER_DIR = ROOT / "ledger"
GRAVEYARD = ROOT / "evolve" / "graveyard.jsonl"


def snapshot_kernel_hashes() -> dict[str, str]:
    hashes = {}
    for p in KERNEL_DIR.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts:
            hashes[str(p.relative_to(ROOT))] = sha256_file(p)
    return hashes


def append_jsonl(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")


def create_worktree(wt_path: Path, branch: str) -> None:
    if wt_path.exists():
        remove_worktree(wt_path, branch)
    wt_path.parent.mkdir(parents=True, exist_ok=True)
    code, out, _ = run_cmd(
        ["git", "worktree", "add", "-B", branch, str(wt_path)],
        ROOT,
        timeout_s=20,
    )
    if code != 0:
        raise RuntimeError(f"Erro ao criar worktree {branch}: {out}")


def remove_worktree(wt_path: Path, branch: str) -> None:
    run_cmd(["git", "worktree", "remove", "--force", str(wt_path)], ROOT, timeout_s=15)
    run_cmd(["git", "branch", "-D", branch], ROOT, timeout_s=10)


def run_hypothesis(
    hyp_id: str,
    run_id: str,
    agent_cmd: list[str],
    kernel_hashes: dict[str, str],
    test_cmd: list[str],
    hidden_test_cmd: list[str] | None,
    stage_timeout_s: int,
) -> dict:
    wt = RUNS_DIR / run_id / f"wt-{hyp_id}"
    branch = f"exp/{run_id}-{hyp_id}"
    t0 = time.perf_counter()

    create_worktree(wt, branch)

    # Executa o agente de terminal (Codex / Claude Code / OpenCode / Ollama)
    a_code, a_out, a_ms = run_cmd(agent_cmd, wt, timeout_s=stage_timeout_s)
    if a_code != 0:
        elapsed = int((time.perf_counter() - t0) * 1000)
        entry = {
            "hyp_id": hyp_id,
            "passed": False,
            "failed_level": 0,
            "elapsed_ms": elapsed,
            "agent_ms": a_ms,
            "log": f"[Agente falhou exit={a_code} em {a_ms}ms] {a_out[:300]}",
        }
        append_jsonl(GRAVEYARD, {"run_id": run_id, "hyp_id": hyp_id, "error": entry["log"]})
        remove_worktree(wt, branch)
        return entry

    # Roda o Juiz Híbrido Fail-Fast
    ver = verify_worktree(wt, kernel_hashes, test_cmd, hidden_test_cmd, timeout_s=30)
    ver["hyp_id"] = hyp_id
    ver["agent_ms"] = a_ms
    ver["total_ms"] = int((time.perf_counter() - t0) * 1000)

    if not ver["passed"]:
        append_jsonl(
            GRAVEYARD,
            {
                "run_id": run_id,
                "hyp_id": hyp_id,
                "level": ver["failed_level"],
                "error": ver["log"][:300],
            },
        )
    return ver


def run_round(
    hypotheses: dict[str, list[str]],
    test_cmd: list[str],
    hidden_test_cmd: list[str] | None = None,
    stage_timeout_s: int = 120,
) -> dict:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    kernel_hashes = snapshot_kernel_hashes()
    t0 = time.perf_counter()

    results = []
    winner = None

    # Execução em paralelo com corte rápido (First-to-Pass)
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(hypotheses)) as pool:
        future_map = {
            pool.submit(
                run_hypothesis,
                hyp_id,
                run_id,
                cmd,
                kernel_hashes,
                test_cmd,
                hidden_test_cmd,
                stage_timeout_s,
            ): hyp_id
            for hyp_id, cmd in hypotheses.items()
        }

        for fut in concurrent.futures.as_completed(future_map):
            res = fut.result()
            results.append(res)
            if res["passed"] and winner is None:
                winner = res
                # Cancela tarefas ainda pendentes na fila para ganhar tempo
                for pending in future_map:
                    if not pending.done():
                        pending.cancel()
                break

    round_ms = int((time.perf_counter() - t0) * 1000)

    pack_hashes = None
    if winner is not None:
        pack_hashes = save_fusion_pack(run_id, winner["hyp_id"], winner)

    # Promoção obrigatória para o ledger permanente antes da limpeza
    ledger_record = {
        "run_id": run_id,
        "round_ms": round_ms,
        "kernel_hash_root": hashlib.sha256(
            json.dumps(kernel_hashes, sort_keys=True).encode()
        ).hexdigest(),
        "winner": winner["hyp_id"] if winner else None,
        "simplicity_score": winner["simplicity_score"] if winner else None,
        "results": results,
    }
    append_jsonl(LEDGER_DIR / f"{run_id}.jsonl", ledger_record)

    # Limpa worktrees temporárias (mantendo apenas o registro no ledger)
    for hyp_id in hypotheses:
        wt = RUNS_DIR / run_id / f"wt-{hyp_id}"
        branch = f"exp/{run_id}-{hyp_id}"
        if wt.exists():
            remove_worktree(wt, branch)

    return ledger_record


if __name__ == "__main__":
    prompt = "Leia seed.yaml e implemente a tarefa passando nos testes. Não toque em kernel/."

    hipoteses = {
        "A": ["codex", "--quiet", prompt],          # OpenAI Codex CLI
        "B": ["claude", "-p", prompt],              # Claude Code CLI
        # Alternativa local ultra-rápida:
        # "C": ["ollama", "run", "qwen2.5-coder", prompt],
    }

    out = run_round(
        hypotheses=hipoteses,
        test_cmd=["python", "-m", "unittest"],
        hidden_test_cmd=None,
        stage_timeout_s=120,
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
