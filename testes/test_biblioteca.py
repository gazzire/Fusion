import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "prototipo"))

from biblioteca import Biblioteca, ErroBiblioteca


class TestBiblioteca(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bib = Biblioteca(os.path.join(self.tmp, "biblioteca.json"))
        self.bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        self.bib.registrar_ficha("VID-002", "Vídeo", "youtube", "MIT")

    def test_emprestimo_e_devolucao_gravam_historico(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        self.bib.devolver("VID-001", "funcionou", "video de lancamento", "prototipo/motor.py:10")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(len(ficha["historico"]), 1)
        self.assertEqual(ficha["historico"][0]["resultado"], "funcionou")

    def test_ficha_emprestada_nao_empresta_de_novo(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-001", "muse2", 9)

    def test_devolucao_exige_evidencia(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("VID-001", "funcionou", "uso", "sem evidencia")

    def test_devolucao_sem_emprestimo_falha(self):
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10")

    def test_atraso_aparece_na_rodada_seguinte(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        self.assertEqual(len(self.bib.atrasos(10)), 1)
        self.assertEqual(len(self.bib.atrasos(9)), 0)

    def test_escolha_prefere_uso_provado(self):
        self.bib.emprestar("VID-002", "muse1", 9)
        self.bib.devolver("VID-002", "funcionou", "uso", "comando: python -m unittest")
        ordem = [f["codigo"] for f in self.bib.escolher("Vídeo")]
        self.assertEqual(ordem[0], "VID-002")


if __name__ == "__main__":
    unittest.main()
