"""Fatia 1: teto coerente, ponto de salvamento, disjuntor do redisparo e tempo por etapa."""
import base64
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("GITHUB_REPOSITORY", "gazzire/fusion")
os.environ.setdefault("GITHUB_TOKEN", "teste")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "kernel"))
FLUXO = (RAIZ / ".github/workflows/governanta.yml").read_text(encoding="utf-8")


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


gov = carregar("gov_f1", "prototipo/governanta_github.py")
salv = carregar("ponto_f1", "prototipo/ponto_de_salvamento.py")

# Construcao num processo separado, com modelo de mentira. modo "travar": o teste
# das etapas dorme e o processo e morto de fora, como no teto do fluxo.
FILHO = r'''
import importlib.util, json, sys, time, subprocess
from pathlib import Path
codigo, raiz, modo = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
spec = importlib.util.spec_from_file_location("g", codigo / "prototipo/governanta_github.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
spec = importlib.util.spec_from_file_location("p", codigo / "prototipo/ponto_de_salvamento.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
chamadas = []
def abrir(url, corpo, cabecalhos):
    pedido = json.loads(corpo)
    if "PACOTE:" in json.dumps(pedido):
        chamadas.append(1)
    conteudo = json.dumps({"arquivos": {"provas/novo.py": "X = 1\n"}, "resultado": {"construido": ["provas/novo.py:1"]}})
    return 200, json.dumps({"choices": [{"message": {"content": conteudo}}]})
def executar(args, **k):
    if modo == "travar":
        (raiz / "no-teste").write_text("x"); time.sleep(120)
    return subprocess.CompletedProcess(args, 0, "OK", "")
ponto = p.Ponto(raiz, "rodada-x")
ponto.abrir_tentativa(modo)
saida = g.construir({"tarefa": "rodada-x"}, {}, "d", ambiente={"GROQ_API_KEY": "k"}, abrir=abrir,
                    raiz=raiz, executar=executar, ponto=ponto)
ponto.concluir()
print(json.dumps({"ok": saida[3], "chamadas": len(chamadas), "arquivos": list(saida[0])}))
'''


class TestRetomada(unittest.TestCase):
    def test_interrompida_por_teto_retoma_do_ponto_e_grava(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            filho = raiz / "filho.py"
            filho.write_text(FILHO, encoding="utf-8")
            comando = [sys.executable, str(filho), str(RAIZ), str(raiz)]
            morto = subprocess.Popen(comando + ["travar"], stdout=subprocess.DEVNULL)
            limite = datetime.now() + timedelta(seconds=60)
            while not (raiz / "no-teste").exists() and datetime.now() < limite and morto.poll() is None:
                pass
            morto.kill()
            morto.wait()
            salvo = json.loads((raiz / salv.caminho_do_ponto("rodada-x")).read_text(encoding="utf-8"))
            self.assertEqual(salvo["pendente"]["arquivos"], {"provas/novo.py": "X = 1\n"})
            (raiz / "provas/novo.py").unlink()   # a arvore do robo seguinte e limpa
            volta = subprocess.run(comando + ["retomar"], capture_output=True, text=True, timeout=120)
            saida = json.loads(volta.stdout.strip().splitlines()[-1])
            self.assertEqual(saida, {"ok": True, "chamadas": 0, "arquivos": ["provas/novo.py"]}, volta.stderr)
            self.assertIn("medicao_ausente: etapa testes:", volta.stdout)
            self.assertTrue((raiz / "provas/novo.py").is_file())
            final = json.loads((raiz / salv.caminho_do_ponto("rodada-x")).read_text(encoding="utf-8"))
            self.assertTrue(final["concluido"])
            etapas = final["tentativas"][-1]["etapas"]
            self.assertEqual([e["etapa"].split(":")[0] for e in etapas], ["saude", "testes"])
            self.assertTrue(all(e["inicio"] and e["fim"] and e["duracao_s"] is not None for e in etapas))

    def test_modelo_que_travou_ate_o_teto_nao_volta_primeiro(self):
        with tempfile.TemporaryDirectory() as t:
            antes = salv.Ponto(t, "rodada-x")
            antes.abrir_tentativa("1")
            antes.dados["tentativas"][-1]["etapas"].append(
                {"etapa": "modelo:groq:1", "inicio": "2026-12-21T00:00:00+00:00", "fim": None, "duracao_s": None})
            antes.gravar()
            depois = salv.Ponto(t, "rodada-x")
            depois.abrir_tentativa("2")
            self.assertEqual(depois.dados["esgotados"], ["groq"])
            self.assertEqual(depois.dados["alertas"],
                             ["medicao_ausente: etapa modelo:groq:1 da tentativa 1 interrompida sem fim"])

    def test_modelo_nao_escreve_o_ponto(self):
        with self.assertRaises(gov.ErroGovernanta):
            gov.validar_caminhos({"prototipo/rodadas/ponto-rodada-x.json": "{}"})


def execucao(conclusao, minutos, n=1):
    quando = (datetime.now(timezone.utc) - timedelta(minutes=minutos)).isoformat()
    return {"id": n, "path": ".github/workflows/governanta.yml", "status": "completed",
            "conclusion": conclusao, "updated_at": quando, "name": "FUSION Governanta"}


class TestDisjuntor(unittest.TestCase):
    def setUp(self):
        self.cao = carregar("cao_f1", "kernel/watchdog.py")

    def test_tetos_lado_a_lado_o_fluxo_corta_antes_do_cao(self):
        fluxo = int(re.search(r"(?m)^    timeout-minutes: (\d+)", FLUXO).group(1))
        passo = int(re.search(r"(?m)^        timeout-minutes: (\d+)", FLUXO).group(1))
        cao = self.cao.limite_para_job("governanta")
        self.assertEqual((passo, fluxo, cao), (50, 60, 75))

    def test_espera_crescente_e_parada_depois_de_tres_redisparos(self):
        for falhas, espera in ((1, 10), (2, 30), (3, 60)):
            runs = [execucao("cancelled", espera - 1)] * falhas
            self.assertEqual(self.cao.redisparo_da_governanta(runs, None)["decisao"], "esperar")
            runs = [execucao("cancelled", espera + 1)] * falhas
            self.assertEqual(self.cao.redisparo_da_governanta(runs, None)["decisao"], "disparar")
        self.assertEqual(self.cao.redisparo_da_governanta([execucao("failure", 999)] * 4, None)["decisao"], "parar")

    def passagem(self, runs, ponto=None):
        arquivos = {"prototipo/rodadas/pacote-muse.json": {"tarefa": "rodada-x"},
                    "prototipo/rodadas/estado.json": {"estado": "aguardando_correcao_muse"}}
        if ponto:
            arquivos["prototipo/rodadas/ponto-rodada-x.json"] = ponto
        posts = []

        def gh(metodo, caminho, corpo=None):
            if metodo == "POST":
                posts.append(corpo)
                return {"_ok": True}
            if "/actions/runs?" in caminho:
                return {"workflow_runs": runs}
            if "/git/ref/" in caminho:
                return {"object": {"sha": "a" * 40}}
            nome = caminho.split("/contents/")[1].split("?")[0]
            if nome == "prototipo/rodadas":
                return [{"path": c} for c in arquivos]
            if nome not in arquivos:
                return {"_error": "HTTP 404"}
            return {"content": base64.b64encode(json.dumps(arquivos[nome]).encode()).decode()}
        self.cao.gh = gh
        self.cao.main()
        return posts

    def test_parada_declarada_grava_motivo_e_nao_vira_laco(self):
        posts = self.passagem([execucao("cancelled", 999)] * 4)
        self.assertEqual(len(posts), 1)
        self.assertIn("3 redisparos esgotados", posts[0]["inputs"]["parada"])
        self.assertEqual(self.passagem([execucao("success", 999)], ponto={"parada": {"motivo": "m"}}), [])

    def test_salvar_ponto_registra_a_parada_no_porteiro(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "prototipo/rodadas").mkdir(parents=True)
            (raiz / "prototipo/rodadas/pacote-muse.json").write_text('{"tarefa": "rodada-x"}', encoding="utf-8")
            chamadas = []
            original = gov.porteiro.registrar_escrita
            gov.porteiro.registrar_escrita = lambda *a, **k: chamadas.append((a, k))
            try:
                escritos = gov.salvar_ponto("3 redisparos esgotados", raiz=raiz,
                                            executar=lambda *a, **k: subprocess.CompletedProcess(a, 0, "a" * 40, ""))
            finally:
                gov.porteiro.registrar_escrita = original
            self.assertEqual(escritos, ["prototipo/rodadas/ponto-rodada-x.json", gov.REGISTRO])
            self.assertEqual(chamadas[0][1]["papel"], "ciclo")
            dados = json.loads((raiz / escritos[0]).read_text(encoding="utf-8"))
            self.assertEqual(dados["parada"]["motivo"], "3 redisparos esgotados")


if __name__ == "__main__":
    unittest.main()
