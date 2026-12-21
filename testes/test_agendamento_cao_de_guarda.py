"""Agendamento do Cão de Guarda: causa provada e correção.

Prova coletada na lista pública de execuções do fluxo cao-de-guarda.yml em 2026-12-20 (consulta de
leitura, fora do código): 27 execuções, 23 manuais e 4 do evento schedule, todas no ramo main:
09:53 (falhou), 15:30, 19:32 e 22:45 UTC. Com cron */5 a plataforma deveria ter entregue uns 12 por
hora. A premissa "nunca disparou sozinho" é falsa; o defeito é a taxa: o agendamento chega a cada
horas, não a cada 5 minutos. A causa que a evidência sustenta (hipótese, não observável de dentro) é o minuto do disparo: */5 cai
exatamente nos minutos redondos (00, 05, 10...), onde a documentação do GitHub diz que o evento
schedule atrasa sob carga e pode ser descartado. A correção desloca os minutos (3-58/5) mantendo o
intervalo de 5 minutos. O que só a plataforma informa (a taxa depois da mudança) fica declarado.
"""
import importlib.util
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FLUXO = RAIZ / ".github" / "workflows" / "cao-de-guarda.yml"


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


da = carregar("diag_agendamento", RAIZ / "prototipo" / "diagnostico_agendamento.py")

OBSERVADAS_UTC = ["2026-12-20T09:53:27", "2026-12-20T15:30:28", "2026-12-20T19:32:34", "2026-12-20T22:45:04"]


class TestProvaDaTaxa(unittest.TestCase):
    def test_premissa_nunca_disparou_e_falsa_mas_a_taxa_e_quase_nula(self):
        instantes = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in OBSERVADAS_UTC]
        self.assertEqual(len(instantes), 4)  # dispararam: a premissa original não se sustenta
        janela_h = (instantes[-1] - instantes[0]).total_seconds() / 3600
        esperadas = janela_h * 60 / 5
        self.assertGreater(esperadas, 30)
        self.assertLess(len(instantes) / esperadas, 0.15)  # menos de 15% do esperado
        maior_lacuna_h = max((b - a).total_seconds() for a, b in zip(instantes, instantes[1:])) / 3600
        self.assertGreater(maior_lacuna_h, 3)


class TestDefeitoNoFluxo(unittest.TestCase):
    def setUp(self):
        self.analise = da.analisar_fluxo(FLUXO)
        self.expr = self.analise["agendamentos"][0]["expressao"]

    def test_reproduz_o_defeito_cron_nao_dispara_em_minuto_redondo(self):
        # Reprova com "*/5 * * * *": minutos 0, 5, 10, ... todos de pico.
        self.assertEqual(da.minutos_de_pico(self.expr), [], self.expr)
        self.assertEqual(self.analise["agendamentos"][0]["minutos_de_pico"], [])

    def test_a_deteccao_pega_o_cron_antigo(self):
        self.assertEqual(da.minutos_de_pico("*/5 * * * *"), list(range(0, 60, 5)))

    def test_intervalo_continua_5_minutos_e_a_expressao_e_valida(self):
        ag = self.analise["agendamentos"][0]
        self.assertTrue(ag["valida"])
        self.assertEqual(ag["intervalo_min"], 5)
        self.assertFalse(ag["abaixo_do_minimo"])
        self.assertEqual(len(ag["campos"]["minuto"]), 12)

    def test_disparo_manual_e_agendamento_coexistem(self):
        self.assertEqual(self.analise["gatilhos"], ["schedule", "workflow_dispatch"])


class TestOQueNaoMudou(unittest.TestCase):
    def setUp(self):
        os_env = {"GITHUB_REPOSITORY": "gazzire/fusion", "GITHUB_TOKEN": "teste"}
        import os
        for k, v in os_env.items():
            os.environ.setdefault(k, v)
        self.wd = carregar("watchdog_agenda", RAIZ / "kernel" / "watchdog.py")

    def test_tetos_intactos(self):
        self.assertEqual(self.wd.LIMITES_JOB_MIN, {"ataca": 65, "interpela": 20, "guarda": 10,
                                                   "juiz": 150, "julgar": 150, "sentinela": 20,
                                                   # fatia 1 (21/12): teto nomeado da governanta
                                                   "governanta": 75})
        self.assertEqual(self.wd.DEFAULT_JOB_LIMITE_MIN, 45)

    def test_fluxo_nao_cancela_execucao_na_fila_e_o_teto_do_job_continua(self):
        t = FLUXO.read_text(encoding="utf-8")
        self.assertRegex(t, r"cancel-in-progress:\s*false")
        self.assertRegex(t, r"timeout-minutes:\s*3\b")
        self.assertIn("python kernel/watchdog.py", t)

    def test_preempcao_so_cancela_o_que_ainda_esta_na_fila_com_cabeca_substituida(self):
        # A regra existente (nunca cancelar trabalho que já começou) fica no código.
        src = (RAIZ / "kernel" / "watchdog.py").read_text(encoding="utf-8")
        self.assertIn("ja comecou", src)
        self.assertIn('atual.get("status") in ("queued", "waiting")', src)


if __name__ == "__main__":
    unittest.main()
