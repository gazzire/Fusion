import base64
import importlib.util
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("GITHUB_REPOSITORY", "gazzire/fusion")
os.environ.setdefault("GITHUB_TOKEN", "teste")

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("watchdog", RAIZ / "kernel" / "watchdog.py")
watchdog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watchdog)


def iso(minutos_atras: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutos_atras)).strftime("%Y-%m-%dT%H:%M:%SZ")


class TestPreempcao(unittest.TestCase):
    def montar(self, runs, cabeca, estado="aguardando_ataque_claude"):
        chamadas = []

        def fake_gh(method, path, body=None):
            chamadas.append((method, path, body))
            if path.startswith("/actions/runs?branch="):
                return {"workflow_runs": runs}
            if path.startswith("/git/ref/heads/"):
                return {"object": {"sha": cabeca}}
            if path.endswith("/jobs"):
                return {"jobs": []}
            if path.startswith("/contents/"):
                conteudo = base64.b64encode(json.dumps({"estado": estado}).encode()).decode()
                return {"content": conteudo}
            if path.startswith("/actions/runs/") and method == "GET":
                rid = int(path.rsplit("/", 1)[-1])
                for r in runs:
                    if r["id"] == rid:
                        return {"status": r["status"]}
            return {"_ok": True}

        watchdog.gh = fake_gh
        return chamadas

    def test_cancela_fila_substituida_mas_nao_quem_julga(self):
        runs = [
            {"id": 1, "name": "FUSION Claude ataca", "status": "queued", "conclusion": None,
             "path": ".github/workflows/claude-ataca.yml", "head_sha": "velha111",
             "created_at": iso(30), "updated_at": iso(30), "html_url": "https://exemplo/1"},
            {"id": 2, "name": "FUSION Claude ataca", "status": "in_progress", "conclusion": None,
             "path": ".github/workflows/claude-ataca.yml", "head_sha": "velha111",
             "created_at": iso(20), "updated_at": iso(1), "html_url": "https://exemplo/2"},
            {"id": 3, "name": "FUSION Claude ataca", "status": "queued", "conclusion": None,
             "path": ".github/workflows/claude-ataca.yml", "head_sha": "nova2222",
             "created_at": iso(2), "updated_at": iso(2), "html_url": "https://exemplo/3"},
        ]
        chamadas = self.montar(runs, "nova2222")
        self.assertEqual(watchdog.main(), 0)
        canceladas = [c[1] for c in chamadas if c[1].endswith("/cancel")]
        self.assertEqual(canceladas, ["/actions/runs/1/cancel"])


if __name__ == "__main__":
    unittest.main()
