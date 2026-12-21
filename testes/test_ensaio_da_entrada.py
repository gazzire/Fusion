"""Ensaio da entrada unica: monta sobre a base num clone descartavel e nunca toca nas origens."""
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ensaio_c", RAIZ / "prototipo/ensaio_da_entrada.py")
ensaio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ensaio)


def repo(pasta, arquivos):
    pasta.mkdir(parents=True)
    ensaio.git(pasta, "init", "-q")
    for nome, texto in arquivos.items():
        (pasta / nome).parent.mkdir(parents=True, exist_ok=True)
        (pasta / nome).write_text(texto, encoding="utf-8")
    ensaio.git(pasta, "add", "-A")
    ensaio.git(pasta, "commit", "-q", "-m", "base")
    return pasta


class TestEnsaioDaEntrada(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.t = Path(self._t.name)
        estado = json.dumps({"cabeca_base_zero_cartao": "0" * 40})
        self.base = repo(self.t / "base", {"velho.py": "v = 1\n", "x/mantido.py": "m = 1\n",
                                           "prototipo/rodadas/estado.json": estado})
        self.fonte = repo(self.t / "fonte", {"x/mantido.py": "m = 2\n", "novo.py": "n = 1\n",
                                             "prototipo/rodadas/estado.json": estado,
                                             "e36-e-reproducao.md": "entrega\n",
                                             "suite-saida.txt": "saida\n"})
        (self.fonte / "nao_rastreado.py").write_text("u = 1\n", encoding="utf-8")

    def test_monta_a_entrada_sobre_a_base_e_declara_a_base_da_prova_no_ultimo_commit(self):
        saida = self.t / "saida"
        r = ensaio.montar_entrada(self.base, self.fonte, saida)
        self.assertEqual(sorted(p.name for p in saida.iterdir() if p.is_file()),
                         ["nao_rastreado.py", "novo.py"])
        self.assertFalse((saida / "velho.py").exists())          # o que a fonte nao tem sai
        self.assertEqual((saida / "x/mantido.py").read_text(encoding="utf-8"), "m = 2\n")
        self.assertFalse((saida / "e36-e-reproducao.md").exists())   # documento de entrega fica de fora
        self.assertFalse((saida / "suite-saida.txt").exists())
        estado = json.loads((saida / "prototipo/rodadas/estado.json").read_text(encoding="utf-8"))
        self.assertEqual(estado["cabeca_base_zero_cartao"], r["entrada"])
        self.assertIn("papel_obrigatorio_desde", estado)
        log = ensaio.git(saida, "log", "--format=%H").split()
        self.assertEqual(log, [r["declaracao"], r["entrada"], r["cabeca_do_ramo"]])

    def test_base_e_fonte_ficam_intactas(self):
        antes = (ensaio.git(self.base, "rev-parse", "HEAD"), ensaio.git(self.fonte, "status", "--short"))
        ensaio.montar_entrada(self.base, self.fonte, self.t / "saida")
        depois = (ensaio.git(self.base, "rev-parse", "HEAD"), ensaio.git(self.fonte, "status", "--short"))
        self.assertEqual(antes, depois)
        self.assertTrue((self.base / "velho.py").exists())

    def avancar(self, arquivos):
        anterior = ensaio.git(self.base, "rev-parse", "HEAD").strip()
        for nome, texto in arquivos.items():
            (self.base / nome).parent.mkdir(parents=True, exist_ok=True)
            (self.base / nome).write_bytes(texto.encode("utf-8"))
        ensaio.git(self.base, "add", "-A")
        ensaio.git(self.base, "commit", "-q", "-m", "ramo avancou")
        return anterior

    def test_o_que_o_ramo_gravou_depois_fica_intacto(self):
        estado = json.dumps({"cabeca_base_zero_cartao": "0" * 40, "rodadas": 16})
        ancestral = self.avancar({"prototipo/rodadas/rodada-019-claude.md": "ataque\n",
                                  "velho.py": "v = 2\n",
                                  "prototipo/rodadas/estado.json": estado})
        (self.fonte / "velho.py").write_text("v = 1\n", encoding="utf-8")   # igual ao ancestral
        saida = self.t / "saida"
        r = ensaio.montar_entrada(self.base, self.fonte, saida, ancestral=ancestral)
        self.assertEqual((saida / "prototipo/rodadas/rodada-019-claude.md").read_bytes(), b"ataque\n")
        self.assertEqual((saida / "velho.py").read_bytes(), b"v = 2\n")
        self.assertEqual(json.loads((saida / "prototipo/rodadas/estado.json").read_bytes())["rodadas"], 16)
        self.assertEqual(r["apagados"], [])

    def test_mudado_dos_dois_lados_recusa_nomeada(self):
        ancestral = self.avancar({"x/mantido.py": "m = 3\n"})
        with self.assertRaises(ensaio.ErroEnsaio) as c:
            ensaio.montar_entrada(self.base, self.fonte, self.t / "saida", ancestral=ancestral)
        self.assertIn("conflito_com_o_ramo", str(c.exception))
        self.assertIn("x/mantido.py", str(c.exception))

    def test_fim_de_linha_do_windows_nao_reescreve_arquivo_inalterado(self):
        (self.fonte / "velho.py").write_bytes(b"v = 1\r\n")
        r = ensaio.montar_entrada(self.base, self.fonte, self.t / "saida")
        mudados = ensaio.git(self.t / "saida", "diff", "--name-only", r["cabeca_do_ramo"], r["entrada"]).split()
        self.assertNotIn("velho.py", mudados)

    def test_recusa_saida_que_nao_esta_vazia(self):
        saida = self.t / "ocupada"
        saida.mkdir()
        (saida / "a.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(ensaio.ErroEnsaio):
            ensaio.montar_entrada(self.base, self.fonte, saida)
        self.assertEqual(ensaio.main(["--base", str(self.base), "--fonte", str(self.fonte),
                                      "--saida", str(saida)]), 2)


if __name__ == "__main__":
    unittest.main()
