import importlib.util
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("custo_guardrail", RAIZ / "prototipo" / "custo_guardrail.py")
cg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cg)


def decl(fonte="claude", e=100, s=50, c=2, t=3.5, custo=None, grat="assinatura"):
    return cg.declarar_medicao(fonte, e, s, c, t, custo, grat)


class TestCustoGuardrail(unittest.TestCase):
    def test_declaracao_valida_passa(self):
        d = decl()
        self.assertEqual((d["fonte"], d["fichas_entrada"], d["custo_usd"], d["gratuidade"]), ("claude", 100, None, "assinatura"))
        self.assertEqual(decl(custo=0, grat="gratuito")["custo_usd"], 0.0)
        self.assertEqual(decl(custo=0.25, grat=None)["custo_usd"], 0.25)

    def test_fonte_fora_da_lista_recusa(self):
        for f in ("humano", "", None, 3):
            with self.assertRaises(cg.FonteInvalida):
                decl(fonte=f)

    def test_numero_negativo_recusa(self):
        for kw in ({"e": -1}, {"s": -1}, {"c": -1}):
            with self.assertRaises(cg.NumeroNegativo):
                decl(**kw)

    def test_tempo_negativo_recusa(self):
        with self.assertRaises(cg.NumeroNegativo):
            decl(t=-0.1)

    def test_custo_negativo_recusa(self):
        with self.assertRaises(cg.NumeroNegativo):
            decl(custo=-0.01, grat=None)

    def test_booleano_como_numero_recusa(self):
        for kw in ({"e": True}, {"s": False}, {"c": True}, {"t": True}, {"custo": True, "grat": None}):
            with self.assertRaises(cg.TipoErrado):
                decl(**kw)

    def test_tipo_errado_recusa(self):
        for kw in ({"e": "1"}, {"e": 1.5}, {"c": None}, {"t": "3"}, {"t": float("nan")}, {"custo": "1", "grat": None}):
            with self.assertRaises(cg.TipoErrado):
                decl(**kw)

    def test_chamadas_zero_recusa(self):
        with self.assertRaises(cg.TipoErrado):
            decl(c=0)
        with self.assertRaises(cg.TipoErrado):
            cg.fechar_rodada([dict(decl(), chamadas=0)])

    def test_custo_ausente_ou_zero_sem_gratuidade_recusa(self):
        with self.assertRaises(cg.CustoSemGratuidade):
            decl(custo=None, grat=None)
        with self.assertRaises(cg.CustoSemGratuidade):
            decl(custo=0, grat=None)

    def test_gratuidade_invalida_ou_contraditoria_recusa(self):
        with self.assertRaises(cg.GratuidadeInvalida):
            decl(grat="talvez")
        with self.assertRaises(cg.GratuidadeInvalida):
            decl(custo=1.0, grat="gratuito")

    def test_fechamento_soma_certo(self):
        f = cg.fechar_rodada([decl("claude", 100, 50, 2, 3.5), decl("gemini", 10, 5, 1, 1.5), decl("governanta", 1, 2, 3, 1.0, 0.5, None)])
        self.assertEqual(f["estado_medicao"], "ok")
        self.assertEqual((f["fichas_entrada"], f["fichas_saida"], f["fichas_total"], f["chamadas"]), (111, 57, 168, 6))
        self.assertAlmostEqual(f["tempo_segundos"], 6.0)
        self.assertAlmostEqual(f["custo_usd"], 0.5)
        self.assertEqual(f["fontes"], ["claude", "gemini", "governanta"])

    def test_lista_vazia_devolve_medicao_ausente_sem_zero(self):
        f = cg.fechar_rodada([])
        self.assertEqual(f["estado_medicao"], "medicao_ausente")
        self.assertTrue(f["motivo"])
        self.assertIsNone(f["fichas_total"])
        self.assertIsNone(f["custo_usd"])

    def test_fechamento_recusa_entrada_invalida(self):
        with self.assertRaises(cg.TipoErrado):
            cg.fechar_rodada(None)
        with self.assertRaises(cg.DeclaracaoInvalida):
            cg.fechar_rodada(["claude"])
        with self.assertRaises(cg.DeclaracaoInvalida):
            cg.fechar_rodada([{"fonte": "claude"}])
        with self.assertRaises(cg.NumeroNegativo):
            cg.fechar_rodada([dict(decl(), fichas_entrada=-5)])

    def test_declaracao_ausente_na_lista_vira_medicao_ausente(self):
        f = cg.fechar_rodada([decl(), None])
        self.assertEqual(f["estado_medicao"], "medicao_ausente")
        self.assertEqual(f["ausentes"], 1)
        self.assertEqual(f["fichas_total"], 150)

    def test_teto_de_palavras_estourado_corta_com_motivo(self):
        r = cg.conferir_teto(cg.fechar_rodada([decl(e=100, s=50)]), 100, 1.0)
        self.assertEqual(r["decisao"], "corte")
        self.assertEqual(r["motivos"][0]["motivo"], "teto_palavras_estourado")

    def test_no_teto_exato_aprova(self):
        self.assertEqual(cg.conferir_teto(cg.fechar_rodada([decl(e=100, s=50)]), 150, 1.0)["decisao"], "aprovado")

    def test_teto_de_custo_estourado_corta_com_motivo(self):
        f = cg.fechar_rodada([decl(custo=2.0, grat=None)])
        r = cg.conferir_teto(f, 1000, 1.0)
        self.assertEqual(r["decisao"], "corte")
        self.assertEqual(r["motivos"][0]["motivo"], "teto_custo_estourado")

    def test_custo_positivo_sem_teto_declarado_corta(self):
        r = cg.conferir_teto(cg.fechar_rodada([decl(custo=2.0, grat=None)]), 1000, None)
        self.assertEqual(r["motivos"][0]["motivo"], "custo_sem_teto_declarado")

    def test_gratuito_sem_teto_de_custo_aprova(self):
        self.assertEqual(cg.conferir_teto(cg.fechar_rodada([decl()]), 1000, None)["decisao"], "aprovado")

    def test_medicao_ausente_alerta_sem_aprovar_e_sem_cortar_vigia(self):
        r = cg.conferir_teto(cg.fechar_rodada([]), 1000, 1.0)
        self.assertEqual(r["decisao"], "alerta")
        self.assertNotEqual(r["decisao"], "aprovado")
        self.assertEqual(r["motivos"][0]["motivo"], "medicao_ausente")
        self.assertFalse(r["corta_vigia_tempo"])

    def test_parcial_estourado_corta_mesmo_com_ausencia(self):
        r = cg.conferir_teto(cg.fechar_rodada([decl(e=900, s=200), None]), 1000, None)
        self.assertEqual(r["decisao"], "corte")
        self.assertFalse(r["corta_vigia_tempo"])

    def test_corte_nunca_corta_vigia_de_tempo(self):
        r = cg.conferir_teto(cg.fechar_rodada([decl(e=9999)]), 10, None)
        self.assertEqual(r["decisao"], "corte")
        self.assertFalse(r["corta_vigia_tempo"])

    def test_teto_invalido_recusa(self):
        f = cg.fechar_rodada([decl()])
        for t in (0, -1, None, "9", True):
            with self.assertRaises((cg.TetoInvalido, cg.NumeroNegativo, cg.TipoErrado)):
                cg.conferir_teto(f, t, 1.0)
        with self.assertRaises(cg.NumeroNegativo):
            cg.conferir_teto(f, 100, -1.0)
        with self.assertRaises(cg.FechamentoInvalido):
            cg.conferir_teto({"fichas_total": 1}, 100, 1.0)

    def test_registrar_grava_uma_vez(self):
        estado = {"rodada": 7}
        f = cg.fechar_rodada([decl()])
        cg.registrar_fechamento(estado, f)
        self.assertEqual(estado["fechamento"]["fichas_total"], 150)
        self.assertIsNot(estado["fechamento"], f)

    def test_segundo_fechamento_da_mesma_rodada_recusa(self):
        estado = {"rodada": 7}
        cg.registrar_fechamento(estado, cg.fechar_rodada([decl()]))
        antes = dict(estado["fechamento"])
        with self.assertRaises(cg.FechamentoJaRegistrado):
            cg.registrar_fechamento(estado, cg.fechar_rodada([decl(e=1)]))
        self.assertEqual(estado["fechamento"], antes)

    def test_registrar_recusa_entrada_invalida(self):
        with self.assertRaises(cg.TipoErrado):
            cg.registrar_fechamento(None, cg.fechar_rodada([decl()]))
        with self.assertRaises(cg.FechamentoInvalido):
            cg.registrar_fechamento({}, {"x": 1})

    def test_registrar_medicao_ausente_e_valido_e_unico(self):
        estado = {}
        cg.registrar_fechamento(estado, cg.fechar_rodada([]))
        self.assertEqual(estado["fechamento"]["estado_medicao"], "medicao_ausente")
        with self.assertRaises(cg.FechamentoJaRegistrado):
            cg.registrar_fechamento(estado, cg.fechar_rodada([decl()]))


if __name__ == "__main__":
    unittest.main()
