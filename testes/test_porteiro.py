"""Testes do Porteiro: origem provada, registro sem circularidade,
prova de zero cartao, conferencia no historico e trava de
configuracao. Interface de programacao simulada, sem rede.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kernel"))

import porteiro

REPO = "gazzire/fusion"
CABECA = "a" * 40


def ambiente_valido():
    return {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "50570000001",
            "GITHUB_RUN_ATTEMPT": "1", "GITHUB_TOKEN": "token-efemero"}


def abrir_com(respostas):
    def abrir(url, cabecalhos):
        for trecho, resposta in respostas.items():
            if trecho in url:
                return resposta
        return 404, ""
    return abrir


def execucao_json(status="in_progress", head_sha=CABECA, repo=REPO):
    return json.dumps({"status": status, "head_sha": head_sha,
                       "repository": {"full_name": repo}})


class Origem(unittest.TestCase):
    def test_origem_valida_confirma_na_interface(self):
        abrir = abrir_com({"/actions/runs/": (200, execucao_json())})
        execucao = porteiro.validar_origem(
            REPO, CABECA, ambiente=ambiente_valido(), abrir=abrir)
        self.assertEqual(execucao["status"], "in_progress")

    def test_fora_do_github_recusa(self):
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(REPO, CABECA, ambiente={},
                                    abrir=abrir_com({}))

    def test_variavel_falsificada_sem_execucao_real_recusa(self):
        # Ambiente declara estar no GitHub, mas a interface nao
        # confirma a execucao: a declaracao sozinha nao vale.
        abrir = abrir_com({"/actions/runs/": (404, "")})
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(
                REPO, CABECA, ambiente=ambiente_valido(), abrir=abrir)

    def test_execucao_encerrada_recusa(self):
        abrir = abrir_com(
            {"/actions/runs/": (200, execucao_json(status="completed"))})
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(
                REPO, CABECA, ambiente=ambiente_valido(), abrir=abrir)

    def test_cabeca_divergente_recusa(self):
        abrir = abrir_com(
            {"/actions/runs/": (200, execucao_json(head_sha="b" * 40))})
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(
                REPO, CABECA, ambiente=ambiente_valido(), abrir=abrir)

    def test_repositorio_errado_recusa(self):
        abrir = abrir_com(
            {"/actions/runs/": (200, execucao_json(repo="outro/repo"))})
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(
                REPO, CABECA, ambiente=ambiente_valido(), abrir=abrir)

    def test_sem_credencial_efemera_recusa(self):
        ambiente = ambiente_valido()
        del ambiente["GITHUB_TOKEN"]
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(REPO, CABECA, ambiente=ambiente,
                                    abrir=abrir_com({}))

    def test_cabeca_esperada_vazia_recusa(self):
        abrir = abrir_com({"/actions/runs/": (200, execucao_json())})
        with self.assertRaises(porteiro.ErroPorteiro):
            porteiro.validar_origem(
                REPO, "", ambiente=ambiente_valido(), abrir=abrir)


class Registro(unittest.TestCase):
    def test_registro_sem_circularidade(self):
        abrir = abrir_com({"/actions/runs/": (200, execucao_json())})
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "registro.jsonl"
            entrada = porteiro.registrar_escrita(
                caminho, REPO, "executor",
                ["prototipo/rodadas/resultado.json"], CABECA,
                ambiente=ambiente_valido(), abrir=abrir, papel="ciclo")
            self.assertEqual(entrada["origem"], "github_actions")
            self.assertEqual(entrada["head_sha_base"], CABECA)
            # A entrada nao declara a impressao do proprio commit.
            self.assertNotIn("commit_sha", entrada)
            lidas = porteiro.ler_registro(caminho)
            self.assertEqual(len(lidas), 1)
            self.assertEqual(lidas[0]["ator"], "executor")

    def test_registro_recusa_origem_invalida_sem_gravar(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "registro.jsonl"
            with self.assertRaises(porteiro.ErroPorteiro):
                porteiro.registrar_escrita(
                    caminho, REPO, "executor", ["x.py"], CABECA,
                    ambiente={}, abrir=abrir_com({}), papel="ciclo")
            self.assertEqual(porteiro.ler_registro(caminho), [])

    def test_registro_recusa_ator_ou_arquivos_vazios(self):
        abrir = abrir_com({"/actions/runs/": (200, execucao_json())})
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "registro.jsonl"
            with self.assertRaises(porteiro.ErroPorteiro):
                porteiro.registrar_escrita(
                    caminho, REPO, "", ["x.py"], CABECA,
                    ambiente=ambiente_valido(), abrir=abrir, papel="ciclo")
            with self.assertRaises(porteiro.ErroPorteiro):
                porteiro.registrar_escrita(
                    caminho, REPO, "executor", [], CABECA,
                    ambiente=ambiente_valido(), abrir=abrir, papel="ciclo")
            self.assertEqual(porteiro.ler_registro(caminho), [])

    def test_ler_registro_linha_truncada_aponta_numero_da_linha(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "registro.jsonl"
            caminho.write_text('{"ator": "executor"}\n{"ator": "trunc\n', encoding="utf-8")
            with self.assertRaises(porteiro.ErroPorteiro) as ctx:
                porteiro.ler_registro(caminho)
            self.assertIn("linha 2", str(ctx.exception))


class ProvaZeroCartao(unittest.TestCase):
    def entrada(self, run_id="1"):
        return {"ator": "executor", "arquivos": ["x.py"],
                "run_id": run_id, "run_attempt": "1",
                "head_sha_base": CABECA, "origem": "github_actions"}

    def test_janela_limpa_aprova(self):
        aprovado, motivos = porteiro.prova_zero_cartao(
            [self.entrada()],
            [{"sha": "c" * 40, "autor": "github-actions[bot]"}],
            [{"id": 1, "status": "completed"}])
        self.assertTrue(aprovado, motivos)

    def test_commit_fora_da_porta_reprova(self):
        aprovado, motivos = porteiro.prova_zero_cartao(
            [self.entrada()],
            [{"sha": "c" * 40, "autor": "gazzire"}],
            [{"id": 1, "status": "completed"}])
        self.assertFalse(aprovado)
        self.assertTrue(any("fora da porta unica" in m for m in motivos))

    def test_espera_humana_reprova(self):
        aprovado, motivos = porteiro.prova_zero_cartao(
            [self.entrada()],
            [{"sha": "c" * 40, "autor": "github-actions[bot]"}],
            [{"id": 2, "status": "action_required"}])
        self.assertFalse(aprovado)
        self.assertTrue(any("esperou aprovacao humana" in m
                            for m in motivos))

    def test_autor_claude_robo_aprova(self):
        aprovado, motivos = porteiro.prova_zero_cartao(
            [self.entrada()],
            [{"sha": "c" * 40, "autor": "claude[bot]"}],
            [{"id": 1, "status": "completed"}])
        self.assertTrue(aprovado, motivos)

    def test_gravacao_sem_registro_reprova(self):
        aprovado, motivos = porteiro.prova_zero_cartao(
            [],
            [{"sha": "c" * 40, "autor": "github-actions[bot]"}],
            [{"id": 1, "status": "completed"}])
        self.assertFalse(aprovado)

    def test_entrada_sem_origem_provada_reprova(self):
        entrada = self.entrada()
        entrada["origem"] = "conector"
        aprovado, motivos = porteiro.prova_zero_cartao(
            [entrada],
            [{"sha": "c" * 40, "autor": "github-actions[bot]"}],
            [{"id": 1, "status": "completed"}])
        self.assertFalse(aprovado)


class Historico(unittest.TestCase):
    def test_entrada_com_commit_resultante_confere(self):
        entradas = [{"run_id": "1", "head_sha_base": CABECA,
                     "origem": "github_actions"}]
        historico = [{"sha": "c" * 40, "pai": CABECA,
                      "autor": "github-actions[bot]"}]
        aprovado, motivos = porteiro.conferir_registro_no_historico(
            entradas, historico)
        self.assertTrue(aprovado, motivos)

    def test_entrada_sem_commit_resultante_reprova(self):
        entradas = [{"run_id": "1", "head_sha_base": CABECA,
                     "origem": "github_actions"}]
        aprovado, motivos = porteiro.conferir_registro_no_historico(
            entradas, [])
        self.assertFalse(aprovado)

    def test_um_commit_filho_nao_cobre_duas_entradas(self):
        entradas = [
            {"run_id": "1", "head_sha_base": CABECA, "origem": "github_actions"},
            {"run_id": "2", "head_sha_base": CABECA, "origem": "github_actions"},
        ]
        historico = [{"sha": "c" * 40, "pai": CABECA, "autor": "github-actions[bot]"}]
        aprovado, motivos = porteiro.conferir_registro_no_historico(entradas, historico)
        self.assertFalse(aprovado)
        self.assertEqual(len(motivos), 1)


class Configuracao(unittest.TestCase):
    def test_politica_lida(self):
        abrir = abrir_com({"fork-pr-contributor-approval": (
            200, json.dumps({"approval_policy": "first_time_contributors"}))})
        resultado = porteiro.checar_configuracao(
            REPO, ambiente=ambiente_valido(), abrir=abrir)
        self.assertTrue(resultado["verificado"])
        self.assertEqual(resultado["politica"], "first_time_contributors")

    def test_leitura_impossivel_declara_nao_verificado(self):
        abrir = abrir_com({"fork-pr-contributor-approval": (404, "")})
        resultado = porteiro.checar_configuracao(
            REPO, ambiente=ambiente_valido(), abrir=abrir)
        self.assertFalse(resultado["verificado"])
        self.assertIsNone(resultado["politica"])

    def test_politica_bloqueante_declara_trava_ativa(self):
        abrir = abrir_com({"fork-pr-contributor-approval": (
            200, json.dumps({"approval_policy": "first_time_contributors"}))})
        resultado = porteiro.checar_configuracao(
            REPO, ambiente=ambiente_valido(), abrir=abrir)
        self.assertTrue(resultado["verificado"])
        self.assertTrue(resultado["trava_ativa"])


if __name__ == "__main__":
    unittest.main()
