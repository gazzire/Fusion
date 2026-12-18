"""Testes do escape E9 (rodada 007): resposta de adaptador real
com substituto isolado (\\ud800 em JSON valido) derrubava a
gravacao do diario depois da chamada e antes do registro, e a
retomada chamava o lado de novo. Cada teste quebra no codigo
anterior a correcao e passa depois."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROTOTIPO = RAIZ / "prototipo"
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import motor  # noqa: E402
from adaptadores import base  # noqa: E402
from adaptadores.claude_api import AgenteClaude  # noqa: E402
from adaptadores.gemini_api import AgenteGemini  # noqa: E402
from diario import DiarioRodada  # noqa: E402

SUBSTITUTO = "\ud800"
REPLACEMENT = "\ufffd"
EMOJI = "\U0001f600"


class TestDiarioComSubstituto(unittest.TestCase):
    def test_chamada_nao_levanta_e_funcao_roda_uma_vez(self):
        # (a) e (e): o caso original K1 ponta a ponta.
        diario = DiarioRodada(Path(tempfile.mkdtemp()))
        chamadas = {"n": 0}

        def funcao():
            chamadas["n"] += 1
            return {"texto": f"antes {SUBSTITUTO} depois"}

        primeira = diario.chamada("etapa", {"x": 1}, funcao)
        segunda = diario.chamada("etapa", {"x": 1}, funcao)
        self.assertEqual(chamadas["n"], 1)
        self.assertEqual(primeira, segunda)
        self.assertEqual(primeira, {"texto": f"antes {REPLACEMENT} depois"})
        lido = json.loads(
            diario.caminho.read_text(encoding="utf-8").splitlines()[0]
        )
        self.assertEqual(lido["resultado"], primeira)


class TestAdaptadoresComSubstituto(unittest.TestCase):
    def _pelo_diario(self, agente, chamada):
        diario = DiarioRodada(Path(tempfile.mkdtemp()))
        primeira = diario.chamada(
            "etapa", {"x": 1}, chamada, modo="real", papel=agente.nome
        )
        segunda = diario.chamada(
            "etapa", {"x": 1}, chamada, modo="real", papel=agente.nome
        )
        self.assertEqual(primeira, segunda)
        return primeira

    def test_claude_com_substituto_no_json(self):
        # (b) Claude: transporte devolve \ud800 no JSON da resposta.
        chamadas = {"n": 0}

        def transporte(payload, chave):
            chamadas["n"] += 1
            return {
                "content": [
                    {"type": "text", "text": '{"texto": "a \\ud800 b"}'}
                ],
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

        agente = AgenteClaude(transporte=transporte)
        agente.chave = "chave-de-prova"
        resultado = self._pelo_diario(
            agente, lambda: agente.arquitetar({"ideia": "prova"})
        )
        self.assertEqual(chamadas["n"], 1)
        self.assertEqual(resultado, {"texto": f"a {REPLACEMENT} b"})

    def test_gemini_com_substituto_no_json(self):
        # (b) Gemini: transporte devolve \ud800 no JSON da resposta.
        chamadas = {"n": 0}

        def transporte(modelo, payload, chave):
            chamadas["n"] += 1
            return {
                "candidates": [
                    {"content": {"parts": [{"text": '{"texto": "a \\ud800 b"}'}]}}
                ],
                "usageMetadata": {"promptTokenCount": 1, "candidatesTokenCount": 1},
            }

        agente = AgenteGemini(transporte=transporte)
        agente.chave = "chave-de-prova"
        resultado = self._pelo_diario(
            agente,
            lambda: agente.interpelar({"ideia": "prova"}, {"fatias": []}),
        )
        self.assertEqual(chamadas["n"], 1)
        self.assertEqual(resultado, {"texto": f"a {REPLACEMENT} b"})


class TestMotorComSubstituto(unittest.TestCase):
    def test_main_grava_sem_excecao(self):
        # (c) motor.main com PASTA_RODADAS temporaria e agente
        # simulado devolvendo substituto isolado em construir.
        pasta = Path(tempfile.mkdtemp())
        semente = json.loads(
            (PROTOTIPO / "sementes" / "semente-de-prova.json").read_text(
                encoding="utf-8"
            )
        )
        caminho_semente = pasta / "semente.json"
        caminho_semente.write_text(
            json.dumps(semente, ensure_ascii=False), encoding="utf-8"
        )

        class AgenteComSubstituto(base.AgenteSimulado):
            def construir(self, semente, desenho, interpelacao):
                resultado = super().construir(semente, desenho, interpelacao)
                resultado["texto"] = f"antes {SUBSTITUTO} depois"
                return resultado

        class InterpeladorComSubstituto(base.AgenteSimulado):
            def interpelar(self, semente, desenho):
                return {"perguntas": [f"antes {SUBSTITUTO} depois"]}

        agentes = {
            "claude": base.AgenteSimulado("claude"),
            "gemini": InterpeladorComSubstituto("gemini"),
            "muse": AgenteComSubstituto("muse"),
        }
        original_pasta = motor.PASTA_RODADAS
        original_montar = motor.reais.montar_agentes
        original_argv = sys.argv
        try:
            motor.PASTA_RODADAS = pasta / "rodadas"
            motor.reais.montar_agentes = lambda modo, pasta_rodadas: (
                agentes,
                [],
            )
            sys.argv = ["motor.py", str(caminho_semente), "--modo", "simulado"]
            saida = io.StringIO()
            with redirect_stdout(saida):
                codigo = motor.main()
        finally:
            motor.PASTA_RODADAS = original_pasta
            motor.reais.montar_agentes = original_montar
            sys.argv = original_argv
        self.assertEqual(codigo, 0)
        for nome in ("rodada-001.json", "estado.json", "ultima-rodada.json"):
            texto = (pasta / "rodadas" / nome).read_text(encoding="utf-8")
            json.loads(texto)
        ultima = json.loads(
            (pasta / "rodadas" / "ultima-rodada.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn(REPLACEMENT, json.dumps(ultima, ensure_ascii=False))
        self.assertNotIn(SUBSTITUTO, saida.getvalue())


class TestTextoValidoIntacto(unittest.TestCase):
    def test_par_substituto_valido_e_texto_normal(self):
        # (d) emoji (par substituto valido) e texto normal intactos.
        objeto = base.extrair_json(
            '{"texto": "ola \\ud83d\\ude00 mundo", "lista": ["ok"]}', "prova"
        )
        self.assertEqual(objeto, {"texto": f"ola {EMOJI} mundo", "lista": ["ok"]})
        self.assertEqual(base.normalizar_texto("texto normal"), "texto normal")
        self.assertEqual(base.normalizar_texto(EMOJI), EMOJI)

    def test_chave_e_lista_aninhada_normalizadas(self):
        objeto = base.extrair_json(
            '{"a\\ud800b": ["x\\ud800y", {"c": "d\\ud800e"}]}', "prova"
        )
        self.assertEqual(
            objeto,
            {f"a{REPLACEMENT}b": [f"x{REPLACEMENT}y", {"c": f"d{REPLACEMENT}e"}]},
        )


if __name__ == "__main__":
    unittest.main()
