"""Testes do roteiro de provas do Degrau 2 e da conferência do pacote 0.2.0.

Cada prova é coberta nos três desfechos com dados falsos: PASSOU, FALHOU e
SEM_PROVA. Nenhum teste usa rede nem instala o pacote de verdade; a prova de
instalação limpa é coberta pela conferência do pyproject e pelo caminho
SEM_PROVA de origem ausente.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "prototipo"))

import prova_instalacao_limpa as instalacao  # noqa: E402
import provas_degrau2 as provas  # noqa: E402

PASSOU, FALHOU, SEM_PROVA = provas.PASSOU, provas.FALHOU, provas.SEM_PROVA


def rodada_limpa(numero):
    return {"numero": numero, "veredito": "aprovado", "limpa": True,
            "conjunto_escondido": {"veredito": "aprovado", "total": 3, "aprovados": 3, "falhas": []}}


def rodada_reprovada(numero):
    return {"numero": numero, "veredito": "reprovado", "limpa": False,
            "conjunto_escondido": {"veredito": "reprovado", "total": 3, "aprovados": 2,
                                   "falhas": [{"id": "c2", "motivo": "nao_confere"}]}}


def rodada_sem_prova(numero):
    return {"numero": numero, "veredito": "sem_prova", "limpa": False,
            "conjunto_escondido": {"veredito": "sem_prova", "motivo": "conjunto_ausente"}}


class TestDuasRodadasLimpas(unittest.TestCase):
    def test_passou_duas_limpas_seguidas_no_fim(self):
        r = provas.prova_duas_rodadas_limpas([rodada_reprovada(1), rodada_limpa(2), rodada_limpa(3)])
        self.assertEqual(r["resultado"], PASSOU)
        self.assertEqual(r["evidencia"]["limpas_seguidas_no_fim"], 2)
        self.assertEqual(r["evidencia"]["faltam"], 0)

    def test_falhou_ultima_reprovada_nomeia_a_rodada(self):
        r = provas.prova_duas_rodadas_limpas([rodada_limpa(1), rodada_limpa(2), rodada_reprovada(3)])
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("rodada 3", r["motivo"])

    def test_falhou_conjunto_com_falha_mesmo_com_veredito_aprovado(self):
        ruim = rodada_limpa(2)
        ruim["conjunto_escondido"] = {"veredito": "aprovado", "total": 3, "aprovados": 2,
                                      "falhas": [{"id": "c1", "motivo": "x"}]}
        r = provas.prova_duas_rodadas_limpas([rodada_limpa(1), ruim])
        self.assertEqual(r["resultado"], FALHOU)

    def test_sem_prova_uma_limpa_so_nomeia_quantas_faltam(self):
        r = provas.prova_duas_rodadas_limpas([rodada_limpa(1)])
        self.assertEqual(r["resultado"], SEM_PROVA)
        self.assertEqual(r["evidencia"]["faltam"], 1)

    def test_sem_prova_sem_rodadas_e_com_sem_prova(self):
        self.assertEqual(provas.prova_duas_rodadas_limpas([])["evidencia"]["faltam"], 2)
        r = provas.prova_duas_rodadas_limpas([rodada_sem_prova(1), rodada_sem_prova(2)])
        self.assertEqual(r["resultado"], SEM_PROVA)

    def test_sem_prova_caminho_ausente_e_estado_do_ciclo(self):
        r = provas.prova_duas_rodadas_limpas(caminho_estado="/nao/existe/estado.json")
        self.assertEqual(r["resultado"], SEM_PROVA)
        estado_ciclo = {"rodadas": 17, "rodadas_limpas_seguidas": 0,
                        "ultima_rodada": {"numero": 17, "limpa": False, "escapes": 2,
                                          "conjunto_escondido": "nao rodado: construcao reprovada"}}
        r = provas.prova_duas_rodadas_limpas(estado_ciclo)
        self.assertEqual(r["resultado"], SEM_PROVA)
        self.assertEqual(r["evidencia"]["faltam"], 2)

    def test_le_estado_do_motor_de_arquivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "estado.json"
            caminho.write_text(json.dumps({"rodadas": [rodada_limpa(1), rodada_limpa(2)]}),
                               encoding="utf-8")
            r = provas.prova_duas_rodadas_limpas(caminho_estado=caminho)
        self.assertEqual(r["resultado"], PASSOU)


def execucoes_24h(passo_horas=1, total_horas=25):
    return [{"evento": "schedule", "created_at": f"2026-12-20T{h:02d}:03:00+00:00"}
            for h in range(0, total_horas, passo_horas)]


class TestAgendamento24h(unittest.TestCase):
    def test_passou_24_horas_sem_lacuna_grande(self):
        execucoes = execucoes_24h(1, 24) + [{"evento": "schedule",
                                              "created_at": "2026-12-21T00:03:00+00:00"}]
        r = provas.prova_agendamento_24h(execucoes)
        self.assertEqual(r["resultado"], PASSOU)
        self.assertGreaterEqual(r["evidencia"]["cobertura_horas"], 24)

    def test_falhou_cobertura_menor_que_24_horas(self):
        r = provas.prova_agendamento_24h(execucoes_24h(1, 10))
        self.assertEqual(r["resultado"], FALHOU)
        self.assertGreater(r["evidencia"]["faltam_horas"], 0)

    def test_falhou_lacuna_acima_da_maxima_nomeia_entre_quais(self):
        execucoes = [{"created_at": "2026-12-20T00:03:00+00:00"},
                     {"created_at": "2026-12-20T06:03:00+00:00"},
                     {"created_at": "2026-12-21T00:03:00+00:00"}]
        r = provas.prova_agendamento_24h(execucoes, lacuna_maxima_horas=2.0)
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("lacuna", r["motivo"])
        self.assertEqual(len(r["evidencia"]["lacuna_entre"]), 2)

    def test_sem_prova_sem_dados_e_com_um_carimbo_so(self):
        self.assertEqual(provas.prova_agendamento_24h([])["resultado"], SEM_PROVA)
        r = provas.prova_agendamento_24h([{"created_at": "2026-12-20T00:03:00+00:00"}])
        self.assertEqual(r["resultado"], SEM_PROVA)
        self.assertEqual(provas.prova_agendamento_24h(caminho="/nao/existe.json")["resultado"],
                         SEM_PROVA)

    def test_manual_nao_conta_como_agendada(self):
        execucoes = execucoes_24h(1, 10) + [{"evento": "workflow_dispatch",
                                             "created_at": "2026-12-21T00:03:00+00:00"}]
        r = provas.prova_agendamento_24h(execucoes)
        self.assertEqual(r["resultado"], FALHOU)
        self.assertEqual(r["evidencia"]["agendadas"], 10)


def passagem(veredito="aprovado", falhas=(), tempo=100, construcao="abc"):
    return {"veredito": veredito, "falhas_confirmadas": list(falhas),
            "tempo_ms": tempo, "construcao": construcao}


class TestParidadeJuiz(unittest.TestCase):
    def test_passou_tres_passagens_iguais(self):
        r = provas.prova_paridade_juiz_3_passagens(
            [passagem(tempo=100), passagem(tempo=120), passagem(tempo=90)])
        self.assertEqual(r["resultado"], PASSOU)
        self.assertEqual(len(r["evidencia"]["tempos_ms"]), 3)

    def test_passou_forma_serial_paralelo(self):
        passagens = [{"serial": passagem(tempo=200), "paralelo": passagem(tempo=80)}
                     for _ in range(3)]
        r = provas.prova_paridade_juiz_3_passagens(passagens)
        self.assertEqual(r["resultado"], PASSOU)

    def test_falhou_veredito_divergente_nomeia_passagem(self):
        r = provas.prova_paridade_juiz_3_passagens(
            [passagem(), passagem(), passagem(veredito="reprovado", falhas=["x"])])
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("passagem 3", r["motivo"])

    def test_falhou_falhas_divergentes_no_par(self):
        passagens = [{"serial": passagem(falhas=["a"]), "paralelo": passagem(falhas=["b"])}
                     for _ in range(3)]
        r = provas.prova_paridade_juiz_3_passagens(passagens)
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("falhas_diferentes", r["motivo"])

    def test_sem_prova_menos_de_tres_e_passagem_incompleta(self):
        r = provas.prova_paridade_juiz_3_passagens([passagem(), passagem()])
        self.assertEqual(r["resultado"], SEM_PROVA)
        incompleta = passagem()
        del incompleta["tempo_ms"]
        r = provas.prova_paridade_juiz_3_passagens([passagem(), passagem(), incompleta])
        self.assertEqual(r["resultado"], SEM_PROVA)
        self.assertIn(3, r["evidencia"]["passagens_incompletas"])


def medidor(total_fichas=800, total_custo=1.5, teto_fichas=1000, teto_custo=2.0,
            completa=True, alertas=()):
    return {"total_fichas": total_fichas, "total_custo_usd": total_custo,
            "teto_fichas": teto_fichas, "teto_custo_usd": teto_custo,
            "medicao_completa": completa, "alertas": list(alertas),
            "total_chamadas": 2,
            "registros": [{"etapa": "construir", "fichas_total": total_fichas,
                           "custo_usd": total_custo, "status": "medido"}]}


class TestCustoMedido(unittest.TestCase):
    def test_passou_dentro_dos_tetos(self):
        r = provas.prova_custo_medido_com_trava(medidor())
        self.assertEqual(r["resultado"], PASSOU)

    def test_falhou_teto_de_fichas_excedido_nomeia_excesso(self):
        r = provas.prova_custo_medido_com_trava(medidor(total_fichas=1200))
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("fichas", r["motivo"])

    def test_falhou_teto_de_custo_excedido(self):
        r = provas.prova_custo_medido_com_trava(medidor(total_custo=2.5))
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("custo_usd", r["motivo"])

    def test_sem_prova_medicao_ausente_ou_incompleta(self):
        r = provas.prova_custo_medido_com_trava(
            medidor(completa=False, alertas=[{"alerta": "MEDICAO_AUSENTE", "etapa": "julgar"}]))
        self.assertEqual(r["resultado"], SEM_PROVA)
        self.assertEqual(provas.prova_custo_medido_com_trava({})["resultado"], SEM_PROVA)

    def test_sem_prova_sem_teto_declarado_e_teto_por_parametro(self):
        sem_teto = medidor()
        sem_teto["teto_fichas"] = None
        self.assertEqual(provas.prova_custo_medido_com_trava(sem_teto)["resultado"], SEM_PROVA)
        r = provas.prova_custo_medido_com_trava(sem_teto, teto_fichas=1000)
        self.assertEqual(r["resultado"], PASSOU)


class TestRoteiroCompleto(unittest.TestCase):
    def test_degrau2_passou_so_com_as_quatro(self):
        execucoes = execucoes_24h(1, 24) + [{"created_at": "2026-12-21T00:03:00+00:00"}]
        r = provas.executar_provas_degrau2(
            rodadas=[rodada_limpa(1), rodada_limpa(2)], execucoes=execucoes,
            passagens=[passagem(), passagem(), passagem()], medidor=medidor())
        self.assertEqual(r["degrau2"], PASSOU)
        self.assertEqual(r["contagem"], {PASSOU: 4, FALHOU: 0, SEM_PROVA: 0})

    def test_degrau2_sem_prova_quando_falta_prova_e_falhou_quando_reprova(self):
        r = provas.executar_provas_degrau2(rodadas=[rodada_limpa(1)])
        self.assertEqual(r["degrau2"], SEM_PROVA)
        r = provas.executar_provas_degrau2(medidor=medidor(total_fichas=9999))
        self.assertEqual(r["degrau2"], FALHOU)

    def test_cada_prova_carrega_o_criterio_escrito(self):
        r = provas.executar_provas_degrau2()
        for p in r["provas"]:
            self.assertTrue(p["criterio"].startswith("PASSOU somente se"), p["prova"])
            self.assertIn(p["resultado"], (PASSOU, FALHOU, SEM_PROVA))
            self.assertTrue(p["motivo"])


class TestPacote020(unittest.TestCase):
    def _arvore(self, tmp, pyproject):
        raiz = Path(tmp)
        (raiz / "gift_fusion").mkdir()
        for nome in ("__init__.py", "motor.py", "cli.py"):
            (raiz / "gift_fusion" / nome).write_text("# falso\n", encoding="utf-8")
        (raiz / "pyproject.toml").write_text(pyproject, encoding="utf-8")
        return raiz

    def test_pyproject_completo_passa_na_conferencia(self):
        texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            r = instalacao.conferir_pyproject(self._arvore(tmp, texto))
        self.assertEqual(r["resultado"], PASSOU)
        self.assertEqual(r["evidencia"]["versao"], "0.2.0")

    def test_pyproject_sem_comando_fusion_falha_nomeando(self):
        texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8").replace(
            'fusion = "gift_fusion.cli:main"', "")
        with tempfile.TemporaryDirectory() as tmp:
            r = instalacao.conferir_pyproject(self._arvore(tmp, texto))
        self.assertEqual(r["resultado"], FALHOU)
        self.assertIn("fusion", r["motivo"])

    def test_origem_ausente_fecha_sem_prova_sem_rede(self):
        r = instalacao.provar_instalacao_limpa("/nao/existe/pacote")
        self.assertEqual(r["resultado"], SEM_PROVA)


if __name__ == "__main__":
    unittest.main()
