import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

from ensaio_primeira_ideia import executar_ensaio_primeira_ideia


class TestLiberacaoGiftFusion(unittest.TestCase):
    def test_1_pyproject_gift_fusion_020_e_dependencias(self):
        txt = (RAIZ_TESTE / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "gift-fusion"', txt)
        self.assertIn('version = "0.2.0"', txt)
        self.assertIn('"anti-surto==1.0.0"', txt)
        self.assertIn('"conexao-viva==1.0.0"', txt)

    def test_2_workflow_publicacao_confiavel_e_trava_do_dono(self):
        wf = (RAIZ_TESTE / ".github" / "workflows" / "publish-gift-fusion.yml").read_text(encoding="utf-8")
        self.assertIn("id-token: write", wf)
        self.assertIn("python -m unittest discover -v", wf)
        self.assertIn("python -m build", wf)
        self.assertIn("pypa/gh-action-pypi-publish@release/v1", wf)
        self.assertIn("confirmar_publicacao == 'SIM'", wf)

    def test_3_ensaio_primeira_ideia_ponta_a_ponta(self):
        with tempfile.TemporaryDirectory() as tmp:
            rel = executar_ensaio_primeira_ideia(Path(tmp), rodada_id="ensaio-ideia-001")
            self.assertTrue(rel["entregue"])
            self.assertEqual(len(rel["etapas"]), 6)
            self.assertGreaterEqual(rel["custo_usd"], 0.0)
            self.assertTrue(rel["veredito"]["portao_1_ok"])
            self.assertTrue(rel["veredito"]["portao_2_ok"])

            dir_out = Path(tmp) / "ensaio-ideia-001"
            self.assertTrue((dir_out / "app_tarefas.py").exists())
            self.assertTrue((dir_out / "test_app_tarefas.py").exists())
            self.assertTrue((dir_out / "INSTRUCOES_DE_USO.md").exists())
            self.assertTrue((dir_out / "RELATORIO_ENTREGA.json").exists())

            # Garante que a palavra proibida para o dono nao aparece em nenhum artefato
            for arq in ("INSTRUCOES_DE_USO.md", "RELATORIO_ENTREGA.json"):
                texto = (dir_out / arq).read_text(encoding="utf-8").lower()
                self.assertNotIn("cartão", texto)
                self.assertNotIn("cartao", texto)

            dados = json.loads((dir_out / "RELATORIO_ENTREGA.json").read_text(encoding="utf-8"))
            self.assertTrue(dados["entregue"])


if __name__ == "__main__":
    unittest.main()
