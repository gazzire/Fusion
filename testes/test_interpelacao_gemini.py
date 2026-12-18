"""Testes da interpelacao do Gemini (rodada 004, escapes E1, E3 e E4).

Reproduzem, com transporte simulado, os casos do ataque executavel
prototipo/rodadas/rodada-004-claude-ataque.py: G1 (modelo listado
mas recusado nao e trocado), G3a (conexao cortada vira excecao),
G3b (conta sem modelo utilizavel derruba o script) e G4 (instante
comparado como texto escolhe o resultado errado). Inclui tambem o
teste do fluxo (E2): o trabalho claude-ataca exige always() no if,
para rodar mesmo se a interpelacao falhar.
"""
import io
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "prototipo"))
import interpelacao_gemini as ig  # noqa: E402

MENSAGEM_404 = (
    "This model models/gemini-2.5-flash is no longer available to "
    "new users. Please update your code to use "
    "models/gemini-3.5-flash-lite"
)


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_erro(codigo, status, mensagem):
    corpo = json.dumps(
        {"error": {"code": codigo, "status": status, "message": mensagem}}
    ).encode()
    return urllib.error.HTTPError(
        "http://x", codigo, status, {}, io.BytesIO(corpo)
    )


class TestInterpelacaoGemini(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        (self.pasta / "prototipo/rodadas").mkdir(parents=True)
        (self.pasta / "prototipo/rodadas/estado.json").write_text(
            '{"rodadas": 3}'
        )
        (self.pasta / "FUSION-DESENHO-OFICIAL.md").write_text("desenho")
        self.cwd = os.getcwd()
        os.chdir(self.pasta)
        self.urlopen_original = ig.urllib.request.urlopen
        self.sleep_original = ig.time.sleep
        ig.time.sleep = lambda s: None
        self.chave_original = os.environ.get("GEMINI_API_KEY")
        os.environ["GEMINI_API_KEY"] = "chave-de-teste"

    def tearDown(self):
        ig.urllib.request.urlopen = self.urlopen_original
        ig.time.sleep = self.sleep_original
        if self.chave_original is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = self.chave_original
        os.chdir(self.cwd)

    def gravar_resultado(self, nome, conteudo):
        (self.pasta / "prototipo/rodadas" / nome).write_text(
            json.dumps(conteudo)
        )

    def servidor_falso(self, lista_de_modelos, falha_por_modelo, corpo_post=None):
        chamados = []

        def urlopen(pedido, timeout=None):
            url = pedido.full_url
            if url.endswith("/models"):
                modelos = [
                    {
                        "name": f"models/{m}",
                        "supportedGenerationMethods": ["generateContent"],
                    }
                    for m in lista_de_modelos
                ]
                return Resposta(json.dumps({"models": modelos}).encode())
            modelo = re.search(
                r"/models/([^:]+):generateContent", url
            ).group(1)
            chamados.append(modelo)
            if modelo in falha_por_modelo:
                raise falha_por_modelo[modelo]
            if corpo_post is not None:
                return Resposta(corpo_post)
            corpo = {
                "candidates": [
                    {"content": {"parts": [{"text": "1. objecao dura (x.py:1)"}]}}
                ]
            }
            return Resposta(json.dumps(corpo).encode())

        ig.urllib.request.urlopen = urlopen
        return chamados

    def textos_de_interpelacao(self):
        arquivos = sorted(
            (self.pasta / "prototipo/rodadas").glob(
                "interpelacao-gemini-*.md"
            )
        )
        return {p.name: p.read_text() for p in arquivos}

    def test_g1_modelo_recusado_passa_ao_proximo(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        chamados = self.servidor_falso(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {"gemini-2.5-flash": http_erro(404, "NOT_FOUND", MENSAGEM_404)},
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertEqual(
            chamados, ["gemini-2.5-flash", "gemini-3.5-flash-lite"]
        )
        self.assertTrue(textos)
        self.assertFalse(
            any("Ausencia declarada" in t for t in textos.values())
        )
        self.assertTrue(
            any("objecao dura" in t for t in textos.values())
        )

    def test_lista_esgotada_cita_todos_os_modelos_e_erros(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_falso(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {
                "gemini-2.5-flash": http_erro(404, "NOT_FOUND", MENSAGEM_404),
                "gemini-3.5-flash-lite": http_erro(
                    404, "NOT_FOUND", "model not found"
                ),
            },
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(textos)
        ausencia = next(iter(textos.values()))
        self.assertIn("Ausencia declarada", ausencia)
        self.assertIn("gemini-2.5-flash", ausencia)
        self.assertIn("gemini-3.5-flash-lite", ausencia)
        self.assertNotIn("chave-de-teste", ausencia)

    def test_g3a_conexao_cortada_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_falso(
            ["gemini-2.5-flash"],
            {"gemini-2.5-flash": ConnectionResetError("conexao cortada")},
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(textos)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_g3b_sem_modelo_utilizavel_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_falso(["text-embedding-004"], {})
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(textos)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_resposta_invalida_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_falso(
            ["gemini-2.5-flash"], {}, corpo_post=b"isto nao e json"
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(textos)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_g4_fusos_misturados_escolhem_o_mais_recente(self):
        self.gravar_resultado(
            "resultado-muse-antigo.json",
            {"gravado_em": "2026-12-18T19:00:00+00:00"},
        )
        self.gravar_resultado(
            "resultado-muse-novo.json",
            {"gravado_em": "2026-12-18T16:30:00-03:00"},
        )
        escolhido = ig.resultado_mais_recente()
        self.assertTrue(escolhido.endswith("resultado-muse-novo.json"))

    def test_g2_claude_ataca_exige_always_no_if(self):
        fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(
            encoding="utf-8"
        )
        bloco = re.search(
            r"^  claude-ataca:\n(.*?)(?=^  \S|\Z)", fluxo, re.S | re.M
        ).group(1)
        condicao = re.search(r"^    if:\s*(.+)$", bloco, re.M).group(1)
        self.assertIn("always()", condicao)


if __name__ == "__main__":
    unittest.main()
