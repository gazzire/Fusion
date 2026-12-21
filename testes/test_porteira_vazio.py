import importlib.util
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("porteira_vazio", RAIZ / "prototipo" / "porteira_vazio.py")
pv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pv)

CONSTRUCAO = {"prototipo/a.py": "x = 1\n"}
CONJUNTO = [{"id": "c1", "criterio_aprovacao": "sai 0"}, {"id": "c2", "criterio_aprovacao": "sem erro"}]
MEDICAO = {"tempo_ms": 1200, "origem": "claude"}


class TestPorteiraVazio(unittest.TestCase):
    def test_construcao_vazia_ou_ausente_recusa(self):
        with self.assertRaises(pv.ConstrucaoVazia):
            pv.conferir_construcao({})
        with self.assertRaises(pv.ConstrucaoAusente):
            pv.conferir_construcao(None)
        with self.assertRaises(pv.TipoErrado):
            pv.conferir_construcao("a.py")

    def test_arquivo_vazio_ou_so_espacos_recusa(self):
        for c in ("", "   \n\t ", None, b"", b"  \n"):
            with self.assertRaises(pv.ArquivoVazio):
                pv.conferir_construcao({"a.py": c})
        with self.assertRaises(pv.ArquivoVazio):
            pv.conferir_construcao({"ok.py": "x", "a.py": "  "})

    def test_construcao_cheia_passa(self):
        self.assertTrue(pv.conferir_construcao(CONSTRUCAO))

    def test_conjunto_escondido_vazio_ou_ausente_recusa(self):
        with self.assertRaises(pv.ConjuntoVazio):
            pv.conferir_conjunto_escondido([])
        with self.assertRaises(pv.ConjuntoAusente):
            pv.conferir_conjunto_escondido(None)
        with self.assertRaises(pv.TipoErrado):
            pv.conferir_conjunto_escondido({"id": "c1"})

    def test_caso_sem_criterio_ou_sem_id_recusa(self):
        for crit in (None, "", "  "):
            with self.assertRaises(pv.CasoSemCriterio):
                pv.conferir_conjunto_escondido([{"id": "c1", "criterio_aprovacao": crit}])
        with self.assertRaises(pv.CasoSemCriterio):
            pv.conferir_conjunto_escondido([{"id": "c1"}])
        for ident in (None, "", " "):
            with self.assertRaises(pv.CasoSemIdentificador):
                pv.conferir_conjunto_escondido([{"id": ident, "criterio_aprovacao": "x"}])
        with self.assertRaises(pv.CasoSemCriterio):
            pv.conferir_conjunto_escondido(CONJUNTO + [{"id": "c3"}])

    def test_conjunto_cheio_passa(self):
        self.assertTrue(pv.conferir_conjunto_escondido(CONJUNTO))

    def test_medicao_ausente_recusa(self):
        with self.assertRaises(pv.MedicaoAusente):
            pv.conferir_medicao(None)
        with self.assertRaises(pv.MedicaoAusente):
            pv.conferir_medicao({})
        with self.assertRaises(pv.TipoErrado):
            pv.conferir_medicao([1200])

    def test_tempo_ausente_recusa(self):
        with self.assertRaises(pv.TempoAusente):
            pv.conferir_medicao({"origem": "claude"})

    def test_tempo_negativo_recusa(self):
        with self.assertRaises(pv.TempoNegativo):
            pv.conferir_medicao({"tempo_ms": -1, "origem": "claude"})

    def test_tempo_tipo_errado_recusa(self):
        for t in ("12", True, float("nan"), float("inf")):
            with self.assertRaises(pv.TipoErrado):
                pv.conferir_medicao({"tempo_ms": t, "origem": "claude"})

    def test_tempo_fracionario_recusa(self):
        for t in (1.5, 100.0, 0.1):
            with self.assertRaises(pv.TipoErrado):
                pv.conferir_medicao({"tempo_ms": t, "origem": "claude"})
        self.assertEqual(pv.veredito_da_porteira(CONSTRUCAO, CONJUNTO, {"tempo_ms": 1.5, "origem": "claude"})["estado"], "reprovado")

    def test_identificador_de_caso_repetido_recusa(self):
        repetido = CONJUNTO + [{"id": "c1", "criterio_aprovacao": "outro"}]
        with self.assertRaises(pv.CasoSemIdentificador) as ctx:
            pv.conferir_conjunto_escondido(repetido)
        self.assertIn("c1", str(ctx.exception))
        self.assertEqual(pv.veredito_da_porteira(CONSTRUCAO, repetido, MEDICAO)["estado"], "sem_prova")

    def test_origem_fora_da_lista_recusa(self):
        with self.assertRaises(pv.OrigemInvalida):
            pv.conferir_medicao({"tempo_ms": 5, "origem": "humano"})
        with self.assertRaises(pv.OrigemAusente):
            pv.conferir_medicao({"tempo_ms": 5})
        with self.assertRaises(pv.OrigemAusente):
            pv.conferir_medicao({"tempo_ms": 5, "origem": ""})

    def test_medicao_cheia_passa_com_cada_origem(self):
        for o in ("governanta", "gemini", "claude"):
            self.assertTrue(pv.conferir_medicao({"tempo_ms": 0, "origem": o}))

    def test_tres_lados_cheios_aprovam(self):
        v = pv.veredito_da_porteira(CONSTRUCAO, CONJUNTO, MEDICAO)
        self.assertEqual(v["estado"], "aprovado")
        self.assertEqual(v["motivos"], [])
        self.assertTrue(v["rodada_limpa"])

    def test_um_lado_vazio_devolve_sem_prova_com_motivo(self):
        casos = [
            ({}, CONJUNTO, MEDICAO, "construcao", "ConstrucaoVazia"),
            (CONSTRUCAO, [], MEDICAO, "conjunto_escondido", "ConjuntoVazio"),
            (CONSTRUCAO, CONJUNTO, None, "medicao", "MedicaoAusente"),
            (None, CONJUNTO, MEDICAO, "construcao", "ConstrucaoAusente"),
            ({"a.py": "  "}, CONJUNTO, MEDICAO, "construcao", "ArquivoVazio"),
        ]
        for c, j, m, lado, erro in casos:
            v = pv.veredito_da_porteira(c, j, m)
            self.assertEqual(v["estado"], "sem_prova", erro)
            self.assertEqual([(x["lado"], x["erro"]) for x in v["motivos"]], [(lado, erro)])

    def test_tudo_vazio_lista_os_tres_motivos(self):
        v = pv.veredito_da_porteira(None, None, None)
        self.assertEqual(v["estado"], "sem_prova")
        self.assertEqual([m["lado"] for m in v["motivos"]], ["construcao", "conjunto_escondido", "medicao"])

    def test_sem_prova_nao_e_aprovado_nem_reprovado_nem_rodada_limpa(self):
        v = pv.veredito_da_porteira({}, [], None)
        self.assertNotIn(v["estado"], ("aprovado", "reprovado"))
        self.assertFalse(v["rodada_limpa"])

    def test_vazio_domina_malformado(self):
        v = pv.veredito_da_porteira({}, CONJUNTO, {"tempo_ms": -5, "origem": "claude"})
        self.assertEqual(v["estado"], "sem_prova")

    def test_malformado_com_tres_lados_presentes_reprova(self):
        v = pv.veredito_da_porteira(CONSTRUCAO, CONJUNTO, {"tempo_ms": -5, "origem": "claude"})
        self.assertEqual(v["estado"], "reprovado")
        self.assertFalse(v["rodada_limpa"])
        v = pv.veredito_da_porteira(CONSTRUCAO, CONJUNTO, {"tempo_ms": 5, "origem": "humano"})
        self.assertEqual(v["estado"], "reprovado")

    def test_nunca_aprova_por_omissao(self):
        for args in [(None, None, None), ({}, {}, {}), ("", "", ""), (0, 0, 0), ([], [], [])]:
            self.assertNotEqual(pv.veredito_da_porteira(*args)["estado"], "aprovado")


if __name__ == "__main__":
    unittest.main()
