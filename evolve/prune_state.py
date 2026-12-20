"""Poda do estado do ciclo: o estado vivo fica leve, a historia vai para o arquivo.

Regras:
- estado.json guarda apenas as ultimas N entradas de cada lista de historico;
- o excedente vai para arquivos datados em arquivo/estado/, com nome unico;
- o resumo guardado no estado preserva os escapes confirmados e as contagens;
- a escrita e atomica e verificada linha a linha contra a memoria antes de valer;
- trava exclusiva com expiracao impede duas podas ao mesmo tempo;
- o indice do arquivo so e gravado depois que o estado novo esta no disco.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HISTORY_KEYS = ("reapreciacoes", "avisos", "historico", "rodadas_detalhe")
KEEP = 5
LOCK_TTL_SECONDS = 600


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now_tag() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")


def _acquire_lock(lock_path: Path) -> str:
    token = secrets.token_hex(8)
    payload = json.dumps({"token": token, "pid": os.getpid(), "ts": time.time()}).encode("utf-8")
    for _ in range(2):
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, payload)
            os.close(fd)
            return token
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
            except FileNotFoundError:
                continue
            if age > LOCK_TTL_SECONDS:
                lock_path.unlink(missing_ok=True)
                continue
            raise RuntimeError("poda em andamento: trava ativa")
    raise RuntimeError("nao foi possivel adquirir a trava da poda")


def _release_lock(lock_path: Path, token: str) -> None:
    try:
        current = json.loads(lock_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return
    if current.get("token") == token:
        lock_path.unlink(missing_ok=True)


def _extract_escapes(entry: object) -> list[str]:
    found: list[str] = []
    if isinstance(entry, dict):
        raw = entry.get("escapes_confirmados")
        if isinstance(raw, list):
            found.extend(str(x) for x in raw)
        for key in ("escape", "escapes", "falhas_confirmadas"):
            val = entry.get(key)
            if isinstance(val, list):
                found.extend(str(x) for x in val)
            elif isinstance(val, str) and val:
                found.append(val)
    return found


def prune_state(state_path: Path, archive_dir: Path, keep: int = KEEP) -> dict:
    state_path = Path(state_path)
    archive_dir = Path(archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    lock_path = state_path.with_name(state_path.name + ".prune.lock")
    token = _acquire_lock(lock_path)
    try:
        original_bytes = state_path.read_bytes()
        state = json.loads(original_bytes.decode("utf-8"))
        if not isinstance(state, dict):
            raise ValueError("estado nao e um objeto JSON")

        archives: list[dict] = []
        pending_index: list[dict] = []
        total_pruned = 0
        escapes_total: list[str] = []

        for key in HISTORY_KEYS:
            value = state.get(key)
            if not isinstance(value, list) or len(value) <= keep:
                continue
            excess = value[: len(value) - keep]
            state[key] = value[len(value) - keep :]
            for entry in excess:
                escapes_total.extend(_extract_escapes(entry))
            payload = json.dumps(excess, ensure_ascii=False, indent=2).encode("utf-8")
            name = f"{key}-{_now_tag()}-{secrets.token_hex(4)}.json"
            target = archive_dir / name
            target.write_bytes(payload)
            record = {
                "chave": key,
                "arquivo": name,
                "itens": len(excess),
                "sha256": _sha256_bytes(payload),
            }
            archives.append(record)
            pending_index.append(record)
            total_pruned += len(excess)

        if total_pruned == 0:
            return {"podado": 0, "arquivos": [], "estado": str(state_path)}

        summary = state.get("resumo_arquivo")
        if not isinstance(summary, dict):
            summary = {"escapes_confirmados": [], "arquivos": [], "total_podado": 0}
        merged_escapes = list(dict.fromkeys(list(summary.get("escapes_confirmados", [])) + escapes_total))
        summary["escapes_confirmados"] = merged_escapes
        summary["arquivos"] = list(summary.get("arquivos", [])) + archives
        summary["total_podado"] = int(summary.get("total_podado", 0)) + total_pruned
        state["resumo_arquivo"] = summary

        new_bytes = json.dumps(state, ensure_ascii=False, indent=2).encode("utf-8")
        tmp_path = state_path.with_name(state_path.name + ".tmp")
        tmp_path.write_bytes(new_bytes)

        disk_lines = tmp_path.read_text(encoding="utf-8").splitlines()
        mem_lines = new_bytes.decode("utf-8").splitlines()
        if disk_lines != mem_lines:
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError("verificacao da poda falhou: disco difere da memoria")
        reparsed = json.loads(tmp_path.read_text(encoding="utf-8"))
        if reparsed != state:
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError("verificacao da poda falhou: estado relido difere")

        os.replace(tmp_path, state_path)

        index_path = archive_dir / "indice.json"
        index: list = []
        if index_path.exists():
            try:
                index = json.loads(index_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                index = []
        index.extend(pending_index)
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

        return {"podado": total_pruned, "arquivos": archives, "estado": str(state_path)}
    finally:
        _release_lock(lock_path, token)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("uso: python evolve/prune_state.py <estado.json> <pasta-de-arquivo>", file=sys.stderr)
        return 2
    result = prune_state(Path(argv[1]), Path(argv[2]))
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
