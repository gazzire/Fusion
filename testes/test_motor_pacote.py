import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from gift_fusion import cli, motor  # noqa: E402
from gift_fusion import conjunto_escondido as conjunto_mod  # noqa: E402

ESCOPO = {"arquivos": ["saida.txt"], "criterio_aceitacao": "arquivo gerado e conferido pelo julgador"}
CASOS = [{"id": "c1", "criterio_aprovacao": "saida confere"}]
CHAVE_FALSA = "AK" + "IA" + "IOSFODNN7" + "EXAMPLE"


def construtor_ok(contexto):
    return {"arquivos": {"saida.txt": "resultado da ideia\n"}}


def julgador_ok(construcao):
    return {"conjunto_escondido": CASOS, "resultados": {"c1": True}, "falhas": []}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.pasta = self.raiz / "ideia"
        motor.criar_ideia(self.pasta, "uma ideia de teste", raiz=self.raiz)
        self.caminho_conjunto = self.raiz / "guarda" / "c.json"
        self.impressao = conjunto_mod.criar_conjunto(self.caminho_conjunto, CASOS, pasta_ideia=self.pasta)

    def rodar(self, construtor=construtor_ok, julgador=julgador_ok, escopo=ESCOPO, **kw):
        # Decisão do dono: rodada sem conjunto declarado fecha sem_prova; por isso o conjunto vai por padrão.
        kw.setdefault("conjunto", self.caminho_conjunto)
        kw.setdefault("impressao_conjunto", self.impressao)
        return motor.executar_rodada(self.pasta, construtor, julgador, escopo=escopo, **kw)


class TestCriarELer(Base):
    def test_criar_ideia_grava_estado_inicial(self):
        estado = motor.ler_estado(self.pasta)
        self.assertEqual((estado["ideia"], estado["ponto"], estado["rodadas"], estado["limpas_seguidas"]),
                         ("uma ideia de teste", "nova", [], 0))
        self.assertTrue((self.pasta / "estado.json").is_file())

    def test_criar_de_novo_na_mesma_pasta_recusa(self):
        with self.assertRaises(motor.PastaJaTemEstado):
            motor.criar_ideia(self.pasta, "outra", raiz=self.raiz)

    def test_ideia_vazia_recusa(self):
        for ideia in ("", "   ", None, 5):
            with self.assertRaises(motor.IdeiaVazia):
                motor.criar_ideia(self.raiz / "x", ideia, raiz=self.raiz)

    def test_pasta_fora_do_lugar_declarado_recusa(self):
        for fora in (self.raiz.parent / "fora-da-raiz", "../fora-da-raiz", ""):
            with self.assertRaises(motor.ForaDoLugarDeclarado):
                motor.criar_ideia(fora, "ideia", raiz=self.raiz)
        self.assertFalse((self.raiz.parent / "fora-da-raiz").exists())

    def test_pasta_sem_estado_recusa(self):
        with self.assertRaises(motor.PastaSemEstado):
            motor.ler_estado(self.raiz / "vazia")

    def test_estado_ilegivel_recusa_com_nome(self):
        (self.pasta / "estado.json").write_text("{nao e json", encoding="utf-8")
        with self.assertRaises(motor.EstadoIlegivel):
            motor.ler_estado(self.pasta)
        (self.pasta / "estado.json").write_text(json.dumps({"ideia": "x"}), encoding="utf-8")
        with self.assertRaises(motor.EstadoIlegivel):
            motor.ler_estado(self.pasta)


class TestRodada(Base):
    def test_rodada_com_funcoes_falsas_grava_veredito_e_prova(self):
        r = self.rodar()
        self.assertEqual((r["veredito"], r["limpa"]), ("aprovado", True))
        self.assertEqual(r["prova"]["casos"], ["c1"])
        self.assertIn("saida.txt", r["prova"]["arquivos"])
        self.assertEqual(len(r["prova"]["arquivos"]["saida.txt"]), 64)
        self.assertEqual(r["prova"]["medicao"]["origem"], "governanta")
        estado = motor.ler_estado(self.pasta)
        self.assertEqual((len(estado["rodadas"]), estado["limpas_seguidas"], estado["ponto"]), (1, 1, "em_rodadas"))
        self.assertEqual((self.pasta / "construcao" / "saida.txt").read_text(encoding="utf-8"), "resultado da ideia\n")

    def test_construcao_vazia_reprova_na_porteira_e_nao_grava(self):
        r = self.rodar(construtor=lambda c: {"arquivos": {}})
        self.assertEqual((r["veredito"], r["limpa"]), ("reprovado", False))
        self.assertEqual(r["motivos"][0]["motivo"], "reprovada_na_porteira")
        self.assertFalse((self.pasta / "construcao" / "saida.txt").exists())
        r2 = self.rodar(construtor=lambda c: {"arquivos": {"saida.txt": "   \n"}})
        self.assertEqual(r2["veredito"], "reprovado")

    def test_sem_construcao_interpretavel_grava_sem_prova(self):
        for ruim in (lambda c: None, lambda c: "texto", lambda c: {"outra": 1}, lambda c: {"arquivos": ["a"]}):
            r = self.rodar(construtor=ruim)
            self.assertEqual((r["veredito"], r["limpa"]), ("sem_prova", False))
            self.assertEqual(r["motivos"][0]["motivo"], "construcao_nao_interpretavel")

    def test_construtor_que_falha_vira_sem_prova_sem_vazar_mensagem(self):
        def quebra(c):
            raise RuntimeError("detalhe interno")
        r = self.rodar(construtor=quebra)
        self.assertEqual(r["veredito"], "sem_prova")
        self.assertEqual(r["motivos"][0]["detalhe"], "RuntimeError")
        self.assertNotIn("detalhe interno", json.dumps(r))

    def test_conjunto_escondido_vazio_vira_sem_prova(self):
        r = self.rodar(julgador=lambda c: {"conjunto_escondido": [], "falhas": []})
        self.assertEqual((r["veredito"], r["limpa"]), ("sem_prova", False))
        self.assertFalse((self.pasta / "construcao" / "saida.txt").exists())

    def test_sem_prova_nao_conta_como_limpa_nem_como_falha(self):
        self.rodar()
        self.rodar(construtor=lambda c: None)
        self.assertEqual(motor.ler_estado(self.pasta)["limpas_seguidas"], 1)

    def test_falha_confirmada_reprova(self):
        r = self.rodar(julgador=lambda c: {"conjunto_escondido": CASOS, "resultados": {"c1": True}, "falhas": ["teste 3 falhou"]})
        self.assertEqual((r["veredito"], r["limpa"]), ("reprovado", False))
        self.assertEqual(r["motivos"][0]["motivo"], "falha_confirmada")

    def test_escrita_fora_do_escopo_recusa_antes_de_gravar(self):
        with self.assertRaises(motor.EscritaForaDoEscopo) as ctx:
            self.rodar(construtor=lambda c: {"arquivos": {"saida.txt": "x", "intruso.txt": "y"}})
        self.assertEqual(ctx.exception.arquivos, ["intruso.txt"])
        self.assertEqual(list((self.pasta / "construcao").iterdir()), [])
        self.assertEqual(motor.ler_estado(self.pasta)["rodadas"], [])

    def test_caminho_com_subida_de_pasta_recusa(self):
        with self.assertRaises(motor.escopo_mod.SubidaDePasta):
            self.rodar(construtor=lambda c: {"arquivos": {"../fora.txt": "y"}})
        self.assertFalse((self.raiz / "fora.txt").exists())

    def test_segredo_na_construcao_recusa_sem_gravar_e_sem_valor(self):
        with self.assertRaises(motor.seguranca.SegredoEncontrado) as ctx:
            self.rodar(construtor=lambda c: {"arquivos": {"saida.txt": f"chave {CHAVE_FALSA}"}})
        self.assertFalse(CHAVE_FALSA in str(ctx.exception))
        self.assertEqual(list((self.pasta / "construcao").iterdir()), [])

    def test_escopo_ausente_ou_invalido_recusa_antes_de_construir(self):
        chamado = []
        def construtor(c):
            chamado.append(1)
            return {"arquivos": {"saida.txt": "x"}}
        with self.assertRaises(motor.EscopoNaoDeclarado):
            motor.executar_rodada(self.pasta, construtor, julgador_ok)
        with self.assertRaises(motor.escopo_mod.EscopoVazio):
            self.rodar(construtor=construtor, escopo={"arquivos": [], "criterio_aceitacao": "x"})
        with self.assertRaises(motor.escopo_mod.PadraoLargo):
            self.rodar(construtor=construtor, escopo={"arquivos": ["*"], "criterio_aceitacao": "x"})
        self.assertEqual(chamado, [])

    def test_funcoes_invalidas_recusam(self):
        with self.assertRaises(motor.FuncaoInvalida):
            motor.executar_rodada(self.pasta, "nao e funcao", julgador_ok, escopo=ESCOPO)

    def test_orcamento_opcional_registra_fechamento_e_corte(self):
        decl = custo.declarar_medicao("claude", 900, 200, 1, 2.0, None, "assinatura")
        r = self.rodar(construtor=lambda c: {"arquivos": {"saida.txt": "x\n"}, "declaracoes": [decl]},
                       teto_palavras=1000, teto_custo_usd=None)
        self.assertEqual(r["orcamento"]["decisao"]["decisao"], "corte")
        self.assertTrue(motor.ler_estado(self.pasta)["corte_proximo"])
        self.assertIn("cortado", motor.resumo(self.pasta)["proximo_passo"])

    def test_biblioteca_empresta_e_devolve_com_evidencia(self):
        indice = [{"id": "F1", "problema": "uma ideia de teste simples", "licenca": "livre"}]
        r = self.rodar(indice_fichas=indice)
        self.assertEqual(r["fichas"], ["F1"])
        h = motor.ler_estado(self.pasta)["biblioteca"]["historico"]
        self.assertEqual((h[0]["estado"], h[0]["resultado"]), ("fechado", "funcionou"))
        self.assertTrue(h[0]["evidencia"])


class TestResumo(Base):
    def test_resumo_inicial(self):
        r = motor.resumo(self.pasta)
        self.assertEqual((r["rodadas_fechadas"], r["limpas_seguidas"]), (0, 0))
        self.assertIn("fusion rodada", r["proximo_passo"])

    def test_resumo_zera_limpas_seguidas_apos_reprovacao(self):
        self.rodar()
        self.rodar()
        self.assertEqual(motor.resumo(self.pasta)["limpas_seguidas"], 2)
        self.rodar(julgador=lambda c: {"conjunto_escondido": CASOS, "resultados": {"c1": True}, "falhas": ["quebrou"]})
        r = motor.resumo(self.pasta)
        self.assertEqual((r["rodadas_fechadas"], r["limpas_seguidas"]), (3, 0))
        self.assertIn("reprovou", r["proximo_passo"])
        self.assertIn("Rodadas limpas seguidas: 0", r["texto"])


class TestCli(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._antes = os.getcwd()
        os.chdir(self._tmp.name)
        self.addCleanup(os.chdir, self._antes)

    def chamar(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            codigo = cli.main(list(args))
        return codigo, out.getvalue(), err.getvalue()

    def test_status_continua_igual(self):
        codigo, out, _ = self.chamar("status")
        self.assertEqual(codigo, 0)
        self.assertIn("No run found", out)

    def test_nova_ideia_e_estado(self):
        codigo, out, _ = self.chamar("nova-ideia", "minha", "ideia", "boa")
        self.assertEqual(codigo, 0)
        codigo, out, _ = self.chamar("estado", "minha")
        self.assertEqual(codigo, 0)
        self.assertIn("Ideia: ideia boa", out)
        self.assertIn("Rodadas fechadas: 0", out)

    def test_erro_do_motor_sai_simples_e_com_codigo_diferente_de_zero(self):
        self.chamar("nova-ideia", "minha", "ideia")
        codigo, out, err = self.chamar("nova-ideia", "minha", "outra")
        self.assertEqual(codigo, 1)
        self.assertTrue(err.startswith("Erro:"))
        self.assertNotIn("Traceback", err)
        codigo, _, err = self.chamar("estado", "nao-existe")
        self.assertEqual(codigo, 1)
        self.assertNotIn("Traceback", err)

    def test_nova_ideia_fora_do_lugar_recusa(self):
        codigo, _, err = self.chamar("nova-ideia", "../fora", "ideia")
        self.assertEqual(codigo, 1)
        self.assertIn("fora do lugar", err)

    def test_rodada_completa_pelo_cli(self):
        self.chamar("nova-ideia", "minha", "ideia")
        pasta = Path("minha")
        (pasta / "ciclo").mkdir()
        (pasta / "ciclo" / "construtor.py").write_text(
            "def construir(contexto):\n    return {'arquivos': {'saida.txt': 'ok\\n'}}\n", encoding="utf-8")
        (pasta / "ciclo" / "julgador.py").write_text(
            "def julgar(construcao):\n    return {'resultados': {'c1': True}, 'falhas': []}\n",
            encoding="utf-8")
        (pasta / "escopo.json").write_text(json.dumps(ESCOPO), encoding="utf-8")
        impressao = conjunto_mod.criar_conjunto(Path("guarda") / "c.json", [{"id": "c1", "criterio_aprovacao": "ok"}],
                                                pasta_ideia=pasta)
        codigo, out, err = self.chamar("rodada", "minha", "--conjunto", str(Path("guarda") / "c.json"),
                                       "--impressao", impressao)
        self.assertEqual((codigo, err), (0, ""))
        self.assertIn("Rodada 1 fechada: aprovado", out)
        self.assertIn("Rodadas limpas seguidas: 1", out)

    def test_rodada_sem_arquivos_do_ciclo_recusa_simples(self):
        self.chamar("nova-ideia", "minha", "ideia")
        codigo, _, err = self.chamar("rodada", "minha")
        self.assertEqual(codigo, 1)
        self.assertNotIn("Traceback", err)

    def test_comando_desconhecido_mantem_codigo_dois(self):
        self.assertEqual(self.chamar("xyz")[0], 2)


class TestPacote(unittest.TestCase):
    def test_modulos_do_pacote_sao_iguais_aos_confrontados(self):
        for nome in ("escopo_positivo", "porteira_vazio", "custo_guardrail", "seguranca_enxuta", "biblioteca_ponte"):
            a = (RAIZ / "prototipo" / f"{nome}.py").read_bytes()
            b = (RAIZ / "gift_fusion" / f"{nome}.py").read_bytes()
            self.assertEqual(a, b, nome)

    def test_nenhum_caminho_pessoal_no_motor_nem_nos_testes(self):
        proibidos = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/", ".cla" + "ude"]
        for caminho in (RAIZ / "gift_fusion" / "motor.py", RAIZ / "gift_fusion" / "cli.py", Path(__file__)):
            texto = caminho.read_text(encoding="utf-8")
            for p in proibidos:
                self.assertNotIn(p, texto, caminho.name)

    def test_motor_nao_usa_rede(self):
        for nome in ("motor.py", "cli.py"):
            texto = (RAIZ / "gift_fusion" / nome).read_text(encoding="utf-8")
            for modulo in ("socket", "urllib", "http.client", "requests"):
                self.assertNotIn(f"import {modulo}", texto, nome)


from gift_fusion import custo_guardrail as custo  # noqa: E402

if __name__ == "__main__":
    unittest.main()
