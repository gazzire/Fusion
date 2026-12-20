import importlib.util
import multiprocessing as mp
import tempfile
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_cache", RAIZ / "kernel" / "run_cache.py")
run_cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_cache)


def _trabalhador(cache_dir: str, contador: str, resultado: mp.Queue) -> None:
    cache = run_cache.RunCache(run_id="passagem-teste", cache_dir=Path(cache_dir))

    def computar():
        p = Path(contador)
        n = int(p.read_text()) + 1 if p.exists() else 1
        p.write_text(str(n))
        time.sleep(0.3)
        return {"valor": 42}

    resultado.put(cache.get_or_compute("ataque_09", computar))


class TestRunCache(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.cache = run_cache.RunCache(run_id="passagem-teste", cache_dir=Path(self.dir.name))

    def tearDown(self):
        self.dir.cleanup()

    def test_computa_uma_vez_e_reusa(self):
        chamadas = []
        v1 = self.cache.get_or_compute("k", lambda: chamadas.append(1) or {"a": 1})
        v2 = self.cache.get_or_compute("k", lambda: chamadas.append(1) or {"a": 2})
        self.assertEqual(v1, {"a": 1})
        self.assertEqual(v2, {"a": 1})
        self.assertEqual(len(chamadas), 1)

    def test_falha_guardada_sem_recomputar(self):
        chamadas = []

        def falhar():
            chamadas.append(1)
            raise ValueError("quebrou")

        with self.assertRaises(run_cache.CachedExecutionError):
            self.cache.get_or_compute("k", falhar)
        with self.assertRaises(run_cache.CachedExecutionError):
            self.cache.get_or_compute("k", falhar)
        self.assertEqual(len(chamadas), 1)

    def test_recusa_numero_nao_finito(self):
        with self.assertRaises(run_cache.CachedExecutionError):
            self.cache.get_or_compute("k", lambda: {"x": float("inf")})

    def test_recusa_tipo_fora_do_contrato(self):
        with self.assertRaises(run_cache.CachedExecutionError):
            self.cache.get_or_compute("k", lambda: {"x": (1, 2)})

    def test_get_ausente(self):
        ok, valor = self.cache.get("nada")
        self.assertFalse(ok)
        self.assertIsNone(valor)

    def test_trava_morta_e_quebrada(self):
        cache = run_cache.RunCache(run_id="passagem-teste", cache_dir=Path(self.dir.name), lock_ttl_s=1)
        trava = cache._lock_file("k")
        trava.write_text("pid=999999 owner=morto at=2020-01-01T00:00:00+00:00 key=k\n", encoding="utf-8")
        valor = cache.get_or_compute("k", lambda: {"ok": True})
        self.assertEqual(valor, {"ok": True})

    def test_exatamente_uma_vez_entre_processos(self):
        contador = str(Path(self.dir.name) / "contador.txt")
        fila: mp.Queue = mp.Queue()
        procs = [mp.Process(target=_trabalhador, args=(self.dir.name, contador, fila)) for _ in range(4)]
        for p in procs:
            p.start()
        resultados = [fila.get(timeout=30) for _ in procs]
        for p in procs:
            p.join(timeout=30)
        self.assertEqual(resultados, [{"valor": 42}] * 4)
        self.assertEqual(Path(contador).read_text(), "1")

    def test_clear_remove_residuos(self):
        self.cache.get_or_compute("k", lambda: {"a": 1})
        self.cache.clear()
        ok, _ = self.cache.get("k")
        self.assertFalse(ok)
        self.assertEqual(list(Path(self.dir.name).glob("passagem-teste-*")), [])


if __name__ == "__main__":
    unittest.main()
