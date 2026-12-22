"""A skill da Muse: etapas trancadas e prova dentro do próprio navegador."""
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "testes")]
from gift_fusion import web  # noqa: E402
from test_web import CENAS, FALTA, LOGICA, PAGINA, SPEC, TESTES, P  # noqa: E402

SKILL = RAIZ / "muse" / "gift-fusion"
_spec = importlib.util.spec_from_file_location("fusion_muse", SKILL / "scripts" / "fusion.py")
fusion = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fusion)


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.pasta = Path(d.name)
        self.gravar("especificacao.json", json.dumps(dict(SPEC, aprovado_por="sim, pode", guarda_dados=True)))
        self.gravar("testes.js", TESTES)
        self.gravar("cenas.json", json.dumps(CENAS))

    def gravar(self, nome, texto):
        (self.pasta / nome).write_text(texto, encoding="utf-8")

    def rodar(self, comando, *resto):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = fusion.main([comando, str(self.pasta), *resto])
        return codigo, saida.getvalue()

    def app(self, pagina=PAGINA, logica=LOGICA):
        self.gravar("logica.js", logica)
        self.gravar("index.html", pagina)


class TestEtapas(Base):
    def test_testes_vem_antes_do_app(self):
        self.app()
        self.assertIn("Os testes vem antes", self.rodar("trancar")[1])

    def test_sem_aprovacao_nao_tranca(self):
        self.gravar("especificacao.json", json.dumps(SPEC))
        self.assertIn("aprovado_por", self.rodar("trancar")[1])

    def test_mexer_no_teste_depois_de_trancar_para_tudo(self):
        self.rodar("trancar")
        self.app()
        self.gravar("cenas.json", json.dumps(CENAS + [dict(CENAS[2], nome="outra")]))
        self.assertIn("mudaram depois de trancados", self.rodar("montar")[1])
        self.assertEqual(self.rodar("retrancar", "a cena x pede y, e a especificação diz z")[0], 0)
        self.assertEqual(self.rodar("montar")[0], 0)
        self.assertIn("ja foi usada", self.rodar("retrancar", "outro motivo bem comprido")[1])

    def test_cenas_fracas_nao_trancam(self):
        for cenas in (CENAS[:2], CENAS[:2] + [{"nome": "x", "passos": [P("clicar", botao="Marcar")]}], CENAS[1:] + [dict(CENAS[2], nome="y")]):
            self.gravar("cenas.json", json.dumps(cenas))
            self.assertIn("PAROU", self.rodar("trancar")[1])

    def test_so_tres_correcoes(self):
        self.rodar("trancar")
        for n in range(4):
            self.app(PAGINA + "<!-- %d -->" % n)
            self.assertEqual(self.rodar("montar")[0], 0)
        self.app(PAGINA + "<!-- mais uma -->")
        self.assertIn("acabaram", self.rodar("montar")[1])

    def test_codigo_inventado_ou_cortado_nao_vale(self):
        self.rodar("trancar")
        self.app()
        self.rodar("montar")
        for ruim in ("PRONTO", "FUSION1.e30.0", ""):
            self.assertIn("codigo incompleto", self.rodar("fechar", ruim)[1])

    def test_metodos_sao_os_mesmos_do_app(self):
        self.assertEqual((SKILL / "scripts" / "metodos.json").read_bytes(), (RAIZ / "gift_fusion" / "skills.json").read_bytes())

    def test_skill_so_cita_comando_que_existe(self):
        texto = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(texto.startswith("---\nname: gift-fusion\ndescription: "))
        for comando in ("metodos", "trancar", "montar", "fechar", "retrancar"):
            self.assertIn("fusion.py " + comando, texto)
            self.assertIn("fusion.py " + comando, fusion.__doc__)


@unittest.skipIf(FALTA, "sem navegador: " + FALTA)
class TestProva(Base):
    def provar(self, pagina=PAGINA, logica=LOGICA, modo="", vezes=1):
        self.rodar("trancar")
        self.app(pagina, logica)
        self.assertEqual(self.rodar("montar")[0], 0)
        r = subprocess.run(["node", str(RAIZ / "testes" / "abrir_prova.js"), str(self.pasta / "prova.html"), modo],
                           capture_output=True, text=True, encoding="utf-8", timeout=90, env=web._ambiente())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.visto = json.loads(r.stdout)
        return self.rodar("fechar", self.visto["codigo"])[1]

    def test_app_certo_fica_pronto(self):
        self.assertIn("PRONTO. 7 testes passaram", self.provar())
        self.assertNotIn("logica.js\"></script>", (self.pasta / "app.html").read_text(encoding="utf-8"))
        velho = self.visto["codigo"]
        self.app(PAGINA + "<!-- mudou -->")
        self.assertIn("outra versao", self.rodar("fechar", velho)[1])

    def test_endereco_que_nao_guarda_dados_avisa(self):
        saida = self.provar(modo="fechado")
        self.assertIn("PRONTO", saida)
        self.assertIn("nao guarda dados", saida)
        self.assertIn("ATENÇÃO", (self.pasta / "relatorio.md").read_text(encoding="utf-8"))

    def test_testes_fracos_nao_aprovam(self):
        self.gravar("testes.js", "\n".join('teste("t%d", () => verdade(true));' % n for n in range(9)))
        self.assertIn("SEM PROVA", self.provar())

    def test_defeitos_plantados(self):
        casos = {
            "botão ligado errado": ("guardar(remover(lista, n))", "guardar([])", "cancela um so"),
            "não guarda": ('localStorage.setItem("agenda", JSON.stringify(lista)); ', "", "marca e continua"),
            "grava sobre dado estragado": ("if (ruim) return; ", "", "gravou por cima"),
            "passa da largura": ("<h1>", '<h1 style="width:600px">', "passa da tela"),
            "campo sem rótulo": ('<input id="c">', '<input id="c"><input id="d">', "sem rotulo"),
            "arquivo de fora": ("<h1>", '<img src="https://exemplo.com/a.png" alt=""><h1>', "arquivo de fora"),
            "texto vira HTML": ('li.textContent = n + " "', "li.innerHTML = n", "virou HTML"),
            "botão coberto": ("<h1>", '<div style="position:fixed;inset:0;z-index:9"></div><h1>', "coberto"),
            "código quebrado": ("mostrar();\n</script>", "mostrar(); naoExiste();\n</script>", "naoExiste"),
        }
        for nome, (a, b, esperado) in casos.items():
            with self.subTest(nome):
                self.setUp()
                self.assertIn(a, PAGINA)
                saida = self.provar(PAGINA.replace(a, b))
                self.assertIn("CORRIGIR", saida)
                self.assertIn(esperado, saida)

    def test_logica_errada(self):
        self.assertIn("acrescenta", self.provar(logica=LOGICA.replace("lista.concat([nome.trim()])", "[nome.trim()]")))


if __name__ == "__main__":
    unittest.main()
