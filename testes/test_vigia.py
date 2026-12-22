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


class TestPorStart(unittest.TestCase):
    """Liga no start, trabalha enquanto ha trabalho e desliga sozinha."""
    montar_gh = TestMain.montar_gh

    def construcoes(self, *finais, minutos=5):
        return [{"id": 300 + i, "name": "FUSION Governanta", "status": "completed", "conclusion": c,
                 "path": ".github/workflows/governanta.yml", "created_at": iso(minutos + i),
                 "updated_at": iso(minutos + i)} for i, c in enumerate(finais)]

    def rodar(self, runs, estado="concluido", passagem="1", inicio="", jobs=None):
        import contextlib
        import io
        import tempfile
        from unittest import mock
        self.chamadas = self.montar_gh(runs, jobs or {}, estado)
        with tempfile.TemporaryDirectory() as d:
            saida = Path(d) / "saida"
            with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(saida), "FUSION_PASSAGEM": passagem,
                                              "FUSION_INICIO": inicio}), contextlib.redirect_stdout(io.StringIO()) as tela:
                os.environ.pop("GITHUB_STEP_SUMMARY", None)
                watchdog.vigiar()
            return saida.read_text(encoding="utf-8").strip(), tela.getvalue()

    def test_sem_trabalho_desliga(self):
        decisao, tela = self.rodar([])
        self.assertEqual(decisao, "continuar=nao")
        self.assertIn("[DESLIGADO]", tela)

    def test_execucao_viva_continua(self):
        runs = [{"id": 1, "name": "FUSION Governanta", "status": "in_progress", "conclusion": None,
                 "path": ".github/workflows/governanta.yml", "created_at": iso(5), "updated_at": iso(1)}]
        self.assertEqual(self.rodar(runs)[0], "continuar=sim")

    def test_disparo_de_ataque_continua(self):
        self.assertEqual(self.rodar([], estado="aguardando_ataque_claude")[0], "continuar=sim")

    def test_falhas_esgotadas_desligam_e_novo_start_recomeca(self):
        runs = [{"id": 170 + i, "name": "FUSION Claude ataca", "status": "completed", "conclusion": "failure",
                 "path": ".github/workflows/claude-ataca.yml", "created_at": iso(60 + i), "updated_at": iso(50 + i),
                 "html_url": "x"} for i in range(3)]
        decisao, tela = self.rodar(runs, estado="aguardando_ataque_claude", inicio=iso(300))
        self.assertEqual(decisao, "continuar=nao")
        self.assertIn("PARADA DECLARADA", tela.splitlines()[-1])
        self.assertEqual(self.rodar(runs, estado="aguardando_ataque_claude", inicio=iso(1))[0], "continuar=sim")
        self.assertEqual(len([c for c in self.chamadas if c[1].endswith("/dispatches")]), 1)

    def test_falhas_da_governanta_contam_a_partir_do_start(self):
        from unittest import mock
        runs = self.construcoes("failure", "failure", "failure", "failure")
        for inicio, esperado in ((iso(300), "parar"), (iso(1), "disparar")):
            with mock.patch.dict(os.environ, {"FUSION_INICIO": inicio}):
                self.assertEqual(watchdog.redisparo_da_governanta(runs, None)["decisao"], esperado)

    def test_parada_antiga_e_superada_pelo_start(self):
        from unittest import mock
        with mock.patch.dict(os.environ, {"FUSION_INICIO": iso(10)}):
            self.assertFalse(watchdog._parada_vale({"motivo": "x", "instante": iso(30)}))
            self.assertTrue(watchdog._parada_vale({"motivo": "x", "instante": iso(5)}))
            self.assertTrue(watchdog._parada_vale({"motivo": "x"}))

    def test_limite_de_passagens(self):
        self.assertEqual(self.rodar([], estado="aguardando_ataque_claude", passagem="24")[0], "continuar=nao")


if __name__ == "__main__":
    unittest.main()
