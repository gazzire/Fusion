import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import unittest

from entrega_app_pronto import abrir_pedido_mudanca, empacotar_entrega_app


class TestEntregaAppPronto(unittest.TestCase):
    def test_entrega_aprovada_sem_palavra_proibida_e_grava_porteiro(self):
        escritas = {}
        res = empacotar_entrega_app(
            nome_app="Lista de Tarefas",
            slug="lista-tarefas",
            veredito="PASSOU",
            resumo_construido=["Cadastro de tarefa", "Conclusão de tarefa"],
            provas=["CA-01 OK", "CA-02 OK"],
            custo_medido={"total_fichas": 800, "total_custo_usd": 0.08, "medicao_completa": True},
            instrucoes_uso=["Abra o app e clique em Nova Tarefa."],
            pendencias_sem_prova=["Sincronização em nuvem ainda não ensaiada"],
            gravar_porteiro=lambda p, c: escritas.update({p: c}),
        )
        self.assertTrue(res["ok"])
        entrega = res["entrega"]
        self.assertEqual(entrega["estado_entrega"], "PRONTO_COM_PROVA")
        self.assertEqual(len(entrega["sem_prova"]), 1)
        self.assertIn(res["caminho_entrega"], escritas)

        texto_completo = json.dumps(entrega, ensure_ascii=False).lower()
        self.assertNotIn("cartão", texto_completo)
        self.assertNotIn("cartao", texto_completo)

        # Pedido de mudança abre nova rodada com aprovação do dono
        mud = abrir_pedido_mudanca(
            entrega_atual=entrega,
            pedido_dono="Adicionar filtro por data de vencimento.",
            rodada_anterior=1,
            aprovacao_dono=True,
            gravar_porteiro=lambda p, c: escritas.update({p: c}),
        )
        self.assertTrue(mud["ok"])
        self.assertEqual(mud["solicitacao"]["rodada_nova"], 2)
        self.assertIn(mud["caminho_mudanca"], escritas)

    def test_recusa_pronto_sem_prova_ou_sem_veredito_passou(self):
        with self.assertRaises(ValueError):
            empacotar_entrega_app(
                nome_app="App",
                slug="app",
                veredito="SEM_PROVA",
                resumo_construido=["Item"],
                provas=["ok"],
                custo_medido={},
                instrucoes_uso=["Uso"],
                gravar_porteiro=lambda p, c: None,
            )
        with self.assertRaises(ValueError):
            empacotar_entrega_app(
                nome_app="App",
                slug="app",
                veredito="PASSOU",
                resumo_construido=["Item"],
                provas=[],
                custo_medido={},
                instrucoes_uso=["Uso"],
                gravar_porteiro=lambda p, c: None,
            )

    def test_recusa_mudanca_sem_aprovacao_ou_sem_porteiro(self):
        with self.assertRaises(PermissionError):
            abrir_pedido_mudanca(
                entrega_atual={"slug": "app"},
                pedido_dono="Mudar cor",
                rodada_anterior=1,
                aprovacao_dono=False,
                gravar_porteiro=lambda p, c: None,
            )
        with self.assertRaises(PermissionError):
            empacotar_entrega_app(
                nome_app="App",
                slug="app",
                veredito="PASSOU",
                resumo_construido=["Item"],
                provas=["ok"],
                custo_medido={},
                instrucoes_uso=["Uso"],
                gravar_porteiro=None,  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
