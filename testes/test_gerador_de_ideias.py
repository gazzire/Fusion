import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import unittest

from gerador_de_ideias import (
    STATUS_ITEM_VALIDOS,
    conduzir_descoberta_app_builder,
    descoberta_a_partir_de_molde,
    executar_ciclo_ideia_ensaio,
    plantar_ideia_app,
)


class TestGeradorDeIdeias(unittest.TestCase):
    def test_recusa_nascer_sem_aprovacao_do_dono(self):
        spec = conduzir_descoberta_app_builder(
            nome_app="Notas Rápidas",
            ideia_texto="Anotar ideias offline com busca local.",
            funcionalidades_confirmadas=["Criar nota", "Buscar nota"],
        )
        with self.assertRaises(PermissionError):
            plantar_ideia_app(
                especificacao=spec,
                aprovado_dono=False,
                escopo_positivo=["app/notas.py", "app/test_notas.py"],
                conjunto_escondido=[{"nome": "caso_oculto_1", "entrada": "abc"}],
                gravar_porteiro=lambda p, c: None,
            )

    def test_recusa_escopo_invalido_e_conjunto_escondido_vazio(self):
        spec = conduzir_descoberta_app_builder(
            nome_app="Notas Rápidas",
            ideia_texto="Anotar ideias offline.",
            funcionalidades_confirmadas=["Criar nota"],
        )
        with self.assertRaises(ValueError):
            plantar_ideia_app(
                especificacao=spec,
                aprovado_dono=True,
                escopo_positivo=["../fora.py"],
                conjunto_escondido=[{"nome": "c1"}],
                gravar_porteiro=lambda p, c: None,
            )
        with self.assertRaises(ValueError):
            plantar_ideia_app(
                especificacao=spec,
                aprovado_dono=True,
                escopo_positivo=["app/notas.py"],
                conjunto_escondido=[],
                gravar_porteiro=lambda p, c: None,
            )

    def test_aplicativo_exemplo_plantado_do_inicio_ao_veredito_em_ensaio(self):
        escritas = {}

        def gravar_porteiro(caminho: str, conteudo: str) -> None:
            escritas[caminho] = conteudo

        # 1. Descoberta no padrão APP BUILDER v1.0
        spec = conduzir_descoberta_app_builder(
            nome_app="Lista de Tarefas Offline",
            ideia_texto="Aplicativo simples para criar, concluir e listar tarefas sem internet.",
            funcionalidades_confirmadas=[
                "Criar tarefa",
                "Marcar tarefa como concluída",
                "Listar tarefas pendentes",
            ],
            publico_alvo="Dono do projeto no computador e celular",
            duvidas_pendentes=["Definir se haverá sincronização futura"],
            conflitos=[],
            fora_do_escopo=["Login em nuvem na v1"],
        )
        self.assertEqual(spec["padrao"], "APP BUILDER v1.0")
        self.assertIn(spec["problema"]["status"], STATUS_ITEM_VALIDOS)
        self.assertEqual(spec["usuario"]["status"], "confirmado")
        self.assertEqual(spec["pendentes"][0]["status"], "pendente")
        self.assertFalse(spec["aprovado_dono"])

        # 2. Plantio com aprovação explícita do dono
        plantio = plantar_ideia_app(
            especificacao=spec,
            aprovado_dono=True,
            escopo_positivo=["apps/tarefas/main.py", "apps/tarefas/test_main.py"],
            conjunto_escondido=[
                {"nome": "tarefa_vazia_recusada", "esperado": "ValueError"},
                {"nome": "persistencia_local", "esperado": "OK"},
            ],
            gravar_porteiro=gravar_porteiro,
        )
        self.assertTrue(plantio["ok"])
        pacote = plantio["pacote"]
        self.assertEqual(len(pacote["criterios_aceitacao"]), 3)
        self.assertIn(plantio["caminho_pacote"], escritas)

        # 3. Ciclo completo em ensaio: construir -> atacar -> interpelar -> julgar
        resultado = executar_ciclo_ideia_ensaio(
            pacote=pacote,
            construir=lambda p: {"arquivos": p["escopo_positivo"], "ok": True},
            atacar=lambda p, a: [],  # nenhum escape encontrado
            interpelar=lambda p, ach: {"cobertura": "100%", "ok": True},
            julgar=lambda p, a, ach, inter: {
                "veredito": "PASSOU" if (a.get("ok") and not ach and inter.get("ok")) else "FALHOU",
                "prova": "CA-01..CA-03 e conjunto escondido aprovados no ensaio.",
            },
            gravar_porteiro=gravar_porteiro,
        )
        self.assertEqual(resultado["veredito"], "PASSOU")
        self.assertTrue(resultado["prova"])
        self.assertEqual(len(resultado["instrucoes_uso"]), 3)
        caminho_veredito = f"ideias/{pacote['slug']}/veredito-rodada-001.json"
        self.assertIn(caminho_veredito, escritas)
        relido = json.loads(escritas[caminho_veredito])
        self.assertEqual(relido["veredito"], "PASSOU")


    def test_molde_ponto_de_partida_e_entrega_no_veredito_aprovado(self):
        escritas = {}

        def gravar_porteiro(caminho: str, conteudo: str) -> None:
            escritas[caminho] = conteudo

        spec = descoberta_a_partir_de_molde(
            molde_id="lista_cadastro",
            nome_app="Cadastro de Clientes",
            ideia_texto="Cadastrar e listar clientes da oficina.",
            campos_extras=["telefone"],
        )
        self.assertEqual(spec["molde_origem"], "lista_cadastro")
        self.assertFalse(spec["aprovado_dono"])
        self.assertIn("telefone", spec["modelo_dados"]["Item"])
        self.assertGreaterEqual(len(spec["conjunto_escondido_sugerido"]), 2)

        plantio = plantar_ideia_app(
            especificacao=spec,
            aprovado_dono=True,
            escopo_positivo=["apps/clientes/main.py", "apps/clientes/test_main.py"],
            conjunto_escondido=spec["conjunto_escondido_sugerido"],
            gravar_porteiro=gravar_porteiro,
        )
        pacote = plantio["pacote"]

        resultado = executar_ciclo_ideia_ensaio(
            pacote=pacote,
            construir=lambda p: {"arquivos": p["escopo_positivo"], "ok": True},
            atacar=lambda p, a: [],
            interpelar=lambda p, ach: {"ok": True},
            julgar=lambda p, a, ach, inter: {"veredito": "PASSOU", "prova": "CA-01..CA-03 aprovados."},
            gravar_porteiro=gravar_porteiro,
            custo_medido={"total_fichas": 500, "total_custo_usd": 0.05, "medicao_completa": True},
        )
        self.assertEqual(resultado["veredito"], "PASSOU")
        self.assertEqual(resultado["entrega"]["estado_entrega"], "PRONTO_COM_PROVA")
        self.assertIn(f"entregas/{pacote['slug']}/entrega-v1.json", escritas)

        reprovado = executar_ciclo_ideia_ensaio(
            pacote=pacote,
            construir=lambda p: {"ok": False},
            atacar=lambda p, a: ["escape"],
            interpelar=lambda p, ach: {"ok": False},
            julgar=lambda p, a, ach, inter: {"veredito": "FALHOU", "prova": ""},
            gravar_porteiro=gravar_porteiro,
        )
        self.assertIsNone(reprovado["entrega"])


if __name__ == "__main__":
    unittest.main()
