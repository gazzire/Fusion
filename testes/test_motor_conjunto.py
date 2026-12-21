import json
import tempfile
import unittest
from pathlib import Path

import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from gift_fusion import conjunto_escondido as cj  # noqa: E402
from gift_fusion import motor  # noqa: E402

ESCOPO = {"arquivos": ["a.txt"], "criterio_aceitacao": "a.txt existe"}
SEGREDO_DO_CASO = "ENTRADA-ESCONDIDA-DO-TESTE"
CASOS = [{"id": "c1", "criterio_aprovacao": "faz x", "entrada": SEGREDO_DO_CASO},
         {"id": "c2", "criterio_aprovacao": "faz y", "entrada": "y"}]


def construtor(contexto):
    assert "casos" not in contexto and SEGREDO_DO_CASO not in json.dumps(contexto)
    return {"arquivos": {"a.txt": "conteudo\n"}}


def julgador_que(resultados):
    def julgar(entrada):
        assert [c["id"] for c in entrada["casos"]] == ["c1", "c2"]
        return {"resultados": resultados, "falhas": []}
    return julgar


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.raiz = Path(self._t.name)
        self.ideia = self.raiz / "ideia"
        motor.criar_ideia(self.ideia, "ideia de teste", raiz=self.raiz)
        self.caminho = self.raiz / "guarda" / "c.json"
        self.impressao = cj.criar_conjunto(self.caminho, CASOS, pasta_ideia=self.ideia)

    def rodar(self, julgador, construtor_=construtor, **kw):
        return motor.executar_rodada(self.ideia, construtor_, julgador, escopo=ESCOPO, conjunto=self.caminho,
                                     impressao_conjunto=self.impressao, **kw)


class TestRodadaComConjunto(Base):
    def test_conjunto_aprovado_conta_como_limpa(self):
        r = self.rodar(julgador_que({"c1": True, "c2": True}))
        self.assertEqual((r["veredito"], r["limpa"]), ("aprovado", True))
        self.assertEqual(r["conjunto_escondido"], {"veredito": "aprovado", "total": 2, "aprovados": 2, "falhas": []})
        self.assertEqual(r["prova"]["casos"], ["c1", "c2"])
        self.assertEqual(motor.ler_estado(self.ideia)["limpas_seguidas"], 1)

    def test_caso_reprovado_nao_conta_como_limpa(self):
        r = self.rodar(julgador_que({"c1": True, "c2": False}))
        self.assertEqual((r["veredito"], r["limpa"]), ("reprovado", False))
        self.assertEqual(r["conjunto_escondido"]["falhas"], [{"id": "c2", "motivo": "caso_reprovado"}])
        self.assertEqual(r["motivos"][0]["motivo"], "conjunto_escondido_reprovado")
        self.assertFalse((self.ideia / "construcao" / "a.txt").exists())
        self.assertEqual(motor.ler_estado(self.ideia)["limpas_seguidas"], 0)

    def test_caso_sem_resultado_reprova_nomeado(self):
        r = self.rodar(julgador_que({"c1": True}))
        self.assertEqual(r["veredito"], "reprovado")
        self.assertEqual(r["conjunto_escondido"]["falhas"], [{"id": "c2", "motivo": "sem_resultado"}])

    def test_julgador_sem_resultados_grava_sem_prova(self):
        r = self.rodar(lambda e: {"falhas": []})
        self.assertEqual((r["veredito"], r["limpa"]), ("sem_prova", False))
        self.assertEqual(r["conjunto_escondido"]["motivo"], "resultados_nao_interpretaveis")

    def test_sem_conjunto_declarado_fecha_sem_prova_conjunto_ausente_e_nunca_serve_para_pronto(self):
        chamado = []
        sem = lambda e: {"resultados": {"c1": True}, "falhas": []}  # noqa: E731
        for _ in range(2):
            r = motor.executar_rodada(self.ideia, lambda c: chamado.append(1) or {"arquivos": {"a.txt": "x"}}, sem, escopo=ESCOPO)
        self.assertEqual((r["veredito"], r["limpa"]), ("sem_prova", False))
        self.assertEqual(r["motivos"][0]["motivo"], "conjunto_ausente")
        self.assertEqual(r["conjunto_escondido"], {"veredito": "sem_prova", "motivo": "conjunto_ausente"})
        self.assertEqual(chamado, [])
        estado = motor.ler_estado(self.ideia)
        self.assertEqual(estado["limpas_seguidas"], 0)
        self.assertFalse(cj.declarar_pronto(estado))

    def test_duas_limpas_com_conjunto_limpo_declaram_pronto_e_sem_prova_no_meio_quebra(self):
        ok = julgador_que({"c1": True, "c2": True})
        self.rodar(ok)
        self.assertFalse(cj.declarar_pronto(motor.ler_estado(self.ideia)))
        self.rodar(ok)
        self.assertTrue(cj.declarar_pronto(motor.ler_estado(self.ideia)))
        motor.executar_rodada(self.ideia, construtor, ok, escopo=ESCOPO)  # sem conjunto: sem_prova
        self.assertFalse(cj.declarar_pronto(motor.ler_estado(self.ideia)))

    def test_conjunto_adulterado_grava_sem_prova_sem_construir(self):
        dados = json.loads(self.caminho.read_text(encoding="utf-8"))
        dados["casos"][0]["criterio_aprovacao"] = "adulterado"
        self.caminho.write_text(json.dumps(dados), encoding="utf-8")
        chamado = []
        r = self.rodar(julgador_que({}), construtor_=lambda c: chamado.append(1) or {"arquivos": {"a.txt": "x"}})
        self.assertEqual((r["veredito"], r["limpa"]), ("sem_prova", False))
        self.assertEqual(r["conjunto_escondido"], {"veredito": "sem_prova", "motivo": "ConjuntoAlterado"})
        self.assertEqual(chamado, [])
        self.assertEqual(motor.ler_estado(self.ideia)["limpas_seguidas"], 0)

    def test_conjunto_ausente_e_trocado_gravam_sem_prova(self):
        r = motor.executar_rodada(self.ideia, construtor, julgador_que({}), escopo=ESCOPO, conjunto=self.raiz / "nao.json")
        self.assertEqual(r["conjunto_escondido"]["motivo"], "ConjuntoAusente")
        r = motor.executar_rodada(self.ideia, construtor, julgador_que({}), escopo=ESCOPO, conjunto=self.caminho,
                                  impressao_conjunto="0" * 64)
        self.assertEqual((r["veredito"], r["conjunto_escondido"]["motivo"]), ("sem_prova", "ConjuntoAlterado"))

    def test_conteudo_dos_casos_nunca_entra_no_estado(self):
        self.rodar(julgador_que({"c1": True, "c2": False}))
        self.rodar(julgador_que({"c1": True, "c2": True}))
        texto = (self.ideia / motor.ARQUIVO_ESTADO).read_text(encoding="utf-8")
        for proibido in (SEGREDO_DO_CASO, "faz x", "faz y"):
            self.assertNotIn(proibido, texto)

    def test_construtor_nunca_recebe_os_casos(self):
        # o construtor de teste afirma a ausência dos casos no contexto; rodar sem exceção prova
        self.assertEqual(self.rodar(julgador_que({"c1": True, "c2": True}))["veredito"], "aprovado")

    def test_construcao_vazia_reprova_antes_do_conjunto(self):
        r = self.rodar(julgador_que({}), construtor_=lambda c: {"arquivos": {}})
        self.assertEqual((r["veredito"], r["motivos"][0]["motivo"]), ("reprovado", "reprovada_na_porteira"))
        self.assertNotIn("conjunto_escondido", r)

    def test_duas_limpas_com_conjunto_limpo_declaram_pronto(self):
        self.rodar(julgador_que({"c1": True, "c2": True}))
        self.assertFalse(cj.declarar_pronto(motor.ler_estado(self.ideia)))
        self.rodar(julgador_que({"c1": True, "c2": True}))
        estado = motor.ler_estado(self.ideia)
        self.assertTrue(cj.declarar_pronto(estado))

    def test_reprovacao_no_meio_impede_pronto(self):
        self.rodar(julgador_que({"c1": True, "c2": True}))
        self.rodar(julgador_que({"c1": False, "c2": True}))
        self.rodar(julgador_que({"c1": True, "c2": True}))
        self.assertEqual(cj.avaliar_pronto(motor.ler_estado(self.ideia))["motivo"], "penultima_rodada_nao_limpa")


class TestPacote(unittest.TestCase):
    def test_copia_do_conjunto_no_pacote_e_identica_ao_provado(self):
        self.assertEqual((RAIZ / "prototipo" / "conjunto_escondido.py").read_bytes(),
                         (RAIZ / "gift_fusion" / "conjunto_escondido.py").read_bytes())

    def test_sem_caminho_pessoal(self):
        proibidos = ["C:" + "\\Users", "C:" + "/Users", "/home" + "/", ".cla" + "ude"]
        for c in (RAIZ / "gift_fusion" / "motor.py", Path(__file__)):
            t = c.read_text(encoding="utf-8")
            for p in proibidos:
                self.assertNotIn(p, t)


if __name__ == "__main__":
    unittest.main()
