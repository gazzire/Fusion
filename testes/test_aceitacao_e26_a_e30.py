"""Aceitação de E26 a E30 (rodada 019/020). Cada teste reprova no código de hoje
(0e38263 restaurado) e aprova no corrigido. Biblioteca padrão apenas.

E26 biblioteca: substituto isolado vira ErroBiblioteca, sem exceção crua nem resíduo.
E27 disputas: evidência fora da árvore ou em linha inexistente é recusada como na biblioteca.
E28 evidence: serialização própria do símbolo, sem posição e sem ast.dump (reescrito na rodada 021).
E29 um só coletor no núcleo (collect_symbols, por caminho): disputas e biblioteca o chamam.
E30 a recusa por ambiguidade é presa por teste: remover a recusa quebra a suíte de migração.
"""
import ast
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


biblioteca = carregar("biblioteca_e26", RAIZ / "prototipo" / "biblioteca.py")
disputas = carregar("disputas_e27", RAIZ / "prototipo" / "disputas.py")
evidence = carregar("evidence_e28", RAIZ / "kernel" / "evidence.py")


class TestE26SubstitutoNaBiblioteca(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.pasta = Path(self._t.name)
        self.caminho = self.pasta / "b.json"
        self.b = biblioteca.Biblioteca(str(self.caminho))
        self.b.registrar_ficha("VID-1", "cat")

    def residuos(self):
        return [p.name for p in self.pasta.iterdir() if p.name.endswith(".tmp")]

    def test_emprestar_com_substituto_isolado_vira_errobiblioteca(self):
        antes = self.caminho.read_bytes()
        with self.assertRaises(biblioteca.ErroBiblioteca) as c:
            self.b.emprestar("VID-1", "muse\ud800", 1)
        self.assertIn("gravacao da biblioteca falhou", str(c.exception))
        self.assertEqual(self.residuos(), [])
        self.assertEqual(self.caminho.read_bytes(), antes)

    def test_registrar_ficha_com_substituto_isolado_vira_errobiblioteca(self):
        antes = self.caminho.read_bytes()
        with self.assertRaises(biblioteca.ErroBiblioteca):
            self.b.registrar_ficha("VID-2", "cat\udfff")
        self.assertEqual(self.residuos(), [])
        self.assertEqual(self.caminho.read_bytes(), antes)
        self.assertNotIn("VID-2", self.b.dados["fichas"])

    def test_texto_comum_continua_gravando(self):
        self.b.registrar_ficha("VID-3", "catalogo")
        self.assertIn("VID-3", self.b.dados["fichas"])


class TestE27EvidenciaEmDisputas(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.raiz = Path(self._t.name)
        (self.raiz / "sub").mkdir()
        (self.raiz / "sub" / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
        self.fora = self.raiz.parent / ("fora_%d.txt" % os.getpid())
        self.fora.write_text("um\n", encoding="utf-8")
        self.addCleanup(lambda: self.fora.unlink())

    def recusa(self, evidencia):
        with self.assertRaises(disputas.ErroDisputa) as c:
            disputas._validar_evidencia(evidencia, raiz=str(self.raiz))
        return str(c.exception)

    def test_caminho_absoluto_fora_da_arvore_recusa(self):
        self.assertIn("fora da arvore", self.recusa("/%s:1" % self.fora.name))

    def test_subida_de_pasta_recusa(self):
        self.assertIn("fora da arvore", self.recusa("../%s:1" % self.fora.name))

    def test_linha_zero_e_linha_alem_do_arquivo_recusam(self):
        self.assertIn("linha inexistente", self.recusa("sub/a.py:0"))
        self.assertIn("linha inexistente", self.recusa("sub/a.py:3"))
        self.assertIn("linha inexistente", self.recusa("sub/a.py:99999"))

    def test_linha_existente_dentro_da_arvore_aceita(self):
        disputas._validar_evidencia("sub/a.py:1", raiz=str(self.raiz))
        disputas._validar_evidencia("sub/a.py:2", raiz=str(self.raiz))

    def test_disputas_e_biblioteca_recusam_o_mesmo_conjunto(self):
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = self.raiz.resolve()
        for evidencia in ("/etc/hostname:1", "sub/a.py:99999", "sub/a.py:0"):
            with self.assertRaises(disputas.ErroDisputa):
                disputas._validar_evidencia(evidencia, raiz=str(self.raiz))
            with self.assertRaises(biblioteca.ErroBiblioteca):
                bib._conferir_evidencia(evidencia)


OURO_SERIALIZACAO = ('(FunctionDef,args=(arguments,args=[(arg,arg="x")]),body=[(Return,value=(BinOp,'
                     'left=(Name,ctx=(Load),id="x"),op=(Add),right=(Constant,value=1)))],name="simbolo_fixo")')
# valor gravado na prova da rodada 021 (provas/aceitacao_e26_a_e30.py) para o simbolo fixo
OURO_IMPRESSAO = "3e528d7b956775d917e9324b27713e427fcc286ace199cdcf99be891fc7f74ce"
FONTE_FIXA = "def simbolo_fixo(x):\n    return x + 1\n"


class TestE28ImpressaoEstavelEntreVersoes(unittest.TestCase):
    """E28 (reescrito na rodada 021): serializacao propria do nucleo, campos ordenados,
    sem posicao e sem depender de ast.dump. A forma 3.12 de ast.dump deixa de ser o ouro."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.arq = Path(self._t.name) / "m.py"
        self.arq.write_text(FONTE_FIXA, encoding="utf-8")

    def test_serializacao_e_impressao_do_simbolo_fixo_igualam_o_valor_gravado(self):
        no = ast.parse(self.arq.read_text(encoding="utf-8")).body[0]
        self.assertEqual(evidence._canonical_ast_serialization(no), OURO_SERIALIZACAO)
        ok, digest = evidence.symbol_sha256(self.arq, "simbolo_fixo")
        self.assertTrue(ok)
        self.assertEqual(digest, OURO_IMPRESSAO)

    def test_nao_depende_de_ast_dump(self):
        original = ast.dump
        ast.dump = lambda *a, **k: self.fail("ast.dump nao pode ser usado na impressao")
        self.addCleanup(setattr, ast, "dump", original)
        ok, digest = evidence.symbol_sha256(self.arq, "simbolo_fixo")
        self.assertEqual(digest, OURO_IMPRESSAO)

    def test_sem_posicao_mesmo_codigo_em_outras_linhas_e_colunas(self):
        self.arq.write_text("\n\n# comentario\ndef simbolo_fixo(x):\n\n    return   x+1\n", encoding="utf-8")
        self.assertEqual(evidence.symbol_sha256(self.arq, "simbolo_fixo")[1], OURO_IMPRESSAO)

    def test_codigo_diferente_muda_a_impressao_e_tipos_nao_se_confundem(self):
        for fonte in ("def simbolo_fixo(x):\n    return x + 2\n", "def simbolo_fixo(x):\n    return x - 1\n",
                      "def simbolo_fixo(y):\n    return y + 1\n"):
            self.arq.write_text(fonte, encoding="utf-8")
            self.assertNotEqual(evidence.symbol_sha256(self.arq, "simbolo_fixo")[1], OURO_IMPRESSAO)
        impressoes = set()
        for literal in ("1", "1.0", "True", "'1'", "b'1'", "None"):
            self.arq.write_text("def simbolo_fixo():\n    return %s\n" % literal, encoding="utf-8")
            impressoes.add(evidence.symbol_sha256(self.arq, "simbolo_fixo")[1])
        self.assertEqual(len(impressoes), 6)

    def test_disputas_e_biblioteca_dao_a_mesma_impressao_do_nucleo(self):
        self.assertEqual(disputas._simbolos(str(self.arq))["simbolo_fixo"][0][1], OURO_IMPRESSAO)
        self.assertEqual(biblioteca._simbolos(self.arq)["simbolo_fixo"][0][1], OURO_IMPRESSAO)

    def test_evidencia_nova_e_aceita_nos_dois_lados(self):
        evidencia = "m.py::simbolo_fixo#" + OURO_IMPRESSAO
        disputas._validar_evidencia(evidencia, raiz=str(self.arq.parent))
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = self.arq.parent.resolve()
        bib._conferir_evidencia(evidencia)

    def test_modo_duplo_legado_aceita_a_impressao_antiga_e_manda_recalibrar(self):
        no = ast.parse(self.arq.read_text(encoding="utf-8")).body[0]
        antiga = evidence._legacy_ast_dump_sha256(no)
        self.assertNotEqual(antiga, OURO_IMPRESSAO)
        ok, msg = evidence.verify_evidence(self.arq, "simbolo_fixo", antiga)
        self.assertTrue(ok)
        self.assertIn("LEGADO impressao antiga", msg)
        ok, msg = evidence.verify_evidence(self.arq, "simbolo_fixo", OURO_IMPRESSAO)
        self.assertTrue(ok)
        self.assertNotIn("LEGADO", msg)
        ok, _ = evidence.verify_evidence(self.arq, "simbolo_fixo", "0" * 64)
        self.assertFalse(ok)

    def test_pacote_kernel_importa_e_expoe_a_api_do_nucleo(self):
        import kernel
        for nome in kernel.__all__:
            self.assertTrue(hasattr(kernel, nome), nome)


class TestE29ColetorUnico(unittest.TestCase):
    def arquivos(self):
        return sorted(list((RAIZ / "prototipo").glob("*.py")) + list((RAIZ / "kernel").glob("*.py")))

    def test_tres_coletores_dao_o_mesmo_mapa_em_toda_a_arvore(self):
        for arq in self.arquivos():
            kernel = evidence.collect_symbols(arq)
            self.assertEqual(evidence.collect_symbols(str(arq)), kernel, "texto e caminho divergem")
            self.assertEqual(disputas._simbolos(str(arq)), kernel, "disputas diverge em %s" % arq.name)
            self.assertEqual(biblioteca._simbolos(arq), kernel, "biblioteca diverge em %s" % arq.name)

    def test_todo_simbolo_unico_do_kernel_e_aceito_por_disputas_e_biblioteca(self):
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = RAIZ.resolve()
        total = 0
        for arq in self.arquivos():
            rel = arq.relative_to(RAIZ)
            for nome, nos in evidence.collect_symbols(arq).items():
                if len(nos) != 1:
                    continue
                ok, evidencia = evidence.format_evidence(rel, nome)
                self.assertTrue(ok)
                total += 1
                disputas._validar_evidencia(evidencia, raiz=str(RAIZ))
                bib._conferir_evidencia(evidencia)
        self.assertGreater(total, 100)


class TestE30AmbiguidadePresaPorTeste(unittest.TestCase):
    def test_remover_a_recusa_por_ambiguidade_quebra_a_suite_de_migracao(self):
        with tempfile.TemporaryDirectory() as t:
            copia = Path(t) / "r"
            for pasta in ("prototipo", "kernel", "testes"):
                shutil.copytree(RAIZ / pasta, copia / pasta,
                                ignore=shutil.ignore_patterns("__pycache__", "rodadas"))
            alvo = copia / "prototipo" / "disputas.py"
            fonte = alvo.read_text(encoding="utf-8")
            self.assertEqual(fonte.count("if len(achados[simbolo]) > 1:"), 1)
            alvo.write_text(fonte.replace("if len(achados[simbolo]) > 1:", "if False:"), encoding="utf-8")
            res = subprocess.run([sys.executable, "-m", "unittest", "testes.test_migracao_evidencia"],
                                 cwd=copia, capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0, "a mutacao sobreviveu aos testes de migracao")

    def test_remover_a_recusa_na_biblioteca_tambem_quebra(self):
        with tempfile.TemporaryDirectory() as t:
            copia = Path(t) / "r"
            for pasta in ("prototipo", "kernel", "testes"):
                shutil.copytree(RAIZ / pasta, copia / pasta,
                                ignore=shutil.ignore_patterns("__pycache__", "rodadas"))
            alvo = copia / "prototipo" / "biblioteca.py"
            fonte = alvo.read_text(encoding="utf-8")
            self.assertEqual(fonte.count("if len(achados[nome_simbolo]) > 1:"), 1)
            alvo.write_text(fonte.replace("if len(achados[nome_simbolo]) > 1:", "if False:"), encoding="utf-8")
            res = subprocess.run([sys.executable, "-m", "unittest", "testes.test_migracao_evidencia"],
                                 cwd=copia, capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
