import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "kernel"))
sys.path.insert(0, str(ROOT / "evolve"))

from canary_check import run_canaries
from context_builder import build_prompt
from orchestrator import LEDGER_DIR, FUSION_PACK_DIR, run_round, snapshot_kernel_hashes
from promoter import LIBRARY_DIR, INDEX_FILE, promote_clean_streaks
from router import load_stats, select_agents
from verifier import run_cmd


def cmd_plant(args: argparse.Namespace) -> int:
    seed_path = Path(args.seed)
    if not seed_path.exists():
        print(f"Erro: semente não encontrada: {seed_path}")
        return 1

    # 1. Valida o juiz antes de gastar tempo com agentes
    ok, msg = run_canaries(snapshot_kernel_hashes())
    if not ok:
        print(f"[ABORTADO] {msg}")
        return 1
    print(f"[OK] {msg}")

    # 2. Monta prompt enxuto (semente + graveyard + library)
    prompt = build_prompt(seed_path)

    # 3. Seleciona os agentes mais rápidos/confiáveis
    todos = {
        "codex": ["codex", "--quiet", prompt],
        "claude": ["claude", "-p", prompt],
        # "ollama": ["ollama", "run", "qwen2.5-coder", prompt],
    }
    hipoteses = select_agents(todos, slots=args.slots)
    print(f"[CORRIDA] Agentes selecionados: {list(hipoteses.keys())}")

    # 4. Dispara rodada em paralelo com Early Kill + Fail-Fast
    rec = run_round(
        hypotheses=hipoteses,
        test_cmd=args.test.split(),
        stage_timeout_s=args.timeout,
    )

    # 5. Auto-promoção se completou 2 vitórias limpas seguidas
    promoted = promote_clean_streaks() if rec.get("winner") else []
    rec["promoted_count"] = len(promoted)

    print(json.dumps(rec, indent=2, ensure_ascii=False))
    return 0 if rec.get("winner") else 1


def cmd_status(_: argparse.Namespace) -> int:
    stats = load_stats()
    ledger_files = sorted(LEDGER_DIR.glob("*.jsonl")) if LEDGER_DIR.exists() else []
    lib_count = 0
    if INDEX_FILE.exists():
        lib_count = sum(1 for ln in INDEX_FILE.read_text(encoding="utf-8").splitlines() if ln.strip())

    print("=== FUSION v2 STATUS ===")
    print(f"Rodadas no ledger: {len(ledger_files)}")
    print(f"Itens em evolve/library/: {lib_count}")
    if ledger_files:
        last = json.loads(ledger_files[-1].read_text(encoding="utf-8").splitlines()[-1])
        print(
            f"Última rodada: {last.get('run_id')} | "
            f"winner={last.get('winner')} | "
            f"tempo={last.get('round_ms')}ms | "
            f"score={last.get('simplicity_score')}"
        )
    if stats:
        print("Ranking do router:")
        for agent, s in sorted(stats.items(), key=lambda x: -x[1]["score"]):
            print(
                f"  - {agent}: score={s['score']} | "
                f"wins={s['wins']}/{s['runs']} | "
                f"avg={int(s['avg_ms'])}ms"
            )
    return 0


def cmd_merge(args: argparse.Namespace) -> int:
    patch_path = FUSION_PACK_DIR / args.run_id / "diff.patch"
    if not patch_path.exists():
        print(f"Erro: diff.patch não encontrado em {patch_path}")
        return 1

    code, out, ms = run_cmd(["git", "apply", str(patch_path)], ROOT, timeout_s=15)
    if code != 0:
        print(f"[FALHA] git apply falhou em {ms}ms:\n{out}")
        return code

    print(f"[OK] Fusão aplicada com sucesso ({args.run_id}) em {ms}ms.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="fusion", description="CLI da FUSION v2")
    sub = parser.add_subparsers(dest="command", required=True)

    p_plant = sub.add_parser("plant", help="Planta uma semente e executa a rodada")
    p_plant.add_argument("seed", help="Caminho para o seed.yaml")
    p_plant.add_argument("--test", default="python -m unittest", help="Comando de teste")
    p_plant.add_argument("--slots", type=int, default=2, help="Quantidade de agentes em paralelo")
    p_plant.add_argument("--timeout", type=int, default=120, help="Timeout por agente (s)")
    p_plant.set_defaults(func=cmd_plant)

    p_status = sub.add_parser("status", help="Mostra o placar e velocidade do sistema")
    p_status.set_defaults(func=cmd_status)

    p_merge = sub.add_parser("merge", help="Aplica o diff.patch vencedor no repositório principal")
    p_merge.add_argument("run_id", help="ID da rodada (pasta em fusion_pack/)")
    p_merge.set_defaults(func=cmd_merge)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
