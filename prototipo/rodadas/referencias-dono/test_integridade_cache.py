import json
import tempfile
import unittest
from pathlib import Path

from run_cache import CachedExecutionError, RunCache


class TestIntegridade(unittest.TestCase):
    def test_reuso_integro(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = RunCache("r1", Path(tmp))
            self.assertEqual(c.get_or_compute("k", lambda: {"v": 1}), {"v": 1})
            self.assertEqual(c.get("k"), (True, {"v": 1}))

    def test_valor_adulterado_recusado(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = RunCache("r1", Path(tmp))
            c.get_or_compute("k", lambda: {"v": 1})
            f = c._data_file("k")
            env = json.loads(f.read_text())
            env["value"] = {"v": 999}
            f.write_text(json.dumps(env))
            with self.assertRaises(RuntimeError):
                c.get("k")

    def test_envelope_sem_impressao_recusado(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = RunCache("r1", Path(tmp))
            c.get_or_compute("k", lambda: {"v": 1})
            f = c._data_file("k")
            env = json.loads(f.read_text())
            del env["integridade"]
            f.write_text(json.dumps(env))
            with self.assertRaises(RuntimeError):
                c.get("k")

    def test_falha_guardada_integra(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = RunCache("r1", Path(tmp))

            def boom():
                raise ValueError("x")

            with self.assertRaises(CachedExecutionError):
                c.get_or_compute("k", boom)
            with self.assertRaises(CachedExecutionError):
                c.get_or_compute("k", boom)


if __name__ == "__main__":
    unittest.main()
