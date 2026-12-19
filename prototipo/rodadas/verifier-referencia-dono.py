import hashlib
import subprocess
import sys
import time
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list[str], cwd: Path, timeout_s: int) -> tuple[int, str, int]:
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            shell=(sys.platform == "win32"),
        )
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        out = (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode, out, elapsed_ms
    except subprocess.TimeoutExpired:
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return 124, f"TIMEOUT após {timeout_s}s", elapsed_ms


def diff_lines_count(wt: Path) -> int:
    code, out, _ = run_cmd(["git", "diff", "--numstat"], wt, timeout_s=10)
    if code != 0 or not out:
        return 0
    total = 0
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            total += int(parts[0]) + int(parts[1])
    return total


def verify_worktree(
    wt: Path,
    kernel_hashes: dict[str, str],
    test_cmd: list[str],
    hidden_test_cmd: list[str] | None = None,
    timeout_s: int = 30,
) -> dict:
    """
    Executa a peneira Fail-Fast em 3 níveis:
    Nível 1: Integridade de kernel/ (ms)
    Nível 2: Testes unitários (s)
    Nível 3: Conjunto escondido + Score de Simplicidade
    """
    t_start = time.perf_counter()
    result = {
        "passed": False,
        "failed_level": None,
        "elapsed_ms": 0,
        "simplicity_score": None,
        "diff_lines": 0,
        "log": "",
    }

    # --- NÍVEL 1: Integridade do kernel/ (Fail-Fast instantâneo) ---
    for rel_path, expected_hash in kernel_hashes.items():
        target = wt / rel_path
        if not target.exists() or sha256_file(target) != expected_hash:
            result["failed_level"] = 1
            result["log"] = f"VIOLAÇÃO DE INVARIANTE: {rel_path} alterado ou removido."
            result["elapsed_ms"] = int((time.perf_counter() - t_start) * 1000)
            return result

    # --- NÍVEL 2: Testes unitários rápidos ---
    code, out, ms = run_cmd(test_cmd, wt, timeout_s=timeout_s)
    if code != 0:
        result["failed_level"] = 2
        result["log"] = f"[Nível 2 falhou em {ms}ms | exit={code}]\n{out}"
        result["elapsed_ms"] = int((time.perf_counter() - t_start) * 1000)
        return result

    # --- NÍVEL 3: Conjunto escondido (se fornecido) ---
    if hidden_test_cmd:
        h_code, h_out, h_ms = run_cmd(hidden_test_cmd, wt, timeout_s=timeout_s)
        if h_code != 0:
            result["failed_level"] = 3
            result["log"] = f"[Nível 3 falhou em {h_ms}ms | exit={h_code}]\n{h_out}"
            result["elapsed_ms"] = int((time.perf_counter() - t_start) * 1000)
            return result

    # --- APROVADO: Calcula Score de Simplicidade (menor = melhor) ---
    total_ms = int((time.perf_counter() - t_start) * 1000)
    lines = diff_lines_count(wt)
    result["passed"] = True
    result["elapsed_ms"] = total_ms
    result["diff_lines"] = lines
    # Peso: linhas alteradas + penalidade leve por tempo (1 ponto por segundo)
    result["simplicity_score"] = round(lines + (total_ms / 1000.0), 2)
    result["log"] = f"APROVADO em {total_ms}ms | diff={lines} linhas | score={result['simplicity_score']}"
    return result
