import copy
import hashlib
import json
import math
import os
import secrets
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


class CachedExecutionError(RuntimeError):
    """Erro reutilizado do cache quando uma preparação compartilhada já falhou nesta passagem."""

    def __init__(self, key: str, error_info: dict[str, Any]) -> None:
        self.key = key
        self.error_info = error_info
        super().__init__(
            f"[run_cache:{key}] Falha reutilizada ({error_info.get('type')}): {error_info.get('message')}"
        )


def _assert_json_serializable_strict(value: Any, path: str = "$") -> None:
    """
    Contrato estrito: aceita apenas tipos JSON puros e finitos.
    Recusa tuple, set, Path, NaN, Infinity, -Infinity e objetos arbitrários na entrada.
    """
    if value is None or isinstance(value, (str, bool)):
        return
    if isinstance(value, int):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Contrato run_cache violado em {path}: float não finito ({value!r}).")
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            _assert_json_serializable_strict(item, f"{path}[{i}]")
        return
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                raise TypeError(f"Chave JSON deve ser str em {path}: recebido {type(k).__name__}")
            _assert_json_serializable_strict(v, f"{path}.{k}")
        return
    raise TypeError(
        f"Contrato run_cache violado em {path}: tipo '{type(value).__name__}' não é dado simples de documento "
        "(use apenas dict, list, str, int, float finito, bool ou None)."
    )


def _lock_payload(key: str, owner_token: str) -> bytes:
    return (
        f"pid={os.getpid()} owner={owner_token} "
        f"at={datetime.now(timezone.utc).isoformat()} key={key}\n"
    ).encode("utf-8")


def _lock_is_owned_by(lock_path: Path, owner_token: str) -> bool:
    try:
        return f"owner={owner_token}" in lock_path.read_text(encoding="utf-8").split()
    except OSError:
        return False


def _is_lock_stale(lock_path: Path, ttl_s: int) -> bool:
    try:
        content = lock_path.read_text(encoding="utf-8")
        for token in content.split():
            if token.startswith("at="):
                dt = datetime.fromisoformat(token[3:].replace("Z", "+00:00"))
                return (datetime.now(timezone.utc) - dt).total_seconds() > ttl_s
    except Exception:
        pass
    try:
        return (datetime.now(timezone.utc).timestamp() - lock_path.stat().st_mtime) > ttl_s
    except FileNotFoundError:
        return False


class _LockHeartbeat:
    """Renova o sinal de vida (at=) somente enquanto o owner_token no arquivo ainda for o seu."""

    def __init__(self, lock_path: Path, key: str, owner_token: str, interval_s: float = 30.0) -> None:
        self.lock_path = lock_path
        self.key = key
        self.owner_token = owner_token
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self._stop.wait(self.interval_s):
            if not _lock_is_owned_by(self.lock_path, self.owner_token):
                return
            try:
                tmp = self.lock_path.with_name(self.lock_path.name + f".{os.getpid()}.hb")
                tmp.write_bytes(_lock_payload(self.key, self.owner_token))
                if not _lock_is_owned_by(self.lock_path, self.owner_token):
                    tmp.unlink(missing_ok=True)
                    return
                os.replace(tmp, self.lock_path)
            except OSError:
                return

    def __enter__(self) -> "_LockHeartbeat":
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join(timeout=2.0)


class RunCache:
    """
    Cache efêmero inter-processos por passagem do juiz (escopo: uma única run_id).
    - Trava por chave em arquivo (O_CREAT | O_EXCL) com código do dono e sinal de vida a cada 30s.
    - Tempo de espera sempre maior que a expiração da trava (e reinicia ao quebrar trava morta).
    - Leitura com nova tentativa curta para concorrência de troca atômica no Windows.
    - Guarda sucesso e falha (reuso da reprodução sem reexecutar).
    - Contrato estrito de dados simples e números finitos + conferência de chave no envelope.
    """

    def __init__(
        self,
        run_id: str,
        cache_dir: Path,
        lock_ttl_s: int = 600,
        heartbeat_interval_s: float = 30.0,
        poll_interval_s: float = 0.05,
        wait_timeout_s: float | None = None,
        read_retries: int = 5,
        read_retry_delay_s: float = 0.02,
    ) -> None:
        self.run_id = run_id
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock_ttl_s = lock_ttl_s
        self.heartbeat_interval_s = heartbeat_interval_s
        self.poll_interval_s = poll_interval_s
        self.wait_timeout_s = wait_timeout_s if wait_timeout_s is not None else float(lock_ttl_s + 120)
        self.read_retries = read_retries
        self.read_retry_delay_s = read_retry_delay_s

    def _prefix_for(self, key: str) -> Path:
        digest = hashlib.sha256(f"{self.run_id}:{key}".encode("utf-8")).hexdigest()[:16]
        return self.cache_dir / f"{self.run_id}-{digest}"

    def _data_file(self, key: str) -> Path:
        return self._prefix_for(key).with_suffix(".json")

    def _lock_file(self, key: str) -> Path:
        return self._prefix_for(key).with_suffix(".lock")

    def _read_envelope(self, data_path: Path) -> tuple[bool, dict[str, Any]]:
        for attempt in range(self.read_retries):
            if not data_path.exists():
                return False, {}
            try:
                return True, json.loads(data_path.read_text(encoding="utf-8"))
            except (PermissionError, json.JSONDecodeError, FileNotFoundError):
                if attempt == self.read_retries - 1:
                    raise
                time.sleep(self.read_retry_delay_s)
        return False, {}

    def _write_envelope_atomic(self, data_path: Path, envelope: dict[str, Any]) -> None:
        tmp = data_path.with_name(data_path.name + f".{os.getpid()}.tmp")
        tmp.write_text(
            json.dumps(envelope, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, data_path)

    def _unwrap(self, key: str, envelope: dict[str, Any]) -> Any:
        stored_key = envelope.get("key")
        if stored_key != key:
            raise RuntimeError(
                f"[run_cache:{key}] Colisão ou corrupção de chave detectada no envelope (salva={stored_key!r})."
            )
        if envelope.get("ok") is True:
            return copy.deepcopy(envelope.get("value"))
        raise CachedExecutionError(key, envelope.get("error") or {"type": "Unknown", "message": "Erro sem detalhe"})

    def get(self, key: str) -> tuple[bool, Any]:
        found, env = self._read_envelope(self._data_file(key))
        if not found:
            return False, None
        return True, self._unwrap(key, env)

    def get_or_compute(self, key: str, fn: Callable[[], Any]) -> Any:
        data_path = self._data_file(key)
        lock_path = self._lock_file(key)
        owner_token = secrets.token_hex(8)
        deadline = time.monotonic() + self.wait_timeout_s

        while True:
            found, env = self._read_envelope(data_path)
            if found:
                return self._unwrap(key, env)

            try:
                fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, _lock_payload(key, owner_token))
                os.close(fd)
            except FileExistsError:
                if _is_lock_stale(lock_path, self.lock_ttl_s):
                    lock_path.unlink(missing_ok=True)
                    deadline = time.monotonic() + self.wait_timeout_s
                    continue
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"[run_cache:{key}] Timeout aguardando trava de outro processo ({lock_path}).")
                time.sleep(self.poll_interval_s)
                continue

            try:
                with _LockHeartbeat(lock_path, key, owner_token, interval_s=self.heartbeat_interval_s):
                    found, env = self._read_envelope(data_path)
                    if found:
                        return self._unwrap(key, env)

                    try:
                        value = fn()
                        _assert_json_serializable_strict(value)
                        envelope = {"ok": True, "key": key, "value": value}
                        self._write_envelope_atomic(data_path, envelope)
                        return copy.deepcopy(value)
                    except Exception as exc:
                        error_info = {
                            "type": type(exc).__name__,
                            "message": str(exc),
                            "traceback": traceback.format_exc(),
                        }
                        envelope = {"ok": False, "key": key, "error": error_info}
                        self._write_envelope_atomic(data_path, envelope)
                        raise CachedExecutionError(key, error_info) from exc
            finally:
                if _lock_is_owned_by(lock_path, owner_token):
                    lock_path.unlink(missing_ok=True)

    def clear(self) -> None:
        if not self.cache_dir.exists():
            return
        for pattern in (
            f"{self.run_id}-*.json",
            f"{self.run_id}-*.tmp",
            f"{self.run_id}-*.hb",
            f"{self.run_id}-*.lock",
        ):
            for p in self.cache_dir.glob(pattern):
                p.unlink(missing_ok=True)
