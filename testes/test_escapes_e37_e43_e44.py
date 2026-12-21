"""E37, E43 e E44: tarefa do resultado, registro das escritas do ciclo e prova de zero cartão.

E37 a construção fixa o campo tarefa; o julgamento recusa resultado sem tarefa ou divergente.
E43 o registro cobre os commits do Claude e do Gemini, na ordem dos commits, sem falhar por
    cabeça divergente e sem duplicar o que já foi registrado.
E44 a prova de zero cartão fecha com os commits do ciclo dentro da janela, também quando um
    commit só de registro fica entre duas escritas do ciclo.
Sem rede: git e interface de programação são falsos.
"""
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


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


juiz = carregar("juiz_e37", "prototipo/juiz.py")
import governanta_github as governanta  # noqa: E402
import porteiro  # noqa: E402
import registrar_escrita_ciclo as registrar_mod  # noqa: E402
import prova_zero_cartao as prova  # noqa: E402

BASE = "b" * 40
C1, R1, C2 = "1" * 40, "2" * 40, "3" * 40
REGISTRO = "prototipo/rodadas/registro-escritas.jsonl"
CABECA_DA_EXECUCAO = "e" * 40


class TestE37TarefaDoResultado(unittest.TestCase):
    def test_gravar_fixa_o_campo_tarefa_com_o_nome_do_pacote(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            chamadas = []
            original = governanta.porteiro.registrar_escrita
            governanta.porteiro.registrar_escrita = lambda *a, **k: chamadas.append(a)
            try:
                governanta.gravar_resultado_e_registrar(
                    "rodada-x", {}, {"construido": []}, "m", True, "saida", raiz=raiz,
                    executar=lambda *a, **k: type("P", (), {"stdout": "abc\n"})())
            finally:
                governanta.porteiro.registrar_escrita = original
            gravado = json.loads((raiz / "prototipo/rodadas/resultado-governanta-rodada-x.json").read_text(encoding="utf-8"))
            self.assertEqual(gravado["tarefa"], "rodada-x")

    def test_gravar_recusa_resultado_de_outra_tarefa(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            with self.assertRaises(governanta.ErroGovernanta) as c:
                governanta.gravar_resultado_e_registrar(
                    "rodada-x", {}, {"tarefa": "rodada-y"}, "m", True, "saida", raiz=raiz)
            self.assertIn("resultado_tarefa_divergente", str(c.exception))
            self.assertFalse((raiz / "prototipo/rodadas/resultado-governanta-rodada-x.json").exists())

    def test_julgamento_aceita_tarefa_igual_ao_pacote(self):
        juiz.conferir_resultado({"tarefa": "rodada-x"}, "rodada-x")

    def test_julgamento_recusa_com_nome_cada_caso(self):
        casos = [({}, "rodada-x", "resultado_sem_tarefa"),
                 ({"tarefa": ""}, "rodada-x", "resultado_sem_tarefa"),
                 ({"tarefa": None}, "rodada-x", "resultado_sem_tarefa"),
                 ({"tarefa": "rodada-y"}, "rodada-x", "resultado_tarefa_divergente"),
                 ({"tarefa": "rodada-x"}, None, "pacote_sem_tarefa"),
                 (["lista"], "rodada-x", "resultado_nao_e_objeto")]
        for resultado, pacote, nome in casos:
            with self.assertRaises(juiz.ErroResultado) as c:
                juiz.conferir_resultado(resultado, pacote)
            self.assertEqual(c.exception.nome, nome, (resultado, pacote))

    def test_julgar_resultado_do_pacote_le_os_dois_arquivos(self):
        with tempfile.TemporaryDirectory() as t:
            pasta = Path(t)
            (pasta / "pacote.json").write_text(json.dumps({"tarefa": "rodada-x"}), encoding="utf-8")
            (pasta / "ok.json").write_text(json.dumps({"tarefa": "rodada-x", "n": 1}), encoding="utf-8")
            (pasta / "outro.json").write_text(json.dumps({"tarefa": "rodada-y"}), encoding="utf-8")
            self.assertEqual(juiz.julgar_resultado_do_pacote(str(pasta / "ok.json"), str(pasta / "pacote.json"))["n"], 1)
            with self.assertRaises(juiz.ErroResultado):
                juiz.julgar_resultado_do_pacote(str(pasta / "outro.json"), str(pasta / "pacote.json"))


class GitFalso:
    """Historico: BASE <- C1 (claude) <- R1 (so registro, robo) <- C2 (gemini, robo)."""

    def __init__(self, commits):
        self.commits = commits  # lista de (sha, pai, autor, arquivos)

    def __call__(self, comando, **kw):
        saida = ""
        if comando[1] == "log" and "--format=%H|%P|%an" in comando:
            saida = "\n".join("%s|%s|%s" % (s, p, a) for s, p, a, _ in self.commits)
        elif comando[1] == "log" and "--format=%H" in comando and "--" not in comando:
            saida = "\n".join(s for s, _, _, _ in self.commits)
        elif comando[1] == "log":
            saida = ""
        elif comando[1] == "show" and "--name-only" in comando:
            sha = comando[-1]
            saida = "\n".join(next(a for s, _, _, a in self.commits if s == sha))
        elif comando[1] == "show":
            saida = "2026-12-20T00:00:00+00:00"
        elif comando[1] == "merge-base":
            return type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        return type("P", (), {"returncode": 0, "stdout": saida + "\n", "stderr": ""})()


def historico():
    return [(C1, BASE, "claude[bot]", ["prototipo/rodadas/ataque-x.md"]),
            (R1, C1, "github-actions[bot]", [REGISTRO]),
            (C2, R1, "github-actions[bot]", ["prototipo/rodadas/interpelacao-gemini-x.md"])]


def abrir_execucao(url, cabecalhos):
    corpo = {"status": "in_progress", "head_sha": CABECA_DA_EXECUCAO, "repository": {"full_name": "gazzire/fusion"}}
    return 200, json.dumps(corpo)


AMBIENTE = {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "42", "GITHUB_TOKEN": "t", "GITHUB_SHA": CABECA_DA_EXECUCAO}


class TestE43RegistroDasEscritasDoCiclo(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.raiz = Path(self._t.name)
        (self.raiz / "prototipo/rodadas").mkdir(parents=True)
        (self.raiz / "prototipo/rodadas/estado.json").write_text(
            json.dumps({"cabeca_base_zero_cartao": BASE}), encoding="utf-8")

    def registrar(self, commits=None, ambiente=None):
        return registrar_mod.registrar("claude-ataca", ambiente=ambiente or AMBIENTE, abrir=abrir_execucao,
                                       executar=GitFalso(commits or historico()), raiz=self.raiz)

    def entradas(self):
        return porteiro.ler_registro(self.raiz / REGISTRO)

    def test_registra_claude_e_gemini_na_ordem_dos_commits_pulando_so_registro(self):
        self.assertEqual(self.registrar(), 2)
        e = self.entradas()
        self.assertEqual([x["head_sha_base"] for x in e], [BASE, R1])
        self.assertEqual([x["arquivos"] for x in e], [["prototipo/rodadas/ataque-x.md"],
                                                      ["prototipo/rodadas/interpelacao-gemini-x.md"]])

    def test_cabeca_do_checkout_diferente_da_cabeca_da_execucao_nao_derruba_o_passo(self):
        # A origem se prova contra a cabeça da execução (GITHUB_SHA), nunca contra o pai de cada commit.
        self.assertNotIn(CABECA_DA_EXECUCAO, {C1, R1, C2, BASE})
        self.assertEqual(self.registrar(), 2)

    def test_segunda_passagem_nao_duplica_e_cura_so_o_que_falta(self):
        self.registrar(historico()[:1])
        self.assertEqual(len(self.entradas()), 1)
        self.assertEqual(self.registrar(), 1)
        self.assertEqual(len(self.entradas()), 2)
        self.assertEqual(self.registrar(), 0)
        self.assertEqual(len(self.entradas()), 2)

    def test_autor_fora_da_porta_unica_nao_e_registrado(self):
        commits = [(C1, BASE, "alguem", ["x.py"])]
        self.assertEqual(self.registrar(commits), 0)
        self.assertEqual(self.entradas(), [])

    def test_origem_nao_provada_ainda_recusa(self):
        with self.assertRaises(porteiro.ErroPorteiro):
            self.registrar(ambiente={**AMBIENTE, "GITHUB_ACTIONS": "false"})

    def test_o_nome_da_funcao_de_leitura_e_ascii(self):
        self.assertTrue(hasattr(registrar_mod, "gravacao_mais_recente"))


class TestE44ProvaDeZeroCartaoComCommitsDoCiclo(unittest.TestCase):
    def entradas_registradas(self):
        return [{"ator": "claude-ataca", "arquivos": ["prototipo/rodadas/ataque-x.md"], "run_id": "42", "head_sha_base": BASE, "origem": "github_actions"},
                {"ator": "gemini-interpela", "arquivos": ["prototipo/rodadas/interpelacao-gemini-x.md"], "run_id": "43", "head_sha_base": R1, "origem": "github_actions"}]

    def commits_do_ciclo(self):
        return [{"sha": C1, "pai": BASE, "autor": "claude[bot]"}, {"sha": C2, "pai": R1, "autor": "github-actions[bot]"}]

    def test_sem_o_commit_de_registro_a_entrada_seguinte_sai_da_janela(self):
        # Reprova no código anterior: o pai da segunda escrita (R1) só carrega o registro e não estava na janela.
        sem = prova.entradas_da_janela(self.entradas_registradas(), BASE, self.commits_do_ciclo())
        self.assertEqual(len(sem), 1)

    def test_com_os_shas_da_janela_as_duas_entradas_ficam_e_a_prova_fecha(self):
        entradas = prova.entradas_da_janela(self.entradas_registradas(), BASE, self.commits_do_ciclo(), shas_extras=[R1])
        self.assertEqual(len(entradas), 2)
        aprovado, motivos = porteiro.prova_zero_cartao(entradas, self.commits_do_ciclo(), [{"id": 1, "status": "completed"}])
        self.assertTrue(aprovado, motivos)
        ok, motivos = porteiro.conferir_registro_no_historico(entradas, self.commits_do_ciclo())
        self.assertTrue(ok, motivos)

    def test_entrada_de_janela_anterior_continua_fora(self):
        antiga = {"ator": "x", "arquivos": ["z"], "run_id": "1", "head_sha_base": "9" * 40, "origem": "github_actions"}
        entradas = prova.entradas_da_janela(self.entradas_registradas() + [antiga], BASE, self.commits_do_ciclo(), shas_extras=[R1])
        self.assertNotIn(antiga, entradas)

    def test_main_fecha_com_commits_do_ciclo_dentro_da_janela(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            (raiz / "prototipo/rodadas/estado.json").write_text(json.dumps({"cabeca_base_zero_cartao": BASE}), encoding="utf-8")
            registro = raiz / REGISTRO
            registro.write_text("".join(json.dumps(e) + "\n" for e in self.entradas_registradas()), encoding="utf-8")
            guardados = (prova.RAIZ, prova.REGISTRO)
            prova.RAIZ, prova.REGISTRO = raiz, registro
            try:
                codigo = prova.main(executar=GitFalso(historico()),
                                    abrir=lambda url, cab: {"workflow_runs": [{"id": 1, "status": "completed"}]})
            finally:
                prova.RAIZ, prova.REGISTRO = guardados
            self.assertEqual(codigo, 0)

    def test_main_reprova_nomeando_quando_falta_a_entrada_de_um_commit_do_ciclo(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            (raiz / "prototipo/rodadas/estado.json").write_text(json.dumps({"cabeca_base_zero_cartao": BASE}), encoding="utf-8")
            registro = raiz / REGISTRO
            registro.write_text(json.dumps(self.entradas_registradas()[0]) + "\n", encoding="utf-8")
            guardados = (prova.RAIZ, prova.REGISTRO)
            prova.RAIZ, prova.REGISTRO = raiz, registro
            try:
                import contextlib, io
                saida = io.StringIO()
                with contextlib.redirect_stdout(saida):
                    codigo = prova.main(executar=GitFalso(historico()),
                                        abrir=lambda url, cab: {"workflow_runs": []})
            finally:
                prova.RAIZ, prova.REGISTRO = guardados
            self.assertEqual(codigo, 1)
            self.assertIn("sem registro correspondente", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
