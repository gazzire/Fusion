import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("preparar_cache_juiz", RAIZ / "prototipo" / "preparar_cache_juiz.py")
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)

CABECA = "b3df504f66cf6e47bc6f63ecdd530163c930397c"
CONTEUDO = {"versao": 1, "arquivos": ["kernel/run_cache.py", "evolve/compare_etapa2.py"], "total": 2}


def produtor():
    return json.loads(json.dumps(CONTEUDO))


class TestPrepararCacheJuiz(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pasta = Path(self._tmp.name) / "cache"

    def _gravar(self):
        return pc.preparar(CABECA, self.pasta, produtor)

    def _editar(self, arquivo, fn):
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        fn(dados)
        arquivo.write_text(json.dumps(dados), encoding="utf-8")

    def test_chave_deterministica(self):
        imp = pc.impressao_conteudo(CONTEUDO)
        self.assertEqual(pc.chave_cache(CABECA, imp), pc.chave_cache(CABECA, imp))

    def test_chave_muda_com_conteudo_e_com_cabeca(self):
        outro = dict(CONTEUDO, total=3)
        k1 = pc.chave_cache(CABECA, pc.impressao_conteudo(CONTEUDO))
        k2 = pc.chave_cache(CABECA, pc.impressao_conteudo(outro))
        k3 = pc.chave_cache("a" * 40, pc.impressao_conteudo(CONTEUDO))
        self.assertEqual(len({k1, k2, k3}), 3)

    def test_chave_recusa_entrada_invalida(self):
        for cabeca, imp in [("", "0" * 64), ("/tmp/x", "0" * 64), (CABECA, "curta"), (None, "0" * 64), (CABECA, 5)]:
            with self.assertRaises(pc.EntradaInvalida):
                pc.chave_cache(cabeca, imp)

    def test_preparar_e_restaurar_ida_e_volta(self):
        self._gravar()
        self.assertEqual(pc.restaurar(CABECA, self.pasta), CONTEUDO)

    def test_preparar_duas_vezes_nao_sobrescreve(self):
        arq = self._gravar()
        antes = arq.read_bytes()
        with self.assertRaises(pc.PreparacaoJaExiste):
            self._gravar()
        self.assertEqual(arq.read_bytes(), antes)

    def test_restaurar_recusa_adulterada(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d["conteudo"].update(total=99))
        with self.assertRaises(pc.ImpressaoDivergente):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_integridade_adulterada(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d.update(integridade_sha256="0" * 64))
        with self.assertRaises(pc.IntegridadeInvalida):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_ok_trocado(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d.update(ok=False))
        with self.assertRaises(pc.IntegridadeInvalida):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_campo_de_veredito_no_artefato(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d.update(veredito="aprovado"))
        with self.assertRaises(pc.CampoDeVeredito):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_campo_de_veredito_no_conteudo(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d["conteudo"].update(veredito="aprovado"))
        with self.assertRaises(pc.CampoDeVeredito):
            pc.restaurar(CABECA, self.pasta)

    def test_preparar_recusa_produtor_com_veredito(self):
        with self.assertRaises(pc.CampoDeVeredito):
            pc.preparar(CABECA, self.pasta, lambda: {"rodada_002": {"veredito": "ok"}})
        self.assertEqual(list(self.pasta.glob("*.json")), [])

    def test_restaurar_recusa_campo_ausente(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d.pop("integridade_sha256"))
        with self.assertRaises(pc.CampoAusente):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_tipo_errado(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d.update(conteudo=["lista"]))
        with self.assertRaises(pc.TipoErrado):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_campo_desconhecido(self):
        arq = self._gravar()
        self._editar(arq, lambda d: d.update(extra=1))
        with self.assertRaises(pc.CampoDesconhecido):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_ausente_e_ilegivel(self):
        with self.assertRaises(pc.PreparacaoAusente):
            pc.restaurar(CABECA, self.pasta)
        arq = self._gravar()
        arq.write_text("{nao e json", encoding="utf-8")
        with self.assertRaises(pc.PreparacaoIlegivel):
            pc.restaurar(CABECA, self.pasta)

    def test_restaurar_recusa_impressao_pedida_diferente(self):
        self._gravar()
        with self.assertRaises(pc.PreparacaoAusente):
            pc.restaurar(CABECA, self.pasta, impressao="f" * 64)

    def test_sem_caminho_absoluto_ou_temporario_na_chave_nem_no_artefato(self):
        arq = self._gravar()
        texto = arq.read_text(encoding="utf-8")
        chave = json.loads(texto)["chave"]
        self.assertNotIn(str(self.pasta), texto)
        self.assertNotIn(self._tmp.name, texto)
        for proibido in ("/", "\\", ":", "tmp", "Temp"):
            self.assertNotIn(proibido, chave)

    def test_preparar_recusa_conteudo_com_caminho(self):
        for ruim in ("/tmp/x", "C:\\Users\\a", "/home/runner/_temp/x", "x/runner/_temp/y"):
            with self.assertRaises(pc.CaminhoNaPreparacao):
                pc.preparar("c" * 40, self.pasta, lambda r=ruim: {"p": r})

    def test_preparar_recusa_produtor_vazio_e_ausente(self):
        with self.assertRaises(pc.EntradaInvalida):
            pc.preparar(CABECA, self.pasta, lambda: {})
        with self.assertRaises(pc.EntradaInvalida):
            pc.preparar("nao-e-sha", self.pasta, produtor)


if __name__ == "__main__":
    unittest.main()
