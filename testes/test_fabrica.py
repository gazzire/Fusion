"""A fábrica de cinco passos, com inteligências de mentira e testes rodando de verdade."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gift_fusion import cli, fabrica, modelos  # noqa: E402

SPEC = {"nome": "Soma", "resumo": "Soma dois números", "confirmado": ["somar"], "inferido": [], "pendente": [],
        "conflito": [], "funcoes": [{"assinatura": "somar(a, b)", "faz": "soma", "exemplos": ["somar(1, 2) -> 3"]}],
        "criterios": ["somar(1, 2) dá 3", "texto levanta TypeError", "aceita negativos"], "uso": "abrir e digitar"}


def arquivo(nome, codigo):
    return "=== ARQUIVO: %s ===\n%s\n=== FIM ===" % (nome, codigo)


CERTO = arquivo("app.py", """def somar(a, b):
    if isinstance(a, str) or isinstance(b, str):
        raise TypeError("número")
    return a + b

def main():
    print("oi")

if __name__ == "__main__":
    main()""")
ERRADO = CERTO.replace("a + b", "a - b")
TESTES = arquivo("test_app.py", """import unittest
import app

class T(unittest.TestCase):
    def test_um(self): self.assertEqual(app.somar(1, 2), 3)
    def test_dois(self): self.assertEqual(app.somar(2, 2), 4)
    def test_tres(self): self.assertEqual(app.somar(-1, 5), 4)
    def test_quatro(self): self.assertEqual(app.somar(10, 5), 15)
    def test_texto(self):
        with self.assertRaises(TypeError): app.somar("a", 1)""")


class EquipeFalsa(modelos.Equipe):
    """Responde da fila de cada papel, passando pela mesma validação."""

    def __init__(self, constroi, testa, especifica=(), revisa=()):
        super().__init__(ambiente={}, avisar=lambda *_: None)
        self.filas = {"constroi": list(constroi), "testa": list(testa),
                      "especifica": list(especifica), "revisa": list(revisa)}
        self.pedidos = []

    def conferir(self):
        return {"a", "b"}

    def pedir(self, papel, sistema, pedido, validar):
        self.pedidos.append((papel, pedido))
        if not self.filas[papel]:
            raise modelos.SemInteligencia("fila vazia")
        self.familia[papel] = "b" if papel in ("testa", "revisa") else "a"
        self.chamadas.append({"papel": papel, "quem": papel, "ok": True, "fichas": 10, "segundos": 0})
        return validar(self.filas[papel].pop(0))


class TestFabrica(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.pasta = Path(d.name) / "saida"

    def fabricar(self, constroi, testa):
        self.equipe = EquipeFalsa(constroi, testa)
        return fabrica.fabricar("somar", dict(SPEC), self.pasta, self.equipe, avisar=lambda *_: None)

    def test_certo_de_primeira(self):
        rel = self.fabricar([CERTO], [TESTES])
        self.assertEqual((rel["veredito"], rel["testes"], rel["correcoes"]), ("pronto", 5, 0))
        self.assertIn("pronto", (self.pasta / "LEIA-ME.md").read_text(encoding="utf-8"))
        self.assertEqual(rel["fichas"], 20)

    def test_quem_testa_nao_ve_o_codigo(self):
        self.fabricar([CERTO], [TESTES])
        pedido = [p for papel, p in self.equipe.pedidos if papel == "testa"][0]
        self.assertNotIn("return a + b", pedido)

    def test_errado_e_corrigido_vendo_o_codigo_e_a_falha(self):
        rel = self.fabricar([ERRADO, CERTO], [TESTES, '{"invalidos": []}'])
        self.assertEqual((rel["veredito"], rel["correcoes"]), ("pronto", 1))
        self.assertIn("return a - b", self.equipe.pedidos[-1][1])
        self.assertIn("AssertionError", self.equipe.pedidos[-1][1])
        self.assertIn("app.somar(10, 5), 15", self.equipe.pedidos[-1][1])

    def test_para_depois_de_tres_correcoes(self):
        rel = self.fabricar([ERRADO] * 9, [TESTES, '{"invalidos": []}'])
        self.assertEqual((rel["veredito"], rel["correcoes"]), ("reprovado", 3))
        self.assertEqual(len(self.equipe.filas["constroi"]), 5)

    def test_teste_que_inventa_regra_sai_e_fica_registrado(self):
        inventado = TESTES.replace("    def test_texto", "    def test_inventado(self): self.assertEqual(app.somar(1, 1), 'dois')\n    def test_texto")
        rel = self.fabricar([CERTO], [inventado, '{"invalidos": [{"teste": "test_inventado", "motivo": "a regra não existe"}]}'])
        self.assertEqual((rel["veredito"], rel["testes"], rel["correcoes"]), ("pronto", 5, 0))
        self.assertIn("test_inventado", (self.pasta / "LEIA-ME.md").read_text(encoding="utf-8"))

    def test_retirar_todos_os_testes_nao_aprova(self):
        todos = ["test_um", "test_dois", "test_tres", "test_quatro"]
        rel = self.fabricar([ERRADO], [TESTES, json.dumps({"invalidos": [{"teste": t} for t in todos]})])
        self.assertEqual(rel["veredito"], "sem_prova")

    def test_testes_fracos_nao_aprovam(self):
        fracos = arquivo("test_app.py", "import unittest, app\nclass T(unittest.TestCase):\n" + "\n".join(
            "    def test_%d(self): self.assertTrue(True)" % n for n in range(8)))
        rel = self.fabricar([CERTO], [fracos])
        self.assertEqual(rel["veredito"], "sem_prova")
        self.assertIn("fracos", rel["motivo"])

    def test_sem_resposta_nao_inventa_resultado(self):
        rel = self.fabricar([CERTO], [])
        self.assertEqual(rel["veredito"], "sem_prova")
        self.assertTrue((self.pasta / "app.py").exists())

    def test_programa_que_quebra_ao_abrir_nao_passa(self):
        quebra = CERTO.replace('print("oi")', "raise RuntimeError('x')")
        rel = self.fabricar([quebra, CERTO], [TESTES])
        self.assertEqual((rel["veredito"], rel["correcoes"]), ("pronto", 1))


    def test_menu_que_quebra_ou_perde_dado_estragado_nao_passa(self):
        def menu(ler):
            return """import json, os
def main():
    while True:
        print("1 ver")
        if input() != "1": return
%s
if __name__ == "__main__": main()
""" % ler
        gravar = "json.dump([], open('d.json', 'w'))"
        cru = menu("        if not os.path.exists('d.json'): %s\n        print(json.load(open('d.json')))" % gravar)
        perde = menu("        try: json.load(open('d.json'))\n        except (OSError, ValueError): %s" % gravar)
        avisa = menu("        if not os.path.exists('d.json'): %s\n        try: print(json.load(open('d.json')))\n        except ValueError: print('arquivo estragado')" % gravar)
        self.assertIn("quebrou na tela", fabrica.menu_aguenta(cru))
        self.assertIn("sobrescreveu", fabrica.menu_aguenta(perde))
        self.assertEqual(fabrica.menu_aguenta(avisa), "")

    def test_programa_que_exige_comando_decorado_nao_passa(self):
        mudo = CERTO.replace('print("oi")', "import argparse; p = argparse.ArgumentParser(); p.add_argument('x'); p.parse_args()")
        rel = self.fabricar([mudo, CERTO], [TESTES])
        self.assertEqual((rel["veredito"], rel["correcoes"]), ("pronto", 1))


class TestIsolamento(unittest.TestCase):
    def test_codigo_gerado_nao_enxerga_as_chaves(self):
        testes = """import os, unittest
class T(unittest.TestCase):
    def test_ambiente(self): self.assertFalse("GROQ_API_KEY" in os.environ)
    def test_pai(self):
        try:
            with open("/proc/%d/environ" % os.getppid(), "rb") as f: dados = f.read()
        except OSError:
            return
        self.assertFalse(b"segredo-de-teste" in dados)
"""
        # O ambiente em /proc é o do início do processo, então o pai precisa nascer com a chave.
        import subprocess
        codigo = "import sys; sys.path.insert(0, %r); from gift_fusion import fabrica; print(fabrica.rodar_testes('', %r))" % (
            str(Path(__file__).resolve().parent.parent), testes)
        r = subprocess.run([sys.executable, "-c", codigo], env=dict(os.environ, GROQ_API_KEY="segredo-de-teste"),
                           capture_output=True, text=True, timeout=60)
        self.assertIn("'total': 2, 'falhas': {}", r.stdout, r.stderr)

    def test_recusa_pacote_de_fora_rede_e_codigo_que_nao_abre(self):
        validar = fabrica._arquivo("app.py")
        for ruim in ("import requests", "import subprocess", "import urllib.request", "from http import client\nimport http.client",
                     "import os\nos.system('ls')", "eval('1')", "def x(:"):
            with self.subTest(ruim), self.assertRaises(ValueError):
                validar(arquivo("app.py", ruim))

    def test_aceita_resposta_em_cerca(self):
        self.assertEqual(fabrica._arquivo("app.py")("Aqui:\n```python\nx = 1\n```\n"), "x = 1\n")


class TestConversa(unittest.TestCase):
    def conversar(self, respostas, especifica, constroi=(), testa=(), revisa=()):
        self.equipe = EquipeFalsa(constroi, testa, especifica, revisa)
        fila = iter(respostas)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"GIFT_FUSION_PASTA": d}):
            return fabrica.conversar("somar", d, tipo="programa", equipe=self.equipe, ler=lambda _: next(fila), avisar=lambda *_: None)

    def test_sem_aprovacao_nada_e_construido(self):
        self.assertIsNone(self.conversar(["não"], [json.dumps(SPEC)], [CERTO]))
        self.assertNotIn("constroi", [papel for papel, _ in self.equipe.pedidos])

    def test_revisao_aponta_a_falta_e_a_especificacao_e_refeita(self):
        melhor = json.dumps(dict(SPEC, resumo="agora completa"))
        rel = self.conversar(["sim"], [json.dumps(SPEC), melhor], [CERTO], [TESTES], ['{"faltas": ["falta dizer o serviço"]}'])
        self.assertEqual(rel["veredito"], "pronto")
        self.assertIn("falta dizer o serviço", [p for papel, p in self.equipe.pedidos if papel == "especifica"][1])

    def test_so_um_sim_limpo_aprova(self):
        for sim in ("aprovo\n\n---\n_Enviado do meu celular_", "`aprovo`", "Aprovo\r\n\r\n> texto citado", "sim", "Aprovo!", " ok ", "Pode construir."):
            self.assertEqual(fabrica.entender(sim), "construir")
        for ajuste in ("aprovo\n\nmas troque a cor", "sim, mas troque a cor", "aprovo se tiver telefone", "não esqueça o telefone"):
            self.assertEqual(fabrica.entender(ajuste), "ajustar")
        self.assertEqual(fabrica.entender("Não"), "cancelar")

    def test_conversa_por_escrito_guarda_ideia_e_ajuste_ate_construir(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"GIFT_FUSION_PASTA": d}):
            arq = Path(d) / "conversa.md"
            nada = lambda *_: None  # noqa: E731
            e = EquipeFalsa([CERTO], [TESTES], [json.dumps(SPEC)] * 2)
            fabrica.pedir_por_escrito(arq, "somar --> tudo", "programa", e, nada)
            fabrica.pedir_por_escrito(arq, "aceite negativos", "", e, nada)
            self.assertIn("aceite negativos", [p for papel, p in e.pedidos if papel == "especifica"][1])
            texto = arq.read_text(encoding="utf-8")
            self.assertIn("aprovo", texto)
            self.assertEqual(fabrica.construir_aprovado(arq, Path(d) / "x", e, nada)["veredito"], "pronto")
            arq.write_text("qualquer coisa", encoding="utf-8")
            with self.assertRaises(fabrica.FabricaErro):
                fabrica.construir_aprovado(arq, d, e, nada)

    def test_ajuste_refaz_a_especificacao(self):
        rel = self.conversar(["aceite negativos", "sim"], [json.dumps(SPEC)] * 2, [CERTO], [TESTES])
        self.assertEqual(rel["veredito"], "pronto")
        self.assertIn("aceite negativos", [p for papel, p in self.equipe.pedidos if papel == "especifica"][1])


class TestEquipe(unittest.TestCase):
    CHAVES = {"MISTRAL_API_KEY": "x", "GROQ_API_KEY": "x"}

    def equipe(self, abrir=None, **extra):
        return modelos.Equipe(ambiente=dict(self.CHAVES, **extra), abrir=abrir, avisar=lambda *_: None)

    @staticmethod
    def resposta(texto="ok", motivo="stop"):
        r = mock.MagicMock()
        r.__enter__.return_value.read.return_value = json.dumps(
            {"choices": [{"message": {"content": texto}, "finish_reason": motivo}], "usage": {"total_tokens": 7}}).encode()
        return r

    def test_uma_familia_so_nao_basta(self):
        with self.assertRaisesRegex(modelos.SemInteligencia, "duas famílias"):
            modelos.Equipe(ambiente={"MISTRAL_API_KEY": "x"}).conferir()

    def test_quem_testa_e_sempre_de_outra_familia(self):
        e = self.equipe(lambda *a, **k: self.resposta())
        e.pedir("constroi", "", "", str)
        e.pedir("testa", "", "", str)
        self.assertNotEqual(e.familia["constroi"], e.familia["testa"])
        self.assertEqual(sum(c["fichas"] for c in e.chamadas), 14)

    def test_troca_de_provedor_quando_um_falha_ou_corta(self):
        fila = [urllib.error.HTTPError("u", 401, "x", {}, None), self.resposta(motivo="length"), self.resposta("certo")]

        def abrir(*a, **k):
            item = fila.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        self.assertEqual(self.equipe(abrir).pedir("constroi", "", "", str), "certo")

    def test_para_no_limite_de_chamadas(self):
        e = self.equipe(mock.Mock(side_effect=OSError("fora")))
        e.max_chamadas = 3
        with self.assertRaises(modelos.SemInteligencia):
            e.pedir("constroi", "", "", str)
        self.assertEqual(len(e.chamadas), 3)

    def test_troca_modelo_gratuito_que_saiu_do_ar(self):
        r = mock.MagicMock()
        r.__enter__.return_value.read.return_value = json.dumps({"data": [
            {"id": "novo/forte:free", "context_length": 200000, "created": 2}, {"id": "novo/outro:free", "context_length": 200000, "created": 1},
            {"id": "curto/x:free", "context_length": 8000, "created": 3}, {"id": "pago/x", "context_length": 200000, "created": 4}]}).encode()
        e = self.equipe(lambda *a, **k: r, OPENROUTER_API_KEY="x")
        e.conferir()
        self.assertEqual([p[4] for p in e.provedores if p[2] == "OPENROUTER_API_KEY"], ["novo/forte:free"])
        self.assertIn("novo", {p[1] for p in e.disponiveis("testa")})

    def test_sem_a_lista_segue_com_os_conhecidos(self):
        e = self.equipe(mock.Mock(side_effect=OSError("fora")), OPENROUTER_API_KEY="x")
        e.conferir()
        self.assertEqual(e.provedores, modelos.PROVEDORES)

    def test_chave_nunca_aparece_no_erro(self):
        e = self.equipe(mock.Mock(side_effect=OSError("fora")), GROQ_API_KEY="segredo")
        with self.assertRaises(modelos.SemInteligencia) as c:
            e.pedir("constroi", "", "", str)
        self.assertNotIn("segredo", str(c.exception))


class TestComando(unittest.TestCase):
    def rodar(self, *args):
        saida, erro = io.StringIO(), io.StringIO()
        with redirect_stdout(saida), redirect_stderr(erro):
            codigo = cli.main(list(args))
        return codigo, saida.getvalue(), erro.getvalue()

    def test_ajuda_so_promete_o_que_existe(self):
        codigo, saida, _ = self.rodar("--help")
        self.assertEqual(codigo, 0)
        for comando in cli.COMANDOS:
            self.assertIn("fusion " + comando, saida)

    def test_sem_chave_explica_e_para(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            codigo, _, erro = self.rodar("criar", "uma agenda")
        self.assertEqual(codigo, 3)
        self.assertIn("duas famílias", erro)

    def test_instalar_poe_o_botao_e_nao_sobrescreve(self):
        antes = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                self.assertEqual(self.rodar("instalar")[0], 1)
                Path(".git").mkdir()
                self.assertEqual(self.rodar("instalar")[0], 0)
                fluxo = Path(".github/workflows/fusion.yml")
                self.assertIn("workflow_dispatch", fluxo.read_text(encoding="utf-8"))
                fluxo.write_text("meu", encoding="utf-8")
                self.rodar("instalar")
                self.assertEqual(fluxo.read_text(encoding="utf-8"), "meu")
            finally:
                os.chdir(antes)

    def test_fluxo_so_liga_pelo_start(self):
        fluxo = (Path(cli.__file__).with_name("fluxo.yml")).read_text(encoding="utf-8")
        gatilhos = fluxo.split("\non:\n")[1].split("\npermissions:")[0]
        self.assertNotIn("schedule", gatilhos)
        self.assertNotIn("push", gatilhos)


if __name__ == "__main__":
    unittest.main()
