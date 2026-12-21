import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from prototipo.construcao_paralela import (
    ModeloCandidato,
    dividir_pacote_em_lotes,
    executar_construcao_paralela,
    ordenar_modelos,
)
from prototipo.custo_medido import MedidorCustoRodada, TetoExcedidoError


class TestItem7CustoMedido(unittest.TestCase):
    def test_soma_fichas_e_custo_reais(self):
        m = MedidorCustoRodada("r022", teto_fichas=1000, teto_custo_usd=1.0)
        m.registrar_chamada(
            etapa="construcao:a.py",
            modelo="m1",
            fichas_entrada=100,
            fichas_saida=50,
            custo_usd=0.02,
        )
        m.registrar_chamada(
            etapa="construcao:b.py",
            modelo="m1",
            fichas_entrada=200,
            fichas_saida=100,
            custo_usd=0.03,
        )
        res = m.resumo()
        self.assertEqual(res["total_fichas"], 450)
        self.assertAlmostEqual(res["total_custo_usd"], 0.05)
        self.assertTrue(res["medicao_completa"])
        self.assertEqual(res["alertas"], [])

    def test_medicao_ausente_vira_alerta_nomeado(self):
        m = MedidorCustoRodada("r022")
        m.registrar_chamada(
            etapa="construcao:x.py",
            modelo="m_free",
            fichas_entrada=None,
            fichas_saida=10,
            custo_usd=None,
        )
        res = m.resumo()
        self.assertFalse(res["medicao_completa"])
        self.assertEqual(len(res["alertas"]), 1)
        alerta = res["alertas"][0]
        self.assertEqual(alerta["alerta"], "MEDICAO_AUSENTE")
        self.assertEqual(alerta["etapa"], "construcao:x.py")
        self.assertIn("fichas_entrada", alerta["campos_ausentes"])
        self.assertIn("custo_usd", alerta["campos_ausentes"])

    def test_trava_teto_fichas_e_custo(self):
        m1 = MedidorCustoRodada("r022", teto_fichas=100)
        with self.assertRaises(TetoExcedidoError):
            m1.registrar_chamada(
                etapa="construcao:a.py",
                modelo="m1",
                fichas_entrada=80,
                fichas_saida=30,
                custo_usd=0.01,
            )

        m2 = MedidorCustoRodada("r022", teto_custo_usd=0.05)
        with self.assertRaises(TetoExcedidoError):
            m2.registrar_chamada(
                etapa="construcao:a.py",
                modelo="m1",
                fichas_entrada=10,
                fichas_saida=10,
                custo_usd=0.06,
            )

    def test_concorrencia_thread_safe_sem_perda_de_soma(self):
        m = MedidorCustoRodada("r022_stress")
        total_threads = 16
        chamadas_por_thread = 50
        barreira = threading.Barrier(total_threads)

        def worker(idx: int) -> None:
            barreira.wait()
            for j in range(chamadas_por_thread):
                m.registrar_chamada(
                    etapa=f"construcao:mod_{idx}.py",
                    modelo="m_paralelo",
                    fichas_entrada=10,
                    fichas_saida=5,
                    custo_usd=0.001,
                )

        with ThreadPoolExecutor(max_workers=total_threads) as pool:
            futs = [pool.submit(worker, i) for i in range(total_threads)]
            for f in futs:
                f.result()

        res = m.resumo()
        esperado_chamadas = total_threads * chamadas_por_thread
        self.assertEqual(res["total_chamadas"], esperado_chamadas)
        self.assertEqual(res["total_fichas"], esperado_chamadas * 15)
        self.assertAlmostEqual(res["total_custo_usd"], round(esperado_chamadas * 0.001, 8), places=6)
        self.assertTrue(res["medicao_completa"])


class TestItem1ConstrucaoParalela(unittest.TestCase):
    def test_ordenacao_mais_forte_primeiro_em_pacote_dificil(self):
        modelos = [
            ModeloCandidato("barato", forca=1, custo_estimado_usd=0.01, saudavel=True),
            ModeloCandidato("forte", forca=10, custo_estimado_usd=0.10, saudavel=True),
            ModeloCandidato("fora", forca=99, custo_estimado_usd=0.0, saudavel=False),
        ]
        self.assertEqual([m.nome for m in ordenar_modelos(modelos, dificuldade="dificil")], ["forte", "barato"])
        self.assertEqual([m.nome for m in ordenar_modelos(modelos, dificuldade="normal")], ["barato", "forte"])

    def test_dividir_pacote_grande(self):
        lotes = dividir_pacote_em_lotes(["a.py", "b.py", "c.py", "d.py"], tamanho_max_lote=2)
        self.assertEqual(lotes, [["a.py", "b.py"], ["c.py", "d.py"]])

    def test_escopo_positivo_recusa_arquivo_fora(self):
        with self.assertRaises(PermissionError):
            executar_construcao_paralela(
                arquivos_alvo=["a.py", "proibido.py"],
                arquivos_permitidos={"a.py"},
                modelos=[ModeloCandidato("m1", 5, 0.01, True)],
                chamar_modelo=lambda m, a, t, e: {"conteudo": "ok", "fichas_entrada": 1, "fichas_saida": 1, "custo_usd": 0.0},
                testar_arquivo=lambda a, c: (True, ""),
                gravar_porteiro=lambda p: None,
                salvar_ponto=lambda p: None,
                medidor=MedidorCustoRodada("r022"),
            )

    def test_paralelo_reparo_fallback_e_gravacao_porteiro(self):
        modelos = [
            ModeloCandidato("m1", forca=5, custo_estimado_usd=0.01, saudavel=True),
            ModeloCandidato("m2", forca=10, custo_estimado_usd=0.05, saudavel=True),
        ]
        pontos = []
        escritas = {}

        def fake_chamar(modelo, arq, tentativa, erro):
            if arq == "a.py":
                conteudo = "ruin" if tentativa == 1 else "ok_a"
                return {"conteudo": conteudo, "fichas_entrada": 10, "fichas_saida": 10, "custo_usd": 0.01}
            if modelo.nome == "m1":
                return {"conteudo": "quebrado", "fichas_entrada": 10, "fichas_saida": 10, "custo_usd": 0.01}
            return {"conteudo": "ok_b", "fichas_entrada": 15, "fichas_saida": 15, "custo_usd": 0.02}

        def fake_testar(arq, conteudo):
            if conteudo.startswith("ok_"):
                return True, ""
            return False, "erro_de_teste"

        res = executar_construcao_paralela(
            arquivos_alvo=["a.py", "b.py"],
            arquivos_permitidos={"a.py", "b.py"},
            modelos=modelos,
            chamar_modelo=fake_chamar,
            testar_arquivo=fake_testar,
            gravar_porteiro=lambda p: escritas.update(p),
            salvar_ponto=lambda p: pontos.append(p),
            medidor=MedidorCustoRodada("r022", teto_fichas=500, teto_custo_usd=1.0),
            dificuldade="normal",
            max_workers=2,
            tentativas_por_modelo=3,
        )
        self.assertTrue(res["ok"])
        self.assertTrue(res["gravado_pelo_porteiro"])
        self.assertEqual(escritas, {"a.py": "ok_a", "b.py": "ok_b"})
        self.assertGreaterEqual(len(pontos), 6)
        self.assertTrue(res["custo"]["medicao_completa"])


if __name__ == "__main__":
    unittest.main()
