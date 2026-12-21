import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import tempfile
import unittest
from pathlib import Path

from analisador_app_existente import (
    aprovar_correcao_para_rodada,
    executar_analise_app_existente,
    ler_snapshot_somente_leitura,
)


class TestAnalisadorAppExistente(unittest.TestCase):
    def test_app_exemplo_analisado_do_inicio_ao_relatorio_sem_alterar_codigo(self):
        escritas = {}

        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp) / "calculadora_simples"
            app_dir.mkdir()
            (app_dir / "calc.py").write_text(
                "def dividir(a, b):\n"
                "    return a / b\n",
                encoding="utf-8",
            )
            antes = ler_snapshot_somente_leitura(app_dir)

            def atacar(snap, extracao):
                # Ataque executável real contra o código em memória
                ns = {}
                exec(snap["arquivos"]["calc.py"], ns)
                try:
                    ns["dividir"](10, 0)
                except ZeroDivisionError:
                    return [
                        {
                            "id": "PROB-01",
                            "titulo": "Divisão por zero sem tratamento",
                            "arquivo": "calc.py",
                            "gravidade": "alta",
                            "prova": "dividir(10, 0) lançou ZeroDivisionError não tratado.",
                            "correcao_proposta": "Validar b == 0 e lançar ValueError com mensagem clara.",
                        }
                    ]
                return []

            res = executar_analise_app_existente(
                nome_app="Calculadora Simples",
                raiz_app=app_dir,
                atacar=atacar,
                interpelar=lambda s, e, p: [
                    {"decisao": "Sem validação de divisor", "pergunta": "Zero deve lançar ValueError?"}
                ],
                julgar_sentinela=lambda s, p, i: {
                    "veredito": "FALHOU" if p else "PASSOU",
                    "motivo": "1 problema confirmado com prova executável.",
                },
                custo_medido={"total_fichas": 350, "total_custo_usd": 0.03, "medicao_completa": True},
                gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
            )

            depois = ler_snapshot_somente_leitura(app_dir)
            self.assertEqual(antes["digest_global"], depois["digest_global"])
            self.assertTrue(res["ok"])
            rel = res["relatorio"]
            self.assertTrue(rel["somente_leitura_preservado"])
            self.assertFalse(rel["correcoes_aplicadas_automaticamente"])
            self.assertEqual(rel["veredito_sentinela"], "FALHOU")
            self.assertEqual(len(rel["funcionalidades"]), 1)
            self.assertEqual(len(rel["problemas"]), 1)
            self.assertIn(res["caminho_relatorio"], escritas)

            # Sem aprovação explícita -> bloqueado
            with self.assertRaises(PermissionError):
                aprovar_correcao_para_rodada(
                    relatorio_analise=rel,
                    problemas_aprovados_ids=["PROB-01"],
                    aprovado_dono=False,
                    gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
                )

            # Com aprovação explícita -> vira rodada de correção via Porteiro
            rod = aprovar_correcao_para_rodada(
                relatorio_analise=rel,
                problemas_aprovados_ids=["PROB-01"],
                aprovado_dono=True,
                gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
            )
            self.assertTrue(rod["ok"])
            self.assertIn(rod["caminho_pacote"], escritas)
            pacote = json.loads(escritas[rod["caminho_pacote"]])
            self.assertTrue(pacote["especificacao_atualizada"])
            self.assertEqual(pacote["problemas_aprovados"][0]["id"], "PROB-01")

    def test_recusa_problema_sem_prova_ou_escrita_sem_porteiro(self):
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp) / "app"
            app_dir.mkdir()
            (app_dir / "a.py").write_text("def ok():\n    return 1\n", encoding="utf-8")

            with self.assertRaises(ValueError):
                executar_analise_app_existente(
                    nome_app="App",
                    raiz_app=app_dir,
                    atacar=lambda s, e: [{"titulo": "Suposto bug", "gravidade": "alta", "prova": ""}],
                    interpelar=lambda s, e, p: [],
                    julgar_sentinela=lambda s, p, i: {"veredito": "PASSOU"},
                    custo_medido={},
                    gravar_porteiro=lambda c, txt: None,
                )

            with self.assertRaises(PermissionError):
                executar_analise_app_existente(
                    nome_app="App",
                    raiz_app=app_dir,
                    atacar=lambda s, e: [],
                    interpelar=lambda s, e, p: [],
                    julgar_sentinela=lambda s, p, i: {"veredito": "PASSOU"},
                    custo_medido={},
                    gravar_porteiro=None,  # type: ignore[arg-type]
                )




class TestModoAnaliseNoGeradorDeIdeias(unittest.TestCase):
    def test_analise_e_correcao_aprovada_plantam_rodada(self):
        from gerador_de_ideias import analisar_app_existente, aprovar_correcao_e_plantar

        escritas = {}
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp) / "calc"
            app_dir.mkdir()
            (app_dir / "calc.py").write_text("def dividir(a, b):\n    return a / b\n", encoding="utf-8")
            res = analisar_app_existente(
                nome_app="Calc",
                raiz_app=app_dir,
                atacar=lambda s, e: [{
                    "id": "PROB-01", "titulo": "Divisão por zero", "arquivo": "calc.py",
                    "gravidade": "alta", "prova": "dividir(10, 0) lançou ZeroDivisionError.",
                    "correcao_proposta": "Validar b == 0.",
                }],
                interpelar=lambda s, e, p: [],
                julgar_sentinela=lambda s, p, i: {"veredito": "FALHOU"},
                custo_medido={"total_fichas": 10, "total_custo_usd": 0.0, "medicao_completa": True},
                gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
            )
            with self.assertRaises(PermissionError):
                aprovar_correcao_e_plantar(
                    relatorio_analise=res["relatorio"], problemas_aprovados_ids=["PROB-01"],
                    aprovado_dono=False, gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
                )
            saida = aprovar_correcao_e_plantar(
                relatorio_analise=res["relatorio"], problemas_aprovados_ids=["PROB-01"],
                aprovado_dono=True, gravar_porteiro=lambda c, txt: escritas.update({c: txt}),
            )
            self.assertTrue(saida["rodada_correcao"]["ok"])
            self.assertTrue(saida["plantio"]["ok"])
            pacote = saida["plantio"]["pacote"]
            self.assertEqual(pacote["escopo_positivo"], ["calc.py"])
            self.assertTrue(pacote["criterios_aceitacao"])
            self.assertIn(saida["plantio"]["caminho_pacote"], escritas)

if __name__ == "__main__":
    unittest.main()
