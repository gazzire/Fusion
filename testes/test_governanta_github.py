"""Testes da governanta dentro do GitHub e da prova de zero cartão.
Modelo e interface de programação simulados, sem rede.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

import governanta_github as governanta
import porteiro

CABECA = "a" * 40


def resposta_modelo(arquivos=None, resultado=None):
    corpo = {"arquivos": arquivos or {"prototipo/novo.py": "x = 1\n"},
             "resultado": resultado or {"construido": ["prototipo/novo.py:1"],
                                        "testes": "ok"}}
    return json.dumps({"choices": [{"message": {
        "content": json.dumps(corpo)}}]})


def abrir_modelo(respostas):
    def abrir(url, dados, cabecalhos):
        for trecho, resposta in respostas.items():
            if trecho in url:
                return resposta
        return 404, ""
    return abrir


def ambiente_modelo():
    return {"GROQ_API_KEY": "chave-teste"}


def executar_falso_ok(comando, **kwargs):
    class Processo:
        returncode = 0
        stdout = "OK"
        stderr = ""
    if comando[:2] == ["git", "rev-parse"]:
        Processo.stdout = CABECA
    return Processo()


class Modelo(unittest.TestCase):
    def test_primeiro_modelo_responde(self):
        abrir = abrir_modelo({"groq.com": (200, resposta_modelo())})
        nome, texto = governanta.chamar_modelo(
            [{"role": "user", "content": "oi"}],
            ambiente=ambiente_modelo(), abrir=abrir)
        self.assertEqual(nome, "groq")

    def test_reserva_quando_primeiro_falha(self):
        ambiente = {"GROQ_API_KEY": "x", "MISTRAL_API_KEY": "y"}
        abrir = abrir_modelo({"groq.com": (500, ""),
                              "mistral.ai": (200, resposta_modelo())})
        nome, _ = governanta.chamar_modelo(
            [{"role": "user", "content": "oi"}],
            ambiente=ambiente, abrir=abrir)
        self.assertEqual(nome, "mistral")

    def test_sem_modelo_nomeia_tentativas(self):
        with self.assertRaises(governanta.ErroGovernanta) as ctx:
            governanta.chamar_modelo(
                [{"role": "user", "content": "oi"}],
                ambiente={}, abrir=abrir_modelo({}))
        self.assertIn("groq: sem chave", str(ctx.exception))


class Caminhos(unittest.TestCase):
    def test_fluxo_proibido(self):
        with self.assertRaises(governanta.ErroGovernanta):
            governanta.validar_caminhos([".github/workflows/x.yml"])

    def test_porteiro_proibido(self):
        with self.assertRaises(governanta.ErroGovernanta):
            governanta.validar_caminhos(["kernel/porteiro.py"])

    def test_fuga_de_caminho_proibida(self):
        with self.assertRaises(governanta.ErroGovernanta):
            governanta.validar_caminhos(["../fora.py"])


class Construcao(unittest.TestCase):
    def test_constroi_e_testa(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            abrir = abrir_modelo({"groq.com": (200, resposta_modelo())})
            arquivos, resultado, modelo, ok, _ = governanta.construir(
                {"tarefa": "teste"}, {}, "desenho",
                ambiente=ambiente_modelo(), abrir=abrir, raiz=raiz,
                executar=executar_falso_ok)
            self.assertTrue(ok)
            self.assertEqual(modelo, "groq")
            self.assertTrue((raiz / "prototipo/novo.py").exists())

    def test_repara_uma_vez_apos_falha(self):
        chamadas = {"n": 0}

        def executar(comando, **kwargs):
            class Processo:
                stdout = ""
                stderr = "FALHOU"
            chamadas["n"] += 1
            Processo.returncode = 1 if chamadas["n"] == 1 else 0
            return Processo()

        with tempfile.TemporaryDirectory() as pasta:
            abrir = abrir_modelo({"groq.com": (200, resposta_modelo())})
            _, _, _, ok, _ = governanta.construir(
                {"tarefa": "teste"}, {}, "desenho",
                ambiente=ambiente_modelo(), abrir=abrir,
                raiz=Path(pasta), executar=executar)
            self.assertTrue(ok)
            self.assertEqual(chamadas["n"], 2)

    def test_segunda_falha_declara_sem_aprovar(self):
        def executar(comando, **kwargs):
            class Processo:
                returncode = 1
                stdout = ""
                stderr = "FALHOU"
            return Processo()

        with tempfile.TemporaryDirectory() as pasta:
            abrir = abrir_modelo({"groq.com": (200, resposta_modelo())})
            _, _, _, ok, saida = governanta.construir(
                {"tarefa": "teste"}, {}, "desenho",
                ambiente=ambiente_modelo(), abrir=abrir,
                raiz=Path(pasta), executar=executar)
            self.assertFalse(ok)
            self.assertIn("FALHOU", saida)


class RegistroPorteiro(unittest.TestCase):
    def test_resultado_registra_escrita(self):
        def abrir_porteiro(url, cabecalhos):
            return 200, json.dumps({
                "status": "in_progress", "head_sha": CABECA,
                "repository": {"full_name": "gazzire/fusion"}})

        ambiente = {"GITHUB_ACTIONS": "true",
                    "GITHUB_RUN_ID": "50570000002",
                    "GITHUB_RUN_ATTEMPT": "1",
                    "GITHUB_TOKEN": "token"}
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            caminho = governanta.gravar_resultado_e_registrar(
                "teste", {"prototipo/novo.py": "x = 1\n"},
                {"construido": []}, "groq", True, "OK",
                ambiente=ambiente, abrir_porteiro=abrir_porteiro,
                raiz=raiz, executar=executar_falso_ok)
            resultado = json.loads(
                (raiz / caminho).read_text(encoding="utf-8"))
            self.assertEqual(resultado["governanta"], "governanta-github")
            entradas = porteiro.ler_registro(raiz / governanta.REGISTRO)
            self.assertEqual(len(entradas), 1)
            self.assertEqual(entradas[0]["head_sha_base"], CABECA)
            self.assertIn(caminho, entradas[0]["arquivos"])


if __name__ == "__main__":
    unittest.main()
