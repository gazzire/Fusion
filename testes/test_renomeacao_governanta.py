"""Renomeacao executora -> governanta: so o nome muda, o nome antigo segue legivel. Sem rede."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("GITHUB_REPOSITORY", "gazzire/fusion")
os.environ.setdefault("GITHUB_TOKEN", "teste")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "prototipo"))
sys.path.insert(0, str(RAIZ / "kernel"))

import governanta_github as governanta  # noqa: E402
import porteiro  # noqa: E402


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class TestNomesNovos(unittest.TestCase):
    def test_arquivos_e_fluxo_tem_o_nome_novo_e_o_antigo_so_existe_como_ponte(self):
        self.assertTrue((RAIZ / "prototipo/governanta_github.py").exists())
        self.assertTrue((RAIZ / ".github/workflows/governanta.yml").exists())
        self.assertFalse((RAIZ / ".github/workflows/executora.yml").exists())
        ponte = (RAIZ / "prototipo/executora_github.py").read_text(encoding="utf-8")
        self.assertLess(len(ponte.splitlines()), 40, "a ponte nao carrega comportamento")

    def test_fluxo_novo_nao_cita_o_nome_antigo(self):
        fluxo = (RAIZ / ".github/workflows/governanta.yml").read_text(encoding="utf-8").lower()
        self.assertNotIn("executora", fluxo)
        self.assertIn("governanta_github.py", fluxo)

    def test_codigo_novo_nao_usa_o_nome_antigo_fora_da_compatibilidade(self):
        fonte = (RAIZ / "prototipo/governanta_github.py").read_text(encoding="utf-8")
        resto = [l for l in fonte.splitlines() if "xecutora" in l or "XECUTORA" in l]
        for linha in resto:
            self.assertTrue("ATOR_ANTIGO" in linha or "ErroExecutora" in linha or "executora ->" in linha
                            or "executora-github" in linha, linha)

    def test_ator_novo_e_resultado_novo(self):
        self.assertEqual(governanta.ATOR, "governanta-github")
        self.assertEqual(governanta.PREFIXO_RESULTADO, "resultado-governanta-")


class TestNomeAntigoContinuaLegivel(unittest.TestCase):
    def test_modulo_antigo_e_o_mesmo_objeto_do_novo(self):
        import executora_github
        self.assertIs(executora_github, governanta)
        self.assertIs(executora_github.ErroExecutora, governanta.ErroGovernanta)

    def test_ponte_como_script_delega_ao_main_novo(self):
        # nao executa o main (ele tentaria construir): confere so a delegacao
        ponte = (RAIZ / "prototipo/executora_github.py").read_text(encoding="utf-8")
        self.assertIn("raise SystemExit(_modulo.main())", ponte)

    def test_registro_de_escritas_aceita_os_dois_nomes_de_autor(self):
        cabeca = "a" * 40

        def abrir(url, cabecalhos):
            return 200, json.dumps({"status": "in_progress", "head_sha": cabeca,
                                    "repository": {"full_name": "gazzire/fusion"}})
        ambiente = {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "50570000002",
                    "GITHUB_RUN_ATTEMPT": "1", "GITHUB_TOKEN": "token"}
        with tempfile.TemporaryDirectory() as t:
            registro = Path(t) / "registro.jsonl"
            for ator in ("executora-github", "governanta-github"):
                porteiro.registrar_escrita(registro, "gazzire/fusion", ator, ["a.py"], cabeca,
                                           ambiente=ambiente, abrir=abrir)
            atores = [e["ator"] for e in porteiro.ler_registro(registro)]
            self.assertEqual(atores, ["executora-github", "governanta-github"])

    def test_resultado_antigo_continua_candidato_da_barreira_e_do_gemini(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            antigo = raiz / "prototipo/rodadas/resultado-muse-rodada-a.json"
            novo = raiz / "prototipo/rodadas/resultado-governanta-rodada-b.json"
            antigo.write_text(json.dumps({"tarefa": "rodada-a", "testes_ok": True,
                                          "gravado_em": "2026-12-20T10:00:00+00:00"}), encoding="utf-8")
            novo.write_text(json.dumps({"tarefa": "rodada-b", "testes_ok": True,
                                        "gravado_em": "2026-12-20T11:00:00+00:00"}), encoding="utf-8")
            gemini = carregar("gemini_r", "prototipo/interpelacao_gemini.py")
            antes = os.getcwd()
            os.chdir(t)
            try:
                self.assertTrue(gemini.resultado_mais_recente().endswith("resultado-governanta-rodada-b.json"))
                novo.unlink()
                self.assertTrue(gemini.resultado_mais_recente().endswith("resultado-muse-rodada-a.json"))
            finally:
                os.chdir(antes)
            self.assertEqual(governanta._carregar.__name__, "_carregar")


class TestCaoDeGuardaLeOsDoisNomes(unittest.TestCase):
    def setUp(self):
        self.wd = carregar("wd_r", "kernel/watchdog.py")

    def usar(self, arquivos):
        wd = self.wd
        wd._ler_resultado = lambda ramo, caminho: (arquivos[caminho], None) if caminho in arquivos \
            else (None, "ausente")
        wd.gh = lambda metodo, caminho, corpo=None: [{"path": c} for c in arquivos]

    def test_resultado_novo_fecha_a_pendencia(self):
        p = "prototipo/rodadas"
        self.usar({p + "/resultado-governanta-rodada-x.json": {"tarefa": "rodada-x", "testes_ok": True}})
        self.assertEqual(self.wd.resolver_resultado("semente-001", "rodada-x")["estado"], "resolvido")

    def test_resultado_antigo_continua_fechando_a_pendencia(self):
        p = "prototipo/rodadas"
        self.usar({p + "/resultado-muse-rodada-x.json": {"tarefa": "rodada-x", "testes_ok": True}})
        self.assertEqual(self.wd.resolver_resultado("semente-001", "rodada-x")["estado"], "resolvido")

    def test_resultado_novo_reprovado_continua_pendente_com_nome(self):
        p = "prototipo/rodadas"
        self.usar({p + "/resultado-governanta-rodada-x.json": {"tarefa": "rodada-x", "testes_ok": False}})
        self.assertEqual(self.wd.resolver_resultado("semente-001", "rodada-x")["estado"], "testes_reprovados")

    def test_o_cao_de_guarda_reconhece_a_execucao_dos_dois_fluxos(self):
        self.assertEqual(self.wd.WORKFLOWS_GOVERNANTA, ("governanta.yml", "executora.yml"))


class TestFluxosOuvemOsDoisNomes(unittest.TestCase):
    def test_gatilhos_e_prova_de_zero_cartao_cobrem_os_dois_prefixos(self):
        for caminho in (".github/workflows/orquestrador.yml", ".github/workflows/claude-ataca.yml",
                        "prototipo/prova_zero_cartao.py"):
            texto = (RAIZ / caminho).read_text(encoding="utf-8")
            self.assertIn("resultado-governanta-", texto + texto.replace("(muse|governanta)", "governanta-"), caminho)
            self.assertTrue("resultado-muse-" in texto or "(muse|governanta)" in texto, caminho)


if __name__ == "__main__":
    unittest.main()
