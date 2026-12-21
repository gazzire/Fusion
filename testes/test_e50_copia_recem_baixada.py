"""E50 em copia recem-baixada: sem gravado_em vale o commit, nao a data do download."""
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gemini_h", RAIZ / "prototipo/interpelacao_gemini.py")
gemini = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gemini)

PASTA = "prototipo/rodadas/"
VELHO = PASTA + "resultado-muse-antigo.json"
NOVO = PASTA + "resultado-governanta-rodada-099.json"


class TestCopiaRecemBaixada(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        antes = os.getcwd()
        self.addCleanup(self._t.cleanup)
        self.addCleanup(os.chdir, antes)
        self.origem = Path(self._t.name) / "origem"
        (self.origem / PASTA).mkdir(parents=True)
        self.git(self.origem, "init", "-q")
        self.gravar(VELHO, {"tarefa": "antigo"}, "2026-01-01T00:00:00+00:00")
        self.gravar(NOVO, {"tarefa": "rodada-099", "gravado_em": "2026-02-01T00:00:00+00:00"},
                    "2026-02-01T00:00:00+00:00")

    def git(self, pasta, *args, data=None):
        ambiente = dict(os.environ)
        if data:
            ambiente.update(GIT_COMMITTER_DATE=data, GIT_AUTHOR_DATE=data)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=pasta,
                       env=ambiente, capture_output=True, check=True)

    def gravar(self, nome, dados, data):
        (self.origem / nome).write_text(json.dumps(dados), encoding="utf-8")
        self.git(self.origem, "add", "-A")
        self.git(self.origem, "commit", "-q", "-m", nome, data=data)

    def clonar(self, *opcoes):
        destino = Path(self._t.name) / "copia"
        subprocess.run(["git", "clone", "-q", *opcoes, self.origem.as_uri(), str(destino)],
                       capture_output=True, check=True)
        os.chdir(destino)

    def escolhido(self):
        return gemini.resultado_mais_recente().replace("\\", "/")

    def test_resultado_velho_sem_o_campo_nao_vence_o_mais_novo(self):
        self.clonar()
        self.assertEqual(self.escolhido(), NOVO)

    def test_com_a_mesma_data_de_disco_o_novo_com_o_campo_e_o_escolhido(self):
        self.clonar()
        for nome in (VELHO, NOVO):
            os.utime(nome, (1900000000, 1900000000))   # disco posterior aos dois registros
        self.assertEqual(os.path.getmtime(VELHO), os.path.getmtime(NOVO))
        self.assertEqual(self.escolhido(), NOVO)

    def test_arquivo_que_nao_e_objeto_continua_invalido(self):
        self.gravar(PASTA + "resultado-muse-lista.json", [1], "2026-03-01T00:00:00+00:00")
        self.clonar()
        self.assertEqual(self.escolhido(), NOVO)

    def test_sem_o_campo_gravado_depois_no_historico_continua_vencendo(self):
        self.gravar(PASTA + "resultado-muse-ponte.json", {"tarefa": "p"}, "2026-03-01T00:00:00+00:00")
        self.clonar()
        self.assertEqual(self.escolhido(), PASTA + "resultado-muse-ponte.json")

    def test_clone_raso_nao_deixa_o_arquivo_sem_campo_vencer(self):
        self.clonar("--depth", "1")
        self.assertEqual(self.escolhido(), NOVO)

    def test_arquivo_ainda_fora_do_git_vale_a_data_em_disco(self):
        self.clonar()
        Path(PASTA + "resultado-muse-agora.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.escolhido(), PASTA + "resultado-muse-agora.json")


if __name__ == "__main__":
    unittest.main()
