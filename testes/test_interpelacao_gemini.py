"""Testes da interpelacao do Gemini (rodadas 004, 005 e 006).

Reproduzem, com transporte simulado, os casos dos ataques
executaveis prototipo/rodadas/rodada-004-claude-ataque.py,
rodada-005-claude-ataque.py e rodada-006-claude-ataque.py: G1
(modelo listado mas recusado nao e trocado), G3a (conexao
cortada vira excecao), G3b (conta sem modelo utilizavel derruba
o script), G4 (instante comparado como texto escolhe o
resultado errado), H1 e H2 da rodada 005 (falha dentro do
tratamento de erro e resposta de forma inesperada) e H1a, H1b
e H1c da rodada 006 (texto de fora com substituto isolado no
print do tratamento, na ausencia e na gravacao final). Inclui
tambem os testes do fluxo: o trabalho claude-ataca exige
always() no if (E2) e o trabalho julgar roda cada ataque sem
pular arquivo ausente (E8).
"""
import io
import json
import os
import re
import subprocess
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

    def rodar_main_com_stdout_estrito(self):
        antigo = sys.stdout
        sys.stdout = io.TextIOWrapper(
            io.BytesIO(), encoding="utf-8", errors="strict"
        )
        try:
            return ig.main()
        finally:
            sys.stdout = antigo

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
        # Fluxo corrigido: o ataque roda mesmo com julgamento reprovado;
        # so um julgamento ou interpelacao cancelados o impedem.
        self.assertIn("always()", condicao)
        self.assertIn("needs.julgar.result != 'cancelled'", condicao)
        self.assertIn("needs.gemini-interpela.result != 'cancelled'", condicao)
        self.assertNotIn("needs.julgar.result == 'success'", condicao)


    def servidor_por_acoes(self, lista_de_modelos, acoes_por_modelo, lista_bruta=None):
        chamados = []
        posicao = {}

        def urlopen(pedido, timeout=None):
            url = pedido.full_url
            if url.endswith("/models"):
                if lista_bruta is not None:
                    return Resposta(lista_bruta)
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
            acoes = acoes_por_modelo.get(
                modelo,
                [{"candidates": [{"content": {"parts": [{"text": "1. objecao dura (x.py:1)"}]}}]}],
            )
            indice = posicao.get(modelo, 0)
            posicao[modelo] = indice + 1
            acao = acoes[min(indice, len(acoes) - 1)]
            if isinstance(acao, BaseException):
                raise acao
            if isinstance(acao, bytes):
                return Resposta(acao)
            return Resposta(json.dumps(acao).encode())

        ig.urllib.request.urlopen = urlopen
        return chamados

    def test_h1_leitura_do_corpo_de_erro_quebrada_passa_ao_proximo(self):
        class CorpoQuebrado(io.BytesIO):
            def read(self, *a):
                raise ConnectionResetError("conexao cortada lendo o corpo do erro")

        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        quebrado = urllib.error.HTTPError(
            "http://x", 503, "Service Unavailable", {}, CorpoQuebrado()
        )
        chamados = self.servidor_por_acoes(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {"gemini-2.5-flash": [quebrado]},
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertIn("gemini-3.5-flash-lite", chamados)
        self.assertTrue(
            any("objecao dura" in t for t in textos.values())
        )
        self.assertFalse(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h2_resposta_lista_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"], {"gemini-2.5-flash": [[]]}
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h2_resposta_null_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"], {"gemini-2.5-flash": [None]}
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h2_content_null_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"],
            {"gemini-2.5-flash": [{"candidates": [{"content": None}]}]},
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h2_texto_numerico_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"],
            {
                "gemini-2.5-flash": [
                    {"candidates": [{"content": {"parts": [{"text": 5}]}}]}
                ]
            },
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h2_models_lista_vira_ausencia_declarada(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes([], {}, lista_bruta=b"[]")
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertTrue(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h2_forma_invalida_passa_ao_proximo_candidato(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        chamados = self.servidor_por_acoes(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {"gemini-2.5-flash": [[]]},
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertEqual(
            chamados, ["gemini-2.5-flash", "gemini-3.5-flash-lite"]
        )
        self.assertTrue(
            any("objecao dura" in t for t in textos.values())
        )

    def test_o1b_chave_ecoadada_e_redigida_na_ausencia(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"],
            {
                "gemini-2.5-flash": [
                    http_erro(
                        400,
                        "INVALID_ARGUMENT",
                        "chave invalida: chave-de-teste",
                    )
                ]
            },
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        ausencia = next(iter(textos.values()))
        self.assertIn("Ausencia declarada", ausencia)
        self.assertNotIn("chave-de-teste", ausencia)
        self.assertIn("[chave-omitida]", ausencia)

    def test_h3_resposta_vazia_passa_ao_proximo_candidato(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        chamados = self.servidor_por_acoes(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {
                "gemini-2.5-flash": [
                    {"candidates": [{"content": {"parts": [{"text": ""}]}}]}
                ]
            },
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertEqual(
            chamados, ["gemini-2.5-flash", "gemini-3.5-flash-lite"]
        )
        self.assertTrue(
            any("objecao dura" in t for t in textos.values())
        )

    def test_h3_bloqueio_do_pedido_encerra_cedo_declarado(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        chamados = self.servidor_por_acoes(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {
                "gemini-2.5-flash": [
                    {"promptFeedback": {"blockReason": "SAFETY"}}
                ]
            },
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertEqual(chamados, ["gemini-2.5-flash"])
        ausencia = next(iter(textos.values()))
        self.assertIn("Ausencia declarada", ausencia)
        self.assertIn("SAFETY", ausencia)

    def test_h4_resultado_nao_objeto_nao_derruba_a_escolha(self):
        self.gravar_resultado(
            "resultado-muse-rodada-004.json",
            {"gravado_em": "2026-12-18T18:05:00-03:00"},
        )
        (self.pasta / "prototipo/rodadas/resultado-muse-lista.json").write_text(
            "[1, 2]"
        )
        escolhido = ig.resultado_mais_recente()
        self.assertTrue(escolhido.endswith("resultado-muse-rodada-004.json"))

    def test_h1a_corpo_de_erro_com_substituto_isolado_passa_ao_proximo(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        chamados = self.servidor_por_acoes(
            ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
            {
                "gemini-2.5-flash": [
                    http_erro(404, "NOT_FOUND", "cota excedida \ud800 hoje")
                ]
            },
        )
        codigo = self.rodar_main_com_stdout_estrito()
        textos = self.textos_de_interpelacao()
        self.assertEqual(codigo, 0)
        self.assertEqual(
            chamados, ["gemini-2.5-flash", "gemini-3.5-flash-lite"]
        )
        self.assertTrue(
            any("objecao dura" in t for t in textos.values())
        )
        self.assertFalse(
            any("Ausencia declarada" in t for t in textos.values())
        )

    def test_h1b_ausencia_com_substituto_isolado_grava_inteira(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"],
            {
                "gemini-2.5-flash": [
                    http_erro(404, "NOT_FOUND", "cota excedida \ud800 hoje")
                ]
            },
        )
        codigo = self.rodar_main_com_stdout_estrito()
        textos = self.textos_de_interpelacao()
        ausencia = next(iter(textos.values()))
        self.assertEqual(codigo, 0)
        self.assertIn("Ausencia declarada", ausencia)
        self.assertIn("cota excedida", ausencia)
        self.assertIn("\ufffd", ausencia)
        self.assertNotIn("\ud800", ausencia)
        self.assertTrue(ausencia.endswith("registro de disputas.\n"))
        destino = ig.gravar_ausencia_declarada(9, "motivo \ud800 direto")
        direto = (self.pasta / destino).read_text(encoding="utf-8")
        self.assertIn("motivo \ufffd direto", direto)

    def test_h1c_texto_com_substituto_isolado_grava_inteiro(self):
        self.gravar_resultado(
            "resultado-muse-x.json",
            {"gravado_em": "2026-12-18T10:00:00-03:00"},
        )
        self.servidor_por_acoes(
            ["gemini-2.5-flash"],
            {
                "gemini-2.5-flash": [
                    {
                        "candidates": [
                            {
                                "content": {
                                    "parts": [
                                        {"text": "objecao \ud800 dura"}
                                    ]
                                }
                            }
                        ]
                    }
                ]
            },
        )
        codigo = ig.main()
        textos = self.textos_de_interpelacao()
        texto = next(iter(textos.values()))
        self.assertEqual(codigo, 0)
        self.assertIn("objecao \ufffd dura", texto)
        self.assertTrue(texto.endswith("dura\n"))
        self.assertNotIn("Ausencia declarada", texto)
        (self.pasta / "prototipo/rodadas/interpelacao-gemini-004.md").unlink()
        self.servidor_por_acoes(["gemini-2.5-flash"], {})
        substituir_original = ig.os.replace
        chamadas = {"n": 0}

        def substituir_falho(origem, destino):
            chamadas["n"] += 1
            if chamadas["n"] == 1:
                raise OSError("disco cheio simulado")
            return substituir_original(origem, destino)

        ig.os.replace = substituir_falho
        try:
            codigo = ig.main()
        finally:
            ig.os.replace = substituir_original
        textos = self.textos_de_interpelacao()
        ausencia = next(iter(textos.values()))
        self.assertEqual(codigo, 0)
        self.assertIn("Ausencia declarada", ausencia)
        self.assertIn("gravacao final da interpelacao falhou", ausencia)
        self.assertTrue(ausencia.endswith("registro de disputas.\n"))
        temporarios = list(
            (self.pasta / "prototipo/rodadas").glob("tmp*")
        )
        self.assertEqual(temporarios, [])

    def test_ci_julgar_exige_ataques_sem_pular_ausente(self):
        # Mecanismo novo (juiz paralelo): a matriz cobre os ataques
        # obrigatorios de ataques-do-juiz.json e o
        # agregador reprova quando falta medicao de qualquer ataque.
        # Invariante preservada: ataque ausente reprova, nunca pula.
        fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(
            encoding="utf-8"
        )
        bloco_ataques = re.search(
            r"^  julgar_ataques:\n(.*?)(?=^  \S|\Z)", fluxo, re.S | re.M
        ).group(1)
        lista = json.loads((RAIZ / "prototipo/rodadas/ataques-do-juiz.json")
                           .read_text(encoding="utf-8"))
        matriz = re.search(r"ataque: (\[.*\])", bloco_ataques).group(1)
        self.assertEqual(json.loads(matriz), lista["obrigatorios"])
        self.assertTrue(lista["obrigatorios"])
        # nenhum ataque some em silencio: ou e obrigatorio, ou tem motivo escrito
        self.assertEqual(
            sorted(lista["obrigatorios"] + list(lista["historicos"])),
            [f"{n:03d}" for n in range(2, 17)])
        self.assertTrue(all(m.strip() for m in lista["historicos"].values()))
        bloco = re.search(
            r"^  julgar:\n(.*?)(?=^  \S|\Z)", fluxo, re.S | re.M
        ).group(1)
        self.assertIn("esperados", bloco)
        self.assertIn("falta", bloco)
        self.assertIn("sys.exit(0 if ok else 1)", bloco)
        self.assertNotRegex(
            bloco,
            r"if\s+\[\s*-f[^\n]*\]\s*;\s*then\s*\n\s*python -I prototipo/rodadas/rodada-\d+-claude-ataque\.py",
        )
        script_bruto = re.search(
            r"python -m unittest discover -s testes\n(.*?)\n\n  gemini-interpela:",
            fluxo,
            re.S,
        ).group(1)
        linhas = [
            re.sub(r"^ {10}", "", linha)
            for linha in script_bruto.splitlines()
        ]
        script = "\n".join(linhas).replace(
            "python -I", f"{sys.executable} -I"
        )
        pasta = Path(tempfile.mkdtemp())
        (pasta / "prototipo/rodadas").mkdir(parents=True)
        for numero in ("002", "003", "005"):
            (
                pasta / f"prototipo/rodadas/rodada-{numero}-claude-ataque.py"
            ).write_text("")
        resultado = subprocess.run(
            ["bash", "-e", "-c", script],
            cwd=pasta,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(resultado.returncode, 0)


if __name__ == "__main__":
    unittest.main()
