import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAVEYARD = ROOT / "evolve" / "graveyard.jsonl"
LIBRARY_INDEX = ROOT / "evolve" / "library" / "index.jsonl"


def tail_jsonl(path: Path, limit: int = 3) -> list[dict]:
    if not path.exists():
        return []
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    items: list[dict] = []
    for ln in lines[-limit:]:
        try:
            items.append(json.loads(ln))
        except json.JSONDecodeError:
            continue
    return items


def build_prompt(seed_path: Path, max_errors: int = 3) -> str:
    seed_text = seed_path.read_text(encoding="utf-8").strip() if seed_path.exists() else str(seed_path)

    parts = [
        "OBJETIVO (SEMENTE):",
        seed_text,
        "",
        "INVARIANTE ABSOLUTO: Não crie, edite ou apague nada dentro de kernel/.",
    ]

    # Injeta apenas os erros recentes para não repetir falha
    recent_errors = tail_jsonl(GRAVEYARD, limit=max_errors)
    if recent_errors:
        parts.append("")
        parts.append("EVITE REPETIR ESTAS FALHAS RECENTES:")
        for e in recent_errors:
            reason = e.get("reason") or f"level_{e.get('level')}"
            err = (e.get("error") or "").replace("\n", " ")[:120]
            parts.append(f"- [{reason}] {err}")

    # Injeta ponteiro para a última receita provada na biblioteca viva
    latest_lib = tail_jsonl(LIBRARY_INDEX, limit=1)
    if latest_lib:
        lib = latest_lib[0]
        parts.append("")
        parts.append(
            f"REFERÊNCIA PROVADA: {lib.get('patch_file')} "
            f"(agente={lib.get('winner_agent')}, score={lib.get('simplicity_score')}, {lib.get('round_ms')}ms)."
        )

    parts.append("")
    parts.append("Responda de forma direta e altere apenas os arquivos necessários para passar nos testes.")
    return "\n".join(parts)


if __name__ == "__main__":
    print(build_prompt(ROOT / "seed.yaml"))
