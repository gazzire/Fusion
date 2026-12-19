"""Teste da rodada 003: o diario distingue simulado de real.

Reproduz o escape B1 do ataque do Claude: execucao simulada
grava no diario, execucao com papeis reais no mesmo diario nao
pode reaproveitar passo simulado. O papel real tem de ser
chamado de verdade, e sem chamada real nao ha pronto para o
dono. Registro antigo sem campo de modo conta como simulado.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROTOTIPO = RAIZ / "prototipo"
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import diario as diario_mod  # noqa: E402
import motor  # noqa: E402
from adaptadores import base  # noqa: E402

SEMENTE = {
    "ideia": "semente de prova do diario por modo",
    "invariantes": ["ninguem aprova o proprio trabalho"],
    "criterio_de_pronto": ["duas rodadas limpas"],
    "variaveis": {"max_rodadas": 5, "rodadas_limpas_para_parar": 2},
}


class AgenteRealContador(base.AgenteSimulado):
    """Papel real de prova: conta cada chamada recebida."""

    real = True
    preco_entrada = 3.0
    preco_saida = 15.0

    def __init__(self, nome):
        super().__init__(nome)
        self.chamadas = 0

    def arquitetar(self, semente):
        self.chamadas += 1
        return super().arquitetar(semente)

    def interpelar(self, semente, desenho):
        self.chamadas += 1
        return super().interpelar(semente, desenho)

    def construir(self, semente, desenho, interpelacao):
        self.chamadas += 1
        return super().construir(semente, desenho, interpelacao)

    def atacar(self, alvo):
        self.chamadas += 1
        return super().atacar(alvo)

    def revisao_final(self, construcao):
        self.chamadas += 1
        return super().revisao_final(construcao)

    def consenso(self, construcao, revisao):
        self.chamadas += 1
        return super().consenso(construcao, revisao)


class TestDiarioPorModo(unittest.TestCase):
    def test_b1_simulado_nao_alimenta_papel_real(self):
        with tempfile.TemporaryDirectory() as pasta:
            simulados = {
                n: base.AgenteSimulado(n) for n in ("claude", "gemini", "muse")
            }
            motor.rodar(
                SEMENTE, simulados, diario=diario_mod.DiarioRodada(Path(pasta))
            )
            reais = {
                n: AgenteRealContador(n) for n in ("claude", "gemini", "muse")
            }
            resultado = motor.rodar(
                SEMENTE, reais, diario=diario_mod.DiarioRodada(Path(pasta))
            )
            for nome, agente in reais.items():
                self.assertGreater(
                    agente.chamadas,
                    0,
                    f"papel real {nome} nao foi chamado: passo simulado "
                    "foi reaproveitado",
                )
            self.assertTrue(resultado["selo_de_modo_ok"])
            self.assertEqual(resultado["estado"], "pronto_para_o_dono")

    def test_sem_chamada_real_nao_ha_pronto(self):
        # Diario so com registros simulados e papel real que se
        # recusa a trabalhar: nada pode fechar pronto para o dono.
        class Recusa(base.AgenteSimulado):
            real = True
            preco_entrada = 3.0
            preco_saida = 15.0

            def arquitetar(self, semente):
                raise base.ErroAdaptador("papel real recusou a chamada")

        with tempfile.TemporaryDirectory() as pasta:
            simulados = {
                n: base.AgenteSimulado(n) for n in ("claude", "gemini", "muse")
            }
            motor.rodar(
                SEMENTE, simulados, diario=diario_mod.DiarioRodada(Path(pasta))
            )
            resultado = motor.rodar(
                SEMENTE,
                {"claude": Recusa("claude"), "gemini": Recusa("gemini"),
                 "muse": Recusa("muse")},
                diario=diario_mod.DiarioRodada(Path(pasta)),
            )
            self.assertNotEqual(resultado["estado"], "pronto_para_o_dono")
            self.assertFalse(resultado["pronto_para_o_dono"])

    def test_registro_antigo_sem_modo_conta_como_simulado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "diario.jsonl"
            legado = {
                "chave": diario_mod.chave_da_etapa("arquitetar", SEMENTE),
                "etapa": "arquitetar",
                "resultado": {"fatias": ["legada"], "interfaces": []},
                "gravado_em": "2026-12-18T03:18:52+00:00",
            }
            caminho.write_text(json.dumps(legado) + "\n", encoding="utf-8")
            diario = diario_mod.DiarioRodada(Path(pasta))
            self.assertIsNone(
                diario.buscar(
                    "arquitetar", SEMENTE,
                    modo=diario_mod.MODO_REAL, papel="claude",
                )
            )
            self.assertEqual(
                diario.buscar(
                    "arquitetar", SEMENTE,
                    modo=diario_mod.MODO_SIMULADO, papel="claude",
                ),
                {"fatias": ["legada"], "interfaces": []},
            )

    def test_retomada_real_reaproveita_registro_real(self):
        with tempfile.TemporaryDirectory() as pasta:
            reais = {
                n: AgenteRealContador(n) for n in ("claude", "gemini", "muse")
            }
            motor.rodar(
                SEMENTE, reais, diario=diario_mod.DiarioRodada(Path(pasta))
            )
            chamadas = {n: a.chamadas for n, a in reais.items()}
            motor.rodar(
                SEMENTE, reais, diario=diario_mod.DiarioRodada(Path(pasta))
            )
            for nome, agente in reais.items():
                self.assertEqual(
                    agente.chamadas, chamadas[nome],
                    f"papel real {nome} chamado de novo na retomada",
                )


class TestDiarioRodada012(unittest.TestCase):
    """Varredura da rodada 012: duas instancias sobre o mesmo
    diario nao gravam o mesmo passo duas vezes, a leitura rele o
    disco e OSError vira ErroDiario."""

    def test_duas_instancias_nao_duplicam_o_passo(self):
        with tempfile.TemporaryDirectory() as pasta:
            um = diario_mod.DiarioRodada(Path(pasta))
            dois = diario_mod.DiarioRodada(Path(pasta))
            um.registrar("etapa", {"a": 1}, {"r": 1})
            # A segunda instancia nasceu antes do registro: registrar
            # o mesmo passo devolve o gravado, sem linha nova.
            devolvido = dois.registrar("etapa", {"a": 1}, {"r": 2})
            self.assertEqual(devolvido, {"r": 1})
            linhas = (Path(pasta) / "diario.jsonl").read_text(
                encoding="utf-8"
            ).splitlines()
            self.assertEqual(len(linhas), 1)
            self.assertEqual(dois.buscar("etapa", {"a": 1}), {"r": 1})

    def test_falha_de_gravacao_vira_erro_do_diario(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as pasta:
            diario = diario_mod.DiarioRodada(Path(pasta))
            with mock.patch.object(
                diario_mod.os, "fsync", side_effect=OSError("disco cheio")
            ):
                with self.assertRaises(diario_mod.ErroDiario):
                    diario.registrar("etapa", {"a": 1}, {"r": 1})


if __name__ == "__main__":
    unittest.main()
