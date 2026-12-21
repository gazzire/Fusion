import json
import tempfile
import unittest
from pathlib import Path

from compare_etapa2 import compare
from run_cache import CachedExecutionError, RunCache


class TestCompareEtapa2(unittest.TestCase):
    def _write_json(self, path: Path, payload: dict) -> Path:
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    def test_paridade_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_base = self._write_json(
                Path(tmp) / "base.json",
                {
                    "build_id": "b1",
                    "ataques": {
                        "E26": {"veredito": "ok", "elapsed_ms": 1000, "falhas_confirmadas": []},
                        "E27": {"veredito": "falha", "elapsed_ms": 2000, "falhas_confirmadas": ["f2", "f1"]},
                    },
                },
            )
            p_cand = self._write_json(
                Path(tmp) / "cand.json",
                {
                    "build_id": "b1",
                    "ataques": {
                        "E26": {"veredito": "ok", "elapsed_ms": 400, "falhas_confirmadas": []},
                        "E27": {"veredito": "falha", "elapsed_ms": 900, "falhas_confirmadas": ["f1", "f2"]},
                    },
                },
            )
            self.assertEqual(compare(p_base, p_cand), 0)

    def test_build_id_diferente_falha(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_base = self._write_json(Path(tmp) / "base.json", {"build_id": "b1", "ataques": {"E26": {"veredito": "ok", "elapsed_ms": 10}}})
            p_cand = self._write_json(Path(tmp) / "cand.json", {"build_id": "b2", "ataques": {"E26": {"veredito": "ok", "elapsed_ms": 10}}})
            self.assertEqual(compare(p_base, p_cand), 1)

    def test_ataque_ausente_ou_sem_medicao_falha(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_base = self._write_json(
                Path(tmp) / "base.json",
                {
                    "build_id": "b1",
                    "ataques": {
                        "E26": {"veredito": "ok", "elapsed_ms": 100},
                        "E27": {"veredito": "ok", "elapsed_ms": 200},
                    },
                },
            )
            p_cand = self._write_json(
                Path(tmp) / "cand.json",
                {
                    "build_id": "b1",
                    "ataques": {
                        "E26": {"veredito": "ok", "elapsed_ms": None},
                    },
                },
            )
            self.assertEqual(compare(p_base, p_cand), 1)


class TestRunCache(unittest.TestCase):
    def test_reuso_sucesso_sem_reexecutar(self):
        chamadas = {"n": 0}

        def fn():
            chamadas["n"] += 1
            return {"ok": True, "lista": [1, 2, 3]}

        with tempfile.TemporaryDirectory() as tmp:
            cache = RunCache("r12", Path(tmp))
            v1 = cache.get_or_compute("prep:a", fn)
            v2 = cache.get_or_compute("prep:a", fn)
            self.assertEqual(v1, v2)
            self.assertEqual(chamadas["n"], 1)

    def test_reuso_falha_sem_reexecutar(self):
        chamadas = {"n": 0}

        def fn():
            chamadas["n"] += 1
            raise ValueError("erro simulado")

        with tempfile.TemporaryDirectory() as tmp:
            cache = RunCache("r12", Path(tmp))
            with self.assertRaises(CachedExecutionError):
                cache.get_or_compute("prep:falha", fn)
            with self.assertRaises(CachedExecutionError):
                cache.get_or_compute("prep:falha", fn)
            self.assertEqual(chamadas["n"], 1)

    def test_recusa_tipo_nao_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = RunCache("r12", Path(tmp))
            with self.assertRaises(CachedExecutionError):
                cache.get_or_compute("prep:tuple", lambda: (1, 2))

    def test_colisao_de_chave_no_envelope(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = RunCache("r12", Path(tmp))
            data_file = cache._data_file("chave:a")
            data_file.write_text(json.dumps({"ok": True, "key": "chave:outra", "value": 1}), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                cache.get("chave:a")


if __name__ == "__main__":
    unittest.main()
