import json
import os
import tempfile
import unittest

import app


def emp(ferramenta, pessoa, emprestado, devolvido=None):
    return {"ferramenta": ferramenta, "pessoa": pessoa,
            "emprestado": emprestado, "devolvido": devolvido}


class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "dados.json")
        self.gravar([])

    def gravar(self, dados):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(dados, f)

    def bytes_arquivo(self):
        with open(self.path, "rb") as f:
            return f.read()

    def ler(self):
        return json.loads(self.bytes_arquivo())

    def assert_falha_sem_alterar(self, func, *args):
        antes = self.bytes_arquivo()
        with self.assertRaises(ValueError):
            func(self.path, *args)
        self.assertEqual(self.bytes_arquivo(), antes)

    def test_carregar_dados(self):
        dados = [emp("Martelo", "João", "01/09/2023")]
        self.gravar(dados)
        self.assertEqual(app.carregar_dados(self.path), dados)

    def test_carregar_corrompido(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write('[{"ferramenta": ')
        with self.assertRaises(ValueError):
            app.carregar_dados(self.path)

    def test_salvar_substitui_lista(self):
        self.gravar([emp("Martelo", "João", "01/09/2023")])
        novos = [emp("Serrote", "Maria", "02/09/2023", "03/09/2023")]
        app.salvar_dados(self.path, novos)
        self.assertEqual(self.ler(), novos)

    def test_salvar_falha_preserva_arquivo(self):
        self.gravar([emp("Martelo", "João", "01/09/2023")])
        antes = self.bytes_arquivo()
        invalido = [emp("Serrote", "Maria", "02/09/2023"), {"x": object()}]
        with self.assertRaises(Exception):
            app.salvar_dados(self.path, invalido)
        self.assertEqual(self.bytes_arquivo(), antes)

    def test_registrar_emprestimo(self):
        app.registrar_emprestimo(self.path, "Martelo", "João", "01/09/2023")
        self.assertEqual(self.ler(), [emp("Martelo", "João", "01/09/2023")])

    def test_emprestimo_duplicado(self):
        self.gravar([emp("Martelo", "João", "01/09/2023")])
        self.assert_falha_sem_alterar(
            app.registrar_emprestimo, "Martelo", "João", "02/09/2023")

    def test_emprestimos_distintos_permitidos(self):
        app.registrar_emprestimo(self.path, "Martelo", "João", "01/09/2023")
        app.registrar_emprestimo(self.path, "Martelo", "Maria", "01/09/2023")
        app.registrar_emprestimo(self.path, "Serrote", "João", "01/09/2023")
        self.assertEqual(len(self.ler()), 3)

    def test_emprestar_de_novo_apos_devolucao(self):
        antigo = emp("Martelo", "João", "01/09/2023", "02/09/2023")
        self.gravar([antigo])
        app.registrar_emprestimo(self.path, "Martelo", "João", "03/09/2023")
        self.assertEqual(
            self.ler(), [antigo, emp("Martelo", "João", "03/09/2023")])

    def test_emprestimo_data_invalida(self):
        for data in ["2023-09-01", "01-09-2023", "1/9/2023", "01/09/23",
                     "31/02/2023", "29/02/2023", "", "abc"]:
            with self.subTest(data=data):
                self.gravar([])
                self.assert_falha_sem_alterar(
                    app.registrar_emprestimo, "Martelo", "João", data)

    def test_registrar_devolucao_somente_correspondente(self):
        outro = emp("Martelo", "Maria", "01/09/2023")
        self.gravar([emp("Martelo", "João", "01/09/2023"), outro])
        app.registrar_devolucao(self.path, "Martelo", "João", "05/09/2023")
        self.assertEqual(
            self.ler(),
            [emp("Martelo", "João", "01/09/2023", "05/09/2023"), outro])

    def test_devolucao_sem_registro_ativo(self):
        self.gravar([emp("Martelo", "João", "01/09/2023", "02/09/2023")])
        for ferramenta, pessoa in [("Martelo", "João"), ("Serrote", "João")]:
            with self.subTest(ferramenta=ferramenta):
                self.assert_falha_sem_alterar(
                    app.registrar_devolucao, ferramenta, pessoa, "05/09/2023")

    def test_devolucao_data_invalida(self):
        for data in ["2023-09-05", "31/04/2023", "05/13/2023", ""]:
            with self.subTest(data=data):
                self.gravar([emp("Martelo", "João", "01/04/2023")])
                self.assert_falha_sem_alterar(
                    app.registrar_devolucao, "Martelo", "João", data)

    def test_listar_ativos(self):
        a = emp("Serrote", "Maria", "02/09/2023")
        b = emp("Alicate", "Ana", "03/09/2023")
        self.gravar([a, emp("Martelo", "João", "01/09/2023", "05/09/2023"), b])
        self.assertEqual(app.listar_ativos(self.path), [a, b])

    def test_atrasados_limite_de_7_dias(self):
        oito = emp("Chave", "Pedro", "02/09/2023")
        self.gravar([oito, emp("Serrote", "Maria", "03/09/2023"),
                     emp("Alicate", "Ana", "10/09/2023")])
        self.assertEqual(
            app.listar_atrasados(self.path, "10/09/2023"), [oito])

    def test_atrasados_ignora_devolvidos(self):
        self.gravar([emp("Martelo", "João", "01/08/2023", "20/08/2023")])
        self.assertEqual(app.listar_atrasados(self.path, "10/09/2023"), [])

    def test_atrasados_virada_de_ano_e_bissexto(self):
        casos = [("28/12/2023", "05/01/2024", True),
                 ("22/02/2024", "01/03/2024", True),
                 ("22/02/2023", "01/03/2023", False)]
        for inicio, referencia, atrasado in casos:
            with self.subTest(inicio=inicio):
                item = emp("Martelo", "João", inicio)
                self.gravar([item])
                self.assertEqual(
                    app.listar_atrasados(self.path, referencia),
                    [item] if atrasado else [])

    def test_atrasados_referencia_invalida(self):
        for data in ["2023-09-10", "10/9/2023", "32/09/2023", ""]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    app.listar_atrasados(self.path, data)


if __name__ == "__main__":
    unittest.main()
