import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "prototipo"))

from disputas import ErroDisputa, RegistroDisputas


class TestDisputas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self.tmp.name, "disputas.json")
        self.registro = RegistroDisputas(self.caminho)

    def tearDown(self):
        self.tmp.cleanup()

    def test_abrir_exige_evidencia_arquivo_linha(self):
        with self.assertRaises(ErroDisputa):
            self.registro.abrir("titulo", "Claude", "sem evidencia", "desc")
        with self.assertRaises(ErroDisputa):
            self.registro.abrir("titulo", "Claude", "", "desc")

    def test_abrir_e_fechar_com_reproducao(self):
        numero = self.registro.abrir(
            "diario reaproveita simulado", "Claude",
            "prototipo/diario.py:42", "escape B1",
        )
        self.assertEqual(len(self.registro.abertas()), 1)
        self.registro.fechar(
            numero, "python -I prototipo/rodadas/rodada-003-claude-ataque.py",
            dissenso={"autor": "Muse", "motivo": "aceito apos reproducao"},
        )
        self.assertEqual(len(self.registro.abertas()), 0)
        resumo = self.registro.resumo()
        self.assertEqual(resumo["fechada"], 1)

    def test_fechar_sem_reproducao_recusa(self):
        numero = self.registro.abrir(
            "titulo", "Gemini", "prototipo/motor.py:10", "desc",
        )
        with self.assertRaises(ErroDisputa):
            self.registro.fechar(numero, "")

    def test_estacionar_fora_do_escopo(self):
        numero = self.registro.abrir(
            "ideia nova", "Gemini", "prototipo/motor.py:10", "desc",
        )
        self.registro.estacionar(numero, "fora do escopo da semente")
        self.assertEqual(self.registro.resumo()["estacionada"], 1)

    def test_dissenso_preservado_apos_reabrir_arquivo(self):
        numero = self.registro.abrir(
            "titulo", "Claude", "prototipo/motor.py:10", "desc",
        )
        self.registro.fechar(
            numero, "reproducao executavel",
            dissenso={"autor": "Muse", "motivo": "discordava, prova decidiu"},
        )
        relido = RegistroDisputas(self.caminho)
        disputa = relido.dados["disputas"][0]
        self.assertEqual(disputa["dissenso"]["autor"], "Muse")


if __name__ == "__main__":
    unittest.main()
