"""Consertos de 21/12/2026: torneira paga, Groq, orcamento e registro do Claude."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gov_conserto", RAIZ / "prototipo/governanta_github.py")
gov = importlib.util.module_from_spec(spec)
sys.modules["gov_conserto"] = gov
spec.loader.exec_module(gov)
CHAVES = {"OPENROUTER_API_KEY": "x", "GROQ_API_KEY": "x", "MISTRAL_API_KEY": "x"}


def chamados(ambiente):
    vistos = []

    def abrir(url, corpo, cabecalhos):
        vistos.append(json.loads(corpo)["model"])
        return 200, json.dumps({"choices": [{"message": {"content": "ok"}}]})
    return [m[0] for m in gov.saude_modelos(ambiente=ambiente, abrir=abrir)], vistos


class TestTorneiraPaga(unittest.TestCase):
    def test_sem_ordem_do_dono_nenhum_modelo_pago_e_chamado(self):
        nomes, vistos = chamados(CHAVES)
        self.assertTrue(nomes)
        self.assertEqual([n for n in nomes if n.endswith("-pago")], [])
        self.assertNotIn("z-ai/glm-5.3", vistos)

    def test_com_a_variavel_do_dono_o_pago_volta(self):
        nomes, _ = chamados({**CHAVES, "FUSION_PERMITIR_PAGO": "sim"})
        self.assertIn("openrouter-glm-pago", nomes)

    def test_na_chamada_sem_lista_o_pago_tambem_fica_fora(self):
        vistos = []

        def abrir(url, corpo, cabecalhos):
            vistos.append(json.loads(corpo)["model"])
            return 429, "limite"
        with self.assertRaises(gov.ErroGovernanta):
            gov.chamar_modelo_com_uso([], ambiente=CHAVES, abrir=abrir)
        self.assertNotIn("z-ai/glm-5.3", vistos)


class TestGroq(unittest.TestCase):
    def test_pedido_leva_user_agent_proprio(self):
        with mock.patch.object(gov.urllib.request, "urlopen", side_effect=OSError("fim")) as aberto:
            with self.assertRaises(OSError):
                gov._abrir_padrao("https://exemplo.test", b"{}", {"Authorization": "Bearer x"})
        self.assertEqual(aberto.call_args[0][0].get_header("User-agent"), "fusion-governanta/1.0")


class TestBarreiraMantemOrcamento(unittest.TestCase):
    def test_construcao_reprovada_grava_o_orcamento_que_o_registro_declara(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)

            def git(*a):
                return subprocess.run(["git", *a], cwd=t, capture_output=True, text=True, check=True).stdout
            pasta = raiz / "prototipo/rodadas"
            pasta.mkdir(parents=True)
            (raiz / gov.ARQUIVO_ORCAMENTO).write_text("{}", encoding="utf-8")
            git("init", "-q")
            git("add", "-A")
            git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
            (raiz / gov.ARQUIVO_ORCAMENTO).write_text('{"fechamento": 1}', encoding="utf-8")
            (raiz / "lixo.py").write_text("x", encoding="utf-8")
            (pasta / "resultado-governanta-rodada-x.json").write_text(json.dumps(
                {"tarefa": "rodada-x", "testes_ok": False, "gravado_em": "2026-12-21T00:00:00+00:00"}),
                encoding="utf-8")
            r = gov.barreira_de_gravacao(raiz)
            self.assertEqual(r["decisao"], "so_resultado")
            self.assertEqual(r["descartados"], ["lixo.py"])
            self.assertIn("orcamento.json", git("status", "--porcelain"))


class TestRegistroDoClaude(unittest.TestCase):
    def test_a_credencial_volta_antes_de_puxar_e_empurrar(self):
        fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
        passo = fluxo.split("  claude-ataca:\n", 1)[1].split("Registra a escrita no Porteiro", 1)[1]
        self.assertLess(passo.index("git remote set-url origin"), passo.index("git pull --ff-only"))


if __name__ == "__main__":
    unittest.main()
