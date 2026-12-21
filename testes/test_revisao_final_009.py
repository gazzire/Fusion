"""Rodada 009: forma fechada da revisao final (E15 e E16) e
resultado da Muse apagado somente depois do registro no diario
(E14).

Cada teste quebra no codigo anterior a correcao e passa depois,
e o caso original de cada escape e reproduzido ponta a ponta
(motor.rodar) antes do conserto: G1 (falha de gravacao do diario
perde a entrega), S1 (melhorias em texto vira correcao por letra,
numero levanta TypeError) e S2 (de_pe falso abre o portao).
Transporte simulado e pastas temporarias: nada grava em
prototipo/rodadas.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
PROTOTIPO = RAIZ / "prototipo"
sys.path.insert(0, str(PROTOTIPO))
sys.path.insert(0, str(PROTOTIPO / "adaptadores"))

import claude_api  # noqa: E402
import diario as diario_mod  # noqa: E402
import motor  # noqa: E402
import muse_estado  # noqa: E402
from adaptadores import base  # noqa: E402

SEMENTE = json.loads(
    (PROTOTIPO / "sementes" / "semente-001-fusion.json").read_text(encoding="utf-8")
)
# Uma rodada limpa basta nos testes da ponte da Muse: o resultado
# de atacar e consumido uma unica vez por rodada.
SEMENTE_UMA_RODADA = dict(
    SEMENTE,
    variaveis={**SEMENTE.get("variaveis", {}), "rodadas_limpas_para_parar": 1},
)


class Real(base.AgenteSimulado):
    """Agente marcado como real, com preco declarado, para o motor
    julgar o portao final."""

    real = True

    def __init__(self, nome, revisao=None):
        super().__init__(nome)
        self.preco_entrada = 1
        self.preco_saida = 1
        self.revisao = revisao
        self.chamadas_revisao = 0
        self.correcoes = []

    def revisao_final(self, construcao):
        self.chamadas_revisao += 1
        return self.revisao if self.revisao is not None else {
            "de_pe": True,
            "melhorias": [],
        }

    def corrigir(self, construcao, escapes):
        self.correcoes.append(list(escapes))
        return construcao

    def consenso(self, construcao, revisao):
        return {"concorda": True, "divergencia": None}


def rodar(revisao, pasta=None):
    pasta = pasta or Path(tempfile.mkdtemp())
    claude = Real("claude", revisao=revisao)
    muse = Real("muse")
    resultado = motor.rodar(
        SEMENTE,
        {"claude": claude, "muse": muse},
        diario=diario_mod.DiarioRodada(pasta),
    )
    return resultado, claude, muse, pasta


class TestFormaRevisao(unittest.TestCase):
    def test_ausente_e_none_viram_lista_vazia(self):
        self.assertEqual(base.forma_revisao({"de_pe": True})["melhorias"], [])
        self.assertEqual(
            base.forma_revisao({"de_pe": True, "melhorias": None})["melhorias"],
            [],
        )

    def test_lista_vira_texto_normalizado(self):
        forma = base.forma_revisao(
            {"de_pe": True, "melhorias": ["subir o nivel", 5, "quebrado\ud800"]}
        )
        self.assertEqual(
            forma["melhorias"], ["subir o nivel", "5", "quebrado\ufffd"]
        )

    def test_texto_numero_e_objeto_levantam_erro_adaptador(self):
        for valor in ("nenhuma", 5, {"a": 1}):
            with self.assertRaises(base.ErroAdaptador):
                base.forma_revisao({"de_pe": True, "melhorias": valor})

    def test_de_pe_so_true_booleano(self):
        self.assertIs(base.forma_revisao({"de_pe": True})["de_pe"], True)
        for valor in (False, "", "false", 0, None):
            self.assertIs(
                base.forma_revisao({"de_pe": valor})["de_pe"], False
            )
        self.assertIs(base.forma_revisao({})["de_pe"], False)

    def test_entrada_valida_sem_alteracao_de_formato(self):
        entrada = {
            "de_pe": True,
            "melhorias": ["melhoria um"],
            "limites_declarados": ["limite"],
        }
        self.assertEqual(base.forma_revisao(dict(entrada)), entrada)


class TestMelhoriasNoMotor(unittest.TestCase):
    """Caso S1 ponta a ponta: antes, texto gerava 7 correcoes de
    uma letra e numero levantava TypeError cru."""

    def test_texto_fecha_sem_correcao_por_letra(self):
        resultado, _claude, muse, _pasta = rodar(
            {"de_pe": True, "melhorias": "nenhuma"}
        )
        self.assertEqual(resultado["estado"], "parado_adaptador")
        self.assertFalse(resultado["pronto_para_o_dono"])
        self.assertEqual(muse.correcoes, [])

    def test_numero_e_objeto_fecham_sem_excecao_crua(self):
        for valor in (5, {"a": 1}):
            resultado, _claude, muse, _pasta = rodar(
                {"de_pe": True, "melhorias": valor}
            )
            self.assertEqual(resultado["estado"], "parado_adaptador")
            self.assertFalse(resultado["pronto_para_o_dono"])
            self.assertEqual(muse.correcoes, [])

    def test_none_vira_lista_vazia_e_segue(self):
        resultado, _claude, _muse, _pasta = rodar(
            {"de_pe": True, "melhorias": None}
        )
        self.assertTrue(resultado["pronto_para_o_dono"])

    def test_forma_invalida_nao_entra_no_diario(self):
        resultado, claude, _muse, pasta = rodar(
            {"de_pe": True, "melhorias": 5}
        )
        self.assertEqual(resultado["estado"], "parado_adaptador")
        diario = (pasta / "diario.jsonl").read_text(encoding="utf-8")
        self.assertNotIn('"etapa": "revisao-final"', diario)
        # Retomada chama o Claude de novo em vez de repetir o erro
        # gravado: a forma invalida nunca foi registrada.
        motor.rodar(
            SEMENTE,
            {"claude": claude, "muse": Real("muse")},
            diario=diario_mod.DiarioRodada(pasta),
        )
        self.assertEqual(claude.chamadas_revisao, 2)


class TestRevisaoClaudeApi(unittest.TestCase):
    """Caso do item 4b: ErroAdaptador antes de o diario registrar."""

    def _agente(self, revisao):
        def transporte(payload, chave):
            return {
                "content": [
                    {"type": "text", "text": json.dumps(revisao)}
                ],
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

        agente = claude_api.AgenteClaude(transporte=transporte)
        agente.chave = "chave-de-prova"
        agente.preco_entrada = 1
        agente.preco_saida = 1
        return agente

    def test_melhorias_texto_e_numero_levantam(self):
        for valor in ("nenhuma", 5):
            agente = self._agente({"de_pe": True, "melhorias": valor})
            with self.assertRaises(base.ErroAdaptador):
                agente.revisao_final({"texto": "construcao"})

    def test_diario_nao_guarda_revisao_invalida(self):
        with tempfile.TemporaryDirectory() as pasta:
            pasta = Path(pasta)
            agente = self._agente({"de_pe": True, "melhorias": "nenhuma"})
            resultado = motor.rodar(
                SEMENTE,
                {"claude": agente, "muse": Real("muse")},
                diario=diario_mod.DiarioRodada(pasta),
            )
            self.assertEqual(resultado["estado"], "parado_adaptador")
            diario = (pasta / "diario.jsonl").read_text(encoding="utf-8")
            self.assertNotIn('"etapa": "revisao-final"', diario)


class TestPortaoDePe(unittest.TestCase):
    """Caso S2 ponta a ponta: antes, de_pe falso chegava a
    pronto_para_o_dono."""

    def test_de_pe_falso_sem_melhorias_nao_abre_o_portao(self):
        for valor in (False, "", "false", 0, None):
            resultado, _claude, _muse, _pasta = rodar(
                {"de_pe": valor, "melhorias": []}
            )
            self.assertFalse(resultado["pronto_para_o_dono"])
            self.assertEqual(resultado["estado"], "sem_consenso")
            self.assertEqual(
                resultado["motivo_parada"],
                "revisao final: de_pe falso sem melhorias",
            )

    def test_de_pe_ausente_sem_melhorias_nao_abre_o_portao(self):
        resultado, _claude, _muse, _pasta = rodar({"melhorias": []})
        self.assertFalse(resultado["pronto_para_o_dono"])
        self.assertEqual(resultado["estado"], "sem_consenso")

    def test_so_true_chega_a_pronto(self):
        resultado, _claude, _muse, _pasta = rodar(
            {"de_pe": True, "melhorias": []}
        )
        self.assertTrue(resultado["pronto_para_o_dono"])
        self.assertEqual(resultado["estado"], "pronto_para_o_dono")

    def test_com_melhorias_segue_para_correcao(self):
        resultado, _claude, muse, _pasta = rodar(
            {"de_pe": False, "melhorias": ["subir o nivel"]}
        )
        self.assertEqual(
            muse.correcoes,
            [[{"reproducao": "revisao final: subir o nivel"}]],
        )
        self.assertFalse(resultado["pronto_para_o_dono"])

    def test_de_pe_falso_com_melhorias_para_com_o_mesmo_motivo(self):
        # Esclarecimento da rodada 010: de_pe diferente de True
        # bloqueia o portao sempre, tambem depois de a correcao das
        # melhorias rodar, porque a revisao nao e refeita. O
        # fechamento para em sem_consenso com o mesmo motivo do caso
        # sem melhorias.
        resultado, _claude, _muse, _pasta = rodar(
            {"de_pe": False, "melhorias": ["subir o nivel"]}
        )
        self.assertEqual(resultado["estado"], "sem_consenso")
        self.assertEqual(
            resultado["motivo_parada"],
            "revisao final: de_pe falso sem melhorias",
        )


class TestApagarDepoisDoRegistro(unittest.TestCase):
    """Caso G1 ponta a ponta: antes, a falha de gravacao do
    diario apagava a entrega e a retomada pedia a Muse de novo."""

    def _preparar(self):
        pasta = Path(tempfile.mkdtemp())
        alvo = pasta / "resultado-muse-construir.json"
        alvo.write_text(json.dumps({"construido": ["x"]}), encoding="utf-8")
        (pasta / "resultado-muse-atacar.json").write_text(
            json.dumps({"reproducao": None, "declaracao": "sem falha"}),
            encoding="utf-8",
        )
        (pasta / "resultado-muse-consenso.json").write_text(
            json.dumps({"concorda": True, "divergencia": None}),
            encoding="utf-8",
        )
        return pasta, alvo

    def test_falha_do_diario_preserva_entrega_e_retomada_consome(self):
        pasta, alvo = self._preparar()
        muse = muse_estado.AgenteMuseEstado(pasta)
        original = diario_mod.DiarioRodada.registrar

        def quebra_na_construcao(diario, etapa, *args, **kwargs):
            if etapa == "construir":
                raise OSError("falha de gravacao simulada")
            return original(diario, etapa, *args, **kwargs)

        with mock.patch.object(
            diario_mod.DiarioRodada, "registrar", quebra_na_construcao
        ):
            with self.assertRaises(OSError):
                motor.rodar(
                    SEMENTE_UMA_RODADA,
                    {"claude": Real("claude"), "muse": muse},
                    diario=diario_mod.DiarioRodada(pasta),
                )
        # A entrega continua na pasta: nada se perdeu.
        self.assertTrue(alvo.exists())
        # A retomada consome a entrega sem pedir a Muse de novo
        # para o mesmo passo e apaga o arquivo depois do registro.
        resultado = motor.rodar(
            SEMENTE_UMA_RODADA,
            {
                "claude": Real("claude"),
                "muse": muse_estado.AgenteMuseEstado(pasta),
            },
            diario=diario_mod.DiarioRodada(pasta),
        )
        self.assertNotEqual(resultado["estado"], "aguardando_muse")
        self.assertFalse(alvo.exists())

    def test_registrado_e_presente_apaga_so_se_conteudo_igual(self):
        pasta, alvo = self._preparar()
        agentes = {
            "claude": Real("claude"),
            "muse": muse_estado.AgenteMuseEstado(pasta),
        }
        motor.rodar(SEMENTE_UMA_RODADA, agentes, diario=diario_mod.DiarioRodada(pasta))
        self.assertFalse(alvo.exists())
        # Queda depois do registro e antes do apagar: o mesmo
        # conteudo volta a pasta e a retomada o apaga.
        alvo.write_text(json.dumps({"construido": ["x"]}), encoding="utf-8")
        motor.rodar(
            SEMENTE_UMA_RODADA,
            {
                "claude": Real("claude"),
                "muse": muse_estado.AgenteMuseEstado(pasta),
            },
            diario=diario_mod.DiarioRodada(pasta),
        )
        self.assertFalse(alvo.exists())
        # Resultado novo de mesmo nome e preservado.
        alvo.write_text(json.dumps({"construido": ["y"]}), encoding="utf-8")
        motor.rodar(
            SEMENTE_UMA_RODADA,
            {
                "claude": Real("claude"),
                "muse": muse_estado.AgenteMuseEstado(pasta),
            },
            diario=diario_mod.DiarioRodada(pasta),
        )
        self.assertTrue(alvo.exists())
        self.assertEqual(
            json.loads(alvo.read_text(encoding="utf-8")),
            {"construido": ["y"]},
        )

    def test_pedir_nao_apaga_e_metodo_e_idempotente(self):
        pasta, alvo = self._preparar()
        muse = muse_estado.AgenteMuseEstado(pasta)
        conteudo = muse.construir(SEMENTE_UMA_RODADA, {}, {})
        self.assertEqual(conteudo, {"construido": ["x"]})
        self.assertTrue(alvo.exists())
        muse.apagar_resultado_entregue(conteudo)
        self.assertFalse(alvo.exists())
        # Arquivo ausente nao levanta.
        muse.apagar_resultado_entregue(conteudo)
        muse.apagar_resultado_entregue()


if __name__ == "__main__":
    unittest.main()
