import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prune_state", RAIZ / "evolve" / "prune_state.py")
prune_state_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prune_state_mod)


class TestPruneState(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.estado = base / "estado.json"
        self.arquivo = base / "arquivo"

    def tearDown(self):
        self.tmp.cleanup()

    def gravar(self, dados):
        self.estado.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")

    def test_poda_todas_as_chaves_e_preserva_escapes(self):
        reap = [{"numero": i, "escapes_confirmados": [f"E{i}"]} for i in range(1, 9)]
        avisos = [{"texto": f"a{i}"} for i in range(8)]
        self.gravar({"estado": "aguardando_ataque_claude", "reapreciacoes": reap, "avisos": avisos})
        r = prune_state_mod.prune_state(self.estado, self.arquivo, keep=5)
        self.assertEqual(r["podado"], 6)
        novo = json.loads(self.estado.read_text(encoding="utf-8"))
        self.assertEqual(len(novo["reapreciacoes"]), 5)
        self.assertEqual(len(novo["avisos"]), 5)
        self.assertEqual(novo["resumo_arquivo"]["escapes_confirmados"], ["E1", "E2", "E3"])
        self.assertEqual(novo["resumo_arquivo"]["total_podado"], 6)
        indice = json.loads((self.arquivo / "indice.json").read_text(encoding="utf-8"))
        self.assertEqual(len(indice), 2)
        for rec in indice:
            conteudo = (self.arquivo / rec["arquivo"]).read_bytes()
            import hashlib
            self.assertEqual(hashlib.sha256(conteudo).hexdigest(), rec["sha256"])

    def test_sem_excedente_nao_mexe(self):
        dados = {"estado": "x", "reapreciacoes": [{"numero": 1}]}
        self.gravar(dados)
        antes = self.estado.read_bytes()
        r = prune_state_mod.prune_state(self.estado, self.arquivo, keep=5)
        self.assertEqual(r["podado"], 0)
        self.assertEqual(self.estado.read_bytes(), antes)

    def test_trava_velha_e_quebrada(self):
        self.gravar({"reapreciacoes": [{"numero": i} for i in range(9)]})
        trava = self.estado.with_name(self.estado.name + ".prune.lock")
        trava.write_text("{}", encoding="utf-8")
        import os, time
        velho = time.time() - 10000
        os.utime(trava, (velho, velho))
        r = prune_state_mod.prune_state(self.estado, self.arquivo, keep=5)
        self.assertEqual(r["podado"], 4)
        self.assertFalse(trava.exists())


if __name__ == "__main__":
    unittest.main()
