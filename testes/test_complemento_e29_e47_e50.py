"""Complemento da rodada 021: E29 (coletor único), E47 (caminhos), E50 (instante) e a segunda
barreira do fluxo da Governanta. E28 e E49 têm os testes em test_aceitacao_e26_a_e30.py e
test_e36_e_reproducao.py. Sem rede."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("GITHUB_REPOSITORY", "gazzire/fusion")
os.environ.setdefault("GITHUB_TOKEN", "teste")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "prototipo"))
sys.path.insert(0, str(RAIZ / "kernel"))


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


import governanta_github as governanta  # noqa: E402

biblioteca = carregar("biblioteca_c", "prototipo/biblioteca.py")
disputas = carregar("disputas_c", "prototipo/disputas.py")
evidence = carregar("evidence_c", "kernel/evidence.py")
gemini = carregar("gemini_c", "prototipo/interpelacao_gemini.py")


class TestE29ColetorUnicoNoNucleo(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.arq = Path(self._t.name) / "m.py"

    def test_aceita_texto_ou_objeto_de_caminho_e_devolve_o_mapa_simbolo_impressao(self):
        self.arq.write_text("X = 1\n\ndef f():\n    return X\n\nclass C:\n    def g(self):\n        pass\n",
                            encoding="utf-8")
        a, b = evidence.collect_symbols(self.arq), evidence.collect_symbols(str(self.arq))
        self.assertEqual(a, b)
        self.assertEqual(sorted(a), ["C", "C.g", "X", "f"])
        for nome, itens in a.items():
            self.assertEqual(len(itens), 1)
            linha, impressao = itens[0]
            self.assertIsInstance(linha, int)
            self.assertRegex(impressao, r"^[0-9a-f]{64}$")

    def test_biblioteca_e_disputas_nao_coletam_nem_imprimem_por_conta_propria(self):
        for nome in ("biblioteca", "disputas"):
            fonte = (RAIZ / "prototipo" / (nome + ".py")).read_text(encoding="utf-8")
            for proibido in ("ast.parse", "ast.walk", "ast.dump", "_collect_symbols", "_canonical_ast"):
                self.assertNotIn(proibido, fonte, "%s ainda coleta por conta propria: %s" % (nome, proibido))
            self.assertIn("collect_symbols(", fonte)

    def test_duplicado_e_recusado_com_as_linhas_do_coletor_do_nucleo(self):
        self.arq.write_text("def f():\n    return 1\n\n\ndef f():\n    return 2\n", encoding="utf-8")
        linhas = [l for l, _ in evidence.collect_symbols(self.arq)["f"]]
        self.assertEqual(linhas, [1, 5])
        evidencia = "m.py::f#" + evidence.collect_symbols(self.arq)["f"][0][1]
        with self.assertRaises(disputas.ErroDisputa) as c:
            disputas._validar_evidencia(evidencia, raiz=str(self.arq.parent))
        self.assertIn(str(linhas), str(c.exception))
        bib = biblioteca.Biblioteca.__new__(biblioteca.Biblioteca)
        bib.raiz = self.arq.parent.resolve()
        with self.assertRaises(biblioteca.ErroBiblioteca) as c:
            bib._conferir_evidencia(evidencia)
        self.assertIn(str(linhas), str(c.exception))

    def test_os_dois_modulos_passam_pelo_coletor_do_nucleo(self):
        self.arq.write_text("def f():\n    return 1\n", encoding="utf-8")
        chamados = []
        for modulo in (biblioteca, disputas):
            kernel = modulo._kernel_evidence()
            real = kernel.collect_symbols

            def espiao(caminho, _real=real, _nome=modulo.__name__):
                chamados.append(_nome)
                return _real(caminho)
            kernel.collect_symbols = espiao
            self.addCleanup(setattr, kernel, "collect_symbols", real)
            modulo._simbolos(self.arq)
        self.assertEqual(sorted(chamados), ["biblioteca_c", "disputas_c"])


PROIBIDOS_DISFARCADOS = [
    "./.github/workflows/x.yml",      # ponto inicial
    ".github//workflows/x.yml",       # separador duplo
    ".github\\workflows\\x.yml",      # barra invertida
    "prototipo/../kernel/x.py",       # subida de pasta
    ".GitHub/Workflows/x.yml",        # maiuscula
    "kernel/",                        # barra final
    "kernel/evidence.py ",            # espaco no fim
    "kernel/evidence.py.",            # ponto no fim
    "\uff4bernel/x.py",               # forma Unicode compativel
]
PROIBIDOS_LIMPOS = [
    ".github/workflows/x.yml", ".github/workflows/novo.yml", "kernel/porteiro.py", "kernel/qualquer.py",
    "kernel/sub/fundo.py", "sentinela/x.py", "sentinela/sub/y.py",
    "prototipo/rodadas/estado.json", "prototipo/rodadas/pacote-muse.json", "FUSION-DESENHO-OFICIAL.md",
    "Kernel/x.py", "SENTINELA/x.py", "prototipo/rodadas/ESTADO.JSON",
]
LIMPOS = [
    "prototipo/novo.py", "testes/test_novo.py", "kernelx/a.py", "sentinela_extra/a.py",
    "prototipo/rodadas/estado.json.bak", "prototipo/rodadas/pacote-muse-2.json", "docs/FUSION-DESENHO.md",
    ".github/CODEOWNERS", ".github/workflowsx/a.yml",
]


class TestE47Caminhos(unittest.TestCase):
    def recusa(self, caminho):
        with self.assertRaises(governanta.ErroGovernanta) as c:
            governanta.validar_caminhos([caminho])
        return str(c.exception)

    def test_proibidos_limpos_recusados_a_pasta_inteira_e_os_arquivos_oficiais(self):
        for caminho in PROIBIDOS_LIMPOS:
            self.assertIn("proibido", self.recusa(caminho), caminho)

    def test_disfarces_sao_recusados(self):
        for caminho in PROIBIDOS_DISFARCADOS:
            mensagem = self.recusa(caminho)
            self.assertTrue("disfar" in mensagem or "fora do reposit" in mensagem or "proibido" in mensagem,
                            (caminho, mensagem))

    def test_quatro_disfarces_do_fluxo_recusados_com_o_nome_limpo_como_controle(self):
        self.assertIn("proibido", self.recusa(".github/workflows/ci.yml"))  # controle: o nome limpo
        for disfarce in ("./.github/workflows/ci.yml", ".github//workflows/ci.yml",
                         ".github\\workflows\\ci.yml", ".GITHUB/workflows/ci.yml"):
            self.assertNotEqual(self.recusa(disfarce), "")

    def test_nomes_limpos_e_permitidos_passam(self):
        governanta.validar_caminhos(LIMPOS)

    def test_normalizar_devolve_o_mesmo_texto_quando_limpo_e_recusa_o_que_muda(self):
        self.assertEqual(governanta.normalizar_caminho("prototipo/a.py"), "prototipo/a.py")
        for ruim in ("a//b", "./a", "a/./b", "a\\b", "a/b/", "", "/abs", "C:/x", "a\x00b"):
            with self.assertRaises(governanta.ErroGovernanta):
                governanta.normalizar_caminho(ruim)

    def test_interpretar_resposta_recusa_o_disfarce_antes_de_gravar(self):
        resposta = json.dumps({"arquivos": {"./kernel/watchdog.py": "x = 1\n"}, "resultado": {"construido": []}})
        with self.assertRaises(governanta.ErroGovernanta):
            governanta.interpretar_resposta(resposta)


class TestE50InstanteDaGravacao(unittest.TestCase):
    def gravar(self, resultado, **extra):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            original = governanta.porteiro.registrar_escrita
            governanta.porteiro.registrar_escrita = lambda *a, **k: None
            try:
                governanta.gravar_resultado_e_registrar(
                    "rodada-x", {}, resultado, "m", True, "saida", raiz=raiz,
                    executar=lambda *a, **k: type("P", (), {"stdout": "abc\n"})(), **extra)
            finally:
                governanta.porteiro.registrar_escrita = original
            return json.loads((raiz / "prototipo/rodadas/resultado-governanta-rodada-x.json").read_text(encoding="utf-8"))

    def test_fixa_o_instante_universal_e_ignora_o_que_o_modelo_mandou(self):
        antes = datetime.now(timezone.utc)
        gravado = self.gravar({"construido": [], "gravado_em": "1999-01-01T00:00:00+00:00",
                               "registrado_em": "2999-01-01T00:00:00Z", "recorded_at": "2999-01-01T00:00:00Z"})
        depois = datetime.now(timezone.utc)
        instante = datetime.fromisoformat(gravado["gravado_em"])
        self.assertEqual(instante.utcoffset(), timedelta(0))
        self.assertTrue(antes <= instante <= depois, gravado["gravado_em"])
        self.assertNotIn("registrado_em", gravado)
        self.assertNotIn("recorded_at", gravado)

    def test_instante_vem_do_relogio_injetado_convertido_para_utc(self):
        fixo = datetime(2026, 12, 20, 21, 0, tzinfo=timezone(timedelta(hours=-3)))
        gravado = self.gravar({"construido": []}, agora=lambda: fixo)
        self.assertEqual(gravado["gravado_em"], "2026-12-21T00:00:00+00:00")


class TestE50MaisRecente(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        antes = os.getcwd()
        os.chdir(self._t.name)
        self.addCleanup(self._t.cleanup)
        self.addCleanup(os.chdir, antes)
        Path("prototipo/rodadas").mkdir(parents=True)

    def r(self, nome, dados):
        Path("prototipo/rodadas/" + nome).write_text(json.dumps(dados), encoding="utf-8")

    def test_instante_vence_o_numero_da_rodada(self):
        self.r("resultado-muse-rodada-009.json", {"gravado_em": "2026-12-20T12:00:00+00:00"})
        self.r("resultado-muse-rodada-003.json", {"gravado_em": "2026-12-20T13:00:00+00:00"})
        self.assertTrue(gemini.resultado_mais_recente().endswith("rodada-003.json"))

    def test_resultado_antigo_sem_instante_desempata_pelo_numero_da_rodada(self):
        # Sem o campo, vale a gravacao no disco; com o mesmo
        # instante de disco, desempata o numero da rodada (E50).
        for nome in ("resultado-muse-rodada-003.json",
                     "resultado-muse-rodada-012.json",
                     "resultado-muse-rodada-007.json"):
            self.r(nome, {"construido": []})
            os.utime("prototipo/rodadas/" + nome, (1700000000, 1700000000))
        self.assertTrue(gemini.resultado_mais_recente().endswith("rodada-012.json"))

    def test_numero_da_rodada_tambem_vem_da_tarefa_gravada_quando_o_nome_nao_tem(self):
        for nome, tarefa in (("resultado-muse-a.json", "rodada-004"),
                             ("resultado-muse-b.json", "rodada-021"),
                             ("resultado-muse-c.json", "rodada-009")):
            self.r(nome, {"tarefa": tarefa})
            os.utime("prototipo/rodadas/" + nome, (1700000000, 1700000000))
        self.assertTrue(gemini.resultado_mais_recente().endswith("resultado-muse-b.json"))

    def test_sem_instante_vale_a_gravacao_no_disco(self):
        # E50: instante autodeclarado de arquivo velho nao vence
        # arquivo novo sem o campo, gravado depois no disco.
        self.r("resultado-muse-rodada-001.json", {"gravado_em": "2026-12-20T12:00:00Z"})
        os.utime("prototipo/rodadas/resultado-muse-rodada-001.json", (1700000000, 1700000000))
        self.r("resultado-muse-rodada-099.json", {"construido": []})
        os.utime("prototipo/rodadas/resultado-muse-rodada-099.json", (1800000000, 1800000000))
        self.assertTrue(gemini.resultado_mais_recente().endswith("rodada-099.json"))


class TestSegundaBarreiraDoFluxo(unittest.TestCase):
    REG = "prototipo/rodadas/registro-escritas.jsonl"
    RES = "prototipo/rodadas/resultado-governanta-rodada-x.json"

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.raiz,
                              capture_output=True, text=True, check=True)

    def novo_repositorio(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name)
        (self.raiz / "prototipo/rodadas").mkdir(parents=True)
        (self.raiz / "prototipo/rodadas/estado.json").write_text("{}", encoding="utf-8")
        (self.raiz / "app.py").write_text("v = 1\n", encoding="utf-8")
        (self.raiz / self.REG).write_text("", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def setUp(self):
        self.novo_repositorio()

    def construir(self, testes_ok, extra=None, sem_testes_ok=False):
        (self.raiz / "app.py").write_text("v = 2\n", encoding="utf-8")       # arquivo rastreado alterado
        (self.raiz / "novo.py").write_text("n = 1\n", encoding="utf-8")      # arquivo novo
        (self.raiz / self.REG).write_text("{}\n", encoding="utf-8")
        dados = {"tarefa": "rodada-x", "testes_ok": testes_ok, "gravado_em": "2026-12-20T12:00:00+00:00"}
        dados.update(extra or {})
        if sem_testes_ok:
            dados.pop("testes_ok")
        (self.raiz / self.RES).write_text(json.dumps(dados), encoding="utf-8")

    def test_testes_reprovados_descartam_todo_o_resto_e_gravam_so_resultado_e_registro(self):
        self.construir(False)
        r = governanta.barreira_de_gravacao(self.raiz)
        self.assertEqual(r["decisao"], "so_resultado")
        self.assertEqual((self.raiz / "app.py").read_text(encoding="utf-8"), "v = 1\n")
        self.assertFalse((self.raiz / "novo.py").exists())
        self.assertEqual(sorted(r["descartados"]), ["app.py", "novo.py"])
        self.assertTrue((self.raiz / self.RES).exists())
        self.assertEqual((self.raiz / self.REG).read_text(encoding="utf-8"), "{}\n")
        self.git("add", "-A")
        mudados = sorted(self.git("diff", "--cached", "--name-only").stdout.split())
        self.assertEqual(mudados, [self.REG, self.RES])

    def test_testes_aprovados_gravam_tudo(self):
        self.construir(True)
        r = governanta.barreira_de_gravacao(self.raiz)
        self.assertEqual((r["decisao"], r["descartados"]), ("gravar_tudo", []))
        self.assertEqual((self.raiz / "app.py").read_text(encoding="utf-8"), "v = 2\n")
        self.assertTrue((self.raiz / "novo.py").exists())

    def test_testes_ok_ausente_ou_nao_booleano_conta_como_reprovado(self):
        for valor, ausente in ((None, True), ("true", False), (1, False)):
            self.novo_repositorio()
            self.construir(valor, sem_testes_ok=ausente)
            self.assertEqual(governanta.barreira_de_gravacao(self.raiz)["decisao"], "so_resultado", valor)
            self.assertFalse((self.raiz / "novo.py").exists())

    def test_resultado_ilegivel_nao_empurra_codigo(self):
        self.construir(True)
        (self.raiz / self.RES).write_text("{quebrado", encoding="utf-8")
        self.assertEqual(governanta.barreira_de_gravacao(self.raiz)["decisao"], "so_resultado")
        self.assertFalse((self.raiz / "novo.py").exists())

    def test_vale_o_resultado_mais_recente_nao_o_primeiro_da_lista(self):
        self.construir(False, {"gravado_em": "2026-12-20T10:00:00+00:00"})
        (self.raiz / "prototipo/rodadas/resultado-muse-rodada-y.json").write_text(
            json.dumps({"tarefa": "rodada-y", "testes_ok": True, "gravado_em": "2026-12-20T11:00:00+00:00"}),
            encoding="utf-8")
        r = governanta.barreira_de_gravacao(self.raiz)
        self.assertEqual(r["decisao"], "gravar_tudo")
        self.assertTrue(r["resultado"].endswith("rodada-y.json"))

    def test_o_fluxo_da_governanta_chama_a_barreira_antes_de_gravar(self):
        fluxo = (RAIZ / ".github/workflows/governanta.yml").read_text(encoding="utf-8")
        i, j, k = (fluxo.index(x) for x in ("governanta_github.py\n", "--barreira", "git add -A"))
        self.assertTrue(i < j < k, "a barreira precisa ficar entre a construcao e o git add")


if __name__ == "__main__":
    unittest.main()
