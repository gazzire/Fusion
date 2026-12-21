"""Vigia local do Cao de Guarda. Borda de rede substituida; nenhuma chamada real."""
import base64
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vigia_t", RAIZ / "prototipo/vigia_local.py")
vigia_local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vigia_local)

AGORA = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
TOKEN = "segredo-de-teste-123"


def ha(minutos):
    return (AGORA - timedelta(minutes=minutos)).isoformat()


def b64(objeto):
    return {"content": base64.b64encode(json.dumps(objeto).encode()).decode()}


class Rede:
    def __init__(self, pacote=None, estado="parado", runs=(), jobs=(), cao=(), resultado=None, falha=None):
        self.pacote, self.estado, self.runs, self.jobs = pacote, estado, list(runs), list(jobs)
        self.cao, self.resultado, self.falha, self.chamadas = list(cao), resultado, falha, []

    def __call__(self, metodo, url, cabecalhos, corpo):
        caminho = url.split("/repos/gazzire/fusion", 1)[1]
        self.chamadas.append((metodo, caminho, corpo, cabecalhos))
        if self.falha and self.falha[0] in caminho:
            if isinstance(self.falha[1], Exception):
                raise self.falha[1]
            return self.falha[1], ""
        if metodo == "POST":
            return 204, ""
        if "cao-de-guarda.yml/runs" in caminho:
            return 200, json.dumps({"workflow_runs": self.cao})
        if caminho.startswith("/actions/runs?"):
            return 200, json.dumps({"workflow_runs": self.runs})
        if caminho.endswith("/jobs"):
            return 200, json.dumps({"jobs": self.jobs})
        if "pacote-muse.json" in caminho:
            return (200, json.dumps(b64(self.pacote))) if self.pacote else (404, "")
        if "estado.json" in caminho:
            return 200, json.dumps(b64({"estado": self.estado}))
        if self.resultado and "resultado-governanta-rodada-x" in caminho:
            return 200, json.dumps(b64(self.resultado))
        if caminho.startswith("/contents/prototipo/rodadas?"):
            return 200, "[]"
        return 404, ""

    def posts(self):
        return [c[1] for c in self.chamadas if c[0] == "POST"]


PACOTE = {"tarefa": "rodada-x"}
DISPARO = "/actions/workflows/cao-de-guarda.yml/dispatches"


class Base(unittest.TestCase):
    def vigia(self, rede, agora=lambda: AGORA):
        self.linhas = []
        return vigia_local.Vigia(ambiente={"GITHUB_TOKEN": TOKEN}, abrir=rede, agora=agora,
                                 dizer=self.linhas.append)

    def passar(self, rede):
        codigo = self.vigia(rede).passagem()
        return codigo, "\n".join(self.linhas)


class TestDisparo(Base):
    def test_dispara_com_pacote_pendente_e_declara_o_motivo(self):
        rede = Rede(pacote=PACOTE)
        codigo, saida = self.passar(rede)
        self.assertEqual((codigo, rede.posts()), (0, [DISPARO]))
        self.assertIn("motivo=pacote_pendente", saida)
        self.assertIn("rodada-x", saida)
        self.assertEqual(json.loads([c for c in rede.chamadas if c[0] == "POST"][0][2]), {"ref": "main"})

    def test_dispara_com_execucao_alem_do_teto_do_trabalho(self):
        rede = Rede(runs=[{"id": 7, "status": "in_progress", "path": ".github/workflows/claude-ataca.yml"}],
                    jobs=[{"status": "in_progress", "name": "ataca", "started_at": ha(66)}])
        codigo, saida = self.passar(rede)
        self.assertEqual(rede.posts(), [DISPARO])
        self.assertIn("motivo=execucao_travada", saida)

    def test_dentro_do_teto_nao_dispara(self):
        rede = Rede(pacote=PACOTE,
                    runs=[{"id": 7, "status": "in_progress", "path": ".github/workflows/claude-ataca.yml"}],
                    jobs=[{"status": "in_progress", "name": "ataca", "started_at": ha(64)}])
        codigo, saida = self.passar(rede)
        self.assertEqual(rede.posts(), [])
        self.assertIn("dentro do teto", saida)

    def test_trabalho_em_fila_nunca_e_cancelado(self):
        rede = Rede(pacote=PACOTE, runs=[{"id": 8, "status": "queued", "head_sha": "velha",
                                          "path": ".github/workflows/claude-ataca.yml"}])
        self.passar(rede)
        self.assertEqual(rede.posts(), [])
        self.assertFalse([c for c in rede.chamadas if "cancel" in c[1]])
        self.assertNotIn("/cancel", (RAIZ / "prototipo/vigia_local.py").read_text(encoding="utf-8"))

    def test_nao_dispara_sem_pendencia(self):
        for rede in (Rede(), Rede(pacote=PACOTE, resultado={"tarefa": "rodada-x", "testes_ok": True})):
            codigo, saida = self.passar(rede)
            self.assertEqual((codigo, rede.posts()), (0, []))
            self.assertIn("sem pendencia", saida)

    def test_ataque_pendente_sem_execucao_viva_dispara(self):
        rede = Rede(estado="aguardando_ataque_claude")
        _, saida = self.passar(rede)
        self.assertEqual(rede.posts(), [DISPARO])
        self.assertIn("motivo=ataque_pendente", saida)

    def test_pendencia_declarada_nao_redispara(self):
        rede = Rede(pacote=PACOTE, resultado={"tarefa": "rodada-x", "testes_ok": False})
        _, saida = self.passar(rede)
        self.assertEqual(rede.posts(), [])
        self.assertIn("pendente_testes_reprovados", saida)


class TestGuardaETetos(Base):
    def test_nao_duplica_no_mesmo_processo_e_volta_a_disparar_depois_da_janela(self):
        relogio = [AGORA]
        rede = Rede(pacote=PACOTE)
        v = self.vigia(rede, agora=lambda: relogio[0])
        v.passagem()
        relogio[0] += timedelta(minutes=9)
        v.passagem()
        self.assertEqual(len(rede.posts()), 1)
        self.assertIn("janela_de_guarda", self.linhas[-1])
        relogio[0] += timedelta(minutes=2)
        v.passagem()
        self.assertEqual(len(rede.posts()), 2)

    def test_nao_duplica_quando_o_cao_ja_esta_na_fila_ou_rodou_na_janela(self):
        for cao in ([{"status": "queued"}], [{"status": "completed", "conclusion": "success", "updated_at": ha(3)}]):
            rede = Rede(pacote=PACOTE, cao=cao)
            _, saida = self.passar(rede)
            self.assertEqual(rede.posts(), [], cao)
            self.assertIn("janela_de_guarda", saida)

    def test_espera_crescente_e_parada_no_teto_de_falhas(self):
        def falhas(n, minutos):
            return [{"status": "completed", "conclusion": "failure", "updated_at": ha(minutos)}] * n
        rede = Rede(pacote=PACOTE, cao=falhas(2, 20))       # espera 30m
        self.passar(rede)
        self.assertEqual(rede.posts(), [])
        rede = Rede(pacote=PACOTE, cao=falhas(2, 31))
        self.passar(rede)
        self.assertEqual(rede.posts(), [DISPARO])
        rede = Rede(pacote=PACOTE, cao=falhas(3, 500))
        _, saida = self.passar(rede)
        self.assertEqual(rede.posts(), [])
        self.assertIn("parada_declarada", saida)


class TestAusenciaECredencial(Base):
    def test_interface_que_nao_responde_vira_ausencia_declarada_sem_disparo(self):
        for falha in (("/actions/runs?", OSError("sem rede")), ("pacote-muse", 500),
                      ("cao-de-guarda.yml/runs", 403)):
            rede = Rede(pacote=PACOTE, falha=falha)
            codigo, saida = self.passar(rede)
            self.assertEqual((codigo, rede.posts()), (1, []), falha)
            self.assertIn("interface_nao_respondeu", saida)

    def test_disparo_recusado_e_declarado_e_nao_e_repetido_na_janela(self):
        rede = Rede(pacote=PACOTE, falha=("dispatches", 422))
        v = self.vigia(rede)
        self.assertEqual(v.passagem(), 1)
        v.passagem()
        self.assertEqual(len(rede.posts()), 1)

    def test_sem_credencial_recusa_nomeada_sem_nenhuma_chamada(self):
        rede, linhas = Rede(), []
        self.assertEqual(vigia_local.main([], ambiente={}, abrir=rede, dizer=linhas.append), 2)
        self.assertIn("sem_credencial", linhas[0])
        self.assertEqual(rede.chamadas, [])

    def test_credencial_nunca_sai_na_saida_nem_em_arquivo(self):
        with tempfile.TemporaryDirectory() as t, contextlib.chdir(t):
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                vigia_local.main([], ambiente={"GH_TOKEN": TOKEN},
                                 abrir=Rede(pacote=PACOTE, falha=("pacote-muse", OSError(TOKEN))))
            self.assertNotIn(TOKEN, saida.getvalue())
            self.assertEqual(list(Path(t).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
