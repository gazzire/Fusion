import copy
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "prototipo"))


def carregar():
    s = importlib.util.spec_from_file_location(
        "governanta_github_e56", RAIZ / "prototipo/governanta_github.py")
    g = importlib.util.module_from_spec(s)
    sys.modules["governanta_github_e56"] = g
    s.loader.exec_module(g)
    return g


P56 = {"tarefa": "rodada-x", "instrucoes": "provar",
       "dados": {"escapes": {"E1": "x"},
                 "escopo_positivo": {"arquivos": ["provas/so_isto.py"],
                                     "criterio_aceitacao": "c"},
                 "plano": {"tarefas": [{"id": "t1", "descricao": "d",
                                        "arquivos": ["./provas/so_isto.py"],
                                        "simbolos": []}]}}}


class TestE56E57Registro(unittest.TestCase):
    def test_e56_caminho_fora_do_formato_recusa_sem_lancar(self):
        g = carregar()
        for caminho in ("./provas/so_isto.py", "provas//so_isto.py",
                        "../provas/so_isto.py", "/provas/so_isto.py"):
            pacote = copy.deepcopy(P56)
            pacote["dados"]["plano"]["tarefas"][0]["arquivos"] = [caminho]
            plano, recusas = g.planejar(pacote)
            self.assertIsNone(plano, caminho)
            self.assertTrue(recusas, caminho)

    def test_e57_campo_desconhecido_em_tarefas_recusa_nomeando(self):
        g = carregar()
        pacote = copy.deepcopy(P56)
        pacote["dados"]["plano"]["tarefas"][0]["arquivos"] = [
            "provas/so_isto.py"]
        pacote["dados"]["plano"]["tarefas"][0]["campo_inventado"] = 1
        plano, recusas = g.planejar(pacote)
        self.assertIsNone(plano)
        self.assertTrue(any("campo_inventado" in r["detalhe"]
                            for r in recusas))

    def test_prova_executavel_nao_confirma_nenhum(self):
        resultado = subprocess.run(
            [sys.executable, "-I", "provas/aceitacao_e56_e57_registro.py"],
            cwd=RAIZ, capture_output=True, text=True)
        self.assertEqual(resultado.returncode, 0, resultado.stdout)
        for item in ("E56", "E57", "REGISTRO"):
            linhas = [l for l in resultado.stdout.splitlines()
                      if l.startswith("NAO CONFIRMADO | %s" % item)]
            self.assertEqual(len(linhas), 1, resultado.stdout)


if __name__ == "__main__":
    unittest.main()
