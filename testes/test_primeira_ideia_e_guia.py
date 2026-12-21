import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

from primeira_ideia_reunioes import executar_primeira_ideia_reunioes


class TestPrimeiraIdeiaEGuia(unittest.TestCase):
    def test_1_aplicativo_reunioes_ponta_a_ponta(self):
        with tempfile.TemporaryDirectory() as tmp:
            rel = executar_primeira_ideia_reunioes(
                Path(tmp), rodada_id="ideia-reunioes-001")
            self.assertTrue(rel["entregue"])
            self.assertGreaterEqual(rel["custo_usd"], 0.0)
            self.assertTrue(rel["veredito"]["portao_1_ok"])
            self.assertTrue(rel["veredito"]["portao_2_ok"])

            # Confirma as 4 marcas obrigatorias na descoberta
            marcas = {item["marca"] for item in rel["descoberta"]}
            self.assertEqual(
                marcas, {"confirmado", "inferido", "pendente", "conflito"})

            # Confirma que os arquivos foram gravados pelo Porteiro
            dir_out = Path(tmp) / "ideia-reunioes-001"
            for arq in ("app_reunioes.py", "test_app_reunioes.py",
                        "INSTRUCOES_DE_USO.md", "RELATORIO_FINAL.json"):
                self.assertTrue((dir_out / arq).exists(), f"faltou {arq}")

            # Garante ausencia da palavra proibida nos artefatos voltados ao dono
            for arq in ("INSTRUCOES_DE_USO.md", "RELATORIO_FINAL.json"):
                txt = (dir_out / arq).read_text(encoding="utf-8").lower()
                self.assertNotIn("cartão", txt)
                self.assertNotIn("cartao", txt)

            dados = json.loads(
                (dir_out / "RELATORIO_FINAL.json").read_text(encoding="utf-8"))
            self.assertEqual(dados["produto"], "Aplicativo de Reuniões")
            self.assertTrue(dados["entregue"])
            self.assertEqual(
                [n["momento"] for n in dados["notificacoes_dono"]],
                ["inicio", "fim"],
            )

    def test_2_guia_de_uso_completo_e_sem_palavra_proibida(self):
        guia = (RAIZ_TESTE / "GUIA_DE_USO_USUARIO.md").read_text(encoding="utf-8")
        for secao in (
            "## 1. Instalar",
            "## 2. Colocar as próprias inteligências",
            "## 3. Escrever a ideia",
            "## 4. Aprovar a especificação",
            "## 5. Receber o produto com a prova",
        ):
            self.assertIn(secao, guia)
        self.assertNotIn("cartão", guia.lower())
        self.assertNotIn("cartao", guia.lower())

    def test_3_sem_aprovacao_recusa_antes_de_construir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PermissionError):
                executar_primeira_ideia_reunioes(
                    Path(tmp), rodada_id="ideia-reunioes-002",
                    aprovado_dono=False)
            dir_out = Path(tmp) / "ideia-reunioes-002"
            self.assertFalse((dir_out / "app_reunioes.py").exists())


if __name__ == "__main__":
    unittest.main()
