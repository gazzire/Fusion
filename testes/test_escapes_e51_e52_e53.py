"""Escapes E51, E52 e E53: pacote no formato 021 vira plano, o escopo do
pacote é o teto da escrita e as mensagens levam o código dos símbolos."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

import governanta_github as governanta  # noqa: E402

PACOTE_021 = {
    "tarefa": "rodada-e51",
    "dados": {
        "escapes_a_provar": {
            "E51": "prototipo/governanta_github.py::planejar recusa "
                   "pacote válido"},
        "escopo_positivo": {
            "arquivos": ["prototipo/novo.py",
                         "testes/test_aceitacao_rodada_e51.py"],
            "criterio_aceitacao": "testes verdes"}},
    "instrucoes": "corrija E51"}


def resposta(arquivos):
    corpo = {"arquivos": arquivos,
             "resultado": {"construido": [], "testes": "ok"}}
    return json.dumps({"choices": [{"message": {"content": json.dumps(corpo)}}]})


def abrir_com(arquivos):
    def abrir(url, dados, cabecalhos):
        return (200, resposta(arquivos)) if "groq.com" in url else (404, "")
    return abrir


def executar_ok(comando, **kwargs):
    class P:
        returncode = 0
        stdout = ""
        stderr = ""
    return P()


class TestE51Pacote021ViraPlano(unittest.TestCase):
    def test_pacote_valido_com_escapes_a_provar_e_escopo_gera_plano(self):
        plano, recusas = governanta.planejar(PACOTE_021)
        self.assertEqual(recusas, [])
        self.assertIsNotNone(plano)
        self.assertEqual([f["id"] for f in plano["fugas"]], ["E51"])
        self.assertEqual(plano["arquivos"],
                         ["prototipo/novo.py",
                          "testes/test_aceitacao_rodada_e51.py"])
        self.assertEqual(plano["escopo_positivo"]["arquivos"],
                         plano["arquivos"])

    def test_pacote_real_da_rodada_021_gera_plano(self):
        pacote = json.loads(
            (RAIZ_TESTE / "prototipo/rodadas/pacote-muse.json")
            .read_text(encoding="utf-8"))
        plano, recusas = governanta.planejar(pacote)
        self.assertEqual(recusas, [])
        self.assertIsNotNone(plano)
        self.assertEqual(plano["arquivos"],
                         ["provas/aceitacao_e26_a_e30.py",
                          "provas/aceitacao_e45_a_e50.py"])
        self.assertIn("E47", [f["id"] for f in plano["fugas"]])

    def test_escapes_e_escapes_a_provar_se_fundem(self):
        pacote = {"tarefa": "r", "dados": {
            "escapes": {"E1": "prototipo/novo.py:1 falha"},
            "escapes_a_provar": {"E2": "prototipo/novo.py:2 falha"}},
            "instrucoes": "x"}
        eng = governanta.pacote_de_engenharia(pacote)
        self.assertEqual(sorted(f["id"] for f in eng["fugas"]), ["E1", "E2"])

    def test_campo_desconhecido_recusa_nomeando_o_campo(self):
        casos = [
            ({"tarefa": "r", "dados": {"campo_inventado": 1},
              "instrucoes": "x"}, "dados.campo_inventado"),
            ({"tarefa": "r", "campo_inventado": 1, "dados": {},
              "instrucoes": "x"}, "pacote.campo_inventado"),
            ({"tarefa": "r", "dados": {"plano": {"campo_inventado": 1}},
              "instrucoes": "x"}, "dados.plano.campo_inventado"),
            ({"tarefa": "r", "dados": {"escopo_positivo": {
                "arquivos": ["a.py"], "criterio_aceitacao": "ok",
                "arquivo": ["a.py"]}}, "instrucoes": "x"},
             "dados.escopo_positivo.arquivo"),
        ]
        for pacote, campo in casos:
            plano, recusas = governanta.planejar(pacote)
            self.assertIsNone(plano, pacote)
            self.assertEqual(recusas[0]["recusa"], "campo_desconhecido")
            self.assertIn(campo, recusas[0]["detalhe"])

    def test_campo_malformado_recusa_nomeando_o_campo(self):
        pacote = {"tarefa": "r", "dados": {"escapes_a_provar": "texto"},
                  "instrucoes": "x"}
        plano, recusas = governanta.planejar(pacote)
        self.assertIsNone(plano)
        self.assertIn("dados.escapes_a_provar", recusas[0]["detalhe"])
        pacote = {"tarefa": "r", "dados": {"escopo_positivo": {
            "arquivos": [], "criterio_aceitacao": "ok"}}, "instrucoes": "x"}
        plano, recusas = governanta.planejar(pacote)
        self.assertIsNone(plano)
        self.assertIn("dados.escopo_positivo", recusas[0]["detalhe"])


class TestE52EscopoDoPacote(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.raiz = Path(self._t.name)
        self.plano, recusas = governanta.planejar(PACOTE_021)
        assert recusas == [] and self.plano is not None

    def test_tarefa_declarada_fora_do_escopo_do_pacote_reprova(self):
        pacote = json.loads(json.dumps(PACOTE_021))
        pacote["dados"]["plano"] = {
            "tarefas": [{"id": "t1", "descricao": "x",
                         "arquivos": ["prototipo/novo.py",
                                      "prototipo/outro.py"],
                         "simbolos": []}],
            "arquivo_testes": "testes/test_aceitacao_rodada_e51.py"}
        plano, recusas = governanta.planejar(pacote)
        self.assertIsNone(plano)
        self.assertEqual(recusas[0]["recusa"],
                         "arquivo_fora_do_escopo_do_pacote")
        self.assertEqual(recusas[0]["detalhe"], "prototipo/outro.py")

    def test_construir_recusa_plano_que_o_pacote_nao_permite(self):
        eng = governanta._carregar("_p52", "engenharia_plano.py")
        pac_eng = governanta.pacote_de_engenharia(
            {"tarefa": "rodada-larga",
             "dados": {"escapes": {"E1": "prototipo/novo.py:1 x"}},
             "instrucoes": "x"})
        pac_eng["tarefas"] = [{"id": "t1", "descricao": "x",
                               "arquivos": ["prototipo/novo.py",
                                            "prototipo/outro.py"],
                               "simbolos": [], "fichas": [], "depende_de": []}]
        plano_largo = eng.montar_plano(pac_eng, [], governanta.simbolos_reais())
        with self.assertRaises(governanta.ErroGovernanta) as c:
            governanta.construir(
                PACOTE_021, {}, "desenho", ambiente={"GROQ_API_KEY": "k"},
                abrir=abrir_com({"prototipo/novo.py": "x\n"}),
                raiz=self.raiz, executar=executar_ok, plano=plano_largo)
        self.assertIn("fora do escopo do pacote", str(c.exception))
        self.assertIn("prototipo/outro.py", str(c.exception))
        self.assertFalse((self.raiz / "prototipo/outro.py").exists())

    def test_escrita_do_modelo_fora_do_escopo_do_pacote_e_recusada(self):
        with self.assertRaises(governanta.ErroGovernanta) as c:
            governanta.construir(
                PACOTE_021, {}, "desenho", ambiente={"GROQ_API_KEY": "k"},
                abrir=abrir_com({"prototipo/outro.py": "y = 2\n"}),
                raiz=self.raiz, executar=executar_ok, plano=self.plano)
        self.assertIn("fora do escopo do pacote", str(c.exception))
        self.assertFalse((self.raiz / "prototipo/outro.py").exists())
        self.assertFalse((self.raiz / "prototipo/novo.py").exists())

    def test_interpretar_resposta_nomeia_a_fonte_do_escopo(self):
        escopo = governanta.escopo_do_pacote(PACOTE_021)
        texto = json.dumps({"arquivos": {"prototipo/outro.py": "y\n"},
                            "resultado": {}})
        with self.assertRaises(governanta.ErroGovernanta) as c:
            governanta.interpretar_resposta(texto, escopo, "pacote")
        self.assertIn("fora do escopo do pacote", str(c.exception))


class TestE53CodigoDosSimbolos(unittest.TestCase):
    def test_mensagens_levam_assinatura_e_corpo_do_simbolo_citado(self):
        plano, recusas = governanta.planejar(PACOTE_021)
        self.assertEqual(recusas, [])
        mensagens = governanta.montar_mensagens(
            PACOTE_021, {}, "desenho", plano=plano, raiz=RAIZ_TESTE)
        texto = "\n".join(m["content"] for m in mensagens)
        self.assertIn("CÓDIGO DOS SÍMBOLOS CITADOS NO PLANO", texto)
        self.assertIn("def planejar(pacote, raiz=RAIZ):", texto)
        self.assertIn("pacote_de_engenharia(pacote)", texto)

    def test_metodo_citado_tambem_leva_o_codigo(self):
        pacote = {"tarefa": "r", "dados": {"escapes": {
            "E27": "prototipo/biblioteca.py::_conferir_evidencia recusa"}},
            "instrucoes": "x"}
        plano, recusas = governanta.planejar(pacote)
        self.assertEqual(recusas, [])
        mensagens = governanta.montar_mensagens(
            pacote, {}, "desenho", plano=plano, raiz=RAIZ_TESTE)
        texto = "\n".join(m["content"] for m in mensagens)
        self.assertIn("def _conferir_evidencia", texto)

    def test_simbolo_nao_localizado_entra_nomeado(self):
        plano = {"arquivos": ["prototipo/novo.py"], "testes_aceitacao": [],
                 "invariantes": ["x"], "ordem": ["t1"],
                 "simbolos": ["prototipo/governanta_github.py::fantasma"],
                 "tarefas": [{"id": "t1", "simbolos": []}]}
        mensagens = governanta.montar_mensagens(
            PACOTE_021, {}, "desenho", plano=plano, raiz=RAIZ_TESTE)
        texto = "\n".join(m["content"] for m in mensagens)
        self.assertIn("SÍMBOLO NÃO LOCALIZADO: "
                      "prototipo/governanta_github.py::fantasma", texto)

    def test_sem_plano_sem_secao_de_simbolos(self):
        mensagens = governanta.montar_mensagens(PACOTE_021, {}, "desenho")
        texto = "\n".join(m["content"] for m in mensagens)
        self.assertNotIn("CÓDIGO DOS SÍMBOLOS CITADOS", texto)


class TestHigiene(unittest.TestCase):
    def test_sem_caminho_pessoal(self):
        proib = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/"]
        for c in (RAIZ_TESTE / "prototipo" / "governanta_github.py",
                  RAIZ_TESTE / "prototipo" / "engenharia_plano.py",
                  Path(__file__)):
            t = c.read_text(encoding="utf-8")
            for p in proib:
                self.assertNotIn(p, t)


if __name__ == "__main__":
    unittest.main()
