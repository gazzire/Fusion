import importlib.util
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("escopo_positivo", RAIZ / "prototipo" / "escopo_positivo.py")
ep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep)

ESCOPO = {"arquivos": ["prototipo/escopo_positivo.py", "testes/test_escopo_positivo.py"], "criterio_aceitacao": "testes verdes"}


def com(**kw):
    e = dict(ESCOPO)
    e.update(kw)
    return e


class TestEscopoPositivo(unittest.TestCase):
    def test_escopo_valido_passa(self):
        self.assertEqual(ep.validar_escopo(ESCOPO)["arquivos"], ESCOPO["arquivos"])

    def test_lista_vazia_recusa(self):
        with self.assertRaises(ep.EscopoVazio):
            ep.validar_escopo(com(arquivos=[]))

    def test_escopo_vazio_nunca_permite_tudo(self):
        with self.assertRaises(ep.EscopoVazio):
            ep.dentro_do_escopo("qualquer/coisa.py", com(arquivos=[]))
        with self.assertRaises(ep.EscopoVazio):
            ep.conferir_escrita(["a.py"], com(arquivos=[]))

    def test_criterio_ausente_ou_vazio_recusa(self):
        for crit in (None, "", "   ", 5):
            with self.assertRaises(ep.CriterioAusente):
                ep.validar_escopo(com(criterio_aceitacao=crit))
        with self.assertRaises(ep.CriterioAusente):
            ep.validar_escopo({"arquivos": ["a.py"]})

    def test_tipo_errado_recusa(self):
        for ruim in (None, [], "x", {"arquivos": "a.py", "criterio_aceitacao": "c"}):
            with self.assertRaises(ep.EscopoInvalido):
                ep.validar_escopo(ruim)

    def test_caminho_absoluto_recusa(self):
        for c in ("/etc/passwd", "C:\\x\\y.py", "c:/x.py", "\\\\srv\\share\\a"):
            with self.assertRaises(ep.CaminhoAbsoluto):
                ep.validar_escopo(com(arquivos=[c]))
            with self.assertRaises(ep.CaminhoAbsoluto):
                ep.dentro_do_escopo(c, ESCOPO)

    def test_subida_de_pasta_recusa(self):
        for c in ("../x.py", "a/../../x.py", "prototipo/../testes/a.py", "a\\..\\b.py"):
            with self.assertRaises(ep.SubidaDePasta):
                ep.validar_escopo(com(arquivos=[c]))
            with self.assertRaises(ep.SubidaDePasta):
                ep.dentro_do_escopo(c, ESCOPO)

    def test_padrao_largo_recusa(self):
        for p in ("*", "**", "**/*", ".", "./", "*.py", "*/x.py", "**/x.py", "prototipo/**"):
            with self.assertRaises(ep.PadraoLargo, msg=p):
                ep.validar_escopo(com(arquivos=[p]))

    def test_padrao_estreito_passa(self):
        e = com(arquivos=["prototipo/rodadas/rodada-*-claude-ataque.py"])
        self.assertTrue(ep.dentro_do_escopo("prototipo/rodadas/rodada-002-claude-ataque.py", e))
        self.assertFalse(ep.dentro_do_escopo("prototipo/rodadas/outro/rodada-002-claude-ataque.py", e))
        self.assertFalse(ep.dentro_do_escopo("prototipo/motor.py", e))

    def test_caminho_declarado_passa_e_nao_declarado_fica_fora(self):
        self.assertTrue(ep.dentro_do_escopo("prototipo/escopo_positivo.py", ESCOPO))
        self.assertTrue(ep.dentro_do_escopo("./prototipo\\escopo_positivo.py", ESCOPO))
        self.assertFalse(ep.dentro_do_escopo("prototipo/motor.py", ESCOPO))
        self.assertFalse(ep.dentro_do_escopo("prototipo/escopo_positivo.py.bak", ESCOPO))

    def test_escrita_com_um_arquivo_fora_devolve_so_esse(self):
        fora = ep.conferir_escrita(["prototipo/escopo_positivo.py", ".github/workflows/ci.yml"], ESCOPO)
        self.assertEqual(fora, [".github/workflows/ci.yml"])

    def test_escrita_dentro_devolve_lista_vazia(self):
        self.assertEqual(ep.conferir_escrita(list(ESCOPO["arquivos"]), ESCOPO), [])

    def test_escrita_recusa_escopo_invalido_antes(self):
        with self.assertRaises(ep.EscopoVazio):
            ep.conferir_escrita(["a.py"], com(arquivos=[]))
        with self.assertRaises(ep.EscopoInvalido):
            ep.conferir_escrita("a.py", ESCOPO)

    def test_escrita_com_caminho_perigoso_recusa_em_vez_de_passar(self):
        with self.assertRaises(ep.SubidaDePasta):
            ep.conferir_escrita(["prototipo/../testes/test_escopo_positivo.py"], ESCOPO)
        with self.assertRaises(ep.CaminhoAbsoluto):
            ep.conferir_escrita(["/prototipo/escopo_positivo.py"], ESCOPO)

    def test_caminho_repetido_recusa(self):
        with self.assertRaises(ep.CaminhoRepetido):
            ep.validar_escopo(com(arquivos=["a/b.py", "a/b.py"]))
        with self.assertRaises(ep.CaminhoRepetido):
            ep.validar_escopo(com(arquivos=["a/b.py", "./a\\b.py"]))

    def test_escopo_retroativo_recusa(self):
        with self.assertRaises(ep.EscopoRetroativo):
            ep.escopo_retroativo(ESCOPO, "2026-12-20T12:00:00+00:00", "2026-12-20T11:00:00+00:00")
        d = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
        e = datetime(2026, 12, 20, 11, tzinfo=timezone.utc)
        with self.assertRaises(ep.EscopoRetroativo):
            ep.escopo_retroativo(ESCOPO, d, e)

    def test_escopo_anterior_ou_igual_a_escrita_passa(self):
        self.assertTrue(ep.escopo_retroativo(ESCOPO, "2026-12-20T10:00:00Z", "2026-12-20T11:00:00Z"))
        self.assertTrue(ep.escopo_retroativo(ESCOPO, "2026-12-20T11:00:00Z", "2026-12-20T11:00:00Z"))

    def test_momento_invalido_recusa(self):
        for d, e in (("ontem", "2026-12-20T11:00:00Z"), (None, "2026-12-20T11:00:00Z"),
                     ("2026-12-20T10:00:00", "2026-12-20T11:00:00Z")):
            with self.assertRaises(ep.MomentoInvalido):
                ep.escopo_retroativo(ESCOPO, d, e)

    def test_retroativo_recusa_escopo_invalido(self):
        with self.assertRaises(ep.EscopoVazio):
            ep.escopo_retroativo(com(arquivos=[]), "2026-12-20T10:00:00Z", "2026-12-20T11:00:00Z")

    def test_ligacao_simbolica_para_fora_da_raiz_recusa(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t) / "repo"
            fora = Path(t) / "fora"
            (raiz / "prototipo").mkdir(parents=True)
            fora.mkdir()
            try:
                os.symlink(fora, raiz / "prototipo" / "ligacao", target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("sem permissão para criar ligação simbólica")
            e = com(arquivos=["prototipo/ligacao/x.py"])
            with self.assertRaises(ep.ForaDaRaiz):
                ep.dentro_do_escopo("prototipo/ligacao/x.py", e, raiz=raiz)
            self.assertTrue(ep.dentro_do_escopo("prototipo/escopo_positivo.py", ESCOPO, raiz=raiz))


if __name__ == "__main__":
    unittest.main()
