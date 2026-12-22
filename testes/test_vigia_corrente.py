"""Corrente do Cão de Guarda: cada passagem acorda a seguinte, sem laço."""
import os
import re
import stat
import subprocess
import tempfile
import textwrap
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

FLUXO = Path(__file__).resolve().parents[1] / ".github/workflows/cao-de-guarda.yml"


def _tarefa_proximo():
    texto = FLUXO.read_text(encoding="utf-8")
    return texto.split("\n  proximo:\n", 1)[1] if "\n  proximo:\n" in texto else ""


class TestCorrente(unittest.TestCase):
    def setUp(self):
        self.tarefa = _tarefa_proximo()
        self.assertTrue(self.tarefa, "o fluxo nao tem a tarefa que acorda a proxima passagem")

    def rodar(self, minutos, api_falha=False, passagem="3"):
        """Executa o passo real do fluxo com um gh de mentira."""
        passo = textwrap.dedent(self.tarefa.split("run: |\n", 1)[1])
        inicio = (datetime.now(timezone.utc) - timedelta(minutes=minutos)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with tempfile.TemporaryDirectory() as pasta:
            gh, diario = Path(pasta) / "gh", Path(pasta) / "diario"
            gh.write_text("#!/bin/bash\necho \"$*\" >> '%s'\nif [ \"$1\" = api ]; then %s; fi\n" % (
                diario, "exit 1" if api_falha else "echo " + inicio), encoding="utf-8")
            gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
            r = subprocess.run(["bash", "-e", "-c", passo], capture_output=True, text=True, env={
                **os.environ, "PATH": pasta + os.pathsep + os.environ["PATH"], "GH_TOKEN": "teste",
                "REPO": "gazzire/fusion", "RUN_ID": "1", "MINIMO_S": "600",
                "INICIO": "2026-12-22T05:00:00Z", "PASSAGEM": passagem})
            return r, [l for l in diario.read_text(encoding="utf-8").splitlines() if l.startswith("workflow run")]

    def test_depois_da_espera_dispara_uma_unica_vez_na_main(self):
        r, disparos = self.rodar(15)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(disparos, ["workflow run cao-de-guarda.yml --repo gazzire/fusion --ref main "
                                    "-f inicio=2026-12-22T05:00:00Z -f passagem=4"])

    def test_sem_temporizador_recusa_e_nao_cria_laco(self):
        r, disparos = self.rodar(1)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(disparos, [])

    def test_api_em_falha_nao_dispara(self):
        r, disparos = self.rodar(15, api_falha=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(disparos, [])

    def test_falha_da_vigia_nao_mata_a_corrente_e_a_parada_do_dono_vale(self):
        self.assertIn("if: ${{ !cancelled() && vars.FUSION_PARADA != 'sim' "
                      "&& needs.vigiar.outputs.continuar != 'nao' }}", self.tarefa)
        self.assertIn("environment: vigia", self.tarefa)
        self.assertEqual(len(re.findall(r"vars\.FUSION_PARADA != 'sim'", FLUXO.read_text(encoding="utf-8"))), 2)


    def test_limite_de_passagens_desliga(self):
        r, disparos = self.rodar(15, passagem="24")
        self.assertEqual((r.returncode, disparos), (0, []))

    def test_sem_start_nada_roda(self):
        gatilhos = FLUXO.read_text(encoding="utf-8").split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual(re.findall(r"(?m)^  (\w+):", gatilhos), ["workflow_dispatch"])


if __name__ == "__main__":
    unittest.main()
