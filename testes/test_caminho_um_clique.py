import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import tempfile
import unittest
from pathlib import Path

from caminho_um_clique import (
    configurar_chaves_local,
    especificar_ideia,
    executar_caminho_um_clique,
    instalar_pacote_limpo,
    validar_equipe_familias_distintas,
)


class TestCaminhoUmClique(unittest.TestCase):
    def test_instalacao_limpa_e_chaves_fora_da_conversa(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "fusion_app"
            inst = instalar_pacote_limpo(base)
            self.assertTrue(inst["ok"])
            self.assertTrue((base / "config" / "instalacao.json").exists())
            self.assertNotIn("cartão", inst["mensagem"].lower())
            self.assertNotIn("cartao", inst["mensagem"].lower())

            cfg = configurar_chaves_local(
                base / "config" / "chaves.json",
                {"gemini": "sk-segredo-nao-pode-vazar", "claude": "sk-outro-segredo"},
            )
            self.assertTrue(cfg["ok"])
            self.assertEqual(cfg["provedores_configurados"], ["claude", "gemini"])
            self.assertNotIn("sk-segredo-nao-pode-vazar", json.dumps(cfg))
            self.assertNotIn("cartão", cfg["mensagem"].lower())

    def test_equipe_exige_familias_diferentes(self):
        with self.assertRaises(ValueError):
            validar_equipe_familias_distintas(
                {"construcao": "gemini", "ataque": "gemini", "interpelacao": "claude"}
            )
        ok = validar_equipe_familias_distintas(
            {"construcao": "claude", "ataque": "openai", "interpelacao": "gemini"}
        )
        self.assertEqual(len(ok), 3)

    def test_fluxo_exige_aprovacao_e_dispara_sem_palavra_proibida(self):
        spec = especificar_ideia(
            "App de lista de tarefas offline",
            ["Cria tarefa", "Salva localmente"],
            equipe={"construcao": "claude", "ataque": "openai", "interpelacao": "gemini"},
        )
        with self.assertRaises(PermissionError):
            executar_caminho_um_clique(
                especificacao=spec,
                aprovado_usuario=False,
                repositorio_usuario="usuario/tarefas",
                disparar_ciclo=lambda s, r: {"veredito": "PASSOU", "prova": "pytest OK"},
            )

        res = executar_caminho_um_clique(
            especificacao=spec,
            aprovado_usuario=True,
            repositorio_usuario="usuario/tarefas",
            disparar_ciclo=lambda s, r: {"veredito": "PASSOU", "prova": "pytest OK"},
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["veredito"], "PASSOU")
        self.assertEqual(res["prova"], "pytest OK")
        self.assertNotIn("cartão", res["mensagem"].lower())
        self.assertNotIn("cartao", res["mensagem"].lower())


if __name__ == "__main__":
    unittest.main()
