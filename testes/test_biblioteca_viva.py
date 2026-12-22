"""A Biblioteca de verdade: fichas reais, lidas por quem constroi, ordenadas pelo uso."""
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gov_biblioteca", RAIZ / "prototipo/governanta_github.py")
gov = importlib.util.module_from_spec(spec)
sys.modules["gov_biblioteca"] = gov
spec.loader.exec_module(gov)
PROBLEMA = "escrever prova executavel de escape com veredito e codigo de saida"


class TestBibliotecaViva(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name)
        (self.raiz / "prototipo/dados").mkdir(parents=True)
        (self.raiz / "prototipo/rodadas").mkdir(parents=True)
        shutil.copy(RAIZ / "prototipo/dados/fichas.json", self.raiz / "prototipo/dados/fichas.json")

    def plano(self):
        plano, recusas = gov.planejar({"tarefa": "rodada-z", "instrucoes": PROBLEMA,
                                       "dados": {"escapes": {"E1": "provas/x.py:1"}}}, raiz=self.raiz)
        self.assertEqual(recusas, [])
        return plano

    def test_toda_ficha_real_tem_licao_e_origem_que_existe(self):
        desenho = (RAIZ / "FUSION-DESENHO-OFICIAL.md").read_text(encoding="utf-8")
        fichas = json.loads((RAIZ / "prototipo/dados/fichas.json").read_text(encoding="utf-8"))["fichas"]
        self.assertGreaterEqual(len(fichas), 10)
        for f in fichas:
            self.assertGreater(len(f["licao"]), 60, f["id"])
            if not f["id"].startswith("FUS-"):  # ficha da Biblioteca Geral do dono
                self.assertEqual(f["origem"], "Biblioteca Geral " + f["id"])
                continue
            regras = re.findall(r"\b(\d+)[a-z]?\b", f["origem"].split(",")[0])
            self.assertTrue(regras, f["id"])
            self.assertRegex(desenho, r"(?m)^%s\. " % regras[0])

    def test_ficha_chega_ao_pedido_de_quem_constroi(self):
        plano = self.plano()
        self.assertIn("FUS-001", plano["fichas"])
        texto = gov.montar_mensagens({"tarefa": "rodada-z"}, {}, "desenho", plano=plano, raiz=self.raiz)[1]["content"]
        self.assertIn("FICHAS DA BIBLIOTECA", texto)
        self.assertIn("NAO RODOU sai 2", texto)

    def test_acerto_devolvido_sobe_a_ficha_na_busca_seguinte(self):
        antes = [f["id"] for f in gov.fichas_da_biblioteca(PROBLEMA, raiz=self.raiz)]
        ultima = antes[-1]
        self.assertNotEqual(antes[0], ultima)
        plano = {"fichas": [ultima]}
        registro = gov.emprestar_do_plano(plano, "rodada-a", raiz=self.raiz)
        gov.devolver_do_plano(registro, plano, "rodada-a", True, raiz=self.raiz)
        self.assertEqual(gov.fichas_da_biblioteca(PROBLEMA, raiz=self.raiz)[0]["id"], ultima)

    def test_ficha_da_biblioteca_geral_e_encontrada(self):
        for pedido, ficha in (("ajustar teste existente que esta falhando sem enfraquecer o assert", "PRG-089"),
                              ("implementar funcao nova com o minimo de codigo duplicado", "PRG-027")):
            self.assertEqual(gov.fichas_da_biblioteca(pedido, raiz=self.raiz)[0]["id"], ficha)

    def test_assunto_distante_nao_recebe_ficha(self):
        self.assertEqual(gov.fichas_da_biblioteca("pintar parede azul com tinta acrilica", raiz=self.raiz), [])

    def test_indice_quebrado_avisa_em_vez_de_calar(self):
        import contextlib
        import io
        (self.raiz / "prototipo/dados/fichas.json").write_text("{}", encoding="utf-8")
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(gov.fichas_da_biblioteca(PROBLEMA, raiz=self.raiz), [])
        self.assertIn("[BIBLIOTECA] sem fichas", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
