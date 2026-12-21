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


class TestDuplicidadeEConstanteDeModulo(unittest.TestCase):
    """E30: a recusa por ambiguidade e a constante de modulo ficam presas por teste.
    Acrescentado sem alterar os testes anteriores (regra 18: contagem e piso)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def _arquivo(self, texto):
        alvo = self.base / "alvo.py"
        alvo.write_text(texto, encoding="utf-8")
        return alvo

    def test_simbolo_duplicado_recusa_por_ambiguidade_nos_dois_modulos(self):
        self._arquivo("def f():\n    return 1\n\n\ndef f():\n    return 2\n")
        evidencia = "alvo.py::f#" + "0" * 64
        with self.assertRaises(disputas.ErroDisputa) as d:
            disputas._validar_evidencia(evidencia, raiz=str(self.base))
        self.assertIn("ambigua", str(d.exception))
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = self.base.resolve()
        with self.assertRaises(biblioteca.ErroBiblioteca) as b:
            bib._conferir_evidencia(evidencia)
        self.assertIn("ambigua", str(b.exception))

    def test_constante_de_modulo_confere_e_mudar_o_valor_recusa(self):
        alvo = self._arquivo("LIMITE = 10\n")
        digest = evidence.symbol_sha256(alvo, "LIMITE")[1]
        evidencia = "alvo.py::LIMITE#" + digest
        disputas._validar_evidencia(evidencia, raiz=str(self.base))
        alvo.write_text("LIMITE = 11\n", encoding="utf-8")
        with self.assertRaises(disputas.ErroDisputa) as c:
            disputas._validar_evidencia(evidencia, raiz=str(self.base))
        self.assertIn("impressao da evidencia nao confere", str(c.exception))

    def test_metodo_homonimo_em_classes_distintas_nao_e_ambiguo(self):
        alvo = self._arquivo("class A:\n    def m(self):\n        return 1\n\n\nclass B:\n    def m(self):\n        return 2\n")
        digest = evidence.symbol_sha256(alvo, "A.m")[1]
        disputas._validar_evidencia("alvo.py::A.m#" + digest, raiz=str(self.base))
