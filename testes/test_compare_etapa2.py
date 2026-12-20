import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("compare_etapa2", RAIZ / "evolve" / "compare_etapa2.py")
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


def relatorio(build_id="abc123", ataques=None):
    return {"build_id": build_id, "ataques": ataques or {
        "09": {"veredito": "pass", "elapsed_ms": 15200, "falhas_confirmadas": []},
        "10": {"veredito": "pass", "elapsed_ms": 16100, "falhas_confirmadas": []},
    }}


class TestCompare(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.base = Path(self.dir.name) / "base.json"
        self.cand = Path(self.dir.name) / "cand.json"

    def tearDown(self):
        self.dir.cleanup()

    def rodar(self, base, cand):
        self.base.write_text(json.dumps(base), encoding="utf-8")
        self.cand.write_text(json.dumps(cand), encoding="utf-8")
        return compare.compare(self.base, self.cand)

    def test_paridade_aprova(self):
        cand = relatorio(ataques={
            "09": {"veredito": "pass", "elapsed_ms": 15200, "falhas_confirmadas": []},
            "10": {"veredito": "pass", "elapsed_ms": 900, "falhas_confirmadas": []},
        })
        self.assertEqual(self.rodar(relatorio(), cand), 0)

    def test_construcao_diferente_reprova(self):
        self.assertEqual(self.rodar(relatorio(), relatorio(build_id="outra")), 1)

    def test_veredito_divergente_reprova(self):
        cand = relatorio(ataques={
            "09": {"veredito": "fail", "elapsed_ms": 100, "falhas_confirmadas": ["E1"]},
            "10": {"veredito": "pass", "elapsed_ms": 900, "falhas_confirmadas": []},
        })
        self.assertEqual(self.rodar(relatorio(), cand), 1)

    def test_sem_medicao_reprova(self):
        cand = relatorio(ataques={
            "09": {"veredito": "pass", "falhas_confirmadas": []},
            "10": {"veredito": "pass", "elapsed_ms": 900, "falhas_confirmadas": []},
        })
        self.assertEqual(self.rodar(relatorio(), cand), 1)

    def test_ataque_novo_reprova(self):
        cand = relatorio(ataques={
            "09": {"veredito": "pass", "elapsed_ms": 15200, "falhas_confirmadas": []},
            "10": {"veredito": "pass", "elapsed_ms": 900, "falhas_confirmadas": []},
            "17": {"veredito": "pass", "elapsed_ms": 500, "falhas_confirmadas": []},
        })
        self.assertEqual(self.rodar(relatorio(), cand), 1)


if __name__ == "__main__":
    unittest.main()
