"""Porteira do plano na governanta: plano aprovado constrói, reprovado não constrói,
o escopo derivado do plano confere a escrita e o teste de aceitação do plano reprova a construção."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

import governanta_github as governanta  # noqa: E402

ACEITACAO = ("import unittest\n\n\nclass T(unittest.TestCase):\n"
             "    def test_aceitacao_E1(self):\n        self.assertTrue(True)\n")
PACOTE = {"tarefa": "rodada-x", "dados": {"escapes": {
    "E1": "prototipo/novo.py:1 devolve valor errado"}}, "instrucoes": "corrija E1"}


def resposta(arquivos):
    corpo = {"arquivos": arquivos, "resultado": {"construido": ["prototipo/novo.py:1"], "testes": "ok"}}
    return json.dumps({"choices": [{"message": {"content": json.dumps(corpo)}}]})


def abrir_com(arquivos, contador=None):
    def abrir(url, dados, cabecalhos):
        if contador is not None:
            contador.append(url)
        return (200, resposta(arquivos)) if "groq.com" in url else (404, "")
    return abrir


def executar_que(falha_em=None, chamadas=None):
    def executar(comando, **kwargs):
        if chamadas is not None:
            chamadas.append(list(comando))

        class P:
            returncode = 1 if falha_em and any(falha_em in str(c) for c in comando) else 0
            stdout = ""
            stderr = "FALHOU" if returncode else ""
        return P()
    return executar


def construir(plano, arquivos, raiz, executar=None, contador=None):
    return governanta.construir(PACOTE, {}, "desenho", ambiente={"GROQ_API_KEY": "chave-teste"},
                               abrir=abrir_com(arquivos, contador), raiz=raiz,
                               executar=executar or executar_que(), plano=plano)


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.raiz = Path(self._t.name)
        self.plano, self.recusas = governanta.planejar(PACOTE)
        self.bom = {"prototipo/novo.py": "x = 1\n", "testes/test_aceitacao_rodada_x.py": ACEITACAO}


class TestPlano(Base):
    def test_plano_aprovado_constroi(self):
        self.assertEqual(self.recusas, [])
        self.assertEqual(self.plano["testes_aceitacao"][0]["id"], "test_aceitacao_E1")
        arquivos, _, _, ok, _ = construir(self.plano, self.bom, self.raiz)
        self.assertTrue(ok)
        self.assertTrue((self.raiz / "prototipo/novo.py").is_file())
        self.assertTrue((self.raiz / "testes/test_aceitacao_rodada_x.py").is_file())

    def test_lacuna_declarada_quando_nenhuma_ficha_cobre(self):
        self.assertEqual(self.plano["lacunas"][0]["motivo"], "nenhuma_ficha_cobre")
        self.assertEqual(governanta.resumo_do_plano(self.plano, [])["lacunas"], self.plano["lacunas"])

    def test_pacote_sem_arquivo_citado_reprova_e_nao_constroi(self):
        pacote = {"tarefa": "r", "dados": {"escapes": {"E1": "algo sem arquivo"}}, "instrucoes": "x"}
        plano, recusas = governanta.planejar(pacote)
        self.assertIsNone(plano)
        self.assertEqual(recusas[0]["recusa"], "pacote_sem_tarefa")

    def test_simbolo_inexistente_reprova_com_nome(self):
        pacote = {"tarefa": "r", "dados": {"escapes": {"E1": "prototipo/governanta_github.py::fantasma quebra"}},
                  "instrucoes": "x"}
        plano, recusas = governanta.planejar(pacote)
        self.assertIsNone(plano)
        self.assertEqual(recusas[0]["recusa"], "simbolo_inexistente")

    def test_plano_reprovado_nao_constroi_e_grava_a_recusa_nomeada(self):
        pacote = {"tarefa": "rodada-recusa", "dados": {"escapes": {"E1": "sem arquivo"}}, "instrucoes": "x"}
        gravado, construiu = [], []
        originais = (governanta.RAIZ, governanta.construir, governanta.gravar_resultado_e_registrar)
        raiz = self.raiz
        (raiz / "prototipo/rodadas").mkdir(parents=True)
        (raiz / "prototipo/rodadas/pacote-muse.json").write_text(json.dumps(pacote), encoding="utf-8")
        (raiz / "prototipo/rodadas/estado.json").write_text("{}", encoding="utf-8")
        (raiz / "FUSION-DESENHO-OFICIAL.md").write_text("desenho", encoding="utf-8")
        governanta.RAIZ = raiz
        governanta.construir = lambda *a, **k: construiu.append(1)
        governanta.gravar_resultado_e_registrar = lambda *a, **k: gravado.append(a)
        try:
            self.assertEqual(governanta.main(), 0)
        finally:
            governanta.RAIZ, governanta.construir, governanta.gravar_resultado_e_registrar = originais
        self.assertEqual(construiu, [])
        tarefa, arquivos, resultado, modelo, testes_ok, _ = gravado[0]
        self.assertEqual((tarefa, arquivos, modelo, testes_ok), ("rodada-recusa", {}, "nenhum", False))
        self.assertEqual(resultado["plano"]["recusas"][0]["recusa"], "pacote_sem_tarefa")
        self.assertFalse(resultado["plano"]["aprovado"])


class TestEscopoDerivado(Base):
    def test_escopo_derivado_e_o_usado_na_conferencia_da_escrita(self):
        fora = dict(self.bom, **{"prototipo/outro.py": "y = 2\n"})
        contador = []
        with self.assertRaises(governanta.ErroGovernanta) as c:
            construir(self.plano, fora, self.raiz, contador=contador)
        self.assertIn("fora do escopo do plano", str(c.exception))
        self.assertIn("prototipo/outro.py", str(c.exception))
        self.assertFalse((self.raiz / "prototipo/outro.py").exists())
        self.assertFalse((self.raiz / "prototipo/novo.py").exists())

    def test_interpretar_resposta_com_escopo_recusa_so_o_que_sai_dele(self):
        eng = governanta._carregar("_p", "engenharia_plano.py")
        escopo = eng.escopo_do_plano(self.plano)
        texto = json.dumps({"arquivos": {"prototipo/novo.py": "x\n"}, "resultado": {}})
        self.assertEqual(governanta.interpretar_resposta(texto, escopo)[0], {"prototipo/novo.py": "x\n"})
        with self.assertRaises(governanta.ErroGovernanta):
            governanta.interpretar_resposta(json.dumps({"arquivos": {"a/b.py": "x\n"}, "resultado": {}}), escopo)

    def test_sem_plano_o_comportamento_antigo_segue(self):
        _, _, _, ok, _ = construir(None, {"prototipo/qualquer.py": "x = 1\n"}, self.raiz)
        self.assertTrue(ok)


class TestAceitacao(Base):
    def test_teste_de_aceitacao_que_falha_reprova_antes_do_conjunto_completo(self):
        chamadas = []
        _, _, _, ok, saida = construir(self.plano, self.bom, self.raiz,
                                       executar=executar_que("test_aceitacao", chamadas))
        self.assertFalse(ok)
        self.assertTrue(saida.startswith("TESTES DE ACEITACAO DO PLANO FALHARAM"))
        self.assertFalse(any("discover" in c for cmd in chamadas for c in cmd))

    def test_teste_de_aceitacao_ausente_reprova(self):
        sem_teste = {"prototipo/novo.py": "x = 1\n"}
        _, _, _, ok, saida = construir(self.plano, sem_teste, self.raiz)
        self.assertFalse(ok)
        self.assertIn("teste de aceitação do plano ausente", saida)

    def test_aceitacao_roda_antes_da_suite_completa_quando_passa(self):
        chamadas = []
        _, _, _, ok, _ = construir(self.plano, self.bom, self.raiz, executar=executar_que(None, chamadas))
        self.assertTrue(ok)
        self.assertIn("unittest", chamadas[0])
        self.assertNotIn("discover", chamadas[0])
        self.assertIn("discover", chamadas[1])


class TestHigiene(unittest.TestCase):
    def test_sem_caminho_pessoal(self):
        proib = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/"]
        for c in (RAIZ_TESTE / "prototipo" / "governanta_github.py", Path(__file__)):
            t = c.read_text(encoding="utf-8")
            for p in proib:
                self.assertNotIn(p, t)


if __name__ == "__main__":
    unittest.main()
