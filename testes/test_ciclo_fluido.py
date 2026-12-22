"""Ciclo sem espera morta e sem gastar rodada quando o provedor nao respondeu."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def carregar(nome):
    spec = importlib.util.spec_from_file_location("fluido_" + nome, RAIZ / "prototipo" / (nome + ".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules["fluido_" + nome] = m
    spec.loader.exec_module(m)
    return m


gov, passo = carregar("governanta_github"), carregar("proximo_passo")
FALHA = "construcao rapida nao fechou: x.py: Nenhum modelo saudavel respondeu: timeout"


class TestFaltaDeProvedor(unittest.TestCase):
    def test_primeira_vez_tenta_de_novo_e_na_segunda_grava(self):
        self.assertTrue(gov.falta_de_provedor(None, False, FALHA, 1))
        self.assertFalse(gov.falta_de_provedor(None, False, FALHA, 2))

    def test_teste_reprovado_continua_sendo_reprovacao(self):
        self.assertFalse(gov.falta_de_provedor(None, False, "FAIL: test_x", 1))
        self.assertFalse(gov.falta_de_provedor("m", True, "", 1))


class TestSaidaImediata(unittest.TestCase):
    def sair(self, corpo):
        codigo = (
            "import sys, time, concurrent.futures as c\n"
            "sys.path.insert(0, 'prototipo')\n"
            "import governanta_github as g\n"
            "def f():\n"
            "    c.ThreadPoolExecutor(1).submit(time.sleep, 25)\n"
            "    print('trabalho pronto')\n"
            "    %s\n"
            "g.executar_e_sair(f)\n" % corpo)
        inicio = time.monotonic()
        r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, capture_output=True, text=True, timeout=60)
        return r, time.monotonic() - inicio

    def test_nao_espera_modelo_que_nao_respondeu(self):
        r, segundos = self.sair("return 0")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("trabalho pronto", r.stdout)
        self.assertLess(segundos, 15)

    def test_falha_continua_sendo_falha(self):
        r, segundos = self.sair("raise g.ErroGovernanta('x')")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ErroGovernanta", r.stderr)
        self.assertLess(segundos, 15)


class TestModelos(unittest.TestCase):
    def test_modelo_desligado_pelo_groq_saiu_da_cadeia(self):
        self.assertNotIn("llama-3.3-70b-versatile", [m[3] for m in gov.MODELOS])
        self.assertIn("groq", [m[0] for m in gov.MODELOS])


class TestProximoPasso(unittest.TestCase):
    def decidir(self, estado="aguardando_correcao_muse", rodadas=20, resultado=None, tarefa="rodada-x"):
        with tempfile.TemporaryDirectory() as t:
            pasta = Path(t) / "prototipo/rodadas"
            pasta.mkdir(parents=True)
            (Path(t) / "prototipo/sementes").mkdir()
            (Path(t) / "prototipo/sementes/semente-001-fusion.json").write_text(
                json.dumps({"variaveis": {"max_rodadas": 100}}), encoding="utf-8")
            (pasta / "estado.json").write_text(json.dumps({"estado": estado, "rodadas": rodadas}), encoding="utf-8")
            (pasta / "pacote-muse.json").write_text(json.dumps({"tarefa": tarefa}), encoding="utf-8")
            if resultado:
                (pasta / (resultado + "rodada-x.json")).write_text("{}", encoding="utf-8")
            return passo.decidir(t)

    def test_pacote_novo_manda_construir(self):
        self.assertEqual(self.decidir(), "construir")

    def test_pacote_com_resultado_nunca_repete(self):
        for prefixo in passo.PREFIXOS:
            self.assertTrue(self.decidir(resultado=prefixo).startswith("parado"))

    def test_fim_teto_e_pacote_vazio_param(self):
        self.assertTrue(self.decidir(estado="pronto_para_o_dono").startswith("parado"))
        self.assertTrue(self.decidir(rodadas=100).startswith("parado"))
        self.assertTrue(self.decidir(tarefa="").startswith("parado"))


if __name__ == "__main__":
    unittest.main()
