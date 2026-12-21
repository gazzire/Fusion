"""E36 (o Cão de Guarda resolve o resultado pelo campo tarefa) e reprodução executável
conferida pelo juiz. Sem rede: a interface do GitHub é falsa; as reproduções rodam em pastas temporárias."""
import base64
import contextlib
import importlib.util
import io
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


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


wd = carregar("watchdog_e36", "kernel/watchdog.py")
juiz = carregar("juiz_rep", "prototipo/juiz.py")
rep = carregar("reproducao_t", "prototipo/reproducao_escape.py")
PASTA = "prototipo/rodadas"


def b64(d):
    return {"content": base64.b64encode(json.dumps(d).encode()).decode()}


class RamoFalso:
    """arquivos: caminho -> dict (JSON) ou str (texto cru). Responde GET /contents/..."""

    def __init__(self, arquivos):
        self.arquivos = arquivos
        self.chamadas = []

    def __call__(self, metodo, caminho, corpo=None):
        self.chamadas.append((metodo, caminho))
        if not caminho.startswith("/contents/"):
            return {"_error": "HTTP 404"}
        alvo = caminho[len("/contents/"):].split("?")[0]
        if alvo in self.arquivos:
            v = self.arquivos[alvo]
            return {"content": base64.b64encode((v if isinstance(v, str) else json.dumps(v)).encode()).decode()}
        if alvo == PASTA:
            return [{"path": p, "type": "file"} for p in sorted(self.arquivos) if p.startswith(PASTA + "/")]
        return {"_error": "HTTP 404"}


class ComRamo(unittest.TestCase):
    def usar(self, arquivos):
        ramo = RamoFalso({f"{PASTA}/pacote-muse.json": {"tarefa": "rodada-x"},
                          wd.STATE_FILE_PATH: {"estado": "construindo"}, **arquivos})
        original = wd.gh
        wd.gh = ramo
        self.addCleanup(setattr, wd, "gh", original)
        return ramo


class TestE36ResolvePelaTarefa(ComRamo):
    def test_resultado_com_nome_de_arquivo_qualquer_resolve_pelo_campo(self):
        self.usar({f"{PASTA}/resultado-muse-qualquer-nome.json": {"tarefa": "rodada-x", "testes_ok": True}})
        r = wd.situacao_do_pacote("semente-001")
        self.assertEqual((r["estado"], r["arquivo"]), ("resolvido", f"{PASTA}/resultado-muse-qualquer-nome.json"))
        self.assertIsNone(wd.pacote_pendente("semente-001"))

    def test_arquivo_com_o_nome_do_pacote_resolve_se_o_campo_confere(self):
        self.usar({f"{PASTA}/resultado-muse-rodada-x.json": {"tarefa": "rodada-x", "testes_ok": True}})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "resolvido")

    def test_tarefa_divergente_no_arquivo_com_o_nome_do_pacote_e_declarada(self):
        self.usar({f"{PASTA}/resultado-muse-rodada-x.json": {"tarefa": "rodada-y"}})
        r = wd.situacao_do_pacote("semente-001")
        self.assertEqual(r["estado"], "tarefa_divergente")
        self.assertIn("rodada-y", r["declaracoes"][0]["motivo"])
        self.assertEqual(wd.pacote_pendente("semente-001"), "rodada-x")  # E49: segue pendente, com motivo

    def test_resultado_sem_tarefa_e_declarado_com_nome(self):
        for conteudo in ({"construido": []}, {"tarefa": ""}, {"tarefa": 3}):
            self.usar({f"{PASTA}/resultado-muse-rodada-x.json": conteudo})
            r = wd.situacao_do_pacote("semente-001")
            self.assertEqual(r["estado"], "sem_tarefa", conteudo)
            self.assertEqual(r["arquivo"], f"{PASTA}/resultado-muse-rodada-x.json")

    def test_resultado_ilegivel_e_declarado(self):
        self.usar({f"{PASTA}/resultado-muse-rodada-x.json": "{nao e json"})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "ilegivel")

    def test_pacote_sem_resultado_continua_pendente_e_dispara_a_governanta(self):
        self.usar({f"{PASTA}/resultado-muse-outra.json": {"tarefa": "rodada-z"},
                   f"{PASTA}/resultado-muse-antigo.json": {"construido": []}})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "ausente")
        self.assertEqual(wd.pacote_pendente("semente-001"), "rodada-x")

    def test_resultado_de_outra_tarefa_e_legado_sem_tarefa_em_outro_arquivo_nao_viram_anomalia_do_pacote(self):
        self.usar({f"{PASTA}/resultado-muse-a.json": {"tarefa": "rodada-z"}, f"{PASTA}/resultado-muse-b.json": {}})
        r = wd.situacao_do_pacote("semente-001")
        self.assertEqual((r["estado"], r["declaracoes"]), ("ausente", []))

    def test_canonico_divergente_mas_outro_arquivo_confere_resolve_e_mantem_a_declaracao(self):
        self.usar({f"{PASTA}/resultado-muse-rodada-x.json": {"tarefa": "rodada-y"},
                   f"{PASTA}/resultado-muse-certo.json": {"tarefa": "rodada-x", "testes_ok": True}})
        r = wd.situacao_do_pacote("semente-001")
        self.assertEqual(r["estado"], "resolvido")
        self.assertEqual(r["declaracoes"][0]["estado"], "tarefa_divergente")

    def test_main_declara_e_para_com_codigo_1_sem_redisparar(self):
        ramo = self.usar({f"{PASTA}/resultado-muse-rodada-x.json": {"tarefa": "rodada-y"}})
        original = wd.gh

        def gh(metodo, caminho, corpo=None):
            if caminho.startswith("/actions/runs"):
                return {"workflow_runs": []}
            if caminho.startswith("/git/ref"):
                return {"object": {"sha": "abc"}}
            if metodo == "POST":
                self.fail("nao deve disparar: %s" % caminho)
            return original(metodo, caminho, corpo)
        wd.gh = gh
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = wd.main()
        self.assertEqual(codigo, 1)
        self.assertIn("[DECLARADO] pendente_tarefa_divergente em prototipo/rodadas/resultado-muse-rodada-x.json", saida.getvalue())

    def test_main_com_pacote_sem_resultado_dispara_a_governanta(self):
        self.usar({})
        original = wd.gh
        postados = []

        def gh(metodo, caminho, corpo=None):
            if caminho.startswith("/actions/runs"):
                return {"workflow_runs": []}
            if caminho.startswith("/git/ref"):
                return {"object": {"sha": "abc"}}
            if metodo == "POST":
                postados.append(caminho)
                return {"_ok": True}
            return original(metodo, caminho, corpo)
        wd.gh = gh
        with contextlib.redirect_stdout(io.StringIO()):
            codigo = wd.main()
        self.assertEqual(codigo, 0)
        self.assertEqual(postados, ["/actions/workflows/governanta.yml/dispatches"])

    def test_aguardando_ataque_nao_conta_como_pendente(self):
        ramo = self.usar({})
        ramo.arquivos[wd.STATE_FILE_PATH] = {"estado": "aguardando_ataque_claude"}
        self.assertIsNone(wd.situacao_do_pacote("semente-001"))


class TestE49FechaSoComTarefaIgualETestesAprovados(ComRamo):
    ARQ = f"{PASTA}/resultado-muse-rodada-x.json"

    def test_testes_reprovados_continuam_pendentes_com_motivo(self):
        self.usar({self.ARQ: {"tarefa": "rodada-x", "testes_ok": False}})
        r = wd.situacao_do_pacote("semente-001")
        self.assertEqual((r["estado"], r["arquivo"]), ("testes_reprovados", self.ARQ))
        self.assertEqual(wd.pacote_pendente("semente-001"), "rodada-x")

    def test_testes_nao_declarados_nao_fecham(self):
        for conteudo in ({"tarefa": "rodada-x"}, {"tarefa": "rodada-x", "testes_ok": "true"},
                         {"tarefa": "rodada-x", "testes_ok": 1}):
            self.usar({self.ARQ: conteudo})
            self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "testes_nao_declarados", conteudo)
            self.assertEqual(wd.pacote_pendente("semente-001"), "rodada-x")

    def test_tarefa_igual_e_testes_aprovados_fecham(self):
        self.usar({self.ARQ: {"tarefa": "rodada-x", "testes_ok": True}})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "resolvido")
        self.assertIsNone(wd.pacote_pendente("semente-001"))

    def test_tarefa_divergente_com_testes_aprovados_nao_fecha(self):
        self.usar({self.ARQ: {"tarefa": "rodada-y", "testes_ok": True}})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "tarefa_divergente")
        self.assertEqual(wd.pacote_pendente("semente-001"), "rodada-x")

    def test_o_resultado_mais_recente_da_tarefa_decide(self):
        antigo = {"tarefa": "rodada-x", "testes_ok": True, "gravado_em": "2026-12-20T10:00:00+00:00"}
        novo = {"tarefa": "rodada-x", "testes_ok": False, "gravado_em": "2026-12-20T11:00:00+00:00"}
        self.usar({f"{PASTA}/resultado-muse-a.json": antigo, f"{PASTA}/resultado-muse-b.json": novo})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "testes_reprovados")

    def test_sem_instante_o_numero_da_rodada_desempata(self):
        a = {"tarefa": "rodada-x", "testes_ok": True}
        b = {"tarefa": "rodada-x", "testes_ok": False}
        self.usar({f"{PASTA}/resultado-muse-rodada-003.json": a, f"{PASTA}/resultado-muse-rodada-012.json": b})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "testes_reprovados")
        self.usar({f"{PASTA}/resultado-muse-rodada-012.json": a, f"{PASTA}/resultado-muse-rodada-003.json": b})
        self.assertEqual(wd.situacao_do_pacote("semente-001")["estado"], "resolvido")

    def test_main_com_testes_reprovados_declara_e_nao_dispara(self):
        self.usar({self.ARQ: {"tarefa": "rodada-x", "testes_ok": False}})
        original = wd.gh

        def gh(metodo, caminho, corpo=None):
            if caminho.startswith("/actions/runs"):
                return {"workflow_runs": []}
            if caminho.startswith("/git/ref"):
                return {"object": {"sha": "abc"}}
            if metodo == "POST":
                self.fail("nao deve disparar: %s" % caminho)
            return original(metodo, caminho, corpo)
        wd.gh = gh
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = wd.main()
        self.assertEqual(codigo, 1)
        self.assertIn("[DECLARADO] pendente_testes_reprovados em " + self.ARQ, saida.getvalue())
        self.assertIn("continua pendente (testes_reprovados)", saida.getvalue())


class ComArvores(unittest.TestCase):
    """Duas árvores: a anterior (com o defeito) e a corrigida."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        base = Path(self._t.name)
        self.antes, self.depois = base / "antes", base / "depois"
        for p in (self.antes, self.depois):
            p.mkdir()
        (self.antes / "f.py").write_text("print(1 + 1 + 1)\n", encoding="utf-8")  # defeito: 3
        (self.depois / "f.py").write_text("print(1 + 1)\n", encoding="utf-8")  # corrigido: 2

    def escape(self, **mudancas):
        e = {"id": "E1", "reproducao": {"comando": ["python", "f.py"], "saida_esperada": "2"}}
        e.update(mudancas)
        return e


class TestReproducaoConferidaPeloJuiz(ComArvores):
    def test_reproducao_correta_aprova(self):
        r = rep.conferir_escape(self.escape(), self.depois, self.antes)
        self.assertEqual((r["estado"], r["motivo"]), ("aprovado", None))

    def test_reproducao_que_nao_reproduz_reprova_com_nome(self):
        # passa também no código anterior: não demonstra o defeito
        (self.antes / "f.py").write_text("print(2)\n", encoding="utf-8")
        r = rep.conferir_escape(self.escape(), self.depois, self.antes)
        self.assertEqual((r["estado"], r["motivo"]), ("reprovado", "reproducao_nao_reproduz"))

    def test_correcao_que_nao_corrige_reprova_com_nome(self):
        (self.depois / "f.py").write_text("print(3)\n", encoding="utf-8")
        r = rep.conferir_escape(self.escape(), self.depois, self.antes)
        self.assertEqual((r["estado"], r["motivo"]), ("reprovado", "correcao_nao_corrige"))

    def test_reproducao_ausente_vira_sem_prova_nomeado(self):
        for escape in ({"id": "E1"}, {"id": "E1", "reproducao": None}, {"id": "E1", "reproducao": {}}):
            r = rep.conferir_escape(escape, self.depois, self.antes)
            self.assertEqual((r["estado"], r["motivo"]), ("sem_prova", "reproducao_ausente"), escape)

    def test_reproducao_malformada_reprova_com_nome(self):
        casos = [{"comando": "python f.py", "saida_esperada": "2"}, {"comando": [], "saida_esperada": "2"},
                 {"comando": ["python", ""], "saida_esperada": "2"}, {"comando": ["python", "f.py"], "saida_esperada": 2},
                 ["python"]]
        for rp in casos:
            r = rep.conferir_escape(self.escape(reproducao=rp), self.depois, self.antes)
            self.assertEqual(r["estado"], "reprovado", rp)
            self.assertTrue(r["motivo"].startswith("reproducao_invalida"), (rp, r["motivo"]))

    def test_comando_que_nao_executa_vira_sem_prova_nomeado(self):
        r = rep.conferir_escape(self.escape(reproducao={"comando": ["programa-que-nao-existe-xyz"], "saida_esperada": "2"}),
                                self.depois, self.antes)
        self.assertEqual(r["estado"], "sem_prova")
        self.assertTrue(r["motivo"].startswith("reproducao_nao_executou"))

    def test_codigo_de_saida_diferente_de_zero_nao_passa(self):
        (self.depois / "f.py").write_text("print(2)\nraise SystemExit(1)\n", encoding="utf-8")
        r = rep.conferir_escape(self.escape(), self.depois, self.antes)
        self.assertEqual(r["motivo"], "correcao_nao_corrige")

    def test_fim_de_linha_e_espaco_final_nao_derrubam(self):
        (self.depois / "f.py").write_text("print('2   ')\n", encoding="utf-8")
        r = rep.conferir_escape(self.escape(), self.depois, self.antes)
        self.assertEqual(r["estado"], "aprovado")

    def test_lote_reprovado_vale_mais_que_sem_prova_e_vazio_e_sem_prova(self):
        lote = rep.conferir_escapes([self.escape(), {"id": "E2"}], self.depois, self.antes)
        self.assertEqual(lote["estado"], "sem_prova")
        lote = rep.conferir_escapes([self.escape(), {"id": "E2"}, self.escape(id="E3", reproducao={"comando": ["python", "f.py"], "saida_esperada": "9"})],
                                    self.depois, self.antes)
        self.assertEqual(lote["estado"], "reprovado")
        self.assertIn("E3:correcao_nao_corrige", lote["motivos"])
        self.assertEqual(rep.conferir_escapes([], self.depois, self.antes)["estado"], "sem_prova")
        self.assertEqual(rep.conferir_escapes([self.escape()], self.depois, self.antes)["estado"], "aprovado")


class TestJuizRodaAReproducaoAntesDeAceitar(ComArvores):
    CONSTRUCAO = {"a.py": "x = 1\n"}
    CONJUNTO = [{"id": "c1", "criterio_aprovacao": "faz x"}]
    MEDICAO = {"tempo_ms": 1, "origem": "governanta"}

    def julgar(self, escapes, chamados):
        def sentinela(pacote):
            chamados.append(1)
            return {"resultado": "OK"}
        return juiz.julgar_fechado({}, self.CONSTRUCAO, self.CONJUNTO, self.MEDICAO, sentinela,
                                   reproducoes=(escapes, self.depois, self.antes))

    def test_reproducao_correta_deixa_a_sentinela_julgar_e_aprova(self):
        chamados = []
        r = self.julgar([self.escape()], chamados)
        self.assertEqual((r["estado"], r["rodada_limpa"], chamados), ("aprovado", True, [1]))

    def test_reproducao_que_nao_reproduz_reprova_a_correcao_sem_chamar_a_sentinela(self):
        (self.antes / "f.py").write_text("print(2)\n", encoding="utf-8")
        chamados = []
        r = self.julgar([self.escape()], chamados)
        self.assertEqual((r["estado"], r["rodada_limpa"], chamados), ("reprovado", False, []))
        self.assertEqual(r["motivos"], [{"lado": "reproducao", "motivo": "E1:reproducao_nao_reproduz"}])

    def test_reproducao_ausente_vira_sem_prova_nunca_rodada_limpa(self):
        chamados = []
        r = self.julgar([{"id": "E1"}], chamados)
        self.assertEqual((r["estado"], r["rodada_limpa"], chamados), ("sem_prova", False, []))
        self.assertEqual(r["motivos"][0]["motivo"], "E1:reproducao_ausente")

    def test_sem_reproducoes_declaradas_o_julgamento_antigo_segue_igual(self):
        r = juiz.julgar_fechado({}, self.CONSTRUCAO, self.CONJUNTO, self.MEDICAO, lambda p: {"resultado": "OK"})
        self.assertEqual(r["estado"], "aprovado")


class TestHigiene(unittest.TestCase):
    def test_modulo_novo_sem_rede_sem_shell_sem_caminho_pessoal(self):
        t = (RAIZ / "prototipo" / "reproducao_escape.py").read_text(encoding="utf-8")
        for proibido in ("import socket", "import urllib", "shell=True", "os.system", "C:" + "\\Users", "/home" + "/"):
            self.assertNotIn(proibido, t)


if __name__ == "__main__":
    unittest.main()
