import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROTOTIPO = RAIZ / "prototipo"
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import motor  # noqa: E402
from adaptadores import base  # noqa: E402


def agentes_simulados():
    return {
        "claude": base.AgenteSimulado("claude"),
        "gemini": base.AgenteSimulado("gemini"),
        "muse": base.AgenteSimulado("muse"),
    }


class TestMotor(unittest.TestCase):
    def test_semente_de_prova_fecha_com_consenso(self):
        semente = motor.carregar_semente(PROTOTIPO / "sementes" / "semente-de-prova.json")
        resultado = motor.rodar(semente, agentes_simulados())
        self.assertEqual([r["juiz"] for r in resultado["rodadas"]], ["OK", "OK"])
        self.assertEqual(resultado["conjunto_escondido"], {"casos": 2, "escapes": 0})
        self.assertTrue(all(c["concorda"] for c in resultado["consenso"].values()))
        # Selo de modo (rodada 002, falha um da rodada 001): papel
        # simulado fecha em simulado_concluido, nunca em pronto.
        self.assertEqual(resultado["estado"], "simulado_concluido")
        self.assertFalse(resultado["pronto_para_o_dono"])

    def test_semente_sem_invariantes_nao_parte(self):
        caminho = PROTOTIPO / "sementes" / "semente-de-prova.json"
        semente = json.loads(caminho.read_text(encoding="utf-8"))
        semente["invariantes"] = []
        temporario = PROTOTIPO / "sementes" / "semente-sem-invariantes.json"
        temporario.write_text(json.dumps(semente), encoding="utf-8")
        try:
            with self.assertRaises(ValueError):
                motor.carregar_semente(temporario)
        finally:
            temporario.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
