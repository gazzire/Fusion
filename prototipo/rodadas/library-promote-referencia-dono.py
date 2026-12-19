import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER_DIR = ROOT / "ledger"
FUSION_PACK_DIR = ROOT / "fusion_pack"
LIBRARY_DIR = ROOT / "evolve" / "library"
INDEX_FILE = LIBRARY_DIR / "index.jsonl"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_ledger_records() -> list[dict]:
    records: list[dict] = []
    if not LEDGER_DIR.exists():
        return records

    for path in sorted(LEDGER_DIR.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    # Garante ordem cronológica pelo run_id (YYYYMMDDTHHMMSSZ)
    records.sort(key=lambda r: r.get("run_id", ""))
    return records
