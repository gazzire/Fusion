"""Testes de aceitacao do pacote do Gemini para a FUSION (entrada 28).

Quatro itens: escopo positivo declarado, conjunto escondido real,
seguranca minima e validacao das 3 primeiras sementes.
"""
import hashlib
import json
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "prototipo"))

from escopo_positivo_declarado import (
    RecusaEscopo,
    arquivo_permitido,
    arquivos_fora_do_escopo,
    conferir_arquivo,
    conferir_arquivos,
    declarar_escopo,
)
from conjunto_escondido_real import (
    RecusaConjunto,
    carregar_conjunto,
    impressao_sha256,
    julgar_carregando,
    julgar_com_conjunto,
    resolver_caminho,
)
from seguranca_minima import (
    MARCADOR,
    auditar_fluxo,
    auditar_fluxos,
    detectar_segredos,
    mascarar_registro,
    mascarar_segredos,
    preparar_para_registro,
)
from validacao_sementes import (
    salvar_registro,
    validar_e_gravar,
    validar_semente,
    validar_tres_primeiras_sementes,
)


class TestEscopoPositivoDeclarado(unittest.TestCase):
    def test_arquivo_declarado_passa_e_conferencia_devolve_normalizado(self):
        escopo = declarar_escopo("pacote-a", ["prototipo/motor.py", "testes/test_motor.py"])
        self.assertTrue(arquivo_permitido(escopo, "prototipo/motor.py"))
        self.assertTrue(arquivo_permitido(escopo, "./prototipo\\motor.py"))
        self.assertEqual(
            conferir_arquivos(escopo, ["prototipo/motor.py", "testes/test_motor.py"]),
            ["prototipo/motor.py", "testes/test_motor.py"],
        )

    def test_padrao_com_curinga_cobre_sem_atravessar_pasta(self):
        escopo = declarar_escopo("pacote-a", ["prototipo/rodadas/rodada-*-ataque.py"])
        self.assertTrue(arquivo_permitido(escopo, "prototipo/rodadas/rodada-002-ataque.py"))
        self.assertFalse(arquivo_permitido(escopo, "prototipo/rodadas/outro/rodada-002-ataque.py"))
        self.assertFalse(arquivo_permitido(escopo, "prototipo/motor.py"))

    def test_arquivo_fora_recusa_nomeando_o_arquivo(self):
        escopo = declarar_escopo("pacote-a", ["prototipo/motor.py"])
        with self.assertRaises(RecusaEscopo) as ctx:
            conferir_arquivo(escopo, "prototipo/segredo.py")
        self.assertEqual(ctx.exception.motivo, "arquivo_fora_do_escopo")
        self.assertEqual(ctx.exception.arquivo, "prototipo/segredo.py")
        self.assertIn("prototipo/segredo.py", str(ctx.exception))

    def test_lista_com_um_fora_recusa_nomeando_esse(self):
        escopo = declarar_escopo("pacote-a", ["prototipo/motor.py"])
        with self.assertRaises(RecusaEscopo) as ctx:
            conferir_arquivos(escopo, ["prototipo/motor.py", ".github/workflows/ci.yml"])
        self.assertIn(".github/workflows/ci.yml", str(ctx.exception))
        self.assertEqual(
            arquivos_fora_do_escopo(escopo, ["prototipo/motor.py", ".github/workflows/ci.yml"]),
            [".github/workflows/ci.yml"],
        )

    def test_escopo_vazio_recusa_tudo_com_escopo_nao_declarado(self):
        for vazio in ([], None, "prototipo/motor.py"):
            with self.assertRaises(RecusaEscopo) as ctx:
                declarar_escopo("pacote-a", vazio)
            self.assertEqual(ctx.exception.motivo, "escopo_nao_declarado")
        with self.assertRaises(RecusaEscopo) as ctx:
            conferir_arquivos(None, ["prototipo/motor.py"])
        self.assertEqual(ctx.exception.motivo, "escopo_nao_declarado")
        with self.assertRaises(RecusaEscopo) as ctx:
            conferir_arquivos([], ["prototipo/motor.py"])
        self.assertEqual(ctx.exception.motivo, "escopo_nao_declarado")
        self.assertEqual(
            arquivos_fora_do_escopo(None, ["prototipo/motor.py", "testes/test_motor.py"]),
            ["prototipo/motor.py", "testes/test_motor.py"],
        )

    def test_caminho_absoluto_e_subida_recusam(self):
        escopo = declarar_escopo("pacote-a", ["prototipo/motor.py"])
        for perigoso in ("/etc/passwd", "prototipo/../testes/test_motor.py", "../fora.py"):
            with self.assertRaises(RecusaEscopo) as ctx:
                conferir_arquivo(escopo, perigoso)
            self.assertEqual(ctx.exception.motivo, "caminho_invalido")
        with self.assertRaises(RecusaEscopo):
            declarar_escopo("pacote-a", ["/prototipo/motor.py"])

    def test_pacote_sem_nome_recusa(self):
        with self.assertRaises(RecusaEscopo) as ctx:
            declarar_escopo("   ", ["prototipo/motor.py"])
        self.assertEqual(ctx.exception.motivo, "pacote_nao_declarado")


CASOS = [
    {"id": "c1", "criterio_aprovacao": "saida confere", "entrada": "segredo-do-caso", "esperado": 1},
    {"id": "c2", "criterio_aprovacao": "sem erro", "entrada": "x", "esperado": 2},
]


class TestConjuntoEscondidoReal(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.construcao = self.raiz / "construcao"
        self.construcao.mkdir()
        self.arquivo = self.raiz / "guarda" / "conjunto.json"
        self.arquivo.parent.mkdir()

    def gravar(self, dados):
        self.arquivo.write_text(json.dumps(dados), encoding="utf-8")
        return self.arquivo

    def test_carrega_de_caminho_declarado_fora_da_construcao_com_impressao(self):
        self.gravar(CASOS)
        conjunto = carregar_conjunto(self.arquivo, raiz_construcao=self.construcao)
        self.assertEqual(conjunto.total, 2)
        self.assertEqual(conjunto.identificadores, ("c1", "c2"))
        self.assertEqual(len(conjunto.sha256), 64)
        esperado = hashlib.sha256(
            json.dumps({"casos": CASOS}, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False).encode("utf-8")
        ).hexdigest()
        self.assertEqual(conjunto.sha256, esperado)
        self.assertEqual(impressao_sha256(CASOS), esperado)

    def test_carrega_pela_variavel_de_ambiente(self):
        self.gravar({"casos": CASOS})
        ambiente = {"FUSION_CONJUNTO_ESCONDIDO": str(self.arquivo)}
        self.assertEqual(resolver_caminho(None, ambiente), self.arquivo)
        conjunto = carregar_conjunto(None, raiz_construcao=self.construcao, ambiente=ambiente)
        self.assertEqual(conjunto.total, 2)
        with unittest.mock.patch.dict(os.environ, {"FUSION_CONJUNTO_ESCONDIDO": str(self.arquivo)}):
            self.assertEqual(carregar_conjunto(raiz_construcao=self.construcao).total, 2)

    def test_ausente_recusa_nomeado_e_julgamento_fecha_sem_prova(self):
        with self.assertRaises(RecusaConjunto) as ctx:
            carregar_conjunto(self.raiz / "nao-existe.json", raiz_construcao=self.construcao)
        self.assertEqual(ctx.exception.motivo, "conjunto_ausente")
        with self.assertRaises(RecusaConjunto) as ctx:
            carregar_conjunto(None, ambiente={})
        self.assertEqual(ctx.exception.motivo, "conjunto_ausente")
        veredito = julgar_carregando({"c1": True}, self.raiz / "nao-existe.json",
                                     raiz_construcao=self.construcao)
        self.assertEqual((veredito["status"], veredito["motivo"]), ("SEM_PROVA", "conjunto_ausente"))
        self.assertNotEqual(veredito["status"], "PASSOU")
        veredito = julgar_com_conjunto(None, {"c1": True})
        self.assertEqual((veredito["status"], veredito["motivo"]), ("SEM_PROVA", "conjunto_ausente"))

    def test_vazio_recusa_nomeado_e_nunca_nasce_limpo(self):
        self.gravar([])
        with self.assertRaises(RecusaConjunto) as ctx:
            carregar_conjunto(self.arquivo, raiz_construcao=self.construcao)
        self.assertEqual(ctx.exception.motivo, "conjunto_vazio")
        veredito = julgar_com_conjunto([], {})
        self.assertEqual((veredito["status"], veredito["motivo"]), ("SEM_PROVA", "conjunto_vazio"))
        veredito = julgar_carregando({}, self.arquivo, raiz_construcao=self.construcao)
        self.assertEqual(veredito["status"], "SEM_PROVA")

    def test_dentro_da_arvore_de_construcao_recusa(self):
        dentro = self.construcao / "conjunto.json"
        dentro.write_text(json.dumps(CASOS), encoding="utf-8")
        with self.assertRaises(RecusaConjunto) as ctx:
            carregar_conjunto(dentro, raiz_construcao=self.construcao)
        self.assertEqual(ctx.exception.motivo, "conjunto_dentro_da_construcao")

    def test_ilegivel_e_caso_invalido_recusam_sem_expor_conteudo(self):
        self.arquivo.write_text("{nao e json", encoding="utf-8")
        with self.assertRaises(RecusaConjunto) as ctx:
            carregar_conjunto(self.arquivo, raiz_construcao=self.construcao)
        self.assertEqual(ctx.exception.motivo, "conjunto_ilegivel")
        self.gravar([{"criterio_aprovacao": "x", "entrada": "segredo-do-caso"}])
        with self.assertRaises(RecusaConjunto) as ctx:
            carregar_conjunto(self.arquivo, raiz_construcao=self.construcao)
        self.assertEqual(ctx.exception.motivo, "caso_invalido")
        self.assertNotIn("segredo-do-caso", str(ctx.exception))

    def test_julgamento_com_conjunto_aprova_so_com_todos_e_carrega_impressao(self):
        self.gravar(CASOS)
        conjunto = carregar_conjunto(self.arquivo, raiz_construcao=self.construcao)
        veredito = julgar_com_conjunto(conjunto, {"c1": True, "c2": True})
        self.assertEqual(veredito["status"], "PASSOU")
        self.assertEqual(veredito["sha256"], conjunto.sha256)
        self.assertEqual((veredito["total"], veredito["aprovados"]), (2, 2))
        veredito = julgar_com_conjunto(conjunto, {"c1": True, "c2": False})
        self.assertEqual(veredito["status"], "FALHOU")
        self.assertEqual(veredito["falhas"], [{"id": "c2", "motivo": "caso_reprovado"}])
        veredito = julgar_com_conjunto(conjunto, {"c1": True})
        self.assertEqual(veredito["status"], "FALHOU")
        self.assertEqual(veredito["falhas"], [{"id": "c2", "motivo": "sem_resultado"}])
        self.assertNotIn("segredo-do-caso", json.dumps(veredito))

    def test_impressao_muda_com_o_conteudo(self):
        outro = [dict(CASOS[0], esperado=99), CASOS[1]]
        self.assertNotEqual(impressao_sha256(CASOS), impressao_sha256(outro))


FLUXO_MINIMO = """name: conferencia
on: [push]
permissions:
  contents: read
jobs:
  conferir:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""

FLUXO_WRITE_ALL = """name: escrita-total
on: [push]
permissions: write-all
jobs:
  conferir:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""

FLUXO_SEM_PERMISSOES = """name: sem-declaracao
on: [push]
jobs:
  conferir:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""

FLUXO_JOB_WRITE_ALL = """name: job-total
on: [push]
permissions:
  contents: read
jobs:
  publicar:
    permissions: write-all
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""


class TestSegurancaMinima(unittest.TestCase):
    def test_mascara_chaves_e_tokens_sem_vazar_valor(self):
        segredos = [
            "sk-1234567890abcdefghij1234",
            "ghp_" + "A" * 36,
            "AKIA1234567890ABCDEF",
            "AIza" + "B" * 35,
        ]
        texto = "inicio " + " meio ".join(segredos) + " fim"
        mascarado = mascarar_segredos(texto)
        for segredo in segredos:
            self.assertNotIn(segredo, mascarado)
        self.assertEqual(mascarado.count(MARCADOR), len(segredos))
        self.assertTrue(mascarado.startswith("inicio "))
        self.assertTrue(mascarado.endswith(" fim"))

    def test_mascara_atribuicao_de_senha_e_token(self):
        texto = 'senha = "minha-senha-secreta"\napi_key: chave-secreta-123\nregistro comum'
        mascarado = mascarar_segredos(texto)
        self.assertNotIn("minha-senha-secreta", mascarado)
        self.assertNotIn("chave-secreta-123", mascarado)
        self.assertIn("registro comum", mascarado)
        tipos = [a["tipo"] for a in detectar_segredos(texto)]
        self.assertIn("atribuicao_segredo", tipos)

    def test_mascara_portador_chave_privada_e_senha_em_endereco(self):
        texto = (
            "Authorization: Bearer abcdefgh12345678\n"
            "-----BEGIN PRIVATE KEY-----\ncorpo-secreto-da-chave\n-----END PRIVATE KEY-----\n"
            "https://usuario:senha-no-endereco@exemplo.com/caminho"
        )
        mascarado = mascarar_segredos(texto)
        for segredo in ("abcdefgh12345678", "corpo-secreto-da-chave", "senha-no-endereco"):
            self.assertNotIn(segredo, mascarado)
        self.assertIn(MARCADOR, mascarado)

    def test_texto_limpo_e_referencia_nao_mudam(self):
        limpo = "rodada 22 aprovada, 2 arquivos gravados pelo Porteiro"
        self.assertEqual(mascarar_segredos(limpo), limpo)
        referencia = "token: ${{ secrets.TOKEN_DO_CICLO }}"
        self.assertEqual(mascarar_segredos(referencia), referencia)
        self.assertEqual(detectar_segredos(limpo), [])

    def test_mascara_registro_estruturado_antes_de_gravar(self):
        registro = {
            "ator": "governanta",
            "senha": "valor-que-nao-pode-vazar",
            "detalhe": {"token": "outro-valor-secreto", "nota": "chave sk-1234567890abcdefghij1234 aqui"},
            "arquivos": ["prototipo/motor.py"],
        }
        pronto = preparar_para_registro(registro)
        texto = json.dumps(pronto)
        for segredo in ("valor-que-nao-pode-vazar", "outro-valor-secreto", "sk-1234567890abcdefghij1234"):
            self.assertNotIn(segredo, texto)
        self.assertEqual(pronto["senha"], MARCADOR)
        self.assertEqual(pronto["detalhe"]["token"], MARCADOR)
        self.assertEqual(pronto["arquivos"], ["prototipo/motor.py"])
        self.assertEqual(mascarar_registro(["ok", "ghp_" + "C" * 36]), ["ok", MARCADOR])

    def test_fluxo_com_permissao_minima_passa(self):
        veredito = auditar_fluxo("conferencia.yml", FLUXO_MINIMO)
        self.assertEqual(veredito, {"fluxo": "conferencia.yml", "ok": True, "motivos": []})
        vazio = "name: x\npermissions: {}\njobs:\n  a:\n    steps: []\n"
        self.assertTrue(auditar_fluxo("vazio.yml", vazio)["ok"])

    def test_write_all_reprova_nomeando_o_fluxo(self):
        veredito = auditar_fluxo("escrita-total.yml", FLUXO_WRITE_ALL)
        self.assertFalse(veredito["ok"])
        self.assertEqual(veredito["fluxo"], "escrita-total.yml")
        self.assertEqual(veredito["motivos"], ["permissoes_write_all"])
        veredito = auditar_fluxo("job-total.yml", FLUXO_JOB_WRITE_ALL)
        self.assertFalse(veredito["ok"])
        self.assertEqual(veredito["motivos"], ["permissoes_write_all"])

    def test_permissoes_ausentes_reprovam_nomeando_o_fluxo(self):
        veredito = auditar_fluxo("sem-declaracao.yml", FLUXO_SEM_PERMISSOES)
        self.assertFalse(veredito["ok"])
        self.assertEqual(veredito["fluxo"], "sem-declaracao.yml")
        self.assertEqual(veredito["motivos"], ["permissoes_ausentes"])

    def test_auditoria_de_varios_fluxos_nomeia_os_reprovados(self):
        veredito = auditar_fluxos({
            "conferencia.yml": FLUXO_MINIMO,
            "escrita-total.yml": FLUXO_WRITE_ALL,
            "sem-declaracao.yml": FLUXO_SEM_PERMISSOES,
        })
        self.assertFalse(veredito["ok"])
        self.assertEqual(
            sorted(d["fluxo"] for d in veredito["reprovados"]),
            ["escrita-total.yml", "sem-declaracao.yml"],
        )
        self.assertTrue(auditar_fluxos({"conferencia.yml": FLUXO_MINIMO})["ok"])
        self.assertFalse(auditar_fluxos({})["ok"])


class RelogioFalso:
    def __init__(self, passo=0.25):
        self.agora = 1000.0
        self.passo = passo

    def __call__(self):
        valor = self.agora
        self.agora += self.passo
        return valor


class TestValidacaoSementes(unittest.TestCase):
    def test_tres_aprovadas_passam_com_tempo_medido(self):
        resultado = validar_tres_primeiras_sementes(lambda semente: True)
        self.assertEqual(resultado["status_geral"], "PASSOU")
        self.assertEqual(len(resultado["registros"]), 3)
        for registro in resultado["registros"]:
            self.assertEqual(registro["status"], "PASSOU")
            self.assertIsInstance(registro["elapsed_ms"], int)
            self.assertGreaterEqual(registro["elapsed_ms"], 0)
        self.assertEqual(resultado["resumo"], {"PASSOU": 3, "FALHOU": 0, "SEM_PROVA": 0})

    def test_tempo_medido_por_relogio_monotonico_injetado(self):
        registro = validar_semente("semente-001", lambda semente: True, relogio=RelogioFalso(0.25))
        self.assertEqual(registro["elapsed_ms"], 250)
        self.assertEqual(registro["status"], "PASSOU")

    def test_sem_prova_executavel_fecha_sem_prova_nunca_passou(self):
        for funcao in (None, "nao-executavel", 42):
            registro = validar_semente("semente-001", funcao)
            self.assertEqual(registro["status"], "SEM_PROVA")
            self.assertEqual(registro["motivo"], "sem_prova_executavel")
        resultado = validar_tres_primeiras_sementes({"semente-001": lambda s: True})
        status = {r["semente"]: r["status"] for r in resultado["registros"]}
        self.assertEqual(status["semente-001"], "PASSOU")
        self.assertEqual(status["semente-002"], "SEM_PROVA")
        self.assertEqual(status["semente-003"], "SEM_PROVA")
        self.assertEqual(resultado["status_geral"], "SEM_PROVA")
        resultado = validar_tres_primeiras_sementes(None)
        self.assertEqual(resultado["status_geral"], "SEM_PROVA")
        self.assertEqual(resultado["resumo"]["SEM_PROVA"], 3)

    def test_falha_e_excecao_fecham_falhou(self):
        registro = validar_semente("semente-001", lambda semente: False)
        self.assertEqual((registro["status"], registro["motivo"]), ("FALHOU", "validacao_falhou"))

        def quebra(semente):
            raise RuntimeError("prova quebrou")

        registro = validar_semente("semente-002", quebra)
        self.assertEqual((registro["status"], registro["motivo"]), ("FALHOU", "excecao_validacao"))
        self.assertIn("RuntimeError", registro["detalhe"])
        resultado = validar_tres_primeiras_sementes(
            {"semente-001": lambda s: True, "semente-002": quebra, "semente-003": lambda s: True}
        )
        self.assertEqual(resultado["status_geral"], "FALHOU")

    def test_retorno_sem_veredito_fecha_sem_prova(self):
        for retorno in (None, "aprovado", 1, {}, {"detalhe": "sem veredito"}):
            registro = validar_semente("semente-001", lambda semente, r=retorno: r)
            self.assertEqual(registro["status"], "SEM_PROVA", msg=repr(retorno))
            self.assertEqual(registro["motivo"], "veredito_ausente")
        registro = validar_semente("semente-001", lambda s: {"passou": True, "detalhe": "conferido"})
        self.assertEqual(registro["status"], "PASSOU")
        registro = validar_semente("semente-001", lambda s: {"status": "FALHOU", "motivo": "caso_x"})
        self.assertEqual((registro["status"], registro["motivo"]), ("FALHOU", "caso_x"))

    def test_valida_somente_as_tres_primeiras_e_completa_faltantes(self):
        chamadas = []

        def validador(semente):
            chamadas.append(semente)
            return True

        resultado = validar_tres_primeiras_sementes(
            validador, sementes=["semente-001", "semente-002", "semente-003", "semente-004"]
        )
        self.assertEqual(chamadas, ["semente-001", "semente-002", "semente-003"])
        self.assertEqual(len(resultado["registros"]), 3)
        resultado = validar_tres_primeiras_sementes(validador, sementes=["semente-001"])
        self.assertEqual(len(resultado["registros"]), 3)
        self.assertEqual(resultado["registros"][1]["status"], "SEM_PROVA")
        self.assertEqual(resultado["registros"][1]["motivo"], "semente_ausente")
        self.assertEqual(resultado["status_geral"], "SEM_PROVA")

    def test_grava_registro_com_elapsed_e_status_por_semente(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "validacao.json"
            resultado = validar_e_gravar(destino, lambda semente: True)
            relido = json.loads(destino.read_text(encoding="utf-8"))
            self.assertEqual(relido, resultado)
            for registro in relido["registros"]:
                self.assertEqual(set(registro), {"semente", "status", "elapsed_ms", "motivo", "detalhe"})
            outro = Path(tmp) / "outro.json"
            salvar_registro(outro, resultado)
            self.assertEqual(json.loads(outro.read_text(encoding="utf-8")), resultado)


if __name__ == "__main__":
    unittest.main()
