import ast
import io
import json
import os
import sys
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from unittest import mock

import app


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def criar(self, nome, conteudo):
        caminho = os.path.join(self.tmp.name, nome)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(conteudo)
        return caminho

    def ler(self, caminho):
        with open(caminho, "rb") as f:
            return f.read()


class TestCatalogo(Base):
    def test_carregar_devolve_lista_do_arquivo(self):
        dados = [{"id": 1, "nome": "song1.wav", "tamanho": 34231},
                 {"id": 2, "nome": "song2.wav", "tamanho": 0}]
        caminho = self.criar("m.json", json.dumps(dados))
        self.assertEqual(app.carregar_catalogo(caminho), dados)

    def test_carregar_lista_vazia(self):
        caminho = self.criar("m.json", "[]")
        self.assertEqual(app.carregar_catalogo(caminho), [])

    def test_salvar_sobrescreve_arquivo_integro(self):
        caminho = self.criar(
            "m.json", json.dumps([{"id": 9, "nome": "velha.wav", "tamanho": 1}]))
        novo = [{"id": 1, "nome": "canção.wav", "tamanho": 34231}]
        self.assertIsNone(app.salvar_catalogo(caminho, novo))
        self.assertEqual(app.carregar_catalogo(caminho), novo)

    def test_salvar_nao_sobrescreve_arquivo_corrompido(self):
        caminho = self.criar("ruim.json", '[{"id": 1, "nome": ')
        antes = self.ler(caminho)
        try:
            app.salvar_catalogo(
                caminho, [{"id": 2, "nome": "b.wav", "tamanho": 5}])
        except Exception:
            pass  # a especificação não diz se deve levantar erro
        self.assertEqual(self.ler(caminho), antes)


class TestValidar(Base):
    def test_json_valido_devolve_none(self):
        caminho = self.criar("m.json", "[]")
        self.assertIsNone(app.validar_arquivo_json(caminho))

    def test_json_truncado_levanta_valueerror_sem_alterar(self):
        caminho = self.criar("ruim.json", '[{"id": 1')
        antes = self.ler(caminho)
        with self.assertRaises(ValueError):
            app.validar_arquivo_json(caminho)
        self.assertEqual(self.ler(caminho), antes)

    def test_arquivo_vazio_levanta_valueerror(self):
        caminho = self.criar("vazio.json", "")
        with self.assertRaises(ValueError):
            app.validar_arquivo_json(caminho)

    def test_mensagem_de_arquivo_corrompido(self):
        caminho = self.criar("ruim.json", "{isto nao e json}")
        with self.assertRaisesRegex(ValueError, "Arquivo JSON corrompido"):
            app.validar_arquivo_json(caminho)


class TestListar(unittest.TestCase):
    def listar(self, catalogo):
        saida = io.StringIO()
        with redirect_stdout(saida):
            resultado = app.listar_musicas(catalogo)
        self.assertIsNone(resultado)
        return saida.getvalue()

    def test_lista_uma_musica(self):
        self.assertIn("1 - song1.wav",
                      self.listar([{"id": 1, "nome": "song1.wav"}]))

    def test_lista_todas_numeradas_em_ordem(self):
        texto = self.listar([{"id": 1, "nome": "a.wav"},
                             {"id": 2, "nome": "b.wav"},
                             {"id": 3, "nome": "c.wav"}])
        posicoes = [texto.find(s) for s in
                    ("1 - a.wav", "2 - b.wav", "3 - c.wav")]
        self.assertNotIn(-1, posicoes)
        self.assertEqual(posicoes, sorted(posicoes))

    def test_catalogo_vazio_nao_falha(self):
        self.assertNotIn(".wav", self.listar([]))


class TestReproduzir(Base):
    def assert_rejeita(self, nome):
        caminho = self.criar(nome, "nao e audio")
        with self.assertRaises(Exception) as ctx:
            app.reproduzir_musica(caminho)
        self.assertEqual(type(ctx.exception).__name__, "UnsupportedOperation")

    def test_rejeita_mp3(self):
        self.assert_rejeita("song.mp3")

    def test_rejeita_wav_no_meio_do_nome(self):
        self.assert_rejeita("song.wav.txt")

    def test_rejeita_sem_extensao(self):
        self.assert_rejeita("wav")

    def test_aceita_extensao_wav(self):
        caminho = os.path.join(self.tmp.name, "s.wav")
        with wave.open(caminho, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"\x00\x00" * 80)
        falso = mock.MagicMock()
        falso.return_value.returncode = 0
        falso.return_value.wait.return_value = 0
        with mock.patch.dict(sys.modules, {"winsound": mock.MagicMock()}), \
                mock.patch("subprocess.run", falso), \
                mock.patch("subprocess.Popen", falso), \
                mock.patch("subprocess.call", return_value=0), \
                mock.patch("subprocess.check_call", return_value=0), \
                mock.patch("os.system", return_value=0):
            try:
                app.reproduzir_musica(caminho)
            except Exception as erro:
                # outras falhas podem vir da falta de áudio no ambiente
                self.assertNotEqual(type(erro).__name__,
                                    "UnsupportedOperation")


class TestDependencias(unittest.TestCase):
    def importados(self):
        with open(app.__file__, encoding="utf-8") as f:
            arvore = ast.parse(f.read())
        nomes = set()
        for no in ast.walk(arvore):
            if isinstance(no, ast.Import):
                nomes.update(a.name for a in no.names)
            elif isinstance(no, ast.ImportFrom) and no.level == 0:
                nomes.add(no.module)
        return nomes

    def test_somente_biblioteca_padrao(self):
        externos = {n.split(".")[0] for n in self.importados()}
        externos -= set(sys.stdlib_module_names)
        self.assertEqual(externos, set())

    def test_nao_importa_modulos_de_rede(self):
        rede = {"socket", "urllib.request", "http.client",
                "ftplib", "smtplib", "requests"}
        self.assertEqual(self.importados() & rede, set())


if __name__ == "__main__":
    unittest.main()
