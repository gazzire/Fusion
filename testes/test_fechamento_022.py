import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import time
import unittest

from fechamento_022 import Modelo022, executar_construcao_022
from prova_tempo_022 import executar_prova_tempo


class TestFechamento022(unittest.TestCase):
    def test_ponta_a_ponta_reparo_porteiro_e_evento_juiz(self):
        arquivos = ["a.py", "b.py"]
        modelos = [
            Modelo022("barato", forca=2, custo_estimado_usd=0.01, saudavel=True),
            Modelo022("forte", forca=10, custo_estimado_usd=0.05, saudavel=True),
        ]
        escritas = {}
        pontos = []
        eventos = []

        def fake_chamar(modelo, arq, tentativa, erro):
            # arquivo difícil 'a.py' deve começar pelo mais forte
            if arq == "a.py" and tentativa == 1:
                self.assertEqual(modelo.nome, "forte")
                return {"conteudo": "ruim", "fichas_entrada": 10, "fichas_saida": 10, "custo_usd": 0.01}
            return {"conteudo": f"ok:{arq}", "fichas_entrada": 20, "fichas_saida": 10, "custo_usd": 0.02}

        res = executar_construcao_022(
            rodada_id="rodada-022",
            arquivos_alvo=arquivos,
            arquivos_permitidos=set(arquivos),
            modelos=modelos,
            chamar_modelo=fake_chamar,
            testar_arquivo=lambda a, c: (c.startswith("ok:"), "erro_teste"),
            gravar_porteiro=lambda p: escritas.update(p),
            salvar_ponto=pontos.append,
            disparar_julgamento_evento=eventos.append,
            dificuldades_por_arquivo={"a.py": "dificil", "b.py": "normal"},
            max_workers=2,
            tentativas_por_modelo=3,
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["estado"], "CONSTRUIDO")
        self.assertTrue(res["gravado_pelo_porteiro"])
        self.assertEqual(escritas, {"a.py": "ok:a.py", "b.py": "ok:b.py"})
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]["evento"], "construcao_022_encerrada")
        self.assertTrue(res["custo"]["medicao_completa"])
        self.assertGreaterEqual(len(pontos), 3)

    def test_retomada_do_ponto_nao_rechama_arquivo_ja_aprovado(self):
        chamadas = []
        eventos = []

        def fake_chamar(modelo, arq, tentativa, erro):
            chamadas.append(arq)
            return {"conteudo": f"ok:{arq}", "fichas_entrada": 5, "fichas_saida": 5, "custo_usd": 0.01}

        res = executar_construcao_022(
            rodada_id="rodada-022-retomada",
            arquivos_alvo=["a.py", "b.py"],
            arquivos_permitidos={"a.py", "b.py"},
            modelos=[Modelo022("m1", 5, 0.01, True)],
            chamar_modelo=fake_chamar,
            testar_arquivo=lambda a, c: (True, ""),
            gravar_porteiro=lambda p: None,
            salvar_ponto=lambda p: None,
            disparar_julgamento_evento=eventos.append,
            ponto_retomada={"a.py": "ok:a.py"},
        )
        self.assertTrue(res["ok"])
        self.assertEqual(chamadas, ["b.py"])
        self.assertEqual(res["detalhes_arquivos"]["a.py"], "retomado_do_ponto")

    def test_parada_declarada_no_teto_com_evento_ao_juiz(self):
        eventos = []
        pontos = []

        def lento(modelo, arq, tentativa, erro):
            time.sleep(0.05)
            return {"conteudo": "ok", "fichas_entrada": 1, "fichas_saida": 1, "custo_usd": 0.0}

        res = executar_construcao_022(
            rodada_id="rodada-022-teto",
            arquivos_alvo=["a.py", "b.py", "c.py"],
            arquivos_permitidos={"a.py", "b.py", "c.py"},
            modelos=[Modelo022("m1", 5, 0.01, True)],
            chamar_modelo=lento,
            testar_arquivo=lambda a, c: (True, ""),
            gravar_porteiro=lambda p: None,
            salvar_ponto=pontos.append,
            disparar_julgamento_evento=eventos.append,
            tamanho_max_lote=1,
            teto_segundos=0.02,
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["estado"], "PARADA_DECLARADA_TETO")
        self.assertTrue(res["motivo_parada"])
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]["estado"], "PARADA_DECLARADA_TETO")

    def test_prova_tempo_serial_contra_paralelo(self):
        r = executar_prova_tempo(num_arquivos=6, latencia_chamada_s=0.03, teto_segundos=10.0)
        self.assertTrue(r["criterio_aprovado"], msg=str(r))
        self.assertLess(r["paralelo_ms"], r["serial_ms"])
        print("\n[PROVA DE TEMPO]", r)


if __name__ == "__main__":
    unittest.main()
