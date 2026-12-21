import copy
import importlib.util
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("engenharia_plano", RAIZ / "prototipo" / "engenharia_plano.py")
ep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep)
spec2 = importlib.util.spec_from_file_location("escopo_positivo_t", RAIZ / "prototipo" / "escopo_positivo.py")
esc = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(esc)

SIMBOLOS = ["prototipo/escopo_positivo.py::validar_escopo", "prototipo/porteira_vazio.py::conferir_construcao", "gift_fusion/motor.py::executar_rodada"]
FICHAS = [{"id": "F1", "problema": "estilo de legenda"}, {"id": "F2", "problema": "cache do juiz"}]


def pacote(**kw):
    p = {"id": "pac-7", "tipo": "correcao", "problema": "a porteira aceita construcao vazia",
         "tarefas": [
             {"id": "t1", "descricao": "recusar construcao vazia", "arquivos": ["prototipo/porteira_vazio.py"],
              "simbolos": [SIMBOLOS[1]], "fichas": ["F1"]},
             {"id": "t2", "descricao": "ligar no motor", "arquivos": ["gift_fusion/motor.py"],
              "simbolos": [SIMBOLOS[2]], "depende_de": ["t1"]}],
         "fugas": [{"id": "fuga1", "descricao": "construcao vazia passa como limpa"},
                   {"id": "fuga2", "descricao": "arquivo so com espacos passa"}],
         "invariantes": ["vazio nunca aprova"], "limites": ["nao mexer no escopo positivo"]}
    p.update(kw)
    return p


def plano(**kw):
    return ep.montar_plano(pacote(**kw), FICHAS, SIMBOLOS)


def nomes(recusas):
    return [r["recusa"] for r in recusas]


class TestMontar(unittest.TestCase):
    def test_plano_valido_monta_e_confere_limpo(self):
        p = plano()
        self.assertEqual(ep.conferir_plano(p, FICHAS, SIMBOLOS), [])
        self.assertEqual(p["ordem"], ["t1", "t2"])
        self.assertEqual(p["fichas"], ["F1", "F2"])
        self.assertIn("testes/test_pac-7.py", p["arquivos"])
        self.assertEqual([t["fuga_id"] for t in p["testes_aceitacao"]], ["fuga1", "fuga2"])

    def test_cada_fuga_ganha_teste_de_aceitacao_nomeado(self):
        p = plano()
        for fuga in p["fugas"]:
            self.assertTrue(any(t["fuga_id"] == fuga["id"] and t["id"] for t in p["testes_aceitacao"]))

    def test_pacote_sem_tarefa_recusa(self):
        for t in ([], None, "x"):
            with self.assertRaises(ep.PacoteSemTarefa):
                ep.montar_plano(pacote(tarefas=t), FICHAS, SIMBOLOS)

    def test_pacote_de_correcao_sem_fugas_recusa(self):
        for f in (None, []):
            with self.assertRaises(ep.PacoteSemFugas):
                ep.montar_plano(pacote(fugas=f), FICHAS, SIMBOLOS)
        self.assertEqual(ep.montar_plano(pacote(tipo="construcao", fugas=None), FICHAS, SIMBOLOS)["fugas"], [])

    def test_simbolo_citado_fora_da_lista_real_recusa(self):
        p = pacote()
        p["tarefas"][0]["simbolos"] = ["prototipo/inventado.py::nao_existe"]
        with self.assertRaises(ep.SimboloInexistente):
            ep.montar_plano(p, FICHAS, SIMBOLOS)

    def test_entradas_invalidas_recusam(self):
        for ruim in (None, {}, {"id": "x"}, {"id": "x", "problema": " "}):
            with self.assertRaises(ep.PacoteInvalido):
                ep.montar_plano(ruim, FICHAS, SIMBOLOS)
        with self.assertRaises(ep.PacoteInvalido):
            ep.montar_plano(pacote(tipo="outro"), FICHAS, SIMBOLOS)
        with self.assertRaises(ep.TarefaInvalida):
            ep.montar_plano(pacote(tarefas=[{"id": "t1", "descricao": "x"}]), FICHAS, SIMBOLOS)
        with self.assertRaises(ep.FichaInvalida):
            ep.montar_plano(pacote(), "F1", SIMBOLOS)
        with self.assertRaises(ep.FichaInvalida):
            ep.montar_plano(pacote(), [{"sem": "id"}], SIMBOLOS)
        with self.assertRaises(ep.EntradaInvalida):
            ep.montar_plano(pacote(), FICHAS, "simbolo")

    def test_plano_nao_inventa_ficha_nem_simbolo(self):
        p = plano()
        self.assertTrue(set(p["fichas"]) <= {f["id"] for f in FICHAS})
        self.assertTrue(set(p["simbolos"]) <= set(SIMBOLOS))


class TestConferir(unittest.TestCase):
    def test_fuga_sem_teste_de_aceitacao_recusa(self):
        p = plano(testes_aceitacao=[{"id": "t_a", "fuga_id": "fuga1", "arquivo": "testes/test_pac-7.py"}])
        r = ep.conferir_plano(p, FICHAS, SIMBOLOS)
        self.assertEqual(nomes(r), ["fuga_sem_teste_de_aceitacao"])
        self.assertEqual(r[0]["detalhe"], "fuga2")

    def test_ficha_citada_inexistente_recusa(self):
        p = plano()
        p["tarefas"][0]["fichas"] = ["F99"]
        r = ep.conferir_plano(p, FICHAS, SIMBOLOS)
        self.assertEqual((nomes(r), r[0]["detalhe"]), (["ficha_inexistente"], "F99"))
        self.assertEqual(nomes(ep.conferir_plano(plano(), FICHAS[:1], SIMBOLOS)), ["ficha_inexistente"])

    def test_simbolo_citado_inexistente_recusa(self):
        p = plano()
        p["simbolos"].append("prototipo/x.py::fantasma")
        r = ep.conferir_plano(p, FICHAS, SIMBOLOS)
        self.assertEqual((nomes(r), r[0]["detalhe"]), (["simbolo_inexistente"], "prototipo/x.py::fantasma"))

    def test_ordem_com_ciclo_recusa(self):
        p = plano()
        p["tarefas"][0]["depende_de"] = ["t2"]
        p["dependencias"]["t1"] = ["t2"]
        self.assertIn("ordem_com_ciclo", nomes(ep.conferir_plano(p, FICHAS, SIMBOLOS)))

    def test_ciclo_ja_na_montagem_aparece_na_conferencia(self):
        pk = pacote()
        pk["tarefas"][0]["depende_de"] = ["t2"]
        p = ep.montar_plano(pk, FICHAS, SIMBOLOS)
        self.assertIn("ordem_com_ciclo", nomes(ep.conferir_plano(p, FICHAS, SIMBOLOS)))

    def test_ordem_invalida_e_dependencia_inexistente_recusam(self):
        p = plano()
        p["ordem"] = ["t2", "t1"]
        self.assertEqual(nomes(ep.conferir_plano(p, FICHAS, SIMBOLOS)), ["ordem_invalida"])
        p = plano()
        p["dependencias"]["t2"] = ["t77"]
        self.assertIn("dependencia_inexistente", nomes(ep.conferir_plano(p, FICHAS, SIMBOLOS)))

    def test_invariante_ausente_recusa(self):
        p = plano(invariantes=[])
        self.assertEqual(nomes(ep.conferir_plano(p, FICHAS, SIMBOLOS)), ["invariante_ausente"])

    def test_arquivo_fora_do_escopo_derivado_recusa(self):
        p = plano()
        p["tarefas"][0]["arquivos"].append("kernel/intruso.py")
        r = ep.conferir_plano(p, FICHAS, SIMBOLOS)
        self.assertEqual((nomes(r), r[0]["detalhe"]), (["arquivo_fora_do_escopo"], "kernel/intruso.py"))

    def test_conferencia_nunca_devolve_aprovacao_silenciosa_em_plano_ruim(self):
        p = plano(invariantes=[])
        p["tarefas"][0]["fichas"] = ["F99"]
        self.assertGreaterEqual(len(ep.conferir_plano(p, FICHAS, SIMBOLOS)), 2)

    def test_plano_invalido_recusa(self):
        for ruim in (None, {}, {"tarefas": []}):
            with self.assertRaises(ep.PlanoInvalido):
                ep.conferir_plano(ruim, FICHAS, SIMBOLOS)

    def test_conferir_nao_altera_o_plano(self):
        p = plano()
        antes = copy.deepcopy(p)
        ep.conferir_plano(p, FICHAS, SIMBOLOS)
        self.assertEqual(p, antes)


class TestEscopo(unittest.TestCase):
    def test_escopo_derivado_confere_com_os_arquivos_do_plano(self):
        p = plano()
        e = ep.escopo_do_plano(p)
        self.assertEqual(e["arquivos"], p["arquivos"])
        self.assertTrue(e["criterio_aceitacao"].strip())
        self.assertEqual(esc.conferir_escrita(p["arquivos"], e), [])
        self.assertEqual(esc.conferir_escrita(["kernel/outro.py"], e), ["kernel/outro.py"])
        self.assertTrue(esc.validar_escopo(e))

    def test_plano_sem_arquivos_recusa(self):
        p = plano()
        p["arquivos"] = []
        with self.assertRaises(ep.PlanoSemArquivos):
            ep.escopo_do_plano(p)
        self.assertEqual(nomes(ep.conferir_plano(p, FICHAS, SIMBOLOS))[0:1], ["arquivo_fora_do_escopo"])


class TestLacunas(unittest.TestCase):
    def test_lacuna_marcada_aparece_na_lista(self):
        pk = pacote()
        pk["tarefas"][0]["fichas"] = []
        p = ep.montar_plano(pk, [], SIMBOLOS)
        self.assertEqual(ep.lacunas_do_plano(p), [{"problema": "a porteira aceita construcao vazia", "motivo": "nenhuma_ficha_cobre"}])
        self.assertEqual(p["fichas"], [])
        self.assertNotIn("fichas", p["fontes"])
        self.assertEqual(ep.conferir_plano(p, [], SIMBOLOS), [])

    def test_tarefa_que_cita_ficha_sem_ficha_devolvida_recusa(self):
        p = ep.montar_plano(pacote(), [], SIMBOLOS)
        self.assertEqual(nomes(ep.conferir_plano(p, [], SIMBOLOS)), ["ficha_inexistente"])

    def test_sem_lacuna_quando_ha_ficha(self):
        self.assertEqual(ep.lacunas_do_plano(plano()), [])

    def test_lacuna_devolvida_e_copia(self):
        p = ep.montar_plano(pacote(), [], SIMBOLOS)
        ep.lacunas_do_plano(p).clear()
        self.assertEqual(len(p["lacunas"]), 1)


class TestHigiene(unittest.TestCase):
    def test_nenhum_caminho_pessoal(self):
        proibidos = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/", ".cla" + "ude"]
        for caminho in (RAIZ / "prototipo" / "engenharia_plano.py", Path(__file__)):
            texto = caminho.read_text(encoding="utf-8")
            for p in proibidos:
                self.assertNotIn(p, texto, caminho.name)


if __name__ == "__main__":
    unittest.main()
