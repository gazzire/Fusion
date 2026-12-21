import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER_DIR = ROOT / "ledger"


def load_stats() -> dict[str, dict]:
    """Lê todo o ledger/*.jsonl e calcula taxa de vitória e tempo médio por agente."""
    stats: dict[str, dict] = defaultdict(
        lambda: {"runs": 0, "wins": 0, "total_ms": 0, "avg_ms": 0.0, "score": 0.0}
    )

    if not LEDGER_DIR.exists():
        return {}

    for path in sorted(LEDGER_DIR.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue

                winner = rec.get("winner")
                for res in rec.get("results", []):
                    hyp_id = res.get("hyp_id")
                    if not hyp_id:
                        continue
                    # Ignora cancelamentos por Early Kill de outro vencedor para não distorcer a média
                    if res.get("kill_reason") == "CANCELLED_BY_WINNER":
                        continue

                    s = stats[hyp_id]
                    s["runs"] += 1
                    s["total_ms"] += res.get("total_ms", 0)
                    if hyp_id == winner and res.get("passed"):
                        s["wins"] += 1

    # Calcula score: privilegia alta taxa de vitória e menor tempo de conclusão
    for hyp_id, s in stats.items():
        if s["runs"] > 0:
            win_rate = s["wins"] / s["runs"]
            s["avg_ms"] = s["total_ms"] / s["runs"]
            # Fórmula simples e rápida: taxa de vitória dividida pelo tempo em segundos (com piso de 1s)
            avg_sec = max(s["avg_ms"] / 1000.0, 1.0)
            s["score"] = round((win_rate * 100.0) / avg_sec, 3)

    return dict(stats)


def select_agents(
    available: dict[str, list[str]],
    slots: int = 2,
) -> dict[str, list[str]]:
    """
    Retorna os `slots` agentes selecionados:
    - 1º slot: maior score (mais rápido e confiável)
    - Demais slots: garante heterogeneidade (prioriza agentes com menos rodadas ou próximo maior score)
    """
    if len(available) <= slots:
        return dict(available)

    stats = load_stats()
    ids = list(available.keys())

    # Sem histórico suficiente: usa os primeiros da lista
    if not stats:
        return {k: available[k] for k in ids[:slots]}

    # Ordena do maior score para o menor (quem nunca rodou ganha prioridade de exploração)
    ranked = sorted(
        ids,
        key=lambda k: (
            0 if k not in stats else 1,
            -stats[k]["score"] if k in stats else 0.0,
        ),
    )
    return {k: available[k] for k in ranked[:slots]}
