import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ensaio_ponta_a_ponta", RAIZ / "prototipo" / "ensaio_ponta_a_ponta.py")
en = importlib.util.module_from_spec(spec)
spec.loader.exec_module(en)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pasta = Path(self._tmp.name) / "ensaio"
        self.montagem = en.montar_ensaio(self.pasta)
        self.relatorio = en.rodar_ensaio(self.pasta)


class TestEnsaio(Base):
    def test_o_ensaio_roda_as_tres_rodadas_e_confere_limpo(self):
        self.assertEqual([r["veredito"] for r in self.relatorio["rodadas"]], ["aprovado", "reprovado", "sem_prova"])
        self.assertEqual(en.conferir_ensaio(self.relatorio), [])
        self.assertTrue(en.ensaio_aprovado(self.relatorio))

    def test_rodada_limpa_grava_aprovado_com_prova(self):
        r1 = self.relatorio["rodadas"][0]
        self.assertEqual((r1["veredito"], r1["limpa"], r1["conjunto"], r1["orcamento"]), ("aprovado", True, "aprovado", "aprovado"))
        self.assertTrue(r1["prova"]["arquivos"])
        self.assertTrue(all(len(h) == 64 for h in r1["prova"]["arquivos"].values()))
        estado = en.motor.ler_estado(self.pasta / "ideia")
        self.assertEqual(estado["rodadas"][0]["veredito"], "aprovado")
        self.assertEqual(estado["rodadas"][0]["prova"]["arquivos"], r1["prova"]["arquivos"])
        self.assertTrue((self.pasta / "ideia" / "construcao" / "gift_fusion" / "porteira_vazio.py").is_file())

    def test_rodada_vazia_reprova_na_porteira(self):
        r2 = self.relatorio["rodadas"][1]
        self.assertEqual((r2["veredito"], r2["limpa"], r2["motivos"]), ("reprovado", False, ["reprovada_na_porteira"]))

    def test_rodada_nao_interpretavel_grava_sem_prova(self):
        r3 = self.relatorio["rodadas"][2]
        self.assertEqual((r3["veredito"], r3["limpa"], r3["motivos"]), ("sem_prova", False, ["construcao_nao_interpretavel"]))
        self.assertEqual(self.relatorio["limpas_seguidas"], 0)
        self.assertEqual(self.relatorio["pronto"], {"pronto": False, "motivo": "ultima_rodada_nao_limpa"})

    def test_conjunto_escondido_fica_fora_da_pasta_da_ideia(self):
        conjunto = (self.pasta / self.montagem["conjunto"]).resolve()
        self.assertTrue(conjunto.is_file())
        with self.assertRaises(ValueError):
            conjunto.relative_to((self.pasta / "ideia").resolve())
        self.assertTrue(self.relatorio["conjunto"]["fora_da_ideia"])
        self.assertFalse(self.relatorio["construtor_viu_conjunto"])
        self.assertFalse(en.MARCA_CASOS in "".join(p.read_text(encoding="utf-8", errors="ignore")
                                                  for p in (self.pasta / "ideia").rglob("*") if p.is_file()))

    def test_plano_cita_so_fichas_devolvidas_e_simbolos_reais(self):
        self.assertEqual(self.relatorio["plano"]["recusas"], [])
        self.assertIn("FE-1", self.relatorio["plano"]["fichas"])
        self.assertEqual(self.relatorio["plano"]["lacunas"], [])

    def test_emprestimos_todos_devolvidos(self):
        self.assertGreaterEqual(self.relatorio["emprestimos"]["total"], 3)
        self.assertEqual(self.relatorio["emprestimos"]["abertos"], 0)

    def test_ensaio_escreve_somente_na_pasta_de_ensaio(self):
        filhos = sorted(p.name for p in self.pasta.iterdir())
        self.assertEqual(filhos, ["biblioteca", "ensaio.json", "guarda", "ideia", "pacote"])

    def test_falsos_declarados_no_relatorio_e_no_codigo(self):
        self.assertEqual(self.relatorio["falsos"], list(en.FALSOS))
        for nome in en.FALSOS:
            self.assertIn("FALSO", getattr(en, nome).__doc__)

    def test_relatorio_e_json_puro(self):
        self.assertEqual(json.loads(json.dumps(self.relatorio)), self.relatorio)

    def test_texto_do_relatorio_nomeia_o_que_passou_reprovou_e_ficou_sem_prova(self):
        texto = en.texto_relatorio(self.relatorio, en.conferir_ensaio(self.relatorio))
        for trecho in ("passou (rodada limpa)", "reprovou", "ficou sem prova", "O que o ensaio prova", "O que o ensaio não prova",
                       "falsos", "Nenhuma divergência"):
            self.assertIn(trecho, texto)


class TestConferencia(Base):
    def test_relatorio_adulterado_diverge(self):
        casos = []
        r = copy.deepcopy(self.relatorio)
        r["rodadas"][1]["veredito"] = "aprovado"
        casos.append(("vereditos", r))
        r = copy.deepcopy(self.relatorio)
        r["rodadas"][2]["limpa"] = True
        casos.append(("limpas", r))
        r = copy.deepcopy(self.relatorio)
        r["rodadas"][1]["motivos"] = ["outro"]
        casos.append(("motivos", r))
        r = copy.deepcopy(self.relatorio)
        r["construtor_viu_conjunto"] = True
        casos.append(("construtor_viu_conjunto", r))
        r = copy.deepcopy(self.relatorio)
        r["rodadas"][0]["prova"]["arquivos"] = {}
        casos.append(("rodada1.prova_arquivos_com_impressao", r))
        r = copy.deepcopy(self.relatorio)
        r["falsos"] = []
        casos.append(("falsos_declarados", r))
        r = copy.deepcopy(self.relatorio)
        r["plano"]["recusas"] = [{"recusa": "ficha_inexistente", "detalhe": "x"}]
        casos.append(("plano.recusas", r))
        for campo, adulterado in casos:
            campos = [d["campo"] for d in en.conferir_ensaio(adulterado)]
            self.assertIn(campo, campos, campo)
            self.assertFalse(en.ensaio_aprovado(adulterado), campo)

    def test_divergencia_aparece_no_texto_do_relatorio(self):
        r = copy.deepcopy(self.relatorio)
        r["limpas_seguidas"] = 5
        texto = en.texto_relatorio(r, en.conferir_ensaio(r))
        self.assertIn("Divergências", texto)
        self.assertNotIn("Nenhuma divergência", texto)

    def test_relatorio_invalido_recusa(self):
        for ruim in (None, {}, {"rodadas": "x"}, []):
            with self.assertRaises(en.RelatorioInvalido):
                en.conferir_ensaio(ruim)


class TestRecusas(unittest.TestCase):
    def test_pasta_invalida_recusa(self):
        for ruim in (None, "", "  ", 5):
            with self.assertRaises(en.EnsaioInvalido):
                en.montar_ensaio(ruim)
            with self.assertRaises(en.EnsaioInvalido):
                en.rodar_ensaio(ruim)

    def test_rodar_sem_montar_recusa(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(en.EnsaioNaoMontado):
                en.rodar_ensaio(t)

    def test_rodar_duas_vezes_recusa(self):
        with tempfile.TemporaryDirectory() as t:
            en.montar_ensaio(t + "/e")
            en.rodar_ensaio(t + "/e")
            with self.assertRaises(en.EnsaioJaRodado):
                en.rodar_ensaio(t + "/e")

    def test_montar_duas_vezes_na_mesma_pasta_recusa(self):
        with tempfile.TemporaryDirectory() as t:
            en.montar_ensaio(t + "/e")
            with self.assertRaises(en.motor.PastaJaTemEstado):
                en.montar_ensaio(t + "/e")

    def test_conjunto_adulterado_recusa_antes_de_rodar(self):
        with tempfile.TemporaryDirectory() as t:
            en.montar_ensaio(t + "/e")
            arquivo = Path(t) / "e" / "guarda" / "conjunto.json"
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            dados["casos"][0]["esperado"] = "aprovado"
            arquivo.write_text(json.dumps(dados), encoding="utf-8")
            with self.assertRaises(en.conjunto_mod.ConjuntoAlterado):
                en.rodar_ensaio(t + "/e")
            self.assertEqual(en.motor.ler_estado(Path(t) / "e" / "ideia")["rodadas"], [])


class TestHigiene(unittest.TestCase):
    def test_sem_rede_sem_chave_sem_caminho_pessoal(self):
        proibidos = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/", ".cla" + "ude"]
        for caminho in (RAIZ / "prototipo" / "ensaio_ponta_a_ponta.py", Path(__file__)):
            texto = caminho.read_text(encoding="utf-8")
            for p in proibidos:
                self.assertNotIn(p, texto, caminho.name)
            for modulo in ("socket", "urllib", "http.client", "requests"):
                self.assertNotIn(f"import {modulo}", texto, caminho.name)


if __name__ == "__main__":
    unittest.main()
