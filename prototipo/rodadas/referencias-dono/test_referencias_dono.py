import unittest

from custo_guardrail import (
    checar_teto_orcamento,
    fechar_consumo_rodada,
    validar_declaracao_consumo,
)
from escopo_positivo import validar_escritas_no_escopo
from porteira_vazio import recusar_conjunto_escondido_vazio, recusar_construcao_vazia


class TestCustoGuardrail(unittest.TestCase):
    def test_soma_multiplas_fontes_sem_sobrescrita(self):
        estado = {"fichas_acumuladas": 1000, "custo_acumulado_usd": 0.5}
        decls = [
            {"fonte": "governanta", "fichas_entrada": 200, "fichas_saida": 100, "chamadas": 1, "tempo_segundos": 10, "custo_usd": 0.0},
            {"fonte": "gemini", "fichas_entrada": 300, "fichas_saida": 50, "chamadas": 1, "tempo_segundos": 5, "custo_usd": 0.0},
            {"fonte": "claude", "fichas_entrada": 400, "fichas_saida": 150, "chamadas": 1, "tempo_segundos": 20, "custo_usd": 0.0},
        ]
        novo, alertas = fechar_consumo_rodada(estado, decls, fontes_esperadas=["governanta", "gemini", "claude"])
        self.assertEqual(novo["fichas_acumuladas"], 2200)
        self.assertEqual(novo["status_medicao"], "ok")
        self.assertEqual(alertas, [])

    def test_recusa_valor_negativo_ou_invalido(self):
        with self.assertRaises(ValueError):
            validar_declaracao_consumo(
                {"fonte": "claude", "fichas_entrada": -1, "fichas_saida": 10, "chamadas": 1, "tempo_segundos": 1}
            )
        with self.assertRaises(ValueError):
            validar_declaracao_consumo(
                {"fonte": "gemini", "fichas_entrada": float("nan"), "fichas_saida": 10, "chamadas": 1, "tempo_segundos": 1}
            )

    def test_subnotificacao_marca_medicao_ausente(self):
        novo, alertas = fechar_consumo_rodada(
            {"fichas_acumuladas": 0, "custo_acumulado_usd": 0.0},
            [{"fonte": "governanta", "fichas_entrada": 100, "fichas_saida": 50, "chamadas": 1, "tempo_segundos": 3}],
            fontes_esperadas=["governanta", "gemini"],
        )
        self.assertEqual(novo["status_medicao"], "medicao_ausente")
        self.assertTrue(any("gemini" in a for a in alertas))

    def test_corte_no_cao_de_guarda(self):
        v = checar_teto_orcamento({"fichas_acumuladas": 5000, "custo_acumulado_usd": 0.0, "status_medicao": "ok"}, teto_fichas=5000)
        self.assertTrue(v.parar)
        self.assertIn("parada_teto_fichas", v.motivo)

    def test_teto_vazio_e_falha_nao_derrubam_vigia(self):
        v1 = checar_teto_orcamento({"fichas_acumuladas": 100, "status_medicao": "ok"}, teto_fichas=0)
        self.assertFalse(v1.parar)
        self.assertEqual(v1.motivo, "alerta_teto_fichas_nao_declarado")

        v2 = checar_teto_orcamento({"fichas_acumuladas": "corrompido"}, teto_fichas=1000)
        self.assertFalse(v2.parar)
        self.assertEqual(v2.status_medicao, "medicao_ausente")


class TestEscopoEPorteira(unittest.TestCase):
    def test_escopo_positivo_aceita_e_bloqueia(self):
        pacote = {
            "arquivos_permitidos": ["src/a.py", "tests/test_a.py"],
            "criterio_de_aceitacao": "Passar nos testes unitários sem escapar do pacote",
        }
        ok, _ = validar_escritas_no_escopo(pacote, ["src/a.py"])
        self.assertTrue(ok)
        ok_fora, erros = validar_escritas_no_escopo(pacote, ["src/a.py", "src/outro.py"])
        self.assertFalse(ok_fora)
        self.assertTrue(any("fora do escopo" in e for e in erros))

    def test_porteira_do_vazio(self):
        self.assertFalse(recusar_construcao_vazia([], "diff")[0])
        self.assertFalse(recusar_construcao_vazia(["a.py"], "   ")[0])
        self.assertTrue(recusar_construcao_vazia(["a.py"], "+linha")[0])
        self.assertFalse(recusar_conjunto_escondido_vazio([])[0])
        self.assertTrue(recusar_conjunto_escondido_vazio([{"entrada": 1, "esperado": 2}])[0])


if __name__ == "__main__":
    unittest.main()
