import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("biblioteca_ponte", RAIZ / "gift_fusion" / "biblioteca_ponte.py")
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

FICHAS = [
    {"id": "F1", "problema": "gerar legenda de foto no indesign a partir dos metadados", "licenca": "proprietaria", "usos_provados": 0},
    {"id": "F2", "problema": "gerar legenda de foto no indesign a partir dos metadados", "licenca": "livre", "usos_provados": 0},
    {"id": "F3", "problema": "criar estilo de paragrafo no indesign", "licenca": "livre", "usos_provados": 2},
    {"id": "F4", "problema": "cache de preparacao compartilhada no juiz", "licenca": "mit", "usos_provados": 0},
    {"id": "F5", "problema": "legenda de foto", "licenca": "proprietaria", "usos_provados": 0},
]


def gravar(tmp, dados):
    caminho = Path(tmp) / "indice.json"
    caminho.write_text(json.dumps(dados), encoding="utf-8")
    return caminho


class TestBibliotecaPonte(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def indice(self):
        return bp.carregar_indice(gravar(self._tmp.name, {"fichas": FICHAS}))

    def test_indice_valido_carrega(self):
        self.assertEqual([f["id"] for f in self.indice()], ["F1", "F2", "F3", "F4", "F5"])
        self.assertEqual(len(bp.carregar_indice(gravar(self._tmp.name, FICHAS))), 5)

    def test_indice_ausente_ou_ilegivel_recusa(self):
        with self.assertRaises(bp.IndiceAusente):
            bp.carregar_indice(Path(self._tmp.name) / "nao-existe.json")
        with self.assertRaises(bp.IndiceAusente):
            bp.carregar_indice("")
        ruim = Path(self._tmp.name) / "ruim.json"
        ruim.write_text("{nao e json", encoding="utf-8")
        with self.assertRaises(bp.IndiceIlegivel):
            bp.carregar_indice(ruim)

    def test_indice_vazio_recusa(self):
        for dados in ([], {"fichas": []}, {}, {"fichas": "x"}):
            with self.assertRaises(bp.IndiceVazio):
                bp.carregar_indice(gravar(self._tmp.name, dados))

    def test_ficha_sem_identificador_ou_problema_recusa(self):
        with self.assertRaises(bp.FichaSemIdentificador):
            bp.carregar_indice(gravar(self._tmp.name, [{"problema": "x y z"}]))
        with self.assertRaises(bp.FichaSemProblema):
            bp.carregar_indice(gravar(self._tmp.name, [{"id": "A", "problema": "  "}]))

    def test_identificador_repetido_recusa(self):
        with self.assertRaises(bp.IdentificadorRepetido):
            bp.carregar_indice(gravar(self._tmp.name, FICHAS + [dict(FICHAS[0])]))

    def test_ficha_com_tipo_errado_recusa(self):
        for campo, valor in (("usos_provados", True), ("usos_provados", -1), ("usos_provados", 1.5), ("licenca", 3), ("termos", "x")):
            with self.assertRaises(bp.FichaInvalida):
                bp.carregar_indice(gravar(self._tmp.name, [dict(FICHAS[0], **{campo: valor})]))

    def test_busca_ordena_uso_provado_primeiro(self):
        r = bp.buscar_por_problema(self.indice(), "estilo de paragrafo e legenda de foto no indesign", 10)
        self.assertEqual(r[0]["id"], "F3")
        self.assertTrue(r[0]["uso_provado"])
        self.assertFalse(any(c["uso_provado"] for c in r[1:]))

    def test_dentro_da_faixa_licenca_livre_primeiro(self):
        r = [c for c in bp.buscar_por_problema(self.indice(), "gerar legenda de foto no indesign a partir dos metadados", 10)
             if not c["uso_provado"]]
        ids = [c["id"] for c in r]
        self.assertEqual(ids[:2], ["F2", "F1"])
        self.assertTrue(r[0]["licenca_livre"])
        self.assertFalse(r[1]["licenca_livre"])
        self.assertEqual(r[0]["faixa"], r[1]["faixa"])

    def test_faixa_de_relevancia_antes_da_licenca(self):
        r = bp.buscar_por_problema(self.indice(), "gerar legenda de foto no indesign a partir dos metadados", 10)
        ids = [c["id"] for c in r]
        self.assertLess(ids.index("F1"), ids.index("F5"))
        self.assertGreater(r[ids.index("F1")]["faixa"], r[ids.index("F5")]["faixa"])

    def test_sem_candidato_devolve_lista_vazia(self):
        self.assertEqual(bp.buscar_por_problema(self.indice(), "assunto totalmente desconhecido xyzzy", 5), [])

    def test_limite_corta(self):
        self.assertEqual(len(bp.buscar_por_problema(self.indice(), "legenda de foto", 1)), 1)

    def test_problema_vazio_recusa(self):
        for p in ("", "   ", None, 5, "de a o"):
            with self.assertRaises(bp.ProblemaVazio):
                bp.buscar_por_problema(self.indice(), p, 3)

    def test_limite_fora_do_intervalo_recusa(self):
        for lim in (0, -1, 51, True, 2.5, None, "3"):
            with self.assertRaises(bp.LimiteInvalido):
                bp.buscar_por_problema(self.indice(), "legenda de foto", lim)

    def test_emprestimo_aberto_bloqueia_segundo(self):
        reg = bp.criar_registro(self.indice())
        bp.emprestar(reg, "F2", "pacote-1")
        with self.assertRaises(bp.FichaJaEmprestada):
            bp.emprestar(reg, "F2", "pacote-2")
        bp.emprestar(reg, "F3", "pacote-2")

    def test_emprestar_recusa_ficha_inexistente_e_pacote_sem_id(self):
        reg = bp.criar_registro(self.indice())
        with self.assertRaises(bp.FichaInexistente):
            bp.emprestar(reg, "F99", "pacote-1")
        for p in (None, "", "  "):
            with self.assertRaises(bp.PacoteSemIdentificador):
                bp.emprestar(reg, "F2", p)
        self.assertEqual(reg["historico"], [])

    def test_registro_invalido_recusa(self):
        with self.assertRaises(bp.RegistroInvalido):
            bp.emprestar({}, "F2", "p")
        with self.assertRaises(bp.RegistroInvalido):
            bp.devolver(None, "F2", "funcionou", "ok")

    def test_devolucao_sem_evidencia_recusa(self):
        reg = bp.criar_registro(self.indice())
        bp.emprestar(reg, "F2", "pacote-1")
        for ev in (None, "", "   ", 5):
            with self.assertRaises(bp.EvidenciaAusente):
                bp.devolver(reg, "F2", "funcionou", ev)
        self.assertEqual(reg["historico"][0]["estado"], "aberto")

    def test_devolucao_com_resultado_invalido_recusa(self):
        reg = bp.criar_registro(self.indice())
        bp.emprestar(reg, "F2", "pacote-1")
        for r in ("ok", "", None, "FUNCIONOU"):
            with self.assertRaises(bp.ResultadoInvalido):
                bp.devolver(reg, "F2", r, "evidencia")

    def test_devolucao_sem_emprestimo_aberto_recusa(self):
        reg = bp.criar_registro(self.indice())
        with self.assertRaises(bp.SemEmprestimoAberto):
            bp.devolver(reg, "F2", "funcionou", "evidencia")
        bp.emprestar(reg, "F2", "pacote-1")
        bp.devolver(reg, "F2", "falhou", "log da falha")
        with self.assertRaises(bp.SemEmprestimoAberto):
            bp.devolver(reg, "F2", "funcionou", "de novo")

    def test_devolucao_fecha_e_libera_novo_emprestimo(self):
        reg = bp.criar_registro(self.indice())
        bp.emprestar(reg, "F2", "pacote-1")
        fechado = bp.devolver(reg, "F2", "funcionou", "teste verde no pacote 1")
        self.assertEqual((fechado["estado"], fechado["resultado"]), ("fechado", "funcionou"))
        novo = bp.emprestar(reg, "F2", "pacote-2")
        self.assertEqual(novo["estado"], "aberto")

    def test_historico_preserva_emprestimo_fechado(self):
        reg = bp.criar_registro(self.indice())
        bp.emprestar(reg, "F2", "pacote-1")
        bp.devolver(reg, "F2", "funcionou", "evidencia 1")
        bp.emprestar(reg, "F2", "pacote-2")
        h = reg["historico"]
        self.assertEqual(len(h), 2)
        self.assertEqual((h[0]["pacote_id"], h[0]["estado"], h[0]["evidencia"]), ("pacote-1", "fechado", "evidencia 1"))
        self.assertEqual((h[1]["pacote_id"], h[1]["estado"]), ("pacote-2", "aberto"))
        self.assertEqual([e["seq"] for e in h], [1, 2])

    def test_nenhum_caminho_pessoal_no_codigo_nem_nos_testes(self):
        proibidos = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/", ".cla" + "ude"]
        for caminho in (RAIZ / "gift_fusion" / "biblioteca_ponte.py", Path(__file__)):
            texto = caminho.read_text(encoding="utf-8")
            for p in proibidos:
                self.assertNotIn(p, texto, caminho.name)


if __name__ == "__main__":
    unittest.main()
