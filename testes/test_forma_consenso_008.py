"""Rodada 008: forma fechada do consenso (E10), resultado da Muse
validado antes de apagar (E11), registro de disputas atomico e
normalizado (E12) e citacoes do resultado dentro da arvore (E13).

Cada teste quebra no codigo anterior a correcao e passa depois.
Transporte simulado e pastas temporarias: nada grava em
prototipo/rodadas.
"""
import json
import os
import re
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
import disputas  # noqa: E402
import gemini_api  # noqa: E402
import motor  # noqa: E402
import muse_estado  # noqa: E402
from adaptadores import base  # noqa: E402

SEMENTE = json.loads(
    (PROTOTIPO / "sementes" / "semente-001-fusion.json").read_text(encoding="utf-8")
)


class Real(base.AgenteSimulado):
    """Agente marcado como real, com preco declarado, para o motor
    julgar o portao final do consenso."""

    real = True

    def __init__(self, nome, concorda=True):
        super().__init__(nome)
        self.concorda = concorda
        self.preco_entrada = 1
        self.preco_saida = 1

    def consenso(self, construcao, revisao):
        return {"concorda": self.concorda, "divergencia": "discordo: ha escape reproduzido"}


class TestPortaoConsensoMotor(unittest.TestCase):
    def _rodar(self, valor):
        with tempfile.TemporaryDirectory() as pasta:
            agentes = {"claude": Real("claude"), "muse": Real("muse", concorda=valor)}
            return motor.rodar(
                SEMENTE, agentes, diario=diario_mod.DiarioRodada(Path(pasta))
            )

    def test_so_true_booleano_abre_pronto_para_o_dono(self):
        for valor in ("false", "nao", "False", "0", 1, None, [], False):
            resultado = self._rodar(valor)
            self.assertFalse(
                resultado.get("pronto_para_o_dono"),
                f"concorda={valor!r} nao pode abrir o portao",
            )
            self.assertNotEqual(resultado["estado"], "pronto_para_o_dono")

    def test_true_booleano_abre_pronto_para_o_dono(self):
        resultado = self._rodar(True)
        self.assertTrue(resultado.get("pronto_para_o_dono"))
        self.assertEqual(resultado["estado"], "pronto_para_o_dono")

    def test_ataque_que_nao_e_objeto_vira_falha_fechada(self):
        class AtaqueLista(Real):
            def atacar(self, alvo):
                return []

        with tempfile.TemporaryDirectory() as pasta:
            agentes = {"claude": AtaqueLista("claude"), "muse": Real("muse")}
            resultado = motor.rodar(
                SEMENTE, agentes, diario=diario_mod.DiarioRodada(Path(pasta))
            )
        self.assertEqual(resultado["estado"], "parado_adaptador")
        self.assertFalse(resultado.get("pronto_para_o_dono"))

    def test_revisao_que_nao_e_objeto_vira_falha_fechada(self):
        class RevisaoNumero(Real):
            def revisao_final(self, construcao):
                return 3

        with tempfile.TemporaryDirectory() as pasta:
            agentes = {"claude": RevisaoNumero("claude"), "muse": Real("muse")}
            resultado = motor.rodar(
                SEMENTE, agentes, diario=diario_mod.DiarioRodada(Path(pasta))
            )
        self.assertEqual(resultado["estado"], "parado_adaptador")

    def test_consenso_que_nao_e_objeto_vira_falha_fechada(self):
        class ConsensoTexto(Real):
            def consenso(self, construcao, revisao):
                return "concordo"

        with tempfile.TemporaryDirectory() as pasta:
            agentes = {"claude": Real("claude"), "muse": ConsensoTexto("muse")}
            resultado = motor.rodar(
                SEMENTE, agentes, diario=diario_mod.DiarioRodada(Path(pasta))
            )
        self.assertEqual(resultado["estado"], "parado_adaptador")


class TestFormaConsensoAdaptadores(unittest.TestCase):
    def setUp(self):
        self.ambiente = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.ambiente)

    def test_forma_consenso_valores(self):
        self.assertEqual(
            base.forma_consenso({"concorda": True, "divergencia": None})["concorda"],
            True,
        )
        valido = base.forma_consenso({"concorda": False, "divergencia": "discordo"})
        self.assertEqual(valido, {"concorda": False, "divergencia": "discordo"})
        for valor in ("false", "nao", "False", "0", 1, None, []):
            forma = base.forma_consenso({"concorda": valor, "divergencia": "discordo"})
            self.assertIs(forma["concorda"], False, f"valor {valor!r}")
            self.assertEqual(forma["divergencia"], "discordo")
            sem_divergencia = base.forma_consenso({"concorda": valor})
            self.assertIs(sem_divergencia["concorda"], False)
            self.assertIn("forma invalida de concorda", sem_divergencia["divergencia"])

    def test_claude_concorda_em_texto_nao_concorda(self):
        os.environ["ANTHROPIC_API_KEY"] = "chave-de-prova"

        def transporte(payload, chave):
            return {
                "content": [
                    {"type": "text", "text": '{"concorda": "false", "divergencia": "discordo"}'}
                ],
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }

        agente = claude_api.AgenteClaude(transporte=transporte)
        resultado = agente.consenso({}, {})
        self.assertIs(resultado["concorda"], False)
        self.assertEqual(resultado["divergencia"], "discordo")

    def test_gemini_concorda_em_texto_nao_concorda(self):
        os.environ["GEMINI_API_KEY"] = "chave-de-prova"

        def transporte(modelo, payload, chave):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": '{"concorda": "nao", "divergencia": null}'}
                            ]
                        }
                    }
                ],
                "usageMetadata": {"promptTokenCount": 1, "candidatesTokenCount": 1},
            }

        agente = gemini_api.AgenteGemini(transporte=transporte)
        resultado = agente.consenso({}, {})
        self.assertIs(resultado["concorda"], False)
        self.assertIn("forma invalida de concorda", resultado["divergencia"])


class TestMuseEstadoValidaAntesDeApagar(unittest.TestCase):
    def _tentar(self, conteudo):
        pasta = tempfile.mkdtemp()
        agente = muse_estado.AgenteMuseEstado(Path(pasta))
        alvo = Path(pasta) / "resultado-muse-atacar.json"
        alvo.write_text(conteudo, encoding="utf-8")
        return agente, alvo

    def test_formas_erradas_levantam_e_arquivo_permanece(self):
        for conteudo in ("[]", '"x"', "3", "{quebrado"):
            agente, alvo = self._tentar(conteudo)
            with self.assertRaises(base.ErroAdaptador, msg=f"conteudo {conteudo!r}"):
                agente.atacar({})
            self.assertTrue(alvo.exists(), f"arquivo apagado com conteudo {conteudo!r}")

    def test_objeto_valido_e_lido_normalizado_e_apagado(self):
        agente, alvo = self._tentar(
            json.dumps({"reproducao": None, "declaracao": "ok \ud800"})
        )
        resultado = agente.atacar({})
        self.assertEqual(resultado["declaracao"], "ok \ufffd")
        # Rodada 009 (E14): a leitura nao apaga mais; o arquivo
        # sai somente depois do registro no diario, pelo metodo
        # que o motor chama apos chamada_com_origem retornar.
        self.assertTrue(alvo.exists())
        agente.apagar_resultado_entregue(resultado)
        self.assertFalse(alvo.exists())

    def test_pacote_com_substituto_cru_grava_normalizado(self):
        with tempfile.TemporaryDirectory() as pasta:
            agente = muse_estado.AgenteMuseEstado(Path(pasta))
            with self.assertRaises(muse_estado.AguardandoMuse):
                agente._pedir("atacar", {"alvo": {"texto": "cru \ud800"}})
            pacote = json.loads(
                (Path(pasta) / "pacote-muse.json").read_text(encoding="utf-8")
            )
            self.assertEqual(pacote["dados"]["alvo"]["texto"], "cru \ufffd")


class TestDisputasAtomicoENormalizado(unittest.TestCase):
    def test_substituto_isolado_nao_corrompe_registro(self):
        with tempfile.TemporaryDirectory() as pasta:
            # Migracao de evidencia: a evidencia cita arquivo existente;
            # o arquivo citado nasce na pasta do teste.
            (Path(pasta) / "x.py").write_text("x = 1\ny = 2\nz = 3\n", encoding="utf-8")  # E27: linhas 2 e 3 precisam existir
            caminho = Path(pasta) / "disputas.json"
            registro = disputas.RegistroDisputas(str(caminho), raiz=pasta)
            registro.abrir("a", "Gemini", "x.py:1", "ok")
            numero = registro.abrir("b \ud800", "Gemini", "x.py:2", "texto \ud800 solto")
            registro.fechar(numero, "reproducao \ud800 citada", dissenso="dissenso \ud800")
            outro = registro.abrir("c", "Claude", "x.py:3", "ok")
            registro.estacionar(outro, "motivo \ud800")
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            textos = json.dumps(dados, ensure_ascii=False)
            self.assertIn("\ufffd", textos)
            self.assertNotIn("\ud800", textos)
            self.assertEqual(dados["disputas"][1]["estado"], "fechada")
            self.assertEqual(dados["disputas"][2]["estado"], "estacionada")

    def test_falha_no_meio_da_gravacao_deixa_arquivo_antigo_intacto(self):
        with tempfile.TemporaryDirectory() as pasta:
            # Migracao de evidencia: a evidencia cita arquivo existente;
            # o arquivo citado nasce na pasta do teste.
            (Path(pasta) / "x.py").write_text("x = 1\n", encoding="utf-8")
            caminho = Path(pasta) / "disputas.json"
            registro = disputas.RegistroDisputas(str(caminho), raiz=pasta)
            registro.abrir("a", "Gemini", "x.py:1", "ok")
            antes = caminho.read_text(encoding="utf-8")

            def despejar_quebrado(dados, arquivo, **kwargs):
                arquivo.write('{"disputas": [')
                raise OSError("falha simulada no meio da gravacao")

            with mock.patch.object(disputas.json, "dump", despejar_quebrado):
                # Rodada 012: OSError de gravacao vira o erro do
                # modulo (ErroDisputa), nunca excecao crua.
                with self.assertRaises(disputas.ErroDisputa):
                    registro.abrir("b", "Gemini", "x.py:2", "ok")
            self.assertEqual(caminho.read_text(encoding="utf-8"), antes)
            json.loads(caminho.read_text(encoding="utf-8"))
            temporarios = list(Path(pasta).glob(".disputas-*"))
            self.assertEqual(temporarios, [])


CITACAO_RE = re.compile(
    r"((?:prototipo|testes|\.github)/[\w./-]+\.(?:py|yml|json|md)"
    r"|FUSION-DESENHO-OFICIAL\.md):(\d+)"
)


def _itens_construido(dados):
    itens = []
    for item in dados.get("construido") or []:
        if isinstance(item, dict):
            itens.append(
                f"{item.get('item', '')} {item.get('evidencia', '')}".strip()
            )
        else:
            itens.append(str(item))
    return itens


def _git(*argumentos):
    import subprocess

    return subprocess.run(
        ["git", "-C", str(RAIZ), *argumentos],
        capture_output=True,
        text=True,
    )


def _linhas_acrescentadas(base, topo, arquivo):
    """Linhas do arquivo, na numeracao de topo, que o diff base..topo
    acrescenta ou altera. None quando nao ha historico para conferir."""
    diff = _git("diff", "-U0", base, topo, "--", arquivo)
    if diff.returncode != 0:
        return None
    linhas = set()
    for cabecalho in re.findall(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff.stdout, re.M):
        inicio = int(cabecalho[0])
        quantidade = int(cabecalho[1]) if cabecalho[1] else 1
        linhas.update(range(inicio, inicio + quantidade))
    return linhas


class TestCitacoesDoResultado(unittest.TestCase):
    """Regras 9, 18 e 19: a conferencia de citacao cobre todo
    resultado-muse-*.json. Citacao precisa existir na arvore com a
    linha dentro do arquivo; item de construido do resultado mais
    recente cita linha que o diff traz, ou se marca cobertura."""

    def _resultados(self):
        resultados = sorted((PROTOTIPO / "rodadas").glob("resultado-muse-*.json"))
        self.assertTrue(resultados, "nenhum resultado da Muse na arvore")
        return resultados

    def _conferir_existencia(self, nome, citacoes):
        for arquivo, linha in citacoes:
            caminho = RAIZ / arquivo
            self.assertTrue(
                caminho.exists(),
                f"{nome} cita {arquivo}:{linha}, arquivo fora da arvore",
            )
            total = len(caminho.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(
                int(linha),
                total,
                f"{nome} cita {arquivo}:{linha}, arquivo tem {total} linhas",
            )
            self.assertGreaterEqual(
                int(linha), 1, f"{nome} cita {arquivo}:{linha}, linha invalida"
            )

    def test_citacoes_de_todo_resultado_existem_na_arvore(self):
        for resultado in self._resultados():
            texto = resultado.read_text(encoding="utf-8")
            citacoes = sorted(set(CITACAO_RE.findall(texto)))
            self._conferir_existencia(resultado.name, citacoes)

    def test_resultado_mais_recente_cita_linha_do_diff_ou_cobertura(self):
        def instante(resultado):
            dados = json.loads(resultado.read_text(encoding="utf-8"))
            return dados.get("gravado_em") or dados.get("instante") or ""

        ordenados = sorted(self._resultados(), key=instante)
        mais_recente = ordenados[-1]
        dados = json.loads(mais_recente.read_text(encoding="utf-8"))
        itens = _itens_construido(dados)
        self.assertTrue(itens, f"sem itens de construido em {mais_recente.name}")
        historico = _git("rev-parse", "--git-dir").returncode == 0
        topo = None
        base = None
        if historico:
            def introduziu(resultado):
                log = _git(
                    "log", "--diff-filter=A", "-1", "--format=%H", "--",
                    str(resultado.relative_to(RAIZ)),
                )
                return log.stdout.strip() or None

            topo = introduziu(mais_recente)
            if topo:
                # A base e o registro que introduziu o resultado
                # anterior: entrega em dois registros (fluxo separado
                # antes, por recusa da integracao) continua dentro do
                # diff conferido, sem afrouxar a regra.
                anterior = introduziu(ordenados[-2]) if len(ordenados) > 1 else None
                if anterior and anterior != topo:
                    base = anterior
                else:
                    pai = _git("rev-parse", f"{topo}^")
                    base = pai.stdout.strip() if pai.returncode == 0 else None
        for item in itens:
            citacoes = sorted(set(CITACAO_RE.findall(item)))
            cobertura = "cobertura" in item.lower()
            self.assertTrue(
                citacoes or cobertura,
                f"{mais_recente.name}: item de construido sem citacao "
                f"arquivo:linha e sem marca de cobertura: {item[:120]}",
            )
            self._conferir_existencia(mais_recente.name, citacoes)
            if cobertura or not historico or not topo or not base:
                continue
            for arquivo, linha in citacoes:
                acrescentadas = _linhas_acrescentadas(base, topo, arquivo)
                if acrescentadas is None:
                    continue
                self.assertIn(
                    int(linha),
                    acrescentadas,
                    f"{mais_recente.name} cita {arquivo}:{linha}, linha que "
                    "o diff do commit nao traz; marque cobertura se for "
                    "linha da arvore",
                )


if __name__ == "__main__":
    unittest.main()
