import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import unittest

from motor_conducao_muse import MotorConducaoMuse


class TestMotorConducaoMuse(unittest.TestCase):
    def test_ideia_exemplo_conduzida_do_inicio_ao_veredito_e_entrega(self):
        escritas = {}
        motor = MotorConducaoMuse(
            ideia_id="app-reunioes-001",
            titulo_app="App de Reuniões Locais",
            gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
        )
        self.assertEqual(motor.estado, "descoberta")

        motor.registrar_especificacao(
            {"padrao": "APP BUILDER v1.0", "resumo": "Gravar e gerar ata com prova."}
        )
        self.assertEqual(motor.estado, "especificacao")

        motor.solicitar_aprovacao()
        self.assertEqual(motor.estado, "aprovacao")

        motor.registrar_aprovacao_dono(True)
        motor.plantar_no_ciclo({"pacote_id": "semente-reunioes-001"})
        self.assertEqual(motor.estado, "plantio")
        self.assertEqual(len(motor.notificacoes_dono), 1)
        self.assertEqual(motor.notificacoes_dono[0]["momento"], "inicio")

        motor.iniciar_acompanhamento()
        msg = motor.registrar_evento_ciclo("construcao_iniciada", "módulo principal pronto")
        self.assertIn("começou a construir", msg)
        motor.registrar_evento_ciclo("julgamento_fechado", "zero cartão pendente")

        motor.registrar_veredito(
            veredito="PASSOU",
            prova="Todos os critérios CA-01..CA-05 e conjunto escondido aprovados.",
            custo_medido={"total_fichas": 1100, "total_custo_usd": 0.11, "medicao_completa": True},
            sem_prova=[],
        )
        entrega = motor.entregar_ao_dono(
            instrucoes_uso=["1. Abra o aplicativo.", "2. Clique em Gravar reunião."]
        )
        self.assertTrue(entrega["ok"])
        self.assertEqual(motor.estado, "entrega")
        self.assertEqual(len(motor.notificacoes_dono), 2)
        self.assertEqual([n["momento"] for n in motor.notificacoes_dono], ["inicio", "fim"])
        self.assertIn(entrega["caminho_relatorio"], escritas)

        texto_final = json.dumps(entrega["relatorio"], ensure_ascii=False).lower()
        self.assertNotIn("cartão", texto_final)
        self.assertNotIn("cartao", texto_final)

    def test_recusa_construcao_sem_aprovacao_e_entrega_sem_prova(self):
        motor = MotorConducaoMuse(
            ideia_id="app-bloqueado",
            titulo_app="App Bloqueado",
            gravar_porteiro=lambda c, txt: None,
        )
        motor.registrar_especificacao({"padrao": "APP BUILDER v1.0"})
        motor.solicitar_aprovacao()
        motor.registrar_aprovacao_dono(False)
        with self.assertRaises(PermissionError):
            motor.plantar_no_ciclo({"pacote_id": "x"})

        motor.registrar_aprovacao_dono(True)
        motor.plantar_no_ciclo({"pacote_id": "x"})
        motor.iniciar_acompanhamento()
        motor.registrar_veredito(
            veredito="SEM_PROVA",
            prova="",
            custo_medido={"medicao_completa": False},
        )
        with self.assertRaises(ValueError):
            motor.entregar_ao_dono(instrucoes_uso=["Abrir"])


class TestCosturaMotorGerador(unittest.TestCase):
    """Costura: o motor conduz os estados, o gerador planta a ideia aprovada
    e a entrega sai do motor com o veredito e a prova."""

    def _spec(self):
        from gerador_de_ideias import conduzir_descoberta_app_builder

        return conduzir_descoberta_app_builder(
            nome_app="Notas Rápidas",
            ideia_texto="Anotar ideias offline com busca local.",
            funcionalidades_confirmadas=["Criar nota", "Buscar nota", "Apagar nota"],
        )

    def _ciclo(self, veredito, prova):
        return dict(
            construir=lambda pacote: {"arquivos": ["app.py"]},
            atacar=lambda pacote, artefato: [],
            interpelar=lambda pacote, achados: {"resposta": "sem achados"},
            julgar=lambda pacote, artefato, achados, resp: {
                "veredito": veredito,
                "prova": prova,
            },
        )

    def test_conducao_completa_aprovada_entrega_do_motor(self):
        from gerador_de_ideias import conduzir_ideia_com_motor

        escritas = {}
        saida = conduzir_ideia_com_motor(
            especificacao=self._spec(),
            aprovado_dono=True,
            escopo_positivo=["app.py"],
            conjunto_escondido=[{"id": "HE-01"}],
            gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
            custo_medido={"total_fichas": 900, "total_custo_usd": 0.09,
                          "medicao_completa": True},
            **self._ciclo("PASSOU", "CA-01 e CA-02 aprovados com conjunto escondido."),
        )
        self.assertEqual(saida["estado_motor"], "entrega")
        self.assertEqual(
            [n["momento"] for n in saida["notificacoes_dono"]], ["inicio", "fim"]
        )
        self.assertIsNotNone(saida["entrega_motor"])
        relatorio = saida["entrega_motor"]["relatorio"]
        self.assertEqual(relatorio["estado"], "PRONTO_COM_PROVA")
        self.assertEqual(relatorio["veredito"], "PASSOU")
        self.assertIn(saida["plantio"]["caminho_pacote"], escritas)
        self.assertIn(saida["entrega_motor"]["caminho_relatorio"], escritas)
        texto = json.dumps(relatorio, ensure_ascii=False).lower()
        self.assertNotIn("cartão", texto)
        self.assertNotIn("cartao", texto)

    def test_sem_aprovacao_recusa_antes_de_plantar(self):
        from gerador_de_ideias import conduzir_ideia_com_motor

        escritas = {}
        with self.assertRaises(PermissionError):
            conduzir_ideia_com_motor(
                especificacao=self._spec(),
                aprovado_dono=False,
                escopo_positivo=["app.py"],
                conjunto_escondido=[{"id": "HE-01"}],
                gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
                **self._ciclo("PASSOU", "prova"),
            )
        self.assertFalse(any("pacote-rodada" in c for c in escritas))

    def test_veredito_reprovado_nao_entrega(self):
        from gerador_de_ideias import conduzir_ideia_com_motor

        escritas = {}
        saida = conduzir_ideia_com_motor(
            especificacao=self._spec(),
            aprovado_dono=True,
            escopo_positivo=["app.py"],
            conjunto_escondido=[{"id": "HE-01"}],
            gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
            **self._ciclo("FALHOU", "CA-02 reprovado: busca sem resultado."),
        )
        self.assertEqual(saida["estado_motor"], "veredito")
        self.assertIsNone(saida["entrega_motor"])
        self.assertEqual(
            [n["momento"] for n in saida["notificacoes_dono"]], ["inicio"]
        )


if __name__ == "__main__":
    unittest.main()
