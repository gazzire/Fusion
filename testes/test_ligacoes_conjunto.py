"""Testes de ligação do conjunto único: cada módulo confrontado ligado ao lugar onde o ciclo o usa.
Cada ligação tem o caminho feliz e a recusa nomeada. Sem rede, sem chave."""
import base64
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
sys.path.insert(0, str(RAIZ))


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


juiz = carregar("juiz_lig", "prototipo/juiz.py")
watchdog = carregar("watchdog_lig", "kernel/watchdog.py")
import governanta_github as governanta  # noqa: E402

CONSTRUCAO = {"a.py": "x = 1\n"}
CONJUNTO = [{"id": "c1", "criterio_aprovacao": "faz x"}]
MEDICAO = {"tempo_ms": 10, "origem": "governanta"}


def julgador(resultado):
    return lambda pacote: {"resultado": resultado}


class TestPorteiraNoJulgamento(unittest.TestCase):
    def test_tres_lados_cheios_e_sentinela_ok_aprova_e_conta_limpa(self):
        r = juiz.julgar_fechado({}, CONSTRUCAO, CONJUNTO, MEDICAO, julgador("OK"))
        self.assertEqual((r["estado"], r["rodada_limpa"]), ("aprovado", True))

    def test_construcao_vazia_reprova_sem_chamar_a_sentinela(self):
        chamado = []
        for vazio in ({}, None, {"a.py": "   \n"}):
            r = juiz.julgar_fechado({}, vazio, CONJUNTO, MEDICAO, lambda p: chamado.append(1))
            self.assertEqual((r["estado"], r["rodada_limpa"]), ("reprovado", False))
            self.assertEqual(r["motivos"][0]["lado"], "construcao")
            self.assertTrue(r["motivos"][0]["motivo"].startswith("reprovada_na_porteira"))
        self.assertEqual(chamado, [])

    def test_conjunto_escondido_vazio_reprova(self):
        for vazio in ([], None):
            r = juiz.julgar_fechado({}, CONSTRUCAO, vazio, MEDICAO, julgador("OK"))
            self.assertEqual((r["estado"], r["rodada_limpa"]), ("reprovado", False))
            self.assertEqual(r["motivos"][0]["lado"], "conjunto_escondido")

    def test_medicao_ausente_e_sem_prova_nomeado_nunca_limpa_nem_falha(self):
        for ausente in (None, {}):
            r = juiz.julgar_fechado({}, CONSTRUCAO, CONJUNTO, ausente, julgador("OK"))
            self.assertEqual((r["estado"], r["rodada_limpa"]), ("sem_prova", False))
            self.assertEqual(r["motivos"][0]["lado"], "medicao")

    def test_reprovacao_vale_mais_que_sem_prova(self):
        r = juiz.julgar_fechado({}, {}, CONJUNTO, None, julgador("OK"))
        self.assertEqual(r["estado"], "reprovado")

    def test_sentinela_bloqueada_reprova_e_nao_conclusiva_fica_sem_prova(self):
        self.assertEqual(juiz.julgar_fechado({}, CONSTRUCAO, CONJUNTO, MEDICAO, julgador("BLOQUEADO"))["estado"], "reprovado")
        for nao in ("NAO VERIFICADO", "RETRY", None):
            r = juiz.julgar_fechado({}, CONSTRUCAO, CONJUNTO, MEDICAO, julgador(nao))
            self.assertEqual((r["estado"], r["rodada_limpa"]), ("sem_prova", False))


def b64(dados):
    return {"content": base64.b64encode(json.dumps(dados).encode()).decode()}


class TestOrcamentoNoCaoDeGuarda(unittest.TestCase):
    SEMENTE = {"variaveis": {"teto_tokens": 1000, "teto_custo_usd": 10}}

    def fechamento(self, total, estado="ok"):
        return {"fechamento": {"estado_medicao": estado, "motivo": None, "fichas_entrada": total, "fichas_saida": 0,
                               "fichas_total": total, "chamadas": 1, "tempo_segundos": 1.0, "custo_usd": 0.0,
                               "fontes": ["governanta"], "declaracoes": 1, "ausentes": 0}}

    def test_dentro_do_teto_aprova(self):
        r = watchdog.avaliar_orcamento(self.fechamento(500), self.SEMENTE)
        self.assertEqual((r["decisao"], r["motivos"], r["corta_vigia_tempo"]), ("aprovado", [], False))

    def test_teto_estourado_corta_com_motivo_nomeado(self):
        r = watchdog.avaliar_orcamento(self.fechamento(1500), self.SEMENTE)
        self.assertEqual((r["decisao"], r["motivos"]), ("corte", ["teto_palavras_estourado"]))
        self.assertFalse(r["corta_vigia_tempo"])

    def test_medicao_ausente_e_alerta_sem_cortar_a_vigia_de_tempo(self):
        for sem in (None, {}, {"fechamento": None}):
            r = watchdog.avaliar_orcamento(sem, self.SEMENTE)
            self.assertEqual(r["decisao"], "alerta")
            self.assertTrue(r["motivos"][0].startswith("medicao_ausente"))
            self.assertFalse(r["corta_vigia_tempo"])
        r = watchdog.avaliar_orcamento(self.fechamento(10, "medicao_ausente"), self.SEMENTE)
        self.assertEqual(r["decisao"], "alerta")

    def test_semente_sem_teto_e_alerta_nomeado(self):
        self.assertEqual(watchdog.avaliar_orcamento(self.fechamento(10), {})["motivos"][0].split(":")[0], "teto_nao_declarado")

    def rodar_main(self, orcamento, tmp_semente=None):
        postados = []
        arquivos = {
            watchdog.STATE_FILE_PATH: b64({"estado": "aguardando_ataque_claude"}),
            watchdog.ARQUIVO_ORCAMENTO: b64(orcamento) if orcamento is not None else {"_error": "HTTP 404"},
            watchdog.ARQUIVO_SEMENTE: b64(self.SEMENTE),
        }

        def gh(metodo, caminho, corpo=None):
            if metodo == "POST":
                postados.append(caminho)
                return {"_ok": True}
            if caminho.startswith("/actions/runs"):
                return {"workflow_runs": []}
            if caminho.startswith("/git/ref"):
                return {"object": {"sha": "abc"}}
            for arquivo, resposta in arquivos.items():
                if "/contents/" + arquivo in caminho:
                    return resposta
            return {"_error": "HTTP 404"}

        original = watchdog.gh
        watchdog.gh = gh
        try:
            codigo = watchdog.main()
        finally:
            watchdog.gh = original
        return codigo, postados

    def test_main_com_orcamento_estourado_nao_redispara(self):
        codigo, postados = self.rodar_main(self.fechamento(5000))
        self.assertEqual((codigo, postados), (0, []))

    def test_main_com_orcamento_ok_ou_ausente_redispara(self):
        for orcamento in (self.fechamento(10), None):
            codigo, postados = self.rodar_main(orcamento)
            self.assertEqual(codigo, 0)
            self.assertEqual(len(postados), 1)
            self.assertIn("claude-ataca.yml/dispatches", postados[0])


class TestSegurancaNaEscrita(unittest.TestCase):
    def segredo(self):
        return "AK" + "IA" + "IOSFODNN7" + "EXAMPLE"

    def test_achado_recusa_com_arquivo_tipo_e_linha_sem_o_valor(self):
        valor = self.segredo()
        corpo = json.dumps({"arquivos": {"prototipo/x.py": "a = 1\nchave = '%s'\n" % valor}, "resultado": {}})
        with self.assertRaises(governanta.ErroGovernanta) as c:
            governanta.interpretar_resposta(corpo)
        msg = str(c.exception)
        self.assertIn("prototipo/x.py", msg)
        self.assertIn("chave_acesso_provedor", msg)
        self.assertIn("linha 2", msg)
        self.assertNotIn(valor, msg)

    def test_codigo_limpo_e_leitura_de_ambiente_passam(self):
        codigo = "import os\nchave = os.environ['CHAVE_X']\ntoken = os.environ.get('T')\nmax_tokens = 5\n"
        arquivos, _ = governanta.interpretar_resposta(json.dumps({"arquivos": {"prototipo/ok.py": codigo}, "resultado": {}}))
        self.assertEqual(list(arquivos), ["prototipo/ok.py"])

    def test_registro_da_escrita_recusa_segredo_no_resultado_e_nao_grava(self):
        valor = self.segredo()
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            with self.assertRaises(governanta.ErroGovernanta) as c:
                governanta.gravar_resultado_e_registrar("t1", {}, {"construido": ["x"], "testes": "ok " + valor},
                                                       "m", True, "saida", raiz=raiz)
            self.assertNotIn(valor, str(c.exception))
            self.assertIn("resultado", str(c.exception))
            self.assertFalse((raiz / "prototipo/rodadas/resultado-muse-t1.json").exists())


class TestPonteNoPlano(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.raiz = Path(self._t.name)
        (self.raiz / "prototipo/dados").mkdir(parents=True)
        (self.raiz / "prototipo/rodadas").mkdir(parents=True)
        self.pacote = {"tarefa": "rodada-z", "dados": {"escapes": {"E1": "prototipo/novo.py:1 falha"}},
                       "instrucoes": "corrigir cache do juiz sem repeticao"}

    def indice(self, fichas):
        (self.raiz / "prototipo/dados/fichas.json").write_text(json.dumps(fichas), encoding="utf-8")

    def test_plano_cita_fichas_da_ponte_na_ordem_fechada(self):
        self.indice([
            {"id": "F-livre", "problema": "corrigir cache do juiz sem repeticao", "licenca": "livre"},
            {"id": "F-provada", "problema": "corrigir cache do juiz sem repeticao", "licenca": "proprietaria", "usos_provados": 2},
            {"id": "F-longe", "problema": "pintar paredes de azul", "licenca": "livre"}])
        fichas = governanta.fichas_da_biblioteca(self.pacote["instrucoes"], raiz=self.raiz)
        self.assertEqual([f["id"] for f in fichas][:2], ["F-provada", "F-livre"])
        plano, recusas = governanta.planejar(self.pacote, raiz=self.raiz)
        self.assertEqual(recusas, [])
        self.assertEqual(plano["fichas"], sorted(f["id"] for f in fichas))
        self.assertEqual(plano["lacunas"], [])

    def test_lacuna_declarada_quando_nenhuma_ficha_cobre(self):
        self.indice([{"id": "F-longe", "problema": "pintar paredes de azul", "licenca": "livre"}])
        plano, _ = governanta.planejar(self.pacote, raiz=self.raiz)
        self.assertEqual(plano["fichas"], [])
        self.assertEqual(plano["lacunas"][0]["motivo"], "nenhuma_ficha_cobre")
        self.assertIsNone(governanta.emprestar_do_plano(plano, "rodada-z", raiz=self.raiz))

    def test_emprestimo_com_devolucao_por_evidencia_e_bloqueio_do_segundo(self):
        self.indice([{"id": "F1", "problema": "corrigir cache do juiz sem repeticao", "licenca": "livre"}])
        plano, _ = governanta.planejar(self.pacote, raiz=self.raiz)
        registro = governanta.emprestar_do_plano(plano, "rodada-z", raiz=self.raiz)
        self.assertEqual(registro["historico"][0]["estado"], "aberto")
        with self.assertRaises(Exception) as c:
            governanta.emprestar_do_plano(plano, "rodada-w", raiz=self.raiz)
        self.assertEqual(type(c.exception).__name__, "FichaJaEmprestada")
        governanta.devolver_do_plano(registro, plano, "rodada-z", False, raiz=self.raiz)
        gravado = json.loads((self.raiz / governanta.ARQUIVO_EMPRESTIMOS).read_text(encoding="utf-8"))
        entrada = gravado["historico"][0]
        self.assertEqual(entrada["estado"], "fechado")
        self.assertEqual(entrada["resultado"], "falhou")
        self.assertIn("rodada-z", json.dumps(entrada))
        self.assertTrue(governanta.emprestar_do_plano(plano, "rodada-w", raiz=self.raiz))
        self.assertEqual(len(json.loads((self.raiz / governanta.ARQUIVO_EMPRESTIMOS).read_text(encoding="utf-8"))["historico"]), 2)


class TestOrcamentoNaExecutora(unittest.TestCase):
    def test_declaracao_na_origem_e_fechamento_unico(self):
        medicao = {}
        governanta._medir(medicao, [{"content": "uma duas tres"}], "quatro cinco")
        governanta._medir(medicao, [{"content": "x"}], "y z")
        f = governanta.declarar_orcamento(medicao, 3.5)
        self.assertEqual((f["estado_medicao"], f["fichas_entrada"], f["fichas_saida"], f["chamadas"]), ("ok", 4, 4, 2))
        self.assertEqual(f["fontes"], ["governanta"])

    def test_medicao_ausente_nunca_vira_zero(self):
        f = governanta.declarar_orcamento({}, 1.0)
        self.assertEqual(f["estado_medicao"], "medicao_ausente")
        self.assertIsNone(f["fichas_total"])

    def test_orcamento_escrito_e_lido_pelo_vigia(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            governanta.escrever_orcamento(governanta.declarar_orcamento({"chamadas": 1, "fichas_entrada": 5000, "fichas_saida": 10}, 2), raiz=raiz)
            dados = json.loads((raiz / governanta.ARQUIVO_ORCAMENTO).read_text(encoding="utf-8"))
            r = watchdog.avaliar_orcamento(dados, {"variaveis": {"teto_tokens": 1000, "teto_custo_usd": 10}})
            self.assertEqual(r["decisao"], "corte")


class TestImpedimentoDoEmpurrao(unittest.TestCase):
    def test_testes_reprovados_nao_deixam_codigo_no_ramo(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            novo = raiz / "prototipo/novo.py"
            novo.parent.mkdir(parents=True)
            novo.write_text("x = 1\n", encoding="utf-8")
            tocado = raiz / "prototipo/antigo.py"
            tocado.write_text("alterado\n", encoding="utf-8")
            chamadas = []

            def executar(comando, **kw):
                chamadas.append(comando)

                class P:
                    returncode = 0 if "antigo.py" in comando[-1] and comando[1] == "ls-files" else 1
                    stdout = stderr = ""
                return P()

            governanta.desfazer_arquivos({"prototipo/novo.py": "x", "prototipo/antigo.py": "y"}, raiz=raiz, executar=executar)
            self.assertFalse(novo.exists())
            self.assertTrue(tocado.exists())
            self.assertIn(["git", "checkout", "--", "prototipo/antigo.py"], chamadas)


class TestPreparacaoNoJulgarBase(unittest.TestCase):
    CABECA = "a" * 40

    def test_produz_e_restaura_a_preparacao_com_o_produtor_padrao(self):
        preparar = carregar("preparar_lig", "prototipo/preparar_cache_juiz.py")
        sys.path.insert(0, str(RAIZ / "prototipo"))
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "arq" / "sub").mkdir(parents=True)
            (raiz / "arq" / "a.py").write_text("x = 1\n", encoding="utf-8")
            (raiz / "arq" / "sub" / "b.py").write_text("y = 2\n", encoding="utf-8")
            arquivos = preparar._arquivos_da_pasta(raiz / "arq")
            alvo = preparar.preparar(self.CABECA, raiz / "prep", arquivos=arquivos)
            self.assertTrue(alvo.is_file())
            conteudo = preparar.restaurar(self.CABECA, raiz / "prep")
            self.assertEqual(sorted(conteudo["arquivos_b64"]), ["a.py", "sub/b.py"])
            with self.assertRaises(preparar.PreparacaoJaExiste):
                preparar.preparar(self.CABECA, raiz / "prep", arquivos=arquivos)

    def test_preparacao_adulterada_nao_restaura(self):
        preparar = carregar("preparar_lig2", "prototipo/preparar_cache_juiz.py")
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            alvo = preparar.preparar(self.CABECA, raiz / "prep", arquivos={"a.py": b"x = 1\n"})
            dados = json.loads(alvo.read_text(encoding="utf-8"))
            dados["conteudo"]["arquivos_b64"]["a.py"] = "eCA9IDk5OQo="
            alvo.write_text(json.dumps(dados), encoding="utf-8")
            with self.assertRaises(preparar.PreparacaoErro):
                preparar.restaurar(self.CABECA, raiz / "prep")

    def test_fluxo_usa_o_modulo_que_existe_e_nao_cita_nome_antigo_de_escopo(self):
        fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
        self.assertIn("preparar_cache_juiz.py preparar", fluxo)
        self.assertTrue((RAIZ / "prototipo" / "preparacao_compartilhada.py").is_file())
        antigo = "escopo_positivo" + "_plano"
        for caminho in list((RAIZ / "prototipo").glob("*.py")) + list((RAIZ / "testes").glob("*.py")) + list((RAIZ / "gift_fusion").glob("*.py")):
            if caminho.name == "test_ligacoes_conjunto.py":
                continue
            self.assertNotIn(antigo, caminho.read_text(encoding="utf-8"), caminho.name)


class TestLinhaDeComandoComConjunto(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        antes = os.getcwd()
        self.addCleanup(os.chdir, antes)  # roda antes da limpeza da pasta (ordem inversa)

    def montar(self, t):
        from gift_fusion import cli, conjunto_escondido as cj
        os.chdir(t)
        pasta = Path("minha")
        cli.main(["nova-ideia", "minha", "ideia"])
        (pasta / "ciclo").mkdir()
        (pasta / "ciclo" / "construtor.py").write_text(
            "def construir(contexto):\n    return {'arquivos': {'saida.txt': 'ok\\n'}}\n", encoding="utf-8")
        (pasta / "ciclo" / "julgador.py").write_text(
            "def julgar(entrada):\n    return {'resultados': {'c1': True}, 'falhas': []}\n", encoding="utf-8")
        (pasta / "escopo.json").write_text(json.dumps({"arquivos": ["saida.txt"], "criterio_aceitacao": "gera saida"}), encoding="utf-8")
        return cli, cj, pasta

    def chamar(self, cli, *args):
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            codigo = cli.main(list(args))
        return codigo, out.getvalue(), err.getvalue()

    def test_aceita_conjunto_fora_da_ideia_e_registra_o_veredito(self):
        t = self._t.name
        cli, cj, pasta = self.montar(t)
        imp = cj.criar_conjunto(Path("guarda") / "c.json", [{"id": "c1", "criterio_aprovacao": "ok"}], pasta_ideia=pasta)
        codigo, out, err = self.chamar(cli, "rodada", "minha", "--conjunto", "guarda/c.json", "--impressao", imp)
        self.assertEqual((codigo, err), (0, ""))
        self.assertIn("fechada: aprovado", out)
        estado = json.loads((pasta / "estado.json").read_text(encoding="utf-8"))
        self.assertEqual(estado["rodadas"][-1]["conjunto_escondido"]["veredito"], "aprovado")

    def test_recusa_conjunto_dentro_da_pasta_da_ideia(self):
        t = self._t.name
        cli, cj, pasta = self.montar(t)
        destino = pasta / "dentro" / "c.json"
        destino.parent.mkdir()
        destino.write_text("{}", encoding="utf-8")
        codigo, _, err = self.chamar(cli, "rodada", "minha", "--conjunto", str(destino))
        self.assertNotEqual(codigo, 0)
        self.assertIn("dentro da pasta da ideia", err)
        estado = json.loads((pasta / "estado.json").read_text(encoding="utf-8"))
        self.assertEqual(estado["rodadas"], [])

    def test_sem_conjunto_na_linha_fecha_sem_prova_conjunto_ausente(self):
        t = self._t.name
        cli, cj, pasta = self.montar(t)
        codigo, out, _ = self.chamar(cli, "rodada", "minha")
        self.assertEqual(codigo, 0)
        self.assertIn("fechada: sem_prova", out)
        estado = json.loads((pasta / "estado.json").read_text(encoding="utf-8"))
        self.assertEqual(estado["rodadas"][-1]["motivos"][0]["motivo"], "conjunto_ausente")

    def test_opcao_desconhecida_recusa_com_uso(self):
        t = self._t.name
        cli, cj, pasta = self.montar(t)
        codigo, _, err = self.chamar(cli, "rodada", "minha", "--outra", "x")
        self.assertEqual(codigo, 2)
        self.assertIn("Uso:", err)


class TestMotorEConjuntoNoEnsaio(unittest.TestCase):
    def test_ensaio_de_ponta_a_ponta_confere_sem_divergencia(self):
        ensaio = carregar("ensaio_lig", "prototipo/ensaio_ponta_a_ponta.py")
        with tempfile.TemporaryDirectory() as t:
            ensaio.montar_ensaio(t + "/e")
            relatorio = ensaio.rodar_ensaio(t + "/e")
        self.assertEqual([r["veredito"] for r in relatorio["rodadas"]], ["aprovado", "reprovado", "sem_prova"])
        self.assertEqual(relatorio["rodadas"][0]["conjunto"], "aprovado")
        self.assertEqual(ensaio.conferir_ensaio(relatorio), [])

    def test_copias_do_pacote_iguais_as_confrontadas(self):
        for nome in ("escopo_positivo", "porteira_vazio", "custo_guardrail", "seguranca_enxuta", "biblioteca_ponte", "conjunto_escondido"):
            self.assertEqual((RAIZ / "prototipo" / f"{nome}.py").read_bytes(), (RAIZ / "gift_fusion" / f"{nome}.py").read_bytes(), nome)


if __name__ == "__main__":
    unittest.main()
