import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "prototipo"))

from corrigir_fusao_estado import fundir_estados, salvar_json_atomico
from reparar_registro_papel import (
    contar_classificadas,
    contar_com_papel,
    garantir_papel_ponto_salvamento,
    ler_jsonl,
    salvar_jsonl_atomico,
)


class TestFalha1FusaoEstado(unittest.TestCase):
    def test_fusao_preserva_campos_de_main_e_semente_e_atualiza_cabeca(self):
        estado_semente = {
            "rodada": 22,
            "cabeca_base_zero_cartao": "antiga000",
        }
        estado_main = {
            "rodada": 21,
            "reapreciacoes": [{"id": "r1"}],
            "papel_obrigatorio_desde": "2026-12-20",
        }
        fundido = fundir_estados(estado_semente, estado_main, cabeca_subida="693effe")
        self.assertEqual(fundido["rodada"], 22)
        self.assertEqual(fundido["reapreciacoes"], [{"id": "r1"}])
        self.assertEqual(fundido["papel_obrigatorio_desde"], "2026-12-20")
        self.assertEqual(fundido["cabeca_base_zero_cartao"], "693effe")

        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "estado.json"
            salvar_json_atomico(destino, fundido)
            relido = json.loads(destino.read_text(encoding="utf-8"))
            self.assertEqual(relido, fundido)

    def test_recusa_cabeca_vazia(self):
        with self.assertRaises(ValueError):
            fundir_estados({"rodada": 22}, {}, cabeca_subida="   ")


class TestFalha2RegistroPapel(unittest.TestCase):
    def test_fecha_contagem_8_para_9_com_papel_conferivel(self):
        entradas = [
            {"commit": f"c{i}", "ator": "gemini-interpela"} for i in range(8)
        ] + [
            {
                "commit": "172a90b",
                "ator": "governanta-github",
                "arquivos": ["ponto-rodada-022", "prototipo/rodadas/registro-escritas.jsonl"],
            }
        ]
        self.assertEqual(contar_com_papel(entradas), 0)
        self.assertEqual(len(entradas), 9)

        corrigidas, n = garantir_papel_ponto_salvamento(entradas)
        self.assertEqual(n, 1)
        self.assertEqual(contar_com_papel(corrigidas), 1)
        self.assertEqual(contar_classificadas(corrigidas), 9)
        self.assertEqual(corrigidas[-1]["papel"], "ciclo")

        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "registro-escritas.jsonl"
            salvar_jsonl_atomico(arq, corrigidas)
            relido = ler_jsonl(arq)
            self.assertEqual(len(relido), 9)
            self.assertEqual(contar_classificadas(relido), 9)


if __name__ == "__main__":
    unittest.main()
