import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

from governanta_rodada_rapida import (
    OrcamentoEtapa,
    chamar_primeiro_saudavel,
    executar_construcao_governanta,
    executar_sequencial_legado,
)
from porteiro_incremental import PorteiroIncremental


class TestConsertoRodada022(unittest.TestCase):
    def _modelos_ensaio(self):
        return [f"modelo-{i:02d}" for i in range(1, 13)]

    def _invocar_ensaio(self, modelo: str, prompt: str) -> str:
        # 10 primeiros modelos falham/atrasam; modelo-11 é o primeiro saudável rápido; modelo-12 é lento.
        idx = int(modelo.split("-")[1])
        if idx <= 10:
            time.sleep(0.08)
            raise RuntimeError("indisponivel")
        if idx == 11:
            time.sleep(0.02)
            return f"# ok por {modelo}\nconteudo: {prompt}\n"
        time.sleep(0.30)
        return f"# lento por {modelo}\n"

    def test_1_primeiro_saudavel_vence_em_paralelo(self):
        modelos = self._modelos_ensaio()
        res = chamar_primeiro_saudavel(
            modelos=modelos,
            invocar_fn=self._invocar_ensaio,
            prompt="teste",
            timeout_s=2.0,
        )
        self.assertEqual(res.modelo, "modelo-11")
        self.assertLess(res.duracao_s, 0.25)

    def test_2_gravacao_incremental_e_fechamento_por_evento(self):
        with tempfile.TemporaryDirectory() as tmp:
            tarefas = {
                "arq_1.py": "gerar 1",
                "arq_2.py": "gerar 2",
                "arq_3.py": "gerar 3",
            }
            porteiro = PorteiroIncremental(Path(tmp), "rodada-022-ensaio", list(tarefas.keys()))
            eventos = []
            porteiro.registrar_fechamento(lambda recibo: eventos.append(recibo))

            rel = executar_construcao_governanta(
                porteiro=porteiro,
                tarefas_arquivos=tarefas,
                modelos=self._modelos_ensaio(),
                invocar_fn=self._invocar_ensaio,
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0),
                max_arquivos_paralelos=3,
            )

            self.assertTrue(rel["fechada"])
            self.assertEqual(rel["falhas"], {})
            self.assertEqual(len(eventos), 1)
            self.assertEqual(eventos[0]["total_arquivos"], 3)
            self.assertTrue((Path(tmp) / "rodada-022-ensaio" / ".fechamento_rodada.json").exists())

    def test_3_corte_por_orcamento_e_retomada_pelo_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            tarefas = {"a.py": "p1", "b.py": "p2"}
            porteiro = PorteiroIncremental(Path(tmp), "rodada-022-retomada", list(tarefas.keys()))

            # 1a passada: ja grava 'a.py' antes de cair/cortar
            porteiro.gravar_arquivo("a.py", "conteudo salvo\n", "modelo-11", 0.02)

            # 2a passada: retoma do ponto de salvamento e constroi apenas 'b.py'
            porteiro_retomado = PorteiroIncremental(Path(tmp), "rodada-022-retomada", list(tarefas.keys()))
            rel = executar_construcao_governanta(
                porteiro=porteiro_retomado,
                tarefas_arquivos=tarefas,
                modelos=self._modelos_ensaio(),
                invocar_fn=self._invocar_ensaio,
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0),
            )
            self.assertEqual(rel["pulados_por_checkpoint"], ["a.py"])
            self.assertEqual(rel["gravados_agora"], ["b.py"])
            self.assertTrue(rel["fechada"])

    def test_4_benchmark_antes_e_depois_pacote_de_ensaio(self):
        modelos = self._modelos_ensaio()
        tarefas = {f"mod_{i}.py": f"espec {i}" for i in range(4)}

        t_antes = executar_sequencial_legado(
            modelos=modelos,
            tarefas_arquivos=tarefas,
            invocar_fn=self._invocar_ensaio,
            espera_entre_etapas_s=0.05,
        )

        with tempfile.TemporaryDirectory() as tmp:
            porteiro = PorteiroIncremental(Path(tmp), "rodada-022-bench", list(tarefas.keys()))
            rel = executar_construcao_governanta(
                porteiro=porteiro,
                tarefas_arquivos=tarefas,
                modelos=modelos,
                invocar_fn=self._invocar_ensaio,
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0),
                max_arquivos_paralelos=4,
            )
            t_depois = rel["duracao_s"]

        ganho = t_antes / max(t_depois, 1e-6)
        print(f"\n[BENCHMARK ENSAIO] antes(sequencial)={t_antes:.3f}s | depois(paralelo+evento)={t_depois:.3f}s | aceleracao={ganho:.1f}x")
        self.assertTrue(rel["fechada"])
        self.assertLess(t_depois, t_antes)


class TestCosturaGovernanta(unittest.TestCase):
    """Costura do conserto no caminho real da Governanta: construir com
    usar_paralelo roda a corrida de modelos, grava incremental, fecha
    por evento e retoma pelo ponto de salvamento."""

    def _plano(self):
        import engenharia_plano as eng

        return eng.montar_plano(
            {"id": "rodada_022", "tipo": "construcao",
             "problema": "construir o modulo novo",
             "tarefas": [{"id": "t1", "descricao": "modulo novo",
                          "arquivos": ["prototipo/novo.py"], "simbolos": []}],
             "fugas": [], "testes_aceitacao": []},
            [], [])

    def _abrir(self, contador):
        def abrir(url, dados, cabecalhos):
            pedido = json.loads(dados.decode("utf-8"))
            if pedido.get("max_tokens") == 1024:  # teste de saude
                return 200, json.dumps({"choices": [{"message": {"content": "ok"}}]})
            contador["construcao"] += 1
            corpo = {"arquivos": {"prototipo/novo.py": "x = 1\n"},
                     "resultado": {"construido": ["prototipo/novo.py:1"],
                                   "testes": "ok"}}
            return 200, json.dumps({"choices": [{"message": {
                "content": json.dumps(corpo)}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5}})
        return abrir

    def _executar(self, ok=True):
        def executar(comando, **kwargs):
            class Processo:
                returncode = 0 if ok else 1
                stdout = "a" * 40 if comando[:2] == ["git", "rev-parse"] else "OK"
                stderr = "" if ok else "FALHOU"
            return Processo()
        return executar

    def test_caminho_rapido_constroi_e_fecha_por_evento(self):
        import governanta_github as governanta

        contador = {"construcao": 0}
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            arquivos, resultado, modelo, ok, _ = governanta.construir(
                {"tarefa": "rodada-022"}, {}, "desenho",
                ambiente={"GROQ_API_KEY": "chave-teste"},
                abrir=self._abrir(contador), raiz=raiz,
                executar=self._executar(ok=True), plano=self._plano(),
                usar_paralelo=True)
            self.assertTrue(ok)
            self.assertEqual(modelo, "groq")
            self.assertTrue((raiz / "prototipo/novo.py").exists())
            evento = resultado["construcao_rapida"]["evento_fechamento"]
            self.assertEqual(evento["event_type"], "fusion-construcao-gravada")
            self.assertFalse(
                (raiz / "prototipo/rodadas/construcao-rodada_022").exists())

    def test_retomada_pelo_ponto_nao_reconstroi(self):
        import governanta_github as governanta
        import ponto_de_salvamento

        contador = {"construcao": 0}
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            ponto = ponto_de_salvamento.Ponto(raiz, "rodada-022")
            ponto.abrir_tentativa("1")
            _, _, _, ok, _ = governanta.construir(
                {"tarefa": "rodada-022"}, {}, "desenho",
                ambiente={"GROQ_API_KEY": "chave-teste"},
                abrir=self._abrir(contador), raiz=raiz,
                executar=self._executar(ok=False), plano=self._plano(),
                ponto=ponto, usar_paralelo=True)
            self.assertFalse(ok)
            self.assertIn("prototipo/novo.py", ponto.dados["rapido"])
            chamadas_antes = contador["construcao"]
            self.assertGreater(chamadas_antes, 0)

            ponto2 = ponto_de_salvamento.Ponto(raiz, "rodada-022")
            ponto2.abrir_tentativa("2")
            _, _, _, ok2, _ = governanta.construir(
                {"tarefa": "rodada-022"}, {}, "desenho",
                ambiente={"GROQ_API_KEY": "chave-teste"},
                abrir=self._abrir(contador), raiz=raiz,
                executar=self._executar(ok=True), plano=self._plano(),
                ponto=ponto2, usar_paralelo=True)
            self.assertTrue(ok2)
            self.assertEqual(contador["construcao"], chamadas_antes)
            self.assertTrue((raiz / "prototipo/novo.py").exists())


if __name__ == "__main__":
    unittest.main()
