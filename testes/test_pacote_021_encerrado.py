"""Pacote 021 encerrado por ordem do dono: Cao de Guarda, vigia local e Governanta nao agem sobre ele."""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("GITHUB_REPOSITORY", "gazzire/fusion")
os.environ.setdefault("GITHUB_TOKEN", "teste")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "prototipo"))
sys.path.insert(0, str(RAIZ / "kernel"))

TAREFA = "rodada-021-provas-de-aceitacao-e26-a-e30-e47-a-e50-so-arquivos-novos"
MARCA = "prototipo/rodadas/resultado-governanta-%s.json" % TAREFA
ESPERANDO = {"estado": "aguardando_correcao_muse"}


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ensaio = carregar("ensaio_p", "prototipo/ensaio_da_entrada.py")
vigia_local = carregar("vigia_p", "prototipo/vigia_local.py")


def arquivos(com_marca=True, estado=ESPERANDO):
    a = {"prototipo/rodadas/pacote-muse.json": {"tarefa": TAREFA},
         "prototipo/rodadas/estado.json": estado}
    if com_marca:
        a[MARCA] = json.loads((RAIZ / MARCA).read_text(encoding="utf-8"))
    return a


def conteudo(caminho, ramo):
    nome = caminho.split("/contents/")[1].split("?")[0]
    if nome == "prototipo/rodadas":
        return 200, [{"path": c} for c in ramo]
    if nome not in ramo:
        return 404, None
    return 200, {"content": base64.b64encode(json.dumps(ramo[nome]).encode()).decode()}


class TestMarca(unittest.TestCase):
    def test_declara_quem_encerrou_e_traz_a_evidencia_das_provas(self):
        d = json.loads((RAIZ / MARCA).read_text(encoding="utf-8"))
        self.assertEqual((d["tarefa"], d["testes_ok"], d["encerrado_por"]), (TAREFA, True, "dono"))
        self.assertIn("confrontados na entrada", d["motivo"])
        self.assertEqual(sorted(d["evidencia"]["provas"]), d["arquivos_entregues"])
        for nome, prova in d["evidencia"]["provas"].items():
            dados = (RAIZ / nome).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(dados).hexdigest(), prova["sha256"], nome)
            self.assertTrue(prova["saida"])
            self.assertTrue(all(l.startswith("NAO CONFIRMADO") for l in prova["saida"]))


class TestCaoDeGuarda(unittest.TestCase):
    def pendente(self, ramo):
        cao = carregar("cao_p", "kernel/watchdog.py")

        def gh(metodo, caminho, corpo=None):
            self.assertEqual(metodo, "GET")
            estado, dados = conteudo(caminho, ramo)
            return dados if estado == 200 else {"_error": "HTTP 404"}
        cao.gh = gh
        return cao.pacote_pendente("semente-001")

    def test_nenhum_pacote_pendente_depois_da_marca(self):
        self.assertEqual(self.pendente(arquivos(com_marca=False)), TAREFA)   # controle
        self.assertIsNone(self.pendente(arquivos()))


class TestVigiaLocal(unittest.TestCase):
    def passar(self, ramo):
        posts, linhas = [], []

        def abrir(metodo, url, cabecalhos, corpo):
            caminho = url.split("/repos/gazzire/fusion", 1)[1]
            if metodo == "POST":
                posts.append(caminho)
                return 204, ""
            if "/actions/" in caminho:
                return 200, json.dumps({"workflow_runs": []})
            estado, dados = conteudo(caminho, ramo)
            return estado, json.dumps(dados) if estado == 200 else ""
        vigia_local.Vigia(ambiente={"GITHUB_TOKEN": "t"}, abrir=abrir, dizer=linhas.append).passagem()
        return posts, "\n".join(linhas)

    def test_nao_dispara(self):
        self.assertEqual(len(self.passar(arquivos(com_marca=False))[0]), 1)   # controle
        for estado in (ESPERANDO, {"estado": ensaio.ESTADO_APOS_ENCERRAR}):
            posts, saida = self.passar(arquivos(estado=estado))
            self.assertEqual(posts, [], saida)
            self.assertIn("sem pendencia", saida)


class TestGovernanta(unittest.TestCase):
    def test_recusa_construir_pelo_resultado_existente(self):
        governanta = carregar("governanta_p", "prototipo/governanta_github.py")
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            (raiz / "FUSION-DESENHO-OFICIAL.md").write_text("d", encoding="utf-8")
            for nome, dados in arquivos().items():
                (raiz / nome).write_text(json.dumps(dados), encoding="utf-8")
            governanta.RAIZ = raiz

            def proibido(*a, **k):
                self.fail("a Governanta tentou construir ou gravar")
            governanta.planejar = governanta.construir = governanta.gravar_resultado_e_registrar = proibido
            saida, argv = io.StringIO(), sys.argv
            sys.argv = ["governanta_github.py"]
            try:
                with contextlib.redirect_stdout(saida):
                    self.assertEqual(governanta.main(), 0)
            finally:
                sys.argv = argv
        self.assertIn("resultado já existe", saida.getvalue())


class TestEncerramentoNoEnsaio(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.saida = Path(self._t.name)
        (self.saida / "prototipo/rodadas").mkdir(parents=True)
        (self.saida / "prototipo/rodadas/pacote-muse.json").write_text(
            json.dumps({"tarefa": TAREFA}), encoding="utf-8")

    def test_tira_o_estado_da_espera(self):
        (self.saida / MARCA).write_text(json.dumps({"testes_ok": True}), encoding="utf-8")
        estado = dict(ESPERANDO, rodadas=16)
        ensaio.encerrar_pacote(self.saida, estado, TAREFA)
        self.assertEqual((estado["estado"], estado["rodadas"]), (ensaio.ESTADO_APOS_ENCERRAR, 16))
        self.assertIn(TAREFA, estado["motivo_parada"])

    def test_recusas_nomeadas_sem_mexer_no_estado(self):
        estado = dict(ESPERANDO)
        for tarefa, motivo in ((TAREFA, "encerramento_sem_resultado"), ("outra", "encerramento_sem_pacote")):
            with self.assertRaises(ensaio.ErroEnsaio) as c:
                ensaio.encerrar_pacote(self.saida, estado, tarefa)
            self.assertIn(motivo, str(c.exception))
        self.assertEqual(estado, ESPERANDO)


if __name__ == "__main__":
    unittest.main()
