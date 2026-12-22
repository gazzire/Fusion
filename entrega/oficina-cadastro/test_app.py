import contextlib
import io
import json
import os
import tempfile
import unittest

import app


def texto(dados):
    return json.dumps(dados, ensure_ascii=False)


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.caminho = os.path.join(self.tmp.name, "dados.json")

    def base(self):
        dados = {"clientes": []}
        app.adicionar_cliente(dados, "Ana Silva", "21987654321")
        app.adicionar_carro(dados, "Ana Silva", "Fiat Uno", "ABC-1234")
        return dados

    def test_carregar_inexistente_cria_arquivo(self):
        self.assertEqual(app.carregar_dados(self.caminho), {"clientes": []})
        with open(self.caminho, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"clientes": []})

    def test_carregar_corrompido_nao_altera_arquivo(self):
        for conteudo in (b'{"clientes": [', b"isto nao e json", b""):
            with self.subTest(conteudo=conteudo):
                with open(self.caminho, "wb") as f:
                    f.write(conteudo)
                with self.assertRaises(ValueError):
                    app.carregar_dados(self.caminho)
                self.assertEqual(ler_bytes(self.caminho), conteudo)

    def test_salvar_e_carregar_preserva_dados(self):
        dados = self.base()
        app.adicionar_cliente(dados, "João Conceição", "1133334444")
        app.registrar_servico(dados, "ABC-1234", "15/09/2024", 350.5)
        app.salvar_dados(dados, self.caminho)
        self.assertEqual(app.carregar_dados(self.caminho), dados)

    def test_salvar_formatacao_legivel(self):
        app.salvar_dados(self.base(), self.caminho)
        with open(self.caminho, encoding="utf-8") as f:
            self.assertGreater(len(f.read().strip().splitlines()), 1)

    def test_salvar_falho_nao_sobrescreve(self):
        app.salvar_dados(self.base(), self.caminho)
        antes = ler_bytes(self.caminho)
        try:
            app.salvar_dados({"clientes": [], "x": object()}, self.caminho)
        except Exception:
            pass  # a especificação não define o tipo do erro
        self.assertEqual(ler_bytes(self.caminho), antes)

    def test_adicionar_cliente(self):
        dados = {"clientes": []}
        app.adicionar_cliente(dados, "Ana Silva", "21987654321")
        self.assertEqual(len(dados["clientes"]), 1)
        cliente = dados["clientes"][0]
        self.assertIn("Ana Silva", texto(cliente))
        self.assertIn("21987654321", texto(cliente))
        self.assertIn([], list(cliente.values()))

    def test_adicionar_carro_no_cliente_certo(self):
        dados = {"clientes": []}
        app.adicionar_cliente(dados, "Ana Silva", "111")
        app.adicionar_cliente(dados, "Bruno Costa", "222")
        app.adicionar_carro(dados, "Bruno Costa", "Gol", "XYZ-9876")
        ana, bruno = dados["clientes"]
        self.assertNotIn("XYZ-9876", texto(ana))
        self.assertIn("XYZ-9876", texto(bruno))
        self.assertIn("Gol", texto(bruno))

    def test_placa_duplicada_mesmo_ou_outro_cliente(self):
        dados = self.base()
        app.adicionar_cliente(dados, "Bruno Costa", "222")
        for nome in ("Ana Silva", "Bruno Costa"):
            with self.subTest(nome=nome):
                with self.assertRaises(ValueError):
                    app.adicionar_carro(dados, nome, "Gol", "ABC-1234")
        self.assertEqual(texto(dados).count("ABC-1234"), 1)

    def test_servico_no_carro_certo(self):
        dados = self.base()
        app.adicionar_cliente(dados, "Bruno Costa", "222")
        app.adicionar_carro(dados, "Bruno Costa", "Gol", "XYZ-9876")
        app.registrar_servico(dados, "XYZ-9876", "15/09/2024", 350.5)
        ana, bruno = dados["clientes"]
        self.assertNotIn("15/09/2024", texto(ana))
        self.assertIn("15/09/2024", texto(bruno))
        self.assertIn("350.5", texto(bruno))

    def test_servico_placa_inexistente(self):
        dados = self.base()
        with self.assertRaises(ValueError):
            app.registrar_servico(dados, "ZZZ-0000", "15/09/2024", 100.0)

    def test_data_em_formato_errado(self):
        dados = self.base()
        for data in ("2024-09-15", "15-09-2024", "2024/09/15",
                     "15/09/24", "15/13/2024", "abc", ""):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    app.registrar_servico(dados, "ABC-1234", data, 100.0)

    def test_data_sem_zeros_a_esquerda(self):
        dados = self.base()
        with self.assertRaises(ValueError):
            app.registrar_servico(dados, "ABC-1234", "5/9/2024", 100.0)

    def test_valor_nao_positivo(self):
        dados = self.base()
        for valor in (0, 0.0, -0.01, -350.0):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    app.registrar_servico(dados, "ABC-1234", "15/09/2024", valor)
        self.assertNotIn("15/09/2024", texto(dados))

    def test_valor_positivo_minimo_aceito(self):
        dados = self.base()
        app.registrar_servico(dados, "ABC-1234", "29/02/2024", 0.01)
        self.assertIn("0.01", texto(dados))

    def test_listar_tudo_exibe_conteudo(self):
        dados = self.base()
        app.registrar_servico(dados, "ABC-1234", "15/09/2024", 350.0)
        app.salvar_dados(dados, self.caminho)
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            app.listar_tudo(self.caminho)
        for trecho in ("Ana Silva", "21987654321", "Fiat Uno",
                       "ABC-1234", "15/09/2024", "350"):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, saida.getvalue())


if __name__ == "__main__":
    unittest.main()
