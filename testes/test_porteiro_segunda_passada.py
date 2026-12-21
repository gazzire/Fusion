"""Dívidas de segunda passada do Porteiro: trava entre processos, nova tentativa com espera
crescente e conferência dos arquivos da entrada contra o commit. Sem rede, sem chave."""
import json
import multiprocessing
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "kernel"))
import porteiro  # noqa: E402

REPO = "gazzire/fusion"
CABECA = "a" * 40
AMBIENTE = {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "7", "GITHUB_TOKEN": "t"}


def execucao_ok(url, cabecalhos):
    return 200, json.dumps({"status": "in_progress", "head_sha": CABECA, "repository": {"full_name": REPO}})


def _gravar_varias(caminho, ator, quantas):
    # processo filho: usa o mesmo módulo e a mesma trava
    sys.path.insert(0, str(RAIZ / "kernel"))
    import porteiro as p
    for i in range(quantas):
        p.registrar_escrita(caminho, REPO, ator, ["f-%s-%d.txt" % (ator, i)], CABECA,
                            ambiente=AMBIENTE, abrir=execucao_ok, papel="ciclo")


class TestTravaEntreProcessos(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.registro = Path(self._t.name) / "registro.jsonl"

    def test_trava_exclusiva_segura_o_segundo_e_recusa_nomeada(self):
        with porteiro.trava_do_registro(self.registro):
            with self.assertRaises(porteiro.ErroPorteiro) as c:
                with porteiro.trava_do_registro(self.registro, espera=0.2):
                    pass
        self.assertIn("registro.jsonl.lock", str(c.exception))
        self.assertIn("segurada por outro processo", str(c.exception))

    def test_trava_e_liberada_na_saida_e_na_excecao(self):
        with porteiro.trava_do_registro(self.registro):
            pass
        self.assertFalse(Path(str(self.registro) + ".lock").exists())
        with self.assertRaises(RuntimeError):
            with porteiro.trava_do_registro(self.registro):
                raise RuntimeError("falha no meio")
        self.assertFalse(Path(str(self.registro) + ".lock").exists())

    def test_registrar_escrita_recusa_com_trava_presa_e_nao_grava(self):
        original = porteiro.ESPERA_TRAVA_S
        porteiro.ESPERA_TRAVA_S = 0.2
        self.addCleanup(setattr, porteiro, "ESPERA_TRAVA_S", original)
        Path(str(self.registro) + ".lock").write_text("999", encoding="ascii")
        with self.assertRaises(porteiro.ErroPorteiro) as c:
            porteiro.registrar_escrita(self.registro, REPO, "ator", ["a.txt"], CABECA,
                                       ambiente=AMBIENTE, abrir=execucao_ok, papel="ciclo")
        self.assertIn("trava", str(c.exception))
        self.assertFalse(self.registro.exists())

    def test_trava_velha_de_processo_morto_e_retirada(self):
        lock = Path(str(self.registro) + ".lock")
        lock.write_text("999", encoding="ascii")
        velho = time.time() - porteiro.TRAVA_VELHA_S - 5
        os.utime(lock, (velho, velho))
        porteiro.registrar_escrita(self.registro, REPO, "ator", ["a.txt"], CABECA,
                                   ambiente=AMBIENTE, abrir=execucao_ok, papel="ciclo")
        self.assertEqual(len(porteiro.ler_registro(self.registro)), 1)
        self.assertFalse(lock.exists())

    def test_processos_reais_nao_perdem_nem_misturam_linhas(self):
        procs = [multiprocessing.Process(target=_gravar_varias, args=(str(self.registro), "p%d" % n, 8))
                 for n in range(4)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(60)
            self.assertEqual(p.exitcode, 0)
        entradas = porteiro.ler_registro(self.registro)  # linha misturada levantaria ErroPorteiro
        self.assertEqual(len(entradas), 32)
        self.assertEqual(len({e["arquivos"][0] for e in entradas}), 32)


class TestNovaTentativaComEsperaCrescente(unittest.TestCase):
    def setUp(self):
        self.esperas = []
        original = porteiro._dormir
        porteiro._dormir = self.esperas.append
        self.addCleanup(setattr, porteiro, "_dormir", original)

    def abrir_sequencia(self, respostas):
        pilha = list(respostas)
        chamadas = []

        def abrir(url, cabecalhos):
            chamadas.append(url)
            item = pilha.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return abrir, chamadas

    def test_erro_passageiro_tenta_de_novo_com_espera_crescente_e_ao_fim_confirma(self):
        abrir, chamadas = self.abrir_sequencia([OSError("rede"), (503, ""), execucao_ok("", {})])
        execucao = porteiro.validar_origem(REPO, CABECA, ambiente=AMBIENTE, abrir=abrir)
        self.assertEqual(execucao["head_sha"], CABECA)
        self.assertEqual(len(chamadas), 3)
        self.assertEqual(self.esperas, [porteiro.ESPERA_INICIAL_S, porteiro.ESPERA_INICIAL_S * 2])

    def test_http_error_5xx_e_429_tambem_contam_como_passageiros(self):
        erro = urllib.error.HTTPError("u", 502, "x", {}, None)
        abrir, chamadas = self.abrir_sequencia([erro, (429, ""), execucao_ok("", {})])
        porteiro.validar_origem(REPO, CABECA, ambiente=AMBIENTE, abrir=abrir)
        self.assertEqual(len(chamadas), 3)

    def test_esgotadas_as_tentativas_recusa_nomeada_com_o_estado(self):
        abrir, chamadas = self.abrir_sequencia([(503, "")] * porteiro.TENTATIVAS_API)
        with self.assertRaises(porteiro.ErroPorteiro) as c:
            porteiro.validar_origem(REPO, CABECA, ambiente=AMBIENTE, abrir=abrir)
        self.assertIn("nao confirmada", str(c.exception))
        self.assertIn("503", str(c.exception))
        self.assertEqual(len(chamadas), porteiro.TENTATIVAS_API)

    def test_resposta_definitiva_nao_tenta_de_novo(self):
        for estado in (401, 403, 404, 422):
            self.esperas.clear()
            abrir, chamadas = self.abrir_sequencia([(estado, "")])
            with self.assertRaises(porteiro.ErroPorteiro):
                porteiro.validar_origem(REPO, CABECA, ambiente=AMBIENTE, abrir=abrir)
            self.assertEqual((len(chamadas), self.esperas), (1, []), estado)

    def test_checar_configuracao_tambem_repete_e_nunca_aprova_no_silencio(self):
        abrir, _ = self.abrir_sequencia([(500, "")] * porteiro.TENTATIVAS_API)
        r = porteiro.checar_configuracao(REPO, ambiente=AMBIENTE, abrir=abrir)
        self.assertFalse(r["verificado"])


class TestListaDeArquivosDaEntrada(unittest.TestCase):
    def entrada(self, arquivos, base="b" * 40):
        return {"ator": "x", "arquivos": arquivos, "run_id": "9", "head_sha_base": base, "origem": "github_actions"}

    def commit(self, arquivos, pai="b" * 40):
        c = {"sha": "c" * 40, "pai": pai, "autor": "github-actions[bot]"}
        if arquivos is not None:
            c["arquivos"] = arquivos
        return c

    def test_lista_igual_confere(self):
        ok, motivos = porteiro.conferir_registro_no_historico(
            [self.entrada(["a.py", "b.py"])], [self.commit(["b.py", "a.py"])])
        self.assertTrue(ok, motivos)

    def test_arquivo_do_registro_fica_fora_da_conta_nos_dois_lados(self):
        reg = porteiro.ARQUIVO_DO_REGISTRO
        ok, _ = porteiro.conferir_registro_no_historico([self.entrada(["a.py", reg])], [self.commit(["a.py"])])
        self.assertTrue(ok)
        ok, _ = porteiro.conferir_registro_no_historico([self.entrada(["a.py"])], [self.commit(["a.py", reg])])
        self.assertTrue(ok)

    def test_entrada_lista_arquivo_que_o_commit_nao_gravou_recusa_nomeada(self):
        ok, motivos = porteiro.conferir_registro_no_historico(
            [self.entrada(["a.py", "fantasma.py"])], [self.commit(["a.py"])])
        self.assertFalse(ok)
        self.assertEqual(len(motivos), 1)
        self.assertIn("lista fantasma.py, que o commit", motivos[0])
        self.assertIn("nao gravou", motivos[0])

    def test_commit_grava_arquivo_que_a_entrada_nao_lista_recusa_nomeada(self):
        ok, motivos = porteiro.conferir_registro_no_historico(
            [self.entrada(["a.py"])], [self.commit(["a.py", "escondido.py"])])
        self.assertFalse(ok)
        self.assertIn("gravou escondido.py, que a entrada da execucao 9 nao lista", motivos[0])

    def test_commit_sem_lista_no_historico_nao_e_conferido_e_o_resto_segue_igual(self):
        ok, _ = porteiro.conferir_registro_no_historico([self.entrada(["a.py"])], [self.commit(None)])
        self.assertTrue(ok)

    def test_entrada_sem_commit_continua_com_o_motivo_antigo(self):
        ok, motivos = porteiro.conferir_registro_no_historico([self.entrada(["a.py"], base="z" * 40)], [self.commit(["a.py"])])
        self.assertFalse(ok)
        self.assertIn("sem commit resultante", motivos[0])

    def test_prova_de_zero_cartao_traz_os_arquivos_do_commit(self):
        sys.path.insert(0, str(RAIZ / "prototipo"))
        import prova_zero_cartao as prova

        def executar(comando, **kw):
            saida = {"log": "%s|%s|github-actions[bot]" % ("c" * 40, "b" * 40),
                     "show": "x.py\ny.py"}[comando[1]]
            return type("P", (), {"stdout": saida + "\n"})()
        commits = prova.commits_da_janela("b" * 40, executar=executar)
        self.assertEqual(commits[0]["arquivos"], ["x.py", "y.py"])


if __name__ == "__main__":
    unittest.main()
