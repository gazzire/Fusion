import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "prototipo"))

import biblioteca
from biblioteca import Biblioteca, ErroBiblioteca


class TestBiblioteca(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bib = Biblioteca(os.path.join(self.tmp, "biblioteca.json"))
        self.bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        self.bib.registrar_ficha("VID-002", "Vídeo", "youtube", "MIT")

    def test_emprestimo_e_devolucao_gravam_historico(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        self.bib.devolver("VID-001", "funcionou", "video de lancamento", "prototipo/motor.py:10")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(len(ficha["historico"]), 1)
        self.assertEqual(ficha["historico"][0]["resultado"], "funcionou")

    def test_ficha_emprestada_nao_empresta_de_novo(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-001", "muse2", 9)

    def test_devolucao_exige_evidencia(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("VID-001", "funcionou", "uso", "sem evidencia")

    def test_devolucao_sem_emprestimo_falha(self):
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10")

    def test_atraso_aparece_na_rodada_seguinte(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        self.assertEqual(len(self.bib.atrasos(10)), 1)
        self.assertEqual(len(self.bib.atrasos(9)), 0)

    def test_escolha_prefere_uso_provado(self):
        self.bib.emprestar("VID-002", "muse1", 9)
        self.bib.devolver(
            "VID-002", "funcionou", "uso",
            "comando: python -m unittest | saida: OK",
        )
        ordem = [f["codigo"] for f in self.bib.escolher("Vídeo")]
        self.assertEqual(ordem[0], "VID-002")


class TestBibliotecaRodada011(unittest.TestCase):
    """Rodada 011, escapes E18 a E22: um teste por item de 7b (a a e),
    cada um quebrando no código anterior e passando depois. Pastas
    temporárias: nada grava em prototipo/rodadas."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.caminho = os.path.join(self.tmp, "biblioteca.json")
        self.bib = Biblioteca(self.caminho)
        self.bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        self.bib.registrar_ficha("VID-002", "Vídeo", "youtube", "MIT")

    def test_a_emprestimo_concorrente_da_mesma_ficha_e_recusado(self):
        # E18: duas instâncias sobre o mesmo arquivo não emprestam a
        # mesma ficha, e a escrita da primeira não é perdida.
        outra = Biblioteca(self.caminho)
        self.bib.emprestar("VID-001", "muse1", 11)
        with self.assertRaises(ErroBiblioteca):
            outra.emprestar("VID-001", "muse2", 11)
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(
            [e["executora"] for e in disco["emprestimos"]], ["muse1"]
        )
        # Escrita de outra ficha pela segunda instância não apaga a
        # primeira: a gravação parte do disco relido.
        outra.emprestar("VID-002", "muse2", 11)
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(len(disco["emprestimos"]), 2)

    def test_b_falha_de_gravacao_nao_muda_memoria_nem_disco(self):
        # E19: gravação que falha deixa memória e disco como estavam;
        # a retentativa se comporta como se nada tivesse acontecido.
        with mock.patch.object(
            biblioteca.os, "replace", side_effect=OSError("disco cheio simulado")
        ):
            with self.assertRaises(OSError):
                self.bib.emprestar("VID-001", "muse1", 11)
        self.bib.emprestar("VID-001", "muse1", 11)
        with mock.patch.object(
            biblioteca.os, "replace", side_effect=OSError("disco cheio simulado")
        ):
            with self.assertRaises(OSError):
                self.bib.devolver(
                    "VID-001", "funcionou", "uso", "prototipo/motor.py:10"
                )
        devolucao = self.bib.devolver(
            "VID-001", "funcionou", "uso", "prototipo/motor.py:10"
        )
        self.assertEqual(devolucao["devolucao"]["resultado"], "funcionou")
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(len(disco["fichas"]["VID-001"]["historico"]), 1)

    def test_c_tipo_e_forma_invalida_viram_erro_da_biblioteca(self):
        # E20: nenhuma exceção crua sai; tipo errado e arquivo fora da
        # forma viram ErroBiblioteca, e veneno de tipo não persiste.
        self.bib.emprestar("VID-001", "muse1", 11)
        for evidencia in (5, ["a.py:1"], b"a.py:1", None):
            with self.assertRaises(ErroBiblioteca):
                self.bib.devolver("VID-001", "funcionou", "uso", evidencia)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", "muse1", "9")
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", "muse1", True)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", "", 11)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", 7, 11)
        with self.assertRaises(ErroBiblioteca):
            self.bib.atrasos("11")
        for conteudo in ('{"fichas": ', "[]", "{}"):
            caminho = os.path.join(tempfile.mkdtemp(), "y.json")
            open(caminho, "w", encoding="utf-8").write(conteudo)
            with self.assertRaises(ErroBiblioteca):
                Biblioteca(caminho)
        # Rodada texto gravada por fora não entra: a forma do arquivo
        # é conferida na leitura e atrasos nunca levanta TypeError.
        caminho = os.path.join(tempfile.mkdtemp(), "z.json")
        veneno = {
            "fichas": {
                "X-1": {
                    "codigo": "X-1", "categoria": "Vídeo", "origem": "g",
                    "licenca": "MIT", "historico": [],
                }
            },
            "emprestimos": [
                {
                    "codigo": "X-1", "executora": "muse1", "rodada": "9",
                    "instante_emprestimo": "2026-12-19T01:00:00+00:00",
                    "devolucao": None,
                }
            ],
        }
        open(caminho, "w", encoding="utf-8").write(json.dumps(veneno))
        with self.assertRaises(ErroBiblioteca):
            Biblioteca(caminho)

    def test_d_evidencia_e_conferida_na_arvore(self):
        # E21: formato sozinho não vale. Arquivo e linha precisam
        # existir na árvore, comando precisa da saída registrada, e
        # quebra de linha final ou dígito fora do ASCII não passam.
        raiz = tempfile.mkdtemp()
        open(os.path.join(raiz, "prova.py"), "w", encoding="utf-8").write(
            "um\ndois\ntres\n"
        )
        bib = Biblioteca(os.path.join(self.tmp, "com-raiz.json"), raiz=raiz)
        bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        bib.emprestar("VID-001", "muse1", 11)
        for falsa in (
            "nao/existe.py:1",
            "prova.py:99",
            "prova.py:0",
            "prova.py:1\n",
            "prova.py:٣",
            "comando: nunca executado",
            "../fora.py:1",
        ):
            with self.assertRaises(ErroBiblioteca, msg=falsa):
                bib.devolver("VID-001", "funcionou", "uso", falsa)
        bib.devolver("VID-001", "funcionou", "uso", "prova.py:2")
        bib.emprestar("VID-001", "muse1", 11)
        bib.devolver(
            "VID-001", "funcionou", "uso",
            "comando: python -m unittest | saida: OK",
        )
        self.assertEqual(len(bib.dados["fichas"]["VID-001"]["historico"]), 2)

    def test_e_registro_preserva_campo_omitido_e_historico(self):
        # E22: registrar de novo sem licença preserva a anterior; só o
        # campo informado troca, e o histórico fica intacto.
        self.bib.emprestar("VID-001", "muse1", 11)
        self.bib.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10")
        self.bib.registrar_ficha("VID-001", "Vídeo", "github")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(ficha["licenca"], "MIT")
        self.assertEqual(len(ficha["historico"]), 1)
        self.bib.registrar_ficha("VID-001", None, None, "Apache-2.0")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(ficha["licenca"], "Apache-2.0")
        self.assertEqual(ficha["categoria"], "Vídeo")
        self.assertEqual(ficha["origem"], "github")
        self.assertEqual(len(ficha["historico"]), 1)


if __name__ == "__main__":
    unittest.main()
