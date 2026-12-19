import shutil
import tempfile
from pathlib import Path

from verifier import verify_worktree


def run_canaries(kernel_hashes: dict[str, str], timeout_s: int = 10) -> tuple[bool, str]:
    """
    Valida o verifier.py antes de iniciar a rodada:
    - good_case DEVE passar (exit 0)
    - bad_case DEVE falhar (exit != 0)
    """
    with tempfile.TemporaryDirectory(prefix="fusion_canary_") as tmp:
        base = Path(tmp)

        # Cria snapshot mínimo de kernel/ dentro dos canários para o Nível 1
        for case_name in ("good", "bad"):
            case_dir = base / case_name
            case_dir.mkdir(parents=True, exist_ok=True)
            for rel_path in kernel_hashes:
                src = Path(__file__).resolve().parent.parent / rel_path
                dst = case_dir / rel_path
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

        # Canário BOM (deve passar)
        good_dir = base / "good"
        good_res = verify_worktree(
            good_dir,
            kernel_hashes,
            test_cmd=["python", "-c", "assert 1 + 1 == 2"],
            timeout_s=timeout_s,
        )
        if not good_res["passed"]:
            return False, f"CANÁRIO BOM FALHOU (falso-negativo no juiz): {good_res['log']}"

        # Canário RUIM (deve reprovar)
        bad_dir = base / "bad"
        bad_res = verify_worktree(
            bad_dir,
            kernel_hashes,
            test_cmd=["python", "-c", "assert 1 + 1 == 3"],
            timeout_s=timeout_s,
        )
        if bad_res["passed"]:
            return False, "CANÁRIO RUIM PASSOU (falso-positivo no juiz): verifier comprometido."

    return True, "Canários OK (juiz íntegro)."


if __name__ == "__main__":
    from orchestrator import snapshot_kernel_hashes

    ok, msg = run_canaries(snapshot_kernel_hashes())
    print(f"[{'OK' if ok else 'FALHA'}] {msg}")
    raise SystemExit(0 if ok else 1)
