import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

from fechamento_provas_operacionais import (
    coletar_evidencias_operacao,
    coletar_evidencias_reais,
    consolidar_relogio_24h_cao_de_guarda,
    consolidar_relogio_real,
    executar_fechamento_real,
    gerar_relatorio_prontidao_final,
    ler_execucoes_cao_de_guarda,
)
from porteiro_incremental import PorteiroIncremental


def _gerar_24h_limpo():
    inicio = datetime(2026, 12, 20, 17, 0, 0, tzinfo=timezone.utc)
    fim = inicio + timedelta(hours=24)
    # 1 execucao a cada 45 minutos (zero lacunas > 1h)
    ts = []
    atual = inicio + timedelta(minutes=30)
    while atual < fim:
        ts.append(atual.isoformat())
        atual += timedelta(minutes=45)
    return inicio.isoformat(), fim.isoformat(), ts


class TestFechamentoProvasOperacionais(unittest.TestCase):
    def test_1_relogio_24h_limpo_e_com_lacuna_maior_que_1h(self):
        ini, fim, ts = _gerar_24h_limpo()
        ok = consolidar_relogio_24h_cao_de_guarda(ts, ini, fim)
        self.assertTrue(ok["provado"])
        self.assertEqual(ok["lacunas_maiores_que_1h"], [])
        self.assertEqual(len(ok["execucoes_por_hora"]), 24)

        # Remove uma faixa central para criar lacuna > 1h
        ts_com_buraco = [t for i, t in enumerate(ts) if not (8 <= i <= 11)]
        falha = consolidar_relogio_24h_cao_de_guarda(ts_com_buraco, ini, fim)
        self.assertFalse(falha["provado"])
        self.assertGreaterEqual(len(falha["lacunas_maiores_que_1h"]), 1)

    def test_2_relatorio_final_7_de_7_pronto_para_usuario_sem_palavra_proibida(self):
        ini, fim, ts = _gerar_24h_limpo()
        r24 = consolidar_relogio_24h_cao_de_guarda(ts, ini, fim)
        ev = coletar_evidencias_operacao(
            construcao={
                "gravada": True,
                "total_arquivos": 4,
                "tempo_total_s": 12.4,
                "tempo_por_etapa": {"planejar": 1.2, "construir": 9.8, "gravar": 1.4},
                "custo_usd": 0.0082,
            },
            julgamento={
                "portao_1_ok": True,
                "portao_2_ok": True,
                "escapes_resolvidos": {"E51": True, "E52": True},
            },
            historico_rodadas=[
                {"rodada_id": "rodada-022", "limpa": True, "conjunto_escondido_limpo": True},
                {"rodada_id": "rodada-023", "limpa": True, "conjunto_escondido_limpo": True},
            ],
            paridade_juiz={
                "passagens": 3,
                "paridade_ok": True,
                "veredito_referencia": "aprovado",
                "tempos_s": [0.011, 0.010, 0.011],
            },
            frase_prova_zero_ui="Prova confirmada: zero ocorrencia na escrita real da Governanta.",
            relogio_24h=r24,
        )
        with tempfile.TemporaryDirectory() as tmp:
            porteiro = PorteiroIncremental(Path(tmp), "fechamento-final", ["RELATORIO_PRONTIDAO_FINAL.json"])
            rel = gerar_relatorio_prontidao_final(porteiro, ev)
            self.assertTrue(rel["pronto_para_usuario"])
            self.assertEqual(rel["frentes_aprovadas"], 7)

            texto_gravado = (Path(tmp) / "fechamento-final" / "RELATORIO_PRONTIDAO_FINAL.json").read_text(encoding="utf-8")
            self.assertNotIn("cartão", texto_gravado.lower())
            self.assertNotIn("cartao", texto_gravado.lower())
            dados = json.loads(texto_gravado)
            self.assertTrue(dados["pronto_para_usuario"])

    def test_3_sem_prova_nomeado_bloqueia_pronto_para_usuario(self):
        ev = coletar_evidencias_operacao(
            construcao=None,
            julgamento={"portao_1_ok": True, "portao_2_ok": False, "escapes_resolvidos": {"E51": True, "E52": False}},
            historico_rodadas=[{"rodada_id": "rodada-022", "limpa": True, "conjunto_escondido_limpo": True}],
            paridade_juiz=None,
            frase_prova_zero_ui=None,
            relogio_24h=None,
        )
        with tempfile.TemporaryDirectory() as tmp:
            porteiro = PorteiroIncremental(Path(tmp), "fechamento-incompleto", ["RELATORIO_PRONTIDAO_FINAL.json"])
            rel = gerar_relatorio_prontidao_final(porteiro, ev)
            self.assertFalse(rel["pronto_para_usuario"])
            self.assertLess(rel["frentes_aprovadas"], 7)
            status = {f["frente"]: f["status"] for f in rel["frentes"]}
            self.assertEqual(status["1_construcao_tempo_e_custo"], "sem_prova")
            self.assertEqual(status["3_escapes_e51_e52"], "sem_prova")
            self.assertEqual(status["4_duas_rodadas_limpas_escondido_limpo"], "sem_prova")
            self.assertEqual(status["5_paridade_juiz_3_passagens"], "sem_prova")
            self.assertEqual(status["6_frase_prova_zero_item_interface"], "sem_prova")
            self.assertEqual(status["7_relogio_24h_cao_de_guarda"], "sem_prova")


class TestCosturaFontesReais(unittest.TestCase):
    def _arquivo_agendamento(self, tmp, com_lacuna=False):
        ini, fim, ts = _gerar_24h_limpo()
        if com_lacuna:
            ts = [t for i, t in enumerate(ts) if not (8 <= i <= 11)]
        caminho = Path(tmp) / "agendamento-24h.json"
        caminho.write_text(json.dumps(
            [{"carimbo": t, "evento": "schedule"} for t in ts]), encoding="utf-8")
        return caminho

    def test_4_relogio_real_le_arquivo_e_confere_com_o_monitor(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = self._arquivo_agendamento(tmp)
            leitura = ler_execucoes_cao_de_guarda(caminho)
            self.assertIsNone(leitura["erro"])
            self.assertGreater(len(leitura["timestamps"]), 24)

            consolidado = consolidar_relogio_real(caminho)
            self.assertTrue(consolidado["provado"])
            self.assertEqual(consolidado["monitor_condutor"]["veredito"], "PASSOU")

            com_lacuna = consolidar_relogio_real(self._arquivo_agendamento(tmp, com_lacuna=True))
            self.assertFalse(com_lacuna["provado"])
            self.assertGreaterEqual(len(com_lacuna["lacunas_maiores_que_1h"]), 1)

            ausente = consolidar_relogio_real(Path(tmp) / "nao-existe.json")
            self.assertFalse(ausente["provado"])
            self.assertEqual(ausente["status"], "sem_prova")
            self.assertIn("arquivo_ausente", ausente["motivo"])

    def test_5_fechamento_real_com_fontes_reais_e_sem_prova_nomeado(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = self._arquivo_agendamento(tmp)
            estado = Path(tmp) / "estado.json"
            estado.write_text(json.dumps({
                "rodadas": [
                    {"numero": 22, "limpa": True, "escapes": 0,
                     "conjunto_escondido": {"veredito": "aprovado", "total": 3, "aprovados": 3}},
                    {"numero": 23, "limpa": True, "escapes": 0,
                     "conjunto_escondido": {"veredito": "aprovado", "total": 3, "aprovados": 3}},
                ],
            }), encoding="utf-8")

            porteiro = PorteiroIncremental(Path(tmp), "fechamento-real", ["RELATORIO_PRONTIDAO_FINAL.json"])
            rel = executar_fechamento_real(
                porteiro,
                construcao={
                    "fechada": True, "falhas": [], "duracao_s": 12.4,
                    "gravados_agora": ["a.py", "b.py"], "pulados_por_checkpoint": [],
                    "custo_estimado_usd": 0.0082,
                },
                porteiro_snapshot={"arquivos_gravados": {
                    "a.py": {"duracao_s": 5.0}, "b.py": {"duracao_s": 7.4}}},
                veredito_juiz={"estado": "aprovado", "sentinela": "OK", "anti_surto": "APROVADO"},
                conferencia_reproducoes={"itens": [
                    {"id": "E51", "estado": "aprovado"}, {"id": "E52", "estado": "aprovado"}]},
                caminho_estado=estado,
                paridade_juiz={"veredito": "PASSOU", "evidencias": {
                    "tempos_ms_por_passagem": [11, 10, 11], "veredito_referencia": "aprovado"}},
                frase_prova_zero_ui="Prova confirmada: zero ocorrencia na escrita real.",
                caminho_agendamento=caminho,
            )
            self.assertTrue(rel["pronto_para_usuario"])
            self.assertEqual(rel["frentes_aprovadas"], 7)

            # Sem fontes reais: relógio e histórico viram sem_prova nomeado.
            porteiro2 = PorteiroIncremental(Path(tmp), "fechamento-sem-fontes", ["RELATORIO_PRONTIDAO_FINAL.json"])
            rel2 = executar_fechamento_real(
                porteiro2,
                caminho_estado=Path(tmp) / "estado-ausente.json",
                caminho_agendamento=Path(tmp) / "agendamento-ausente.json",
            )
            self.assertFalse(rel2["pronto_para_usuario"])
            status = {f["frente"]: f["status"] for f in rel2["frentes"]}
            self.assertEqual(status["4_duas_rodadas_limpas_escondido_limpo"], "sem_prova")
            self.assertEqual(status["7_relogio_24h_cao_de_guarda"], "sem_prova")
            ev = coletar_evidencias_reais(
                caminho_estado=Path(tmp) / "estado-ausente.json",
                caminho_agendamento=Path(tmp) / "agendamento-ausente.json")
            self.assertEqual(ev["prova_duas_rodadas_roteiro"]["resultado"], "SEM_PROVA")


if __name__ == "__main__":
    unittest.main()
