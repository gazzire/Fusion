"""Testes dos dois portões publicados ligados pela Conexão Viva.

Anti Surto confere o trilho (escopo, ideia e processo), a Sentinela
confere a prova, e a Conexão Viva entrega um veredito só. Os pacotes
são os publicados (anti-surto 1.0.0 e conexao-viva 1.0.0), instalados
no ambiente pelo pyproject e pelos fluxos da suíte."""
import copy
import sys
from pathlib import Path as _P

sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import unittest

import juiz
import portoes_conexao_viva as portoes
from motor_conducao_muse import MotorConducaoMuse

RAIZ = _P(__file__).resolve().parents[1]


def pacote_exemplo():
    return portoes.montar_pacote_entrega(
        titulo="Notas Rápidas",
        prova="CA-01 e CA-02 aprovados com conjunto escondido.",
        custo_medido={"total_fichas": 900, "total_custo_usd": 0.09,
                      "medicao_completa": True},
        instrucoes_uso=["Abra o aplicativo."],
        especificacao={
            "problema": {"valor": "Anotar ideias offline com busca local.",
                         "status": "confirmado"},
            "funcionalidades": [
                {"valor": "Criar nota", "status": "confirmado"},
                {"valor": "Buscar nota", "status": "confirmado"},
                {"valor": "Apagar nota", "status": "confirmado"},
            ],
            "fora_do_escopo": [
                {"valor": "Integrações externas não solicitadas",
                 "status": "confirmado"},
            ],
        },
    )


class TestDoisPortoesNaEntrega(unittest.TestCase):
    def test_entrega_legitima_sai_pelos_dois_portoes(self):
        veredito = portoes.conferir_dois_portoes(pacote_exemplo())
        self.assertEqual(veredito["resultado"], "SAIU")
        self.assertIsNone(veredito["portao_que_segurou"])
        self.assertEqual(veredito["versoes"]["conexao_viva"], "1.0.0")
        self.assertEqual(veredito["versoes"]["anti_surto"]["versao"], "1.0.0")
        self.assertEqual(veredito["vereditos"]["anti-surto"]["resultado"],
                         "APROVADO")
        self.assertEqual(veredito["vereditos"]["sentinela"]["resultado"], "OK")

    def test_item_fora_do_escopo_segura_no_anti_surto(self):
        pacote = copy.deepcopy(pacote_exemplo())
        pacote["resposta"] += (
            " Também incluí integrações externas não solicitadas "
            "para sincronizar tudo em nuvem.")
        veredito = portoes.conferir_dois_portoes(pacote)
        self.assertEqual(veredito["resultado"], "VOLTA")
        self.assertEqual(veredito["portao_que_segurou"], "anti-surto")
        regras = {f["regra"] for f in veredito["vereditos"]["anti-surto"]["falhas"]}
        self.assertIn("ITEM-FORA", regras)

    def test_numero_divergente_da_base_segura(self):
        pacote = copy.deepcopy(pacote_exemplo())
        pacote["resposta"] = pacote["resposta"].replace(
            "fichas medidas: 900", "fichas medidas: 9999")
        veredito = portoes.conferir_dois_portoes(pacote)
        self.assertEqual(veredito["resultado"], "VOLTA")
        self.assertIsNotNone(veredito["portao_que_segurou"])

    def test_sem_atribuicao_segura_na_sentinela(self):
        pacote = copy.deepcopy(pacote_exemplo())
        pacote["resposta"] = pacote["resposta"].replace(
            "Segundo a prova registrada no ciclo, ", "A prova diz que ")
        pacote["resposta"] = pacote["resposta"].replace(
            "O registro de medição do ciclo mostra", "O custo foi")
        veredito = portoes.conferir_dois_portoes(pacote)
        self.assertEqual(veredito["resultado"], "VOLTA")
        self.assertEqual(veredito["portao_que_segurou"], "sentinela")


class TestPortoesNoMotor(unittest.TestCase):
    def _motor(self, conferir_portoes=None):
        motor = MotorConducaoMuse(
            ideia_id="notas-001",
            titulo_app="Notas Rápidas",
            gravar_porteiro=lambda c, txt: None,
            conferir_portoes=conferir_portoes,
        )
        motor.registrar_especificacao({"padrao": "APP BUILDER v1.0"})
        motor.solicitar_aprovacao()
        motor.registrar_aprovacao_dono(True)
        motor.plantar_no_ciclo({"pacote_id": "x"})
        motor.iniciar_acompanhamento()
        motor.registrar_veredito(
            veredito="PASSOU",
            prova="Critérios de aceitação aprovados com conjunto escondido.",
            custo_medido={"total_fichas": 900, "total_custo_usd": 0.09,
                          "medicao_completa": True},
        )
        return motor

    def test_entrega_real_passa_pelos_portoes_e_registra(self):
        motor = self._motor()
        entrega = motor.entregar_ao_dono(instrucoes_uso=["Abra o aplicativo."])
        self.assertTrue(entrega["ok"])
        self.assertEqual(entrega["relatorio"]["portoes"]["resultado"], "SAIU")

    def test_volta_segura_a_entrega_no_veredito(self):
        motor = self._motor(conferir_portoes=lambda pacote: {
            "resultado": "VOLTA", "portao_que_segurou": "anti-surto",
            "versoes": {}, "vereditos": {}, "instrucao_refazer": []})
        with self.assertRaises(ValueError):
            motor.entregar_ao_dono(instrucoes_uso=["Abra o aplicativo."])
        self.assertEqual(motor.estado, "veredito")
        self.assertEqual([n["momento"] for n in motor.notificacoes_dono],
                         ["inicio"])
        self.assertIsNone(motor.relatorio_final)


class TestTrilhoNoFechamentoDaRodada(unittest.TestCase):
    CONSTRUCAO = {"a.py": "x = 1\n"}
    CONJUNTO = [{"id": "c1", "criterio_aprovacao": "faz x"}]
    MEDICAO = {"tempo_ms": 10, "origem": "governanta"}

    def test_fechamento_no_trilho_fecha_limpo(self):
        pacote = {
            "pergunta": "A construção faz x conforme o combinado?",
            "rascunho": "A construção faz x conforme o combinado e "
                        "a prova de aceitação passou.",
            "ideia": {"objetivo": "fazer x", "entra": ["faz x"],
                      "nao_entra": ["sincronização em nuvem"]},
        }
        r = juiz.julgar_fechado(pacote, self.CONSTRUCAO, self.CONJUNTO,
                                self.MEDICAO, lambda p: {"resultado": "OK"})
        self.assertEqual((r["estado"], r["rodada_limpa"]), ("aprovado", True))
        self.assertEqual(r["anti_surto"], "APROVADO")

    def test_item_fora_do_escopo_reprova_o_fechamento(self):
        pacote = {
            "pergunta": "A construção faz x conforme o combinado?",
            "rascunho": "A construção faz x e também incluí "
                        "sincronização em nuvem para todos os usuários.",
            "ideia": {"objetivo": "fazer x", "entra": ["faz x"],
                      "nao_entra": ["sincronização em nuvem"]},
        }
        r = juiz.julgar_fechado(pacote, self.CONSTRUCAO, self.CONJUNTO,
                                self.MEDICAO, lambda p: {"resultado": "OK"})
        self.assertEqual((r["estado"], r["rodada_limpa"]), ("reprovado", False))
        self.assertEqual(r["motivos"][0]["lado"], "anti_surto")
        self.assertIn("ITEM-FORA", r["motivos"][0]["motivo"])

    def test_portao_indisponivel_fica_sem_prova_nomeado(self):
        r = juiz.julgar_fechado(
            {}, self.CONSTRUCAO, self.CONJUNTO, self.MEDICAO,
            lambda p: {"resultado": "OK"},
            portao_trilho=lambda **kw: {"resultado": "INDISPONIVEL",
                                        "falhas": [], "versao": ""})
        self.assertEqual((r["estado"], r["rodada_limpa"]), ("sem_prova", False))
        self.assertEqual(r["motivos"][0]["motivo"], "portao_trilho_indisponivel")


class TestDependenciasDeclaradas(unittest.TestCase):
    def test_pyproject_declara_os_dois_pacotes(self):
        texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("anti-surto==1.0.0", texto)
        self.assertIn("conexao-viva==1.0.0", texto)

    def test_fluxos_da_suite_instalam_os_portoes(self):
        for nome in ("ci.yml", "claude-ataca.yml", "orquestrador.yml"):
            texto = (RAIZ / ".github" / "workflows" / nome).read_text(
                encoding="utf-8")
            self.assertIn("pip install anti-surto==1.0.0 conexao-viva==1.0.0",
                          texto, nome)


if __name__ == "__main__":
    unittest.main()
