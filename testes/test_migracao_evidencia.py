"""Migracao de evidencia: formato novo arquivo::simbolo#impressao.

Prova o desenvolvimento ordenado em
prototipo/rodadas/desenvolvimento-migracao-evidencia.md:
- disputas e biblioteca aceitam o formato novo e conferem arquivo,
  simbolo e impressao por maquina;
- arquivo inexistente recusa nos dois formatos;
- simbolo inexistente e impressao errada recusam;
- o formato antigo arquivo:linha continua aceito na migracao;
- deslocamento de linha nao muda o veredito do formato novo.
"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


disputas = carregar("disputas", RAIZ / "prototipo" / "disputas.py")
biblioteca = carregar("biblioteca", RAIZ / "prototipo" / "biblioteca.py")
evidence = carregar("evidence", RAIZ / "kernel" / "evidence.py")


class TestMigracaoEvidencia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.alvo = base / "alvo.py"
        self.alvo.write_text(
            "LIMITE = 10\n\n\ndef somar(a, b):\n    return a + b\n",
            encoding="utf-8",
        )
        self.raiz = base
        ok, impressao = evidence.symbol_sha256(self.alvo, "somar")
        self.assertTrue(ok)
        self.impressao = impressao
        self.evidencia_nova = f"alvo.py::somar#{impressao}"
        self.registro = disputas.RegistroDisputas(
            str(base / "disputas.json"), raiz=str(base)
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_disputa_aceita_formato_novo(self):
        numero = self.registro.abrir(
            "titulo", "Claude", self.evidencia_nova, "descricao"
        )
        self.assertEqual(numero, 1)

    def test_disputa_recusa_arquivo_inexistente_nos_dois_formatos(self):
        with self.assertRaises(disputas.ErroDisputa):
            self.registro.abrir("t", "Claude", "nao-existe.py:10", "d")
        with self.assertRaises(disputas.ErroDisputa):
            self.registro.abrir(
                "t", "Claude", "nao-existe.py::somar#" + "0" * 64, "d"
            )

    def test_disputa_recusa_simbolo_inexistente_e_impressao_errada(self):
        with self.assertRaises(disputas.ErroDisputa):
            self.registro.abrir(
                "t", "Claude", "alvo.py::nao_existe#" + "0" * 64, "d"
            )
        with self.assertRaises(disputas.ErroDisputa):
            self.registro.abrir(
                "t", "Claude", "alvo.py::somar#" + "0" * 64, "d"
            )

    def test_disputa_aceita_formato_antigo_na_migracao(self):
        numero = self.registro.abrir("t", "Claude", "alvo.py:4", "d")
        self.assertEqual(numero, 1)

    def test_deslocamento_de_linha_nao_muda_veredito(self):
        self.alvo.write_text(
            "# comentario novo\n\n\nLIMITE = 10\n\n\ndef somar(a, b):\n    return a + b\n",
            encoding="utf-8",
        )
        numero = self.registro.abrir(
            "t", "Claude", self.evidencia_nova, "d"
        )
        self.assertEqual(numero, 1)
        ok, mensagem = evidence.verify_evidence(
            self.alvo, "somar", self.impressao, legacy_line=4
        )
        self.assertTrue(ok, mensagem)

    def test_biblioteca_aceita_formato_novo(self):
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = self.raiz.resolve()
        bib._conferir_evidencia(self.evidencia_nova)

    def test_biblioteca_recusa_simbolo_inexistente(self):
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = self.raiz.resolve()
        with self.assertRaises(biblioteca.ErroBiblioteca):
            bib._conferir_evidencia("alvo.py::nao_existe#" + "0" * 64)


if __name__ == "__main__":
    unittest.main()
