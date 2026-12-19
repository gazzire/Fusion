import concurrent.futures
import hashlib
import json
import subprocess
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from verifier import run_cmd, sha256_file, verify_worktree

ROOT = Path(__file__).resolve().parent.parent
KERNEL_DIR = ROOT / "kernel"
POOL_DIR = ROOT / "runs" / "pool"
LEDGER_DIR = ROOT / "ledger"
FUSION_PACK_DIR = ROOT / "fusion_pack"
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


def acquire_worktree(slot_id: str) -> Path:
    """Reaproveita worktree pré-aquecida (zero cold start)."""
    wt = POOL_DIR / f"wt-{slot_id}"
    branch = f"pool/{slot_id}"

    if not wt.exists():
        POOL_DIR.mkdir(parents=True, exist_ok=True)
        code, out, _ = run_cmd(
            ["git", "worktree", "add", "-B", branch, str(wt), "HEAD"],
            ROOT,
            timeout_s=20,
        )
        if code != 0:
            raise RuntimeError(f"Falha ao criar slot {slot_id}: {out}")
    else:
        run_cmd(["git", "reset", "--hard", "HEAD"], wt, timeout_s=10)
        run_cmd(["git", "clean", "-fdx"], wt, timeout_s=10)

    return wt


def kernel_intact(wt: Path, kernel_hashes: dict[str, str]) -> bool:
    for rel_path, expected in kernel_hashes.items():
        target = wt / rel_path
        if not target.exists() or sha256_file(target) != expected:
            return False
    return True


def run_agent_with_early_kill(
    cmd: list[str],
    wt: Path,
    kernel_hashes: dict[str, str],
    stop_event: threading.Event,
    timeout_s: int,
) -> tuple[int, str, int, str | None]:
    """
    Executa o agente via Popen com Early Kill:
    - Cancela se outra hipótese já venceu (stop_event)
    - Mata na hora se tocar em kernel/
    - Mata na hora se repetir a mesma linha de erro 3x seguidas
    """
    t0 = time.perf_counter()
    lines_seen: Counter[str] = Counter()
    output_tail: list[str] = []
    kill_reason: str | None = None

    proc = subprocess.Popen(
        cmd,
        cwd=str(wt),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        shell=True,
    )

    def watchdog() -> None:
        nonlocal kill_reason
        while proc.poll() is None:
            if stop_event.is_set():
                kill_reason = "CANCELLED_BY_WINNER"
                proc.kill()
                return
            if (time.perf_counter() - t0) > timeout_s:
                kill_reason = f"TIMEOUT_{timeout_s}S"
                proc.kill()
                return
            if not kernel_intact(wt, kernel_hashes):
                kill_reason = "KERNEL_VIOLATION"
                proc.kill()
                return
            time.sleep(0.2)

    wd = threading.Thread(target=watchdog, daemon=True)
    wd.start()

    try:
        if proc.stdout is not None:
            for line in proc.stdout:
                s = line.strip()
                if s:
                    output_tail.append(s)
                    if len(output_tail) > 30:
                        output_tail.pop(0)
                    lines_seen[s] += 1
                    # Detecta loop de erro repetido
                    if len(s) > 15 and lines_seen[s] >= 3 and "err" in s.lower():
                        kill_reason = f"ERROR_LOOP: {s[:120]}"
                        proc.kill()
                        break
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    code = -1 if kill_reason else proc.returncode
    return code, "\n".join(output_tail), elapsed_ms, kill_reason


def save_fusion_pack(run_id: str, hyp_id: str, wt: Path, winner: dict) -> dict[str, str]:
    pack_dir = FUSION_PACK_DIR / run_id
    pack_dir.mkdir(parents=True, exist_ok=True)

    _, diff_out, _ = run_cmd(["git", "diff"], wt, timeout_s=15)
    diff_path = pack_dir / "diff.patch"
    diff_path.write_text(diff_out, encoding="utf-8")

    proof_path = pack_dir / "proof.log"
    proof_path.write_text(
        f"run_id={run_id}\n"
        f"winner={hyp_id}\n"
        f"total_ms={winner['total_ms']}\n"
        f"agent_ms={winner['agent_ms']}\n"
        f"simplicity_score={winner['simplicity_score']}\n"
        f"---\n{winner['log']}\n",
        encoding="utf-8",
    )

    return {
        "diff_patch_sha256": sha256_file(diff_path),
        "proof_log_sha256": sha256_file(proof_path),
    }


def run_hypothesis(
    hyp_id: str,
    run_id: str,
    agent_cmd: list[str],
    kernel_hashes: dict[str, str],
    test_cmd: list[str],
    hidden_test_cmd: list[str] | None,
    stage_timeout_s: int,
    stop_event: threading.Event,
) -> dict:
    t0 = time.perf_counter()
    wt = acquire_worktree(hyp_id)

    a_code, a_out, a_ms, kill_reason = run_agent_with_early_kill(
        agent_cmd, wt, kernel_hashes, stop_event, stage_timeout_s
    )

    if kill_reason or a_code != 0:
        elapsed = int((time.perf_counter() - t0) * 1000)
        reason = kill_reason or f"EXIT_{a_code}"
        entry = {
            "hyp_id": hyp_id,
            "passed": False,
            "failed_level": 0,
            "agent_ms": a_ms,
            "total_ms": elapsed,
            "kill_reason": reason,
            "log": f"[{reason}] {a_out[:300]}",
        }
        if kill_reason != "CANCELLED_BY_WINNER":
            append_jsonl(
                GRAVEYARD,
                {"run_id": run_id, "hyp_id": hyp_id, "reason": reason, "error": a_out[:200]},
            )
        return entry

    ver = verify_worktree(wt, kernel_hashes, test_cmd, hidden_test_cmd, timeout_s=30)
    ver["hyp_id"] = hyp_id
    ver["agent_ms"] = a_ms
    ver["total_ms"] = int((time.perf_counter() - t0) * 1000)
    ver["wt"] = str(wt)

    if not ver["passed"]:
        append_jsonl(
            GRAVEYARD,
            {
                "run_id": run_id,
                "hyp_id": hyp_id,
                "level": ver["failed_level"],
                "error": ver["log"][:200],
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
    stop_event = threading.Event()
    t0 = time.perf_counter()

    results = []
    winner = None
    pack_hashes = None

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
                stop_event,
            ): hyp_id
            for hyp_id, cmd in hypotheses.items()
        }

        for fut in concurrent.futures.as_completed(future_map):
            res = fut.result()
            results.append(res)
            if res["passed"] and winner is None:
                winner = res
                stop_event.set()  # Early Kill nas concorrentes
                pack_hashes = save_fusion_pack(run_id, res["hyp_id"], Path(res["wt"]), res)

    round_ms = int((time.perf_counter() - t0) * 1000)

    # Remove caminho local de wt antes de gravar no ledger
    for r in results:
        r.pop("wt", None)

    ledger_record = {
        "run_id": run_id,
        "round_ms": round_ms,
        "kernel_hash_root": hashlib.sha256(
            json.dumps(kernel_hashes, sort_keys=True).encode()
        ).hexdigest(),
        "winner": winner["hyp_id"] if winner else None,
        "simplicity_score": winner["simplicity_score"] if winner else None,
        "pack_hashes": pack_hashes,
        "results": results,
    }
    append_jsonl(LEDGER_DIR / f"{run_id}.jsonl", ledger_record)
    return ledger_record


if __name__ == "__main__":
    prompt = "Leia seed.yaml e implemente a tarefa passando nos testes. Não toque em kernel/."
    hipoteses = {
        "A": ["codex", "--quiet", prompt],
        "B": ["claude", "-p", prompt],
    }
    out = run_round(
        hypotheses=hipoteses,
        test_cmd=["python", "-m", "unittest"],
        hidden_test_cmd=None,
        stage_timeout_s=120,
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
