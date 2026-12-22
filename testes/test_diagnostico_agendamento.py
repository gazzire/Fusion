import importlib.util
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("diagnostico_agendamento", RAIZ / "prototipo" / "diagnostico_agendamento.py")
da = importlib.util.module_from_spec(spec)
spec.loader.exec_module(da)

FLUXO = 'name: x\n\non:\n  schedule:\n    - cron: "*/5 * * * *"\n  workflow_dispatch:\n\njobs:\n  a:\n    runs-on: ubuntu-latest\n'


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.d = Path(self._t.name)

    def arq(self, nome, texto):
        p = self.d / nome
        p.write_text(texto, encoding="utf-8", newline="\n")
        return p


class TestExpressao(unittest.TestCase):
    def test_cinco_minutos_confere(self):
        c = da.conferir_expressao("*/5 * * * *")
        self.assertEqual(c["minuto"], list(range(0, 60, 5)))
        self.assertEqual(da.intervalo_minimo_em_minutos("*/5 * * * *"), 5)

    def test_campos_fora_do_intervalo_recusam_com_nome(self):
        for expr, campo in (("60 * * * *", "minuto"), ("* 24 * * *", "hora"), ("* * 0 * *", "dia_do_mes"),
                            ("* * * 13 *", "mes"), ("* * * * 8", "dia_da_semana"), ("*/0 * * * *", "minuto")):
            with self.assertRaises(da.ExpressaoInvalida) as c:
                da.conferir_expressao(expr)
            self.assertEqual(c.exception.campo, campo, expr)

    def test_formato_errado_recusa(self):
        for expr in ("* * * *", "", None, "a * * * *", "5-1 * * * *"):
            with self.assertRaises(da.ExpressaoInvalida):
                da.conferir_expressao(expr)

    def test_listas_nomes_e_intervalos(self):
        c = da.conferir_expressao("0,30 9-17 * JAN MON")
        self.assertEqual((c["minuto"], c["mes"], c["dia_da_semana"]), ([0, 30], [1], [1]))
        self.assertIsNone(da.intervalo_minimo_em_minutos("20 11 * * 1"))


class TestFluxo(Base):
    def test_fluxo_com_agendamento_e_gatilhos(self):
        r = da.analisar_fluxo(self.arq("a.yml", FLUXO))
        self.assertTrue(r["tem_agendamento"])
        self.assertEqual(r["gatilhos"], ["schedule", "workflow_dispatch"])
        self.assertTrue(r["agendamentos"][0]["valida"])
        self.assertFalse(r["agendamentos"][0]["abaixo_do_minimo"])

    def test_fluxo_sem_agendamento_e_nomeado(self):
        p = self.arq("b.yml", "on:\n  workflow_dispatch:\njobs: {}\n")
        self.assertFalse(da.analisar_fluxo(p)["tem_agendamento"])
        self.assertIn("fluxo_principal_sem_agendamento", da.diagnosticar(p)["divergencias"])

    def test_expressao_invalida_no_arquivo_vira_agendamento_invalido(self):
        r = da.analisar_fluxo(self.arq("c.yml", FLUXO.replace("*/5 * * * *", "61 * * * *")))
        self.assertEqual(r["agendamentos"][0]["erro"]["campo"], "minuto")

    def test_abaixo_do_minimo_e_nomeado(self):
        r = da.analisar_fluxo(self.arq("d.yml", FLUXO.replace("*/5", "*/2")))
        self.assertTrue(r["agendamentos"][0]["abaixo_do_minimo"])

    def test_divergencia_entre_ramos_e_nomeada(self):
        a = self.arq("a.yml", FLUXO)
        b = self.arq("b.yml", FLUXO.replace("*/5", "*/10"))
        d = da.diagnosticar(a, b)["divergencias"]
        self.assertEqual(sorted(d), ["agendamento_diferente_entre_ramos", "conteudo_diferente_entre_ramos"])
        self.assertEqual(da.diagnosticar(a, self.arq("c.yml", FLUXO))["divergencias"], [])

    def test_arquivo_ausente_recusa_com_nome(self):
        for c in (self.d / "nao.yml", None, ""):
            with self.assertRaises(da.ArquivoAusente):
                da.analisar_fluxo(c)
        with self.assertRaises(da.ArquivoAusente):
            da.diagnosticar(self.arq("a.yml", FLUXO), self.d / "nao.yml")

    def test_somente_leitura(self):
        p = self.arq("a.yml", FLUXO)
        antes = (p.read_bytes(), p.stat().st_mtime_ns, sorted(x.name for x in self.d.iterdir()))
        da.diagnosticar(p, p)
        self.assertEqual(antes, (p.read_bytes(), p.stat().st_mtime_ns, sorted(x.name for x in self.d.iterdir())))

    def test_causas_nao_fechadas_sempre_declaradas(self):
        self.assertTrue(da.diagnosticar(self.arq("a.yml", FLUXO))["nao_fechadas"])

    def test_fluxo_real_do_repositorio_se_existir(self):
        real = RAIZ / ".github" / "workflows" / "cao-de-guarda.yml"
        if not real.is_file():
            self.skipTest("fluxo real ausente")
        r = da.analisar_fluxo(real)
        # decisao do dono (22/12/2026, 02:08): a vigia liga por start, sem relogio
        self.assertFalse(r["tem_agendamento"])
        self.assertEqual(r["gatilhos"], ["workflow_dispatch"])


class TestHigiene(unittest.TestCase):
    def test_sem_rede_sem_escrita_sem_caminho_pessoal(self):
        proib = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/"]
        for c in (RAIZ / "prototipo" / "diagnostico_agendamento.py", Path(__file__)):
            t = c.read_text(encoding="utf-8")
            for p in proib:
                self.assertNotIn(p, t)
        t = (RAIZ / "prototipo" / "diagnostico_agendamento.py").read_text(encoding="utf-8")
        for m in ("import socket", "import urllib", "write_text", "write_bytes", "open("):
            self.assertNotIn(m, t)


if __name__ == "__main__":
    unittest.main()
