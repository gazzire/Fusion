import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROTOTIPO = RAIZ / "prototipo"
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import motor  # noqa: E402
from adaptadores import base  # noqa: E402
import claude_api  # noqa: E402
import gemini_api  # noqa: E402
import muse_estado  # noqa: E402
import reais  # noqa: E402


def transporte_claude(payload, chave):
    assert chave == "chave-de-prova"
    assert payload["model"]
    return {
        "content": [{"type": "text", "text": '{"reproducao": null, "declaracao": "conferi as invariantes"}'}],
        "usage": {"input_tokens": 100, "output_tokens": 20},
        "stop_reason": "end_turn",
    }


def transporte_gemini(modelo, payload, chave):
    assert chave == "chave-de-prova"
    return {
        "candidates": [{"content": {"parts": [{"text": '{"perguntas": ["e se a premissa cair?"], "premissas_atacadas": [], "contraopiniao": "x"}'}]}}],
        "usageMetadata": {"promptTokenCount": 50, "candidatesTokenCount": 10},
    }


class TestAdaptadores(unittest.TestCase):
    def setUp(self):
        self.ambiente = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.ambiente)

    def test_claude_devolve_json_e_registra_uso(self):
        os.environ["ANTHROPIC_API_KEY"] = "chave-de-prova"
        agente = claude_api.AgenteClaude(transporte=transporte_claude)
        resultado = agente.atacar({"texto": "alvo"})
        self.assertIsNone(resultado["reproducao"])
        self.assertEqual(agente.uso["tokens_entrada"], 100)
        self.assertEqual(agente.uso["tokens_saida"], 20)

    def test_claude_sem_chave_falha_fechado(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        agente = claude_api.AgenteClaude(transporte=transporte_claude)
        with self.assertRaises(base.ErroAdaptador):
            agente.atacar({"texto": "alvo"})

    def test_gemini_interpela_e_registra_uso(self):
        os.environ["GEMINI_API_KEY"] = "chave-de-prova"
        agente = gemini_api.AgenteGemini(transporte=transporte_gemini)
        resultado = agente.interpelar({"ideia": "x"}, {"fatias": []})
        self.assertEqual(resultado["perguntas"], ["e se a premissa cair?"])
        self.assertEqual(agente.uso["tokens_entrada"], 50)

    def test_resposta_sem_json_nao_entra_na_rodada(self):
        with self.assertRaises(base.ErroAdaptador):
            base.extrair_json("sem json aqui", "claude")

    def test_muse_pausa_e_retoma_por_estado(self):
        with tempfile.TemporaryDirectory() as pasta:
            agente = muse_estado.AgenteMuseEstado(Path(pasta))
            with self.assertRaises(muse_estado.AguardandoMuse):
                agente.construir({"ideia": "x"}, {}, {})
            pacote = json.loads((Path(pasta) / "pacote-muse.json").read_text(encoding="utf-8"))
            self.assertEqual(pacote["tarefa"], "construir")
            (Path(pasta) / "resultado-muse-construir.json").write_text(
                json.dumps({"texto": "Vou construir e te conto o resultado.", "pergunta": "x"}),
                encoding="utf-8",
            )
            resultado = agente.construir({"ideia": "x"}, {}, {})
            self.assertIn("texto", resultado)

    def test_auto_sem_credencial_roda_simulado_e_avisa(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        os.environ.pop("GEMINI_API_KEY", None)
        agentes, avisos = reais.montar_agentes("auto", Path(tempfile.gettempdir()))
        self.assertIsInstance(agentes["claude"], base.AgenteSimulado)
        self.assertTrue(any("ANTHROPIC_API_KEY" in aviso for aviso in avisos))

    def test_teto_de_tokens_para_o_motor(self):
        semente = motor.carregar_semente(PROTOTIPO / "sementes" / "semente-001-fusion.json")
        agentes = {
            "claude": base.AgenteSimulado("claude"),
            "gemini": base.AgenteSimulado("gemini"),
            "muse": base.AgenteSimulado("muse"),
        }
        agentes["claude"].uso["tokens_entrada"] = 3000000
        resultado = motor.rodar(semente, agentes)
        self.assertEqual(resultado["estado"], "parado_teto")

    def test_semente_001_fecha_em_simulado(self):
        semente = motor.carregar_semente(PROTOTIPO / "sementes" / "semente-001-fusion.json")
        agentes = {
            "claude": base.AgenteSimulado("claude"),
            "gemini": base.AgenteSimulado("gemini"),
            "muse": base.AgenteSimulado("muse"),
        }
        resultado = motor.rodar(semente, agentes)
        # Selo de modo (rodada 002): simulado nao gera pronto.
        self.assertEqual(resultado["estado"], "simulado_concluido")
        self.assertEqual(resultado["conjunto_escondido"], {"casos": 2, "escapes": 0})


class TestMuseEstadoRodada012(unittest.TestCase):
    """Varredura da rodada 012: OSError de leitura e de gravacao do
    pacote vira ErroAdaptador, e o apagamento nao levanta cru."""

    def test_leitura_do_resultado_sem_excecao_crua(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as pasta:
            agente = muse_estado.AgenteMuseEstado(Path(pasta))
            (Path(pasta) / "resultado-muse-construir.json").write_text(
                "{}", encoding="utf-8"
            )
            with mock.patch.object(
                Path, "read_text", side_effect=OSError("sem leitura")
            ):
                with self.assertRaises(base.ErroAdaptador):
                    agente.construir({"ideia": "x"}, {}, {})

    def test_gravacao_do_pacote_sem_excecao_crua_e_sem_residuo(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as pasta:
            agente = muse_estado.AgenteMuseEstado(Path(pasta))
            with mock.patch.object(
                muse_estado.os, "replace", side_effect=OSError("disco cheio")
            ):
                with self.assertRaises(base.ErroAdaptador):
                    agente.construir({"ideia": "x"}, {}, {})
            self.assertFalse((Path(pasta) / "pacote-muse.json").exists())
            residuos = [
                n for n in os.listdir(pasta) if n.endswith(".tmp")
            ]
            self.assertEqual(residuos, [])

    def test_apagamento_de_arquivo_ausente_nao_levanta(self):
        with tempfile.TemporaryDirectory() as pasta:
            agente = muse_estado.AgenteMuseEstado(Path(pasta))
            agente.apagar_resultado_entregue({"texto": "x"})


if __name__ == "__main__":
    unittest.main()
