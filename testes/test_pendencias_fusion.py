"""Testes de aceitacao: seguranca minima (mascaramento antes do registro)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "prototipo"))

from seguranca_minima import (
    MARCADOR,
    auditar_fluxo,
    auditar_fluxos,
    detectar_segredos,
    mascarar_registro,
    mascarar_segredos,
    preparar_para_registro,
)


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


