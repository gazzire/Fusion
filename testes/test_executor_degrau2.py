import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import unittest

from executor_degrau2 import (
    executar_provas_degrau2,
    prova_24h_agendamento_cao_de_guarda,
    prova_custo_medido_e_trava_teto,
    prova_duas_rodadas_limpas_seguidas,
    prova_paridade_juiz_tres_passagens,
)


class TestExecutorDegrau2(unittest.TestCase):
    def test_todas_passam_e_grava_pelo_porteiro(self):
        escritas = {}
        horas = {f"{h:02d}:00": 2 for h in range(24)}
        rel = executar_provas_degrau2(
            rodadas=[
                {"rodada_id": "r21", "limpa": True, "conjunto_escondido_limpo": True},
                {"rodada_id": "r22", "limpa": True, "conjunto_escondido_limpo": True},
            ],
            execucoes_por_hora=horas,
            executar_juiz=lambda: {"veredito": "PASSOU", "falhas": []},
            resumo_custo={"medicao_completa": True, "total_fichas": 1200, "total_custo_usd": 0.12},
            trava_teto_provada=True,
            gravar_porteiro=lambda path, txt: escritas.update({path: txt}),
        )
        self.assertEqual(rel["veredito_global"], "PASSOU")
        self.assertEqual(len(rel["provas"]), 4)
        self.assertIn("prototipo/rodadas/relatorio-degrau2.json", escritas)
        relido = json.loads(escritas["prototipo/rodadas/relatorio-degrau2.json"])
        self.assertEqual(relido["veredito_global"], "PASSOU")

    def test_sem_prova_quando_dados_insuficientes(self):
        p1 = prova_duas_rodadas_limpas_seguidas([{"rodada_id": "r1", "limpa": True, "conjunto_escondido_limpo": True}])
        self.assertEqual(p1["veredito"], "SEM_PROVA")

        p2 = prova_24h_agendamento_cao_de_guarda({"00:00": 1, "01:00": 1})
        self.assertEqual(p2["veredito"], "SEM_PROVA")

        p4 = prova_custo_medido_e_trava_teto(None, None)
        self.assertEqual(p4["veredito"], "SEM_PROVA")

    def test_falha_quando_divergencia_ou_hora_zerada(self):
        horas = {f"{h:02d}:00": (0 if h == 5 else 1) for h in range(24)}
        self.assertEqual(prova_24h_agendamento_cao_de_guarda(horas)["veredito"], "FALHOU")

        seq = iter([
            {"veredito": "PASSOU", "falhas": []},
            {"veredito": "FALHOU", "falhas": ["x"]},
            {"veredito": "PASSOU", "falhas": []},
        ])
        self.assertEqual(prova_paridade_juiz_tres_passagens(lambda: next(seq))["veredito"], "FALHOU")

        self.assertEqual(
            prova_custo_medido_e_trava_teto({"medicao_completa": True}, False)["veredito"],
            "FALHOU",
        )

    def test_recusa_escrita_sem_porteiro(self):
        with self.assertRaises(PermissionError):
            executar_provas_degrau2(
                rodadas=[],
                execucoes_por_hora={},
                executar_juiz=lambda: {"veredito": "PASSOU", "falhas": []},
                resumo_custo=None,
                trava_teto_provada=None,
                gravar_porteiro=None,  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
