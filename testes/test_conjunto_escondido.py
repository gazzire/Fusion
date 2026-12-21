import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("conjunto_escondido", RAIZ / "prototipo" / "conjunto_escondido.py")
ce = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ce)

MARCA = "CONTEUDO-SECRETO-DO-CASO"
CASOS = [
    {"id": "c1", "criterio_aprovacao": "saida confere", "entrada": MARCA, "esperado": 1},
    {"id": "c2", "criterio_aprovacao": "sem erro", "entrada": "x", "esperado": 2},
]


def rodada(veredito="aprovado", conjunto="aprovado"):
    r = {"veredito": veredito, "limpa": veredito == "aprovado"}
    if conjunto is not None:
        r["conjunto_escondido"] = {"veredito": conjunto}
    return r


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.arquivo = self.raiz / "guarda" / "conjunto.json"

    def criar(self, casos=CASOS, **kw):
        return ce.criar_conjunto(self.arquivo, casos, **kw)

    def sem_marca(self, excecao):
        self.assertFalse(MARCA in str(excecao))
        self.assertFalse(MARCA in repr(excecao))


class TestCriarELer(Base):
    def test_conjunto_valido_grava_e_le_de_volta(self):
        impressao = self.criar()
        self.assertEqual(len(impressao), 64)
        self.assertEqual(ce.ler_conjunto(self.arquivo), CASOS)
        self.assertEqual(ce.ler_conjunto(self.arquivo, impressao), CASOS)

    def test_conjunto_vazio_recusa(self):
        for vazio in ([], None, "x", {}):
            with self.assertRaises((ce.ConjuntoVazio, ce.ConjuntoInvalido)):
                self.criar(vazio)
        with self.assertRaises(ce.ConjuntoVazio):
            self.criar([])
        self.assertFalse(self.arquivo.exists())

    def test_caso_sem_identificador_recusa(self):
        for ident in (None, "", "  ", 5):
            with self.assertRaises(ce.CasoSemIdentificador):
                self.criar([{"id": ident, "criterio_aprovacao": "x"}])

    def test_caso_sem_criterio_recusa(self):
        with self.assertRaises(ce.CasoSemCriterio):
            self.criar([{"id": "c1"}])

    def test_caso_que_nao_e_objeto_recusa(self):
        with self.assertRaises(ce.CasoInvalido):
            self.criar(["c1"])
        with self.assertRaises(ce.CasoInvalido):
            self.criar([{"id": "c1", "criterio_aprovacao": "x", "n": float("nan")}])

    def test_identificador_repetido_recusa_sem_expor_conteudo(self):
        with self.assertRaises(ce.IdentificadorRepetido) as ctx:
            self.criar(CASOS + [dict(CASOS[0])])
        self.assertIn("c1", str(ctx.exception))
        self.sem_marca(ctx.exception)

    def test_caminho_dentro_da_pasta_da_ideia_recusa(self):
        ideia = self.raiz / "ideia"
        ideia.mkdir()
        with self.assertRaises(ce.CaminhoDentroDaIdeia):
            ce.criar_conjunto(ideia / "construcao" / "conjunto.json", CASOS, pasta_ideia=ideia)
        self.assertFalse((ideia / "construcao").exists())
        self.assertTrue(self.criar(pasta_ideia=ideia))

    def test_conjunto_nao_e_sobrescrito(self):
        self.criar()
        antes = self.arquivo.read_bytes()
        with self.assertRaises(ce.ConjuntoJaExiste):
            self.criar([{"id": "novo", "criterio_aprovacao": "x"}])
        self.assertEqual(self.arquivo.read_bytes(), antes)

    def test_conjunto_ausente_e_ilegivel_recusam(self):
        with self.assertRaises(ce.ConjuntoAusente):
            ce.ler_conjunto(self.raiz / "nao-existe.json")
        with self.assertRaises(ce.ConjuntoAusente):
            ce.ler_conjunto("")
        self.criar()
        self.arquivo.write_text("{nao e json", encoding="utf-8")
        with self.assertRaises(ce.ConjuntoIlegivel):
            ce.ler_conjunto(self.arquivo)
        self.arquivo.write_text(json.dumps({"casos": []}), encoding="utf-8")
        with self.assertRaises(ce.ConjuntoIlegivel):
            ce.ler_conjunto(self.arquivo)

    def test_conteudo_alterado_recusa_na_leitura_sem_expor_conteudo(self):
        self.criar()
        dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
        dados["casos"][1]["esperado"] = 999
        self.arquivo.write_text(json.dumps(dados), encoding="utf-8")
        with self.assertRaises(ce.ConjuntoAlterado) as ctx:
            ce.ler_conjunto(self.arquivo)
        self.sem_marca(ctx.exception)

    def test_conjunto_trocado_por_outro_consistente_recusa_com_impressao_esperada(self):
        impressao = self.criar()
        self.arquivo.unlink()
        ce.criar_conjunto(self.arquivo, [{"id": "outro", "criterio_aprovacao": "x"}])
        self.assertTrue(ce.ler_conjunto(self.arquivo))
        with self.assertRaises(ce.ConjuntoAlterado):
            ce.ler_conjunto(self.arquivo, impressao)

    def test_leitura_devolve_copia(self):
        self.criar()
        lidos = ce.ler_conjunto(self.arquivo)
        lidos[0]["esperado"] = 42
        self.assertEqual(ce.ler_conjunto(self.arquivo)[0]["esperado"], 1)


class TestJulgar(unittest.TestCase):
    def test_todos_aprovados_aprova(self):
        r = ce.julgar_com_conjunto(CASOS, {"c1": True, "c2": True})
        self.assertEqual((r["veredito"], r["total"], r["aprovados"], r["falhas"]), ("aprovado", 2, 2, []))

    def test_caso_sem_resultado_reprova_com_falha_nomeada(self):
        for resultados in ({"c1": True}, {"c1": True, "c2": None}):
            r = ce.julgar_com_conjunto(CASOS, resultados)
            self.assertEqual(r["veredito"], "reprovado")
            self.assertEqual(r["falhas"], [{"id": "c2", "motivo": "sem_resultado"}])

    def test_caso_reprovado_reprova(self):
        r = ce.julgar_com_conjunto(CASOS, {"c1": True, "c2": False})
        self.assertEqual((r["veredito"], r["falhas"]), ("reprovado", [{"id": "c2", "motivo": "caso_reprovado"}]))

    def test_resultado_de_tipo_errado_nunca_aprova(self):
        for ruim in ("aprovado", 1, "True", [], {}):
            r = ce.julgar_com_conjunto(CASOS, {"c1": True, "c2": ruim})
            self.assertEqual(r["veredito"], "reprovado")
            self.assertEqual(r["falhas"][0]["motivo"], "resultado_invalido")

    def test_resultado_sem_caso_reprova(self):
        r = ce.julgar_com_conjunto(CASOS, {"c1": True, "c2": True, "fantasma": True})
        self.assertEqual((r["veredito"], r["falhas"]), ("reprovado", [{"id": "fantasma", "motivo": "resultado_sem_caso"}]))

    def test_conjunto_vazio_reprova(self):
        r = ce.julgar_com_conjunto([], {})
        self.assertEqual((r["veredito"], r["total"]), ("reprovado", 0))
        self.assertEqual(r["falhas"][0]["motivo"], "conjunto_vazio")
        self.assertEqual(ce.julgar_com_conjunto([], {"c1": True})["veredito"], "reprovado")

    def test_entrada_invalida_recusa(self):
        with self.assertRaises(ce.ConjuntoInvalido):
            ce.julgar_com_conjunto(None, {})
        with self.assertRaises(ce.ConjuntoInvalido):
            ce.julgar_com_conjunto(CASOS, [True])
        with self.assertRaises(ce.CasoSemIdentificador):
            ce.julgar_com_conjunto([{"criterio_aprovacao": "x"}], {})

    def test_falhas_nunca_carregam_o_conteudo_dos_casos(self):
        r = ce.julgar_com_conjunto(CASOS, {"c1": False})
        self.assertFalse(MARCA in json.dumps(r))


class TestPronto(unittest.TestCase):
    def estado(self, rodadas, limpas):
        return {"rodadas": rodadas, "limpas_seguidas": limpas}

    def test_duas_limpas_seguidas_com_conjunto_limpo_declara_pronto(self):
        e = self.estado([rodada(), rodada()], 2)
        self.assertIs(ce.declarar_pronto(e), True)
        self.assertEqual(ce.avaliar_pronto(e), {"pronto": True, "motivo": None})

    def test_uma_limpa_so_nao_declara_pronto(self):
        for rodadas, limpas in (([rodada()], 1), ([], 0)):
            e = self.estado(rodadas, limpas)
            self.assertIs(ce.declarar_pronto(e), False)
            self.assertEqual(ce.avaliar_pronto(e)["motivo"], "menos_de_duas_rodadas")

    def test_conjunto_sujo_na_ultima_rodada_nao_declara_pronto(self):
        e = self.estado([rodada(), rodada(conjunto="reprovado")], 2)
        self.assertIs(ce.declarar_pronto(e), False)
        self.assertEqual(ce.avaliar_pronto(e)["motivo"], "conjunto_escondido_sujo_na_ultima_rodada")

    def test_conjunto_ausente_na_ultima_rodada_nao_declara_pronto(self):
        e = self.estado([rodada(), rodada(conjunto=None)], 2)
        self.assertEqual(ce.avaliar_pronto(e)["motivo"], "conjunto_escondido_ausente_na_ultima_rodada")

    def test_nao_seguidas_nao_declara_pronto(self):
        e = self.estado([rodada(), rodada("reprovado"), rodada()], 1)
        self.assertEqual(ce.avaliar_pronto(e)["motivo"], "penultima_rodada_nao_limpa")
        e = self.estado([rodada(), rodada("sem_prova")], 1)
        self.assertEqual(ce.avaliar_pronto(e)["motivo"], "ultima_rodada_nao_limpa")

    def test_contador_inconsistente_nao_declara_pronto(self):
        e = self.estado([rodada(), rodada()], 1)
        self.assertEqual(ce.avaliar_pronto(e)["motivo"], "limpas_seguidas_menor_que_dois")

    def test_estado_invalido_recusa(self):
        for ruim in (None, {}, {"rodadas": "x", "limpas_seguidas": 0}, {"rodadas": [], "limpas_seguidas": True},
                     {"rodadas": ["r"], "limpas_seguidas": 1}):
            with self.assertRaises(ce.EstadoInvalido):
                ce.declarar_pronto(ruim)


class TestHigiene(unittest.TestCase):
    def test_nenhum_caminho_pessoal(self):
        proibidos = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/", ".cla" + "ude"]
        for caminho in (RAIZ / "prototipo" / "conjunto_escondido.py", Path(__file__)):
            texto = caminho.read_text(encoding="utf-8")
            for p in proibidos:
                self.assertNotIn(p, texto, caminho.name)


if __name__ == "__main__":
    unittest.main()
