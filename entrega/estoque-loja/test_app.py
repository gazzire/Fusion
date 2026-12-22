import json
import os
import tempfile
import unittest

import app


class TestEstoque(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arq = os.path.join(self.tmp.name, "estoque.json")

    def listar(self):
        return sorted(app.listar_estoque(self.arq), key=lambda p: p["codigo"])

    def produto(self, codigo, nome, quantidade):
        return {"codigo": codigo, "nome": nome, "quantidade": quantidade}

    def escrever(self, texto):
        with open(self.arq, "w", encoding="utf-8") as f:
            f.write(texto)

    def test_carregar_cria_arquivo_json_valido(self):
        self.assertEqual(app.carregar_estoque(self.arq), [])
        self.assertTrue(os.path.exists(self.arq))
        self.assertEqual(app.carregar_estoque(self.arq), [])
        with open(self.arq, encoding="utf-8") as f:
            json.load(f)

    def test_carregar_arquivo_vazio(self):
        self.escrever("")
        self.assertEqual(app.carregar_estoque(self.arq), [])

    def test_arquivo_corrompido(self):
        self.escrever("{isto nao e json")
        with self.assertRaises(json.JSONDecodeError):
            app.carregar_estoque(self.arq)
        with self.assertRaises(json.JSONDecodeError):
            app.listar_estoque(self.arq)

    def test_cadastrar_e_listar(self):
        self.assertIsNone(app.cadastrar_produto(self.arq, "001", "Lápis ção", 20))
        app.cadastrar_produto(self.arq, "002", "Borracha", 0)
        self.assertEqual(self.listar(), [
            self.produto("001", "Lápis ção", 20),
            self.produto("002", "Borracha", 0),
        ])

    def test_codigo_duplicado_nao_altera(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 20)
        with self.assertRaises(ValueError) as ctx:
            app.cadastrar_produto(self.arq, "001", "Lápis", 10)
        self.assertEqual(str(ctx.exception), "Código já existe")
        self.assertEqual(self.listar(), [self.produto("001", "Caneta", 20)])

    def test_cadastrar_quantidade_negativa(self):
        with self.assertRaises(ValueError) as ctx:
            app.cadastrar_produto(self.arq, "001", "Caneta", -1)
        self.assertEqual(str(ctx.exception), "Quantidade inválida")
        self.assertEqual(self.listar(), [])

    def test_cadastrar_quantidade_nao_inteira(self):
        for valor in (1.5, "10", None):
            with self.subTest(valor=valor):
                with self.assertRaises((TypeError, ValueError)):
                    app.cadastrar_produto(self.arq, "001", "Caneta", valor)
                self.assertEqual(self.listar(), [])

    def test_cadastrar_codigo_nao_string(self):
        with self.assertRaises(TypeError) as ctx:
            app.cadastrar_produto(self.arq, 1, "Caneta", 10)
        self.assertTrue(str(ctx.exception))
        self.assertEqual(self.listar(), [])

    def test_entrada_soma_apenas_no_produto(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 20)
        app.cadastrar_produto(self.arq, "002", "Borracha", 3)
        self.assertIsNone(app.registrar_entrada(self.arq, "001", 5))
        self.assertEqual(self.listar(), [
            self.produto("001", "Caneta", 25),
            self.produto("002", "Borracha", 3),
        ])

    def test_entrada_zero_ou_negativa(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 20)
        for valor in (0, -5):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    app.registrar_entrada(self.arq, "001", valor)
                self.assertEqual(self.listar()[0]["quantidade"], 20)

    def test_entrada_codigo_inexistente(self):
        with self.assertRaises(KeyError) as ctx:
            app.registrar_entrada(self.arq, "999", 3)
        self.assertEqual(ctx.exception.args[0], "Código não encontrado")
        self.assertEqual(self.listar(), [])

    def test_saida_ate_zerar(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 20)
        self.assertIsNone(app.registrar_saida(self.arq, "001", 2))
        self.assertEqual(self.listar()[0]["quantidade"], 18)
        app.registrar_saida(self.arq, "001", 18)
        self.assertEqual(self.listar()[0]["quantidade"], 0)

    def test_saida_insuficiente(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 20)
        with self.assertRaises(ValueError) as ctx:
            app.registrar_saida(self.arq, "001", 21)
        self.assertEqual(str(ctx.exception), "Estoque insuficiente")
        self.assertEqual(self.listar()[0]["quantidade"], 20)

    def test_saida_negativa(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 20)
        with self.assertRaises(ValueError) as ctx:
            app.registrar_saida(self.arq, "001", -3)
        self.assertEqual(str(ctx.exception), "Quantidade inválida")
        self.assertEqual(self.listar()[0]["quantidade"], 20)

    def test_em_falta_limite_padrao_inclusivo(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 6)
        app.cadastrar_produto(self.arq, "002", "Borracha", 5)
        app.cadastrar_produto(self.arq, "003", "Cola", 0)
        falta = app.produtos_em_falta(self.arq)
        self.assertEqual(sorted(falta, key=lambda p: p["codigo"]), [
            self.produto("002", "Borracha", 5),
            self.produto("003", "Cola", 0),
        ])

    def test_em_falta_limite_informado(self):
        app.cadastrar_produto(self.arq, "001", "Caneta", 1)
        app.cadastrar_produto(self.arq, "002", "Borracha", 3)
        app.cadastrar_produto(self.arq, "003", "Cola", 0)
        self.assertEqual(app.produtos_em_falta(self.arq, limite=0),
                         [self.produto("003", "Cola", 0)])
        self.assertEqual(len(app.produtos_em_falta(self.arq, limite=2)), 2)

    def test_em_falta_limite_negativo(self):
        with self.assertRaises(ValueError) as ctx:
            app.produtos_em_falta(self.arq, limite=-1)
        self.assertEqual(str(ctx.exception), "Limite inválido")

    def test_listar_e_em_falta_criam_arquivo(self):
        outro = os.path.join(self.tmp.name, "outro.json")
        self.assertEqual(app.listar_estoque(self.arq), [])
        self.assertEqual(app.produtos_em_falta(outro), [])
        self.assertTrue(os.path.exists(self.arq))
        self.assertTrue(os.path.exists(outro))


if __name__ == "__main__":
    unittest.main()
