"""Separacao de identidades: papel no registro de escritas e na prova de zero cartoes."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("GITHUB_REPOSITORY", "gazzire/fusion")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "prototipo"))
sys.path.insert(0, str(RAIZ / "kernel"))

import porteiro  # noqa: E402
import prova_zero_cartao as prova  # noqa: E402
import registrar_escrita_ciclo as registrar_ciclo  # noqa: E402

REPO = "gazzire/fusion"
CABECA = "a" * 40
AMBIENTE = {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "900", "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_TOKEN": "t"}


def interface(fluxo, evento="push", quem="github-actions[bot]"):
    def abrir(url, cabecalhos):
        return 200, json.dumps({"status": "in_progress", "head_sha": CABECA,
                                "repository": {"full_name": REPO},
                                "path": ".github/workflows/%s@refs/heads/main" % fluxo,
                                "event": evento, "actor": {"login": quem}})
    return abrir


class TestRegistroDeclaraOPapel(unittest.TestCase):
    def registrar(self, ator="x", **kw):
        fluxo = kw.pop("fluxo", "claude-ataca.yml")
        extra = {k: kw.pop(k) for k in ("evento", "quem") if k in kw}
        with tempfile.TemporaryDirectory() as t:
            r = Path(t) / "r.jsonl"
            try:
                return porteiro.registrar_escrita(r, REPO, ator, ["a.py"], CABECA, ambiente=AMBIENTE,
                                                  abrir=interface(fluxo, **extra), **kw)
            except porteiro.ErroPorteiro:
                self.assertFalse(r.exists(), "recusa nao grava")
                raise

    def recusa(self, motivo, **kw):
        with self.assertRaises(porteiro.ErroPorteiro) as c:
            self.registrar(**kw)
        self.assertIn(motivo, str(c.exception))

    def test_ciclo_grava_papel_e_origem_provada(self):
        e = self.registrar(papel="ciclo")
        self.assertEqual((e["papel"], e["fluxo"], e["evento"]), ("ciclo", "claude-ataca.yml", "push"))

    def test_autor_conhecido_do_ciclo_tem_o_papel_deduzido(self):
        self.assertEqual(self.registrar(ator="governanta-github", fluxo="governanta.yml")["papel"], "ciclo")

    def test_recusas_nomeadas(self):
        self.recusa("papel_nao_declarado")
        self.recusa("papel_desconhecido", papel="muse")
        self.recusa("papel_divergente", papel="ciclo", fluxo="conserto.yml")
        self.recusa("papel_divergente", papel="dono", quem="github-actions[bot]", evento="workflow_dispatch")
        self.recusa("papel_divergente", papel="dono", quem="gazzire", evento="push")

    def test_dono_vale_por_disparo_manual_do_dono_do_repositorio(self):
        e = self.registrar(papel="dono", fluxo="conserto.yml", evento="workflow_dispatch", quem="gazzire")
        self.assertEqual(e["papel"], "dono")

    def test_assunto_da_gravacao_separa_reparo_de_ciclo(self):
        self.assertEqual(registrar_ciclo.papel_da_gravacao("Reparo: restaurar base"), "reparo")
        self.assertEqual(registrar_ciclo.papel_da_gravacao("FUSION: ataque do Claude"), "ciclo")


def entrada(papel=None, run="1", fluxo="", instante="2026-12-20T10:00:00+00:00", **kw):
    e = {"ator": "a", "run_id": run, "origem": "github_actions", "instante_utc": instante,
         "arquivos": ["a.py"], "head_sha_base": CABECA, "fluxo": fluxo, "evento": "push",
         "disparado_por": "github-actions[bot]"}
    if papel:
        e["papel"] = papel
    e.update(kw)
    return e


class TestProvaConfereOPapel(unittest.TestCase):
    def conferir(self, entradas, execucoes=(), desde=None):
        return porteiro.conferir_papeis(entradas, list(execucoes), REPO, desde)

    def test_origem_da_interface_vale_mais_que_a_gravada(self):
        motivos, por = self.conferir([entrada("ciclo", fluxo="claude-ataca.yml")],
                                     [{"id": 1, "path": ".github/workflows/conserto.yml"}])
        self.assertIn("papel_divergente", motivos[0])
        self.assertEqual(por["ciclo"], [])

    def test_recusas_nomeadas(self):
        for e, motivo in ((entrada("muse"), "papel_desconhecido"),
                          (entrada("ciclo"), "papel_sem_origem_conferivel"),
                          (entrada("dono", fluxo="x.yml"), "papel_divergente")):
            motivos, _ = self.conferir([e])
            self.assertIn(motivo, motivos[0])

    def test_historico_antigo_legivel_na_transicao_e_recusado_depois_dela(self):
        antiga = entrada(instante="2026-12-19T00:00:00+00:00")
        nova = entrada(instante="2026-12-21T00:00:00+00:00")
        self.assertEqual(self.conferir([antiga, nova])[0], [])          # nada declarado
        motivos, por = self.conferir([antiga, nova], desde="2026-12-20T00:00:00+00:00")
        self.assertEqual(len(motivos), 1)
        self.assertIn("entrada_sem_papel", motivos[0])
        self.assertEqual(por["transicao"], [antiga])
        self.assertIn("ilegivel", self.conferir([], desde="ontem")[0][0])

    def test_registro_historico_do_repositorio_e_legivel(self):
        entradas = porteiro.ler_registro(prova.REGISTRO)
        motivos, por = self.conferir(entradas)
        self.assertEqual(motivos, [])
        # O historico sem papel e transicao legivel; a entrada do ponto de
        # salvamento da Governanta (172a90b) ja nasce com papel ciclo
        # conferivel, entao a contagem fecha por classificacao, nao por
        # exigir que toda entrada esteja em transicao.
        sem_papel = [e for e in entradas if not e.get("papel")]
        self.assertEqual(len(por["transicao"]), len(sem_papel))
        self.assertEqual(sum(len(v) for v in por.values()), len(entradas))


class TestProvaDeZeroCartaoNomeiaOReparo(unittest.TestCase):
    def rodar(self, entradas):
        originais = (prova.base_da_janela, prova.commits_da_janela, prova.shas_da_janela,
                     prova.REGISTRO, prova._git)
        with tempfile.TemporaryDirectory() as t:
            registro = Path(t) / "r.jsonl"
            registro.write_text("".join(json.dumps(e) + "\n" for e in entradas), encoding="utf-8")
            prova.base_da_janela = lambda executar=None: CABECA
            prova.commits_da_janela = lambda base, executar=None: [
                {"sha": "b" * 40, "pai": CABECA, "autor": "github-actions[bot]", "arquivos": ["a.py"]}]
            prova.shas_da_janela = lambda base, executar=None: []
            prova.REGISTRO = registro
            prova._git = lambda *a, **k: "2026-12-20T00:00:00+00:00"
            saida = io.StringIO()
            try:
                with contextlib.redirect_stdout(saida):
                    codigo = prova.main(abrir=lambda u, c: {"workflow_runs": []})
            finally:
                (prova.base_da_janela, prova.commits_da_janela, prova.shas_da_janela,
                 prova.REGISTRO, prova._git) = originais
        return codigo, saida.getvalue()

    def test_reparo_e_nomeado_e_nao_conta_como_ciclo(self):
        codigo, saida = self.rodar([entrada("reparo")])
        self.assertEqual(codigo, 0, saida)
        self.assertIn("reparo, nao conta como escrita do ciclo", saida)
        self.assertIn("ciclo 0, dono 0, reparo 1", saida)

    def test_reparo_fora_da_janela_do_ciclo_fica_nomeado(self):
        codigo, saida = self.rodar([entrada("ciclo", fluxo="claude-ataca.yml"),
                                    entrada("reparo", run="55", head_sha_base="c" * 40)])
        self.assertEqual(codigo, 0, saida)
        self.assertIn("reparo fora da janela", saida)
        self.assertIn("ciclo 1, dono 0, reparo 0", saida)

    def test_papel_divergente_reprova_a_prova(self):
        codigo, saida = self.rodar([entrada("ciclo", fluxo="conserto.yml")])
        self.assertEqual(codigo, 1)
        self.assertIn("papel_divergente", saida)


if __name__ == "__main__":
    unittest.main()
