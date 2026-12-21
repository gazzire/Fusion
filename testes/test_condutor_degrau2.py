import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import unittest

from condutor_degrau2 import (
    avaliar_e_plantar_proxima_rodada,
    gerar_relatorio_prontidao,
    monitorar_relogio_24h,
)


class TestCondutorDegrau2(unittest.TestCase):
    def test_sequenciador_planta_ate_duas_limpas_seguidas(self):
        plantadas = []
        r1 = avaliar_e_plantar_proxima_rodada(
            historico_rodadas=[{"rodada_id": "r1", "limpa": True, "conjunto_escondido_limpo": True}],
            plantar_rodada_porteiro=plantadas.append,
        )
        self.assertTrue(r1["plantada"])
        self.assertEqual(r1["acao"], "PLANTAR_PROXIMA")
        self.assertEqual(len(plantadas), 1)

        r2 = avaliar_e_plantar_proxima_rodada(
            historico_rodadas=[
                {"rodada_id": "r1", "limpa": True, "conjunto_escondido_limpo": True},
                {"rodada_id": "r2", "limpa": True, "conjunto_escondido_limpo": True},
            ],
            plantar_rodada_porteiro=plantadas.append,
        )
        self.assertFalse(r2["plantada"])
        self.assertEqual(r2["acao"], "ENCERRAR_SEQUENCIA")
        self.assertEqual(len(plantadas), 1)

    def test_monitor_relogio_24h_passa_e_detecta_lacuna_nomeada(self):
        base = 1700000000.0
        ts_ok = [base + h * 3600.0 for h in range(24)]
        ok = monitorar_relogio_24h(ts_ok, inicio_janela=base)
        self.assertEqual(ok["veredito"], "PASSOU")
        self.assertEqual(ok["total_execucoes"], 24)
        self.assertEqual(ok["lacunas"], [])

        # Lacuna de 2 horas entre h02 e h04
        ts_lacuna = [base, base + 3600.0, base + 3 * 3600.0]
        falha = monitorar_relogio_24h(ts_lacuna, inicio_janela=base)
        self.assertEqual(falha["veredito"], "FALHOU")
        self.assertEqual(falha["motivo"], "LACUNA_RELOGIO_MAIOR_QUE_1H")
        self.assertEqual(len(falha["lacunas"]), 1)

        # Menos de 24h sem lacuna -> SEM_PROVA
        curto = monitorar_relogio_24h([base, base + 3600.0], inicio_janela=base)
        self.assertEqual(curto["veredito"], "SEM_PROVA")

    def test_relatorio_prontidao_so_pronto_com_todas_passou(self):
        escritas = {}
        base_ok = {
            "construcao_dentro_do_teto": {"veredito": "PASSOU", "numero": 420},
            "julgamento_fechado": {"veredito": "PASSOU", "numero": 2},
            "escapes_resolvidos": {"veredito": "PASSOU", "numero": 0},
            "paridade_juiz_tres_passagens": {"veredito": "PASSOU", "numero": 3},
            "custo_medido": {"veredito": "PASSOU", "numero": 0.45},
            "relogio_24h": {"veredito": "PASSOU", "numero": 24},
            "zero_cartoes": {"veredito": "PASSOU", "numero": 0},
        }
        pronto = gerar_relatorio_prontidao(
            **base_ok,
            gravar_porteiro=lambda p, c: escritas.update({p: c}),
        )
        self.assertEqual(pronto["estado"], "PRONTO_PARA_USUARIO")
        self.assertTrue(pronto["pronto_para_usuario"])
        relido = json.loads(escritas["prototipo/rodadas/relatorio-prontidao-degrau2.json"])
        self.assertEqual(relido["aprovadas"], 7)

        com_sem_prova = dict(base_ok)
        com_sem_prova["relogio_24h"] = {"veredito": "SEM_PROVA", "numero": 12, "motivo": "janela_inferior_a_24h"}
        nao_pronto = gerar_relatorio_prontidao(
            **com_sem_prova,
            gravar_porteiro=lambda p, c: escritas.update({p: c}),
        )
        self.assertEqual(nao_pronto["estado"], "NAO_PRONTO")
        self.assertFalse(nao_pronto["pronto_para_usuario"])
        self.assertEqual(nao_pronto["sem_prova"], 1)


if __name__ == "__main__":
    unittest.main()
