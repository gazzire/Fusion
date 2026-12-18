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
    "ideia": "semente de prova do diario e do selo",
    "invariantes": ["ninguem aprova o proprio trabalho"],
    "criterio_de_pronto": ["duas rodadas limpas"],
    "variaveis": {"max_rodadas": 5, "rodadas_limpas_para_parar": 2},
}


class AgenteRealDeProva(base.AgenteSimulado):
    real = True


class AgenteContador(base.AgenteSimulado):
    real = True

    def __init__(self, nome):
        super().__init__(nome)
        self.contagem = {"arquitetar": 0, "interpelar": 0, "construir": 0}

    def arquitetar(self, semente):
        self.contagem["arquitetar"] += 1
        return super().arquitetar(semente)

    def interpelar(self, semente, desenho):
        self.contagem["interpelar"] += 1
        return super().interpelar(semente, desenho)

    def construir(self, semente, desenho, interpelacao):
        self.contagem["construir"] += 1
        return super().construir(semente, desenho, interpelacao)


class TestDiarioESelo(unittest.TestCase):
    def test_simulado_nao_gera_pronto_para_o_dono(self):
        agentes = {n: base.AgenteSimulado(n) for n in ("claude", "gemini", "muse")}
        resultado = motor.rodar(SEMENTE, agentes)
        self.assertEqual(resultado["estado"], "simulado_concluido")
        self.assertFalse(resultado["pronto_para_o_dono"])

    def test_tres_papeis_reais_geram_pronto(self):
        agentes = {n: AgenteRealDeProva(n) for n in ("claude", "gemini", "muse")}
        agentes["claude"].preco_entrada = 3.0
        agentes["claude"].preco_saida = 15.0
        resultado = motor.rodar(SEMENTE, agentes)
        self.assertEqual(resultado["estado"], "pronto_para_o_dono")
        self.assertTrue(resultado["pronto_para_o_dono"])

    def test_papel_real_pago_sem_preco_nao_roda(self):
        agentes = {n: AgenteRealDeProva(n) for n in ("claude", "gemini", "muse")}
        agentes["claude"].preco_entrada = 0
        agentes["claude"].preco_saida = 0
        resultado = motor.rodar(SEMENTE, agentes)
        self.assertEqual(resultado["estado"], "parado_preco")
        self.assertFalse(resultado["pronto_para_o_dono"])

    def test_diario_impede_chamada_repetida_na_retomada(self):
        with tempfile.TemporaryDirectory() as pasta:
            diario = diario_mod.DiarioRodada(Path(pasta))
            agentes = {n: AgenteContador(n) for n in ("claude", "gemini", "muse")}
            agentes["claude"].preco_entrada = 3.0
            agentes["claude"].preco_saida = 15.0
            motor.rodar(SEMENTE, agentes, diario=diario)
            contagem_apos_primeira = {
                n: dict(a.contagem) for n, a in agentes.items()
            }
            diario_retomado = diario_mod.DiarioRodada(Path(pasta))
            motor.rodar(SEMENTE, agentes, diario=diario_retomado)
            for nome, agente in agentes.items():
                self.assertEqual(
                    agente.contagem,
                    contagem_apos_primeira[nome],
                    f"papel {nome} foi chamado de novo na retomada",
                )


if __name__ == "__main__":
    unittest.main()
