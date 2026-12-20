import json
import sys
from pathlib import Path


def load_report(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Relatório não encontrado: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Formato inválido em {path}: esperado objeto JSON.")
    return data


def _norm_falhas(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    return sorted(str(x).strip() for x in raw if str(x).strip())


def _parse_elapsed_ms(entry: dict) -> int | None:
    raw = entry.get("elapsed_ms")
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return None
    val = int(raw)
    return val if val >= 0 else None


def compare(baseline_path: Path, candidate_path: Path) -> int:
    base = load_report(baseline_path)
    cand = load_report(candidate_path)

    base_id = str(base.get("build_id") or "").strip()
    cand_id = str(cand.get("build_id") or "").strip()
    if not base_id or not cand_id:
        print("[FALHA] Campo 'build_id' obrigatório em ambos os relatórios para garantir comparação da mesma construção.")
        return 1
    if base_id != cand_id:
        print(f"[FALHA] Construções diferentes: baseline='{base_id}' != candidato='{cand_id}'. Comparação inválida.")
        return 1

    base_attacks = base.get("ataques")
    cand_attacks = cand.get("ataques")
    if not isinstance(base_attacks, dict) or not base_attacks:
        print("[FALHA] Relatório base não possui mapa 'ataques' válido.")
        return 1
    if not isinstance(cand_attacks, dict):
        print("[FALHA] Relatório candidato não possui mapa 'ataques' válido.")
        return 1

    todos_ataques = sorted(set(base_attacks.keys()) | set(cand_attacks.keys()))

    divergencias = 0
    total_base_ms = 0
    total_cand_ms = 0
    medicao_completa = True

    print(f"BUILD_ID: {base_id}\n")
    print(
        f"{'ATAQUE':<8} | {'BASE':<6} | {'CAND':<6} | {'BASE (ms)':>10} | "
        f"{'CAND (ms)':>10} | {'DELTA (ms)':>11} | {'FALHAS':<12} | {'STATUS'}"
    )
    print("-" * 102)

    for atk in todos_ataques:
        in_base = atk in base_attacks
        in_cand = atk in cand_attacks

        b = base_attacks.get(atk) or {}
        c = cand_attacks.get(atk) or {}

        b_ver = str(b.get("veredito", "MISSING")).lower() if in_base else "-"
        c_ver = str(c.get("veredito", "MISSING")).lower() if in_cand else "-"
        b_falhas = _norm_falhas(b.get("falhas_confirmadas")) if in_base else []
        c_falhas = _norm_falhas(c.get("falhas_confirmadas")) if in_cand else []
        b_ms = _parse_elapsed_ms(b) if in_base else None
        c_ms = _parse_elapsed_ms(c) if in_cand else None

        b_ms_str = str(b_ms) if b_ms is not None else "AUSENTE"
        c_ms_str = str(c_ms) if c_ms is not None else "AUSENTE"

        if b_ms is not None and c_ms is not None:
            total_base_ms += b_ms
            total_cand_ms += c_ms
            delta_str = f"{c_ms - b_ms:+d}"
        else:
            delta_str = "N/A"
            medicao_completa = False

        if in_base and not in_cand:
            status = "AUSENTE (no candidato)"
            falha_info = f"{len(b_falhas)}->-"
            divergencias += 1
        elif in_cand and not in_base:
            status = "NOVO (no candidato)"
            falha_info = f"->{len(c_falhas)}"
            divergencias += 1
        elif b_ms is None or c_ms is None:
            status = "SEM MEDIÇÃO"
            falha_info = f"{len(b_falhas)}/{len(c_falhas)}"
            divergencias += 1
        elif b_ver != c_ver:
            status = "DIVERGENTE (veredito)"
            falha_info = f"{len(b_falhas)}->{len(c_falhas)}"
            divergencias += 1
        elif b_falhas != c_falhas:
            status = "DIVERGENTE (falhas)"
            falha_info = f"{len(b_falhas)}->{len(c_falhas)}"
            divergencias += 1
        else:
            status = "OK"
            falha_info = f"{len(b_falhas)}={len(c_falhas)}"

        print(
            f"{atk:<8} | {b_ver:<6} | {c_ver:<6} | {b_ms_str:>10} | "
            f"{c_ms_str:>10} | {delta_str:>11} | {falha_info:<12} | {status}"
        )

    print("-" * 102)
    if medicao_completa and total_base_ms > 0:
        economia_ms = total_base_ms - total_cand_ms
        economia_pct = economia_ms / total_base_ms * 100.0
        print(
            f"TOTAL    | {'-':<6} | {'-':<6} | {total_base_ms:>10} | {total_cand_ms:>10} | "
            f"{-economia_ms:>+11} | {'-':<12} | economia={economia_pct:.1f}%"
        )
    else:
        print(
            f"TOTAL    | {'-':<6} | {'-':<6} | {'INCOMPLETO':>10} | {'INCOMPLETO':>10} | "
            f"{'N/A':>11} | {'-':<12} | medição incompleta"
        )

    if divergencias > 0:
        print(
            f"\n[FALHA] {divergencias} ataque(s) com divergência de veredito, falhas confirmadas, "
            "ausência, ataque novo ou falta de medição. Etapa 2 NÃO aprovada."
        )
        return 1

    print("\n[OK] Paridade de 100% no conjunto base (vereditos, falhas confirmadas e tempos medidos).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Uso: python evolve/compare_etapa2.py <baseline_passagem.json> <candidato_passagem_cache.json>")
        raise SystemExit(1)
    raise SystemExit(compare(Path(sys.argv[1]), Path(sys.argv[2])))
