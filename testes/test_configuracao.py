import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROTOTIPO = RAIZ / "prototipo"
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import configuracao  # noqa: E402


class TestConfiguracao(unittest.TestCase):
    def test_presente_e_faltando_sem_mostrar_valor(self):
        ambiente = {"ANTHROPIC_API_KEY": "valor-que-nao-pode-aparecer"}
        estado = configuracao.estado_das_chaves(ambiente)
        texto = str(estado)
        self.assertNotIn("valor-que-nao-pode-aparecer", texto)
        por_segredo = {item["segredo"]: item["presente"] for item in estado}
        self.assertTrue(por_segredo["ANTHROPIC_API_KEY"])
        self.assertFalse(por_segredo["GEMINI_API_KEY"])

    def test_teste_de_caminho_usa_transporte(self):
        def transporte_claude(payload, chave):
            return {
                "content": [{"type": "text", "text": '{"reproducao": null, "declaracao": "ok"}'}],
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

        import os

        anterior = os.environ.get("ANTHROPIC_API_KEY")
        os.environ["ANTHROPIC_API_KEY"] = "chave-de-prova"
        try:
            resultado = configuracao.testar_fornecedor(
                "ANTHROPIC_API_KEY", transporte_claude=transporte_claude
            )
        finally:
            if anterior is None:
                os.environ.pop("ANTHROPIC_API_KEY", None)
            else:
                os.environ["ANTHROPIC_API_KEY"] = anterior
        self.assertEqual(resultado, "Claude respondeu")


if __name__ == "__main__":
    unittest.main()
