import sys
import tempfile
import time
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

from governanta_rodada_rapida import OrcamentoEtapa
from operador_prontidao import (
    ContratoOperador,
    executar_operacao_prontidao,
)


class TestOperadorProntidao(unittest.TestCase):
    def _modelos(self):
        return [f"modelo-{i:02d}" for i in range(1, 13)]

    def _invocar(self, modelo: str, prompt: str) -> str:
        idx = int(modelo.split("-")[1])
        if idx <= 10:
            time.sleep(0.01)
            raise RuntimeError("indisponivel")
        if idx == 11:
            time.sleep(0.01)
            return f"# construido por {modelo}\n{prompt}\n"
        time.sleep(0.15)
        return "# lento\n"

    def _julgar_limpo(self, rodada_id: str, recibo: dict) -> dict:
        return {
            "veredito": "aprovado",
            "portao_1_ok": True,
            "portao_2_ok": True,
            "escapes_resolvidos": {"E51": True, "E52": True},
            "conjunto_escondido_limpo": True,
            "falhas": [],
        }

    def _julgar_e52_falhando(self, rodada_id: str, recibo: dict) -> dict:
        return {
            "veredito": "reprovado",
            "portao_1_ok": True,
            "portao_2_ok": False,
            "escapes_resolvidos": {"E51": True, "E52": False},
            "conjunto_escondido_limpo": False,
            "falhas": ["E52"],
        }

    def _paridade_estavel(self) -> dict:
        return {"veredito": "aprovado", "falhas": []}

    def _paridade_instavel(self) -> dict:
        self._cnt = getattr(self, "_cnt", 0) + 1
        return {"veredito": "aprovado" if self._cnt < 3 else "reprovado", "falhas": []}

    def test_1_fluxo_completo_7_frentes_provadas(self):
        with tempfile.TemporaryDirectory() as tmp:
            tarefas = {"mod_a.py": "a", "mod_b.py": "b"}
            rel = executar_operacao_prontidao(
                raiz_pacote=Path(tmp),
                tarefas_arquivos=tarefas,
                modelos=self._modelos(),
                invocar_fn=self._invocar,
                julgar_fn=self._julgar_limpo,
                medir_custo_fn=lambda res: 0.0025 * len(res.get("gravados_agora", [])),
                paridade_fn=self._paridade_estavel,
                contrato=ContratoOperador(rodada_inicial="rodada-022"),
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0),
                max_arquivos_paralelos=2,
            )
            self.assertTrue(rel["pronto"])
            self.assertEqual(rel["frentes_provadas"], 7)
            self.assertIsNone(rel["parada"])
            self.assertEqual(len(rel["frentes"]), 7)
            for f in rel["frentes"]:
                self.assertEqual(f["status"], "provado")

    def test_2_parada_declarada_quando_e52_falha(self):
        with tempfile.TemporaryDirectory() as tmp:
            tarefas = {"mod_a.py": "a"}
            rel = executar_operacao_prontidao(
                raiz_pacote=Path(tmp),
                tarefas_arquivos=tarefas,
                modelos=self._modelos(),
                invocar_fn=self._invocar,
                julgar_fn=self._julgar_e52_falhando,
                medir_custo_fn=lambda res: 0.001,
                paridade_fn=self._paridade_estavel,
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0),
            )
            self.assertFalse(rel["pronto"])
            self.assertEqual(rel["parada"]["etapa"], "julgamento:rodada-022")
            self.assertIn("E52", rel["parada"]["causa"])
            status_por_frente = {f["frente"]: f["status"] for f in rel["frentes"]}
            self.assertEqual(status_por_frente["4_escapes_e51_e52"], "sem_prova")

    def test_3_parada_declarada_quando_paridade_diverge(self):
        with tempfile.TemporaryDirectory() as tmp:
            tarefas = {"mod_a.py": "a"}
            rel = executar_operacao_prontidao(
                raiz_pacote=Path(tmp),
                tarefas_arquivos=tarefas,
                modelos=self._modelos(),
                invocar_fn=self._invocar,
                julgar_fn=self._julgar_limpo,
                medir_custo_fn=lambda res: 0.001,
                paridade_fn=self._paridade_instavel,
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0),
            )
            self.assertFalse(rel["pronto"])
            self.assertEqual(rel["parada"]["etapa"], "paridade_juiz")
            status_por_frente = {f["frente"]: f["status"] for f in rel["frentes"]}
            self.assertEqual(status_por_frente["7_paridade_juiz_3_passagens"], "sem_prova")


if __name__ == "__main__":
    unittest.main()


class TestCosturaCallbacksReais(unittest.TestCase):
    def test_callbacks_reais_traduzem_juiz_e_paridade(self):
        from operador_prontidao import montar_callbacks_reais

        pacote = {"pergunta": "construir o pacote", "rascunho": "Construcao gravada.",
                  "ideia": {"objetivo": "construir", "entra": ["mod_a.py"], "nao_entra": []}}
        callbacks = montar_callbacks_reais(
            pacote=pacote,
            construcao={"mod_a.py": "x = 1\n"},
            conjunto_escondido=[{"id": "h1", "criterio": "ok"}],
            medicao={"duracao_s": 1.0, "custo_usd": 0.001},
            juiz_executar=lambda: {"veredito": "aprovado", "falhas": []})
        julgamento = callbacks["julgar_fn"]("rodada-022", {})
        self.assertIn("portao_1_ok", julgamento)
        self.assertIn("portao_2_ok", julgamento)
        self.assertEqual(set(julgamento["escapes_resolvidos"]), {"E51", "E52"})
        paridade = callbacks["paridade_fn"]()
        self.assertIn("veredito", paridade)
        self.assertEqual(callbacks["medir_custo_fn"]({}), 0.0)

    def test_operacao_real_grava_relatorio_oficial_pelo_porteiro(self):
        from operador_prontidao import executar_operacao_real

        def abrir(url, dados, cabecalhos):
            import json as _json
            return 200, _json.dumps({"choices": [{"message": {"content": "# ok\n"}}],
                                     "usage": {"prompt_tokens": 3, "completion_tokens": 2, "cost": 0.001}})

        with tempfile.TemporaryDirectory() as tmp:
            resultado = executar_operacao_real(
                raiz_pacote=Path(tmp),
                tarefas_arquivos={"mod_a.py": "a"},
                modelos=["modelo-01"],
                pacote={"pergunta": "construir", "rascunho": "Construcao gravada.",
                        "ideia": {"objetivo": "construir", "entra": ["mod_a.py"], "nao_entra": []}},
                construcao={"mod_a.py": "x = 1\n"},
                conjunto_escondido=[{"id": "h1", "criterio": "ok"}],
                medicao={"duracao_s": 1.0, "custo_usd": 0.001},
                ambiente={"GROQ_API_KEY": "chave-de-ensaio"},
                abrir=abrir,
                juiz_executar=lambda: {"veredito": "aprovado", "falhas": []},
                orcamento=OrcamentoEtapa(chamada_modelo_s=2.0, construcao_arquivo_s=3.0, rodada_total_s=10.0))
            oficial = resultado["oficial"]
            self.assertEqual(oficial["total_provas"], 7)
            self.assertEqual(len(oficial["provas"]), 7)
            gravado = Path(tmp) / "relatorio-prontidao" / "relatorio-prontidao-degrau2.json"
            self.assertTrue(gravado.exists())
