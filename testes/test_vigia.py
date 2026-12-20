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


class TestTetos(unittest.TestCase):
    def test_tetos_por_trabalho(self):
        self.assertEqual(watchdog.limite_para_job("claude-ataca"), 65)
        self.assertEqual(watchdog.limite_para_job("julgar"), 150)
        self.assertEqual(watchdog.limite_para_job("gemini-interpela"), 20)
        self.assertEqual(watchdog.limite_para_job("guarda"), 10)
        self.assertEqual(watchdog.limite_para_job("testes (3.12)"), 45)


class TestEstado(unittest.TestCase):
    def test_le_estado_real(self):
        conteudo = base64.b64encode(json.dumps({"estado": "aguardando_ataque_claude"}).encode()).decode()
        watchdog.gh = lambda m, p, b=None: {"content": conteudo}
        self.assertEqual(
            watchdog.ler_estado_ciclo("semente-001", "prototipo/rodadas/estado.json"),
            "aguardando_ataque_claude",
        )


class TestMain(unittest.TestCase):
    def montar_gh(self, runs, jobs_por_run, estado):
        chamadas = []

        def fake_gh(method, path, body=None):
            chamadas.append((method, path, body))
            if path.startswith("/actions/runs?branch="):
                return {"workflow_runs": runs}
            if path.endswith("/jobs"):
                run_id = int(path.split("/")[3])
                return {"jobs": jobs_por_run.get(run_id, [])}
            if path.startswith("/contents/"):
                conteudo = base64.b64encode(json.dumps({"estado": estado}).encode()).decode()
                return {"content": conteudo}
            return {"_ok": True}

        watchdog.gh = fake_gh
        return chamadas

    def test_redispara_quando_aguardando_sem_execucao_viva(self):
        runs = [{
            "id": 170, "name": "FUSION Claude ataca", "status": "completed",
            "conclusion": "skipped", "path": ".github/workflows/claude-ataca.yml",
            "created_at": iso(120), "updated_at": iso(20),
            "html_url": "https://exemplo/170",
        }]
        chamadas = self.montar_gh(runs, {}, "aguardando_ataque_claude")
        self.assertEqual(watchdog.main(), 0)
        disparos = [c for c in chamadas if c[1].endswith("/dispatches")]
        self.assertEqual(len(disparos), 1)
        self.assertEqual(disparos[0][2], {"ref": "semente-001", "inputs": {"forcar_ataque": "true"}})

    def test_nao_cancela_juiz_legitimo(self):
        runs = [{
            "id": 200, "name": "FUSION Claude ataca", "status": "in_progress",
            "conclusion": None, "path": ".github/workflows/claude-ataca.yml",
            "created_at": iso(100), "updated_at": iso(1),
            "html_url": "https://exemplo/200",
        }]
        jobs = {200: [{"name": "julgar", "status": "in_progress", "started_at": iso(100)}]}
        chamadas = self.montar_gh(runs, jobs, "aguardando_ataque_claude")
        self.assertEqual(watchdog.main(), 0)
        self.assertEqual([c for c in chamadas if c[1].endswith("/cancel")], [])
        self.assertEqual([c for c in chamadas if c[1].endswith("/dispatches")], [])

    def test_cancela_ataque_acima_do_teto(self):
        runs = [{
            "id": 201, "name": "FUSION Claude ataca", "status": "in_progress",
            "conclusion": None, "path": ".github/workflows/claude-ataca.yml",
            "created_at": iso(70), "updated_at": iso(1),
            "html_url": "https://exemplo/201",
        }]
        jobs = {201: [{"name": "claude-ataca", "status": "in_progress", "started_at": iso(70)}]}
        chamadas = self.montar_gh(runs, jobs, "aguardando_ataque_claude")
        self.assertEqual(watchdog.main(), 0)
        cancelamentos = [c for c in chamadas if c[1].endswith("/cancel")]
        self.assertEqual(len(cancelamentos), 1)

    def test_parada_declarada_apos_tres_falhas(self):
        runs = [
            {"id": 300 + i, "name": "FUSION Claude ataca", "status": "completed",
             "conclusion": "cancelled", "path": ".github/workflows/claude-ataca.yml",
             "created_at": iso(200 - i * 10), "updated_at": iso(100 - i * 10),
             "html_url": f"https://exemplo/{300 + i}"}
            for i in range(3)
        ]
        chamadas = self.montar_gh(runs, {}, "aguardando_ataque_claude")
        self.assertEqual(watchdog.main(), 0)
        self.assertEqual([c for c in chamadas if c[1].endswith("/dispatches")], [])


if __name__ == "__main__":
    unittest.main()
