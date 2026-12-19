FUSION_PACK_DIR = ROOT / "fusion_pack"


def save_fusion_pack(run_id: str, hyp_id: str, winner: dict) -> dict[str, str]:
    wt = RUNS_DIR / run_id / f"wt-{hyp_id}"
    pack_dir = FUSION_PACK_DIR / run_id
    pack_dir.mkdir(parents=True, exist_ok=True)

    # Captura apenas o diff limpo da hipótese vencedora
    _, diff_out, _ = run_cmd(["git", "diff"], wt, timeout_s=15)
    diff_path = pack_dir / "diff.patch"
    diff_path.write_text(diff_out, encoding="utf-8")

    # Salva a prova real e o tempo total de conclusão
    proof_path = pack_dir / "proof.log"
    proof_path.write_text(
        f"run_id={run_id}\n"
        f"winner={hyp_id}\n"
        f"elapsed_ms={winner['total_ms']}\n"
        f"agent_ms={winner['agent_ms']}\n"
        f"simplicity_score={winner['simplicity_score']}\n"
        f"---\n{winner['log']}\n",
        encoding="utf-8",
    )

    return {
        "diff_patch_sha256": sha256_file(diff_path),
        "proof_log_sha256": sha256_file(proof_path),
    }
