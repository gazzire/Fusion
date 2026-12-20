import importlib.util
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("evidence", RAIZ / "kernel" / "evidence.py")
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)

CODIGO = '''LIMITES = {"ataca": 35, "juiz": 150}


def externa():
    def interna():
        return 1
    return interna()


class Biblioteca:
    def emprestar(self, ficha):
        return ficha
'''


class TestEvidence(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.arquivo = Path(self.dir.name) / "alvo.py"
        self.arquivo.write_text(CODIGO, encoding="utf-8")

    def tearDown(self):
        self.dir.cleanup()

    def test_imunidade_a_deslocamento_de_linha(self):
        ok, digest = evidence.symbol_sha256(self.arquivo, "Biblioteca.emprestar")
        self.assertTrue(ok)
        deslocado = Path(self.dir.name) / "deslocado.py"
        deslocado.write_text("\n\n# comentário novo\n\n" + CODIGO, encoding="utf-8")
        ok2, msg = evidence.verify_evidence(deslocado, "Biblioteca.emprestar", digest)
        self.assertTrue(ok2, msg)
        self.assertIn("OK (AST)", msg)

    def test_recusa_de_duplicidade(self):
        dup = Path(self.dir.name) / "dup.py"
        dup.write_text("def f():\n    return 1\n\n\ndef f():\n    return 2\n", encoding="utf-8")
        ok, msg = evidence.symbol_sha256(dup, "f")
        self.assertFalse(ok)
        self.assertIn("AMBIGUIDADE", msg)

    def test_constante_de_modulo(self):
        ok, digest = evidence.symbol_sha256(self.arquivo, "LIMITES")
        self.assertTrue(ok)
        ok2, msg = evidence.verify_evidence(self.arquivo, "LIMITES", digest)
        self.assertTrue(ok2, msg)

    def test_funcao_aninhada(self):
        ok, digest = evidence.symbol_sha256(self.arquivo, "externa.interna")
        self.assertTrue(ok)
        ok2, _ = evidence.verify_evidence(self.arquivo, "externa.interna", digest)
        self.assertTrue(ok2)

    def test_modo_duplo_linha_dentro_do_corpo(self):
        ok, digest = evidence.symbol_sha256(self.arquivo, "Biblioteca.emprestar")
        self.assertTrue(ok)
        alterado = Path(self.dir.name) / "alterado.py"
        alterado.write_text(CODIGO.replace("return ficha", "return ficha.upper()"), encoding="utf-8")
        # linha legada 12 cai dentro do corpo de emprestar (linhas 11-12 do CODIGO)
        ok2, msg = evidence.verify_evidence(alterado, "Biblioteca.emprestar", digest, legacy_line=12)
        self.assertTrue(ok2, msg)
        self.assertIn("LEGADO", msg)

    def test_divergencia_fora_do_intervalo(self):
        ok, digest = evidence.symbol_sha256(self.arquivo, "Biblioteca.emprestar")
        self.assertTrue(ok)
        alterado = Path(self.dir.name) / "alterado2.py"
        alterado.write_text(CODIGO.replace("return ficha", "return ficha.upper()"), encoding="utf-8")
        ok2, msg = evidence.verify_evidence(alterado, "Biblioteca.emprestar", digest, legacy_line=1)
        self.assertFalse(ok2)
        self.assertIn("DIVERGÊNCIA", msg)

    def test_formato_novo_ida_e_volta(self):
        ok, texto = evidence.format_evidence(self.arquivo, "externa")
        self.assertTrue(ok)
        lido = evidence.parse_evidence(texto)
        self.assertIsNotNone(lido)
        caminho, simbolo, digest = lido
        self.assertEqual(simbolo, "externa")
        ok2, _ = evidence.verify_evidence(caminho, simbolo, digest)
        self.assertTrue(ok2)

    def test_simbolo_ausente(self):
        ok, msg = evidence.symbol_sha256(self.arquivo, "nao_existe")
        self.assertFalse(ok)
        self.assertIn("não encontrado", msg)


if __name__ == "__main__":
    unittest.main()
