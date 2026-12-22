import contextlib
import datetime
import io
import json
import os
import tempfile
import unittest

import app


def registro(ferramenta, pessoa, emprestimo, devolucao=None):
    return {"ferramenta": ferramenta, "pessoa": pessoa,
            "emprestimo": emprestimo, "devolucao": devolucao}


def dias_atras(n):
    data = datetime.date.today() - datetime.timedelta(days=n)
    return data.strftime("%d/%m/%Y")


class TestApp(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = os.path.join(pasta.name, "dados.json")

    def gravar(self, texto):
        with open(self.caminho, "w", encoding="utf-8") as f:
            f.write(texto)

    def ler_bytes(self):
        with open(self.caminho, "rb") as f:
            return f.read()

    def saida(self, funcao):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            funcao(self.caminho)
        return buffer.getvalue()

    def test_carregar_inexistente_cria_lista_vazia(self):
        self.assertEqual(app.carregar_dados(self.caminho), [])
        with open(self.caminho, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [])

    def test_salvar_e_carregar_preserva_registros(self):
        dados = [registro("Serra", "João", "05/09/2023"),
                 registro("Alicate", "Conceição", "01/09/2023", "02/09/2023")]
        app.salvar_dados(self.caminho, dados)
        self.assertEqual(app.carregar_dados(self.caminho), dados)

    def test_salvar_com_erro_preserva_conteudo(self):
        dados = [registro("Serra", "Carlos", "05/09/2023")]
        app.salvar_dados(self.caminho, dados)
        try:
            app.salvar_dados(self.caminho, dados + [{"x": object()}])
        except Exception:
            pass
        self.assertEqual(app.carregar_dados(self.caminho), dados)

    def test_carregar_corrompido_levanta_e_nao_altera(self):
        self.gravar("[{corrompido")
        antes = self.ler_bytes()
        with self.assertRaises(ValueError):
            app.carregar_dados(self.caminho)
        self.assertEqual(self.ler_bytes(), antes)

    def test_emprestimo_em_arquivo_corrompido_nao_sobrescreve(self):
        self.gravar("isto não é json")
        antes = self.ler_bytes()
        try:
            app.registrar_emprestimo(
                self.caminho, "Martelo", "Ana", "10/09/2023")
        except Exception:
            pass
        self.assertEqual(self.ler_bytes(), antes)

    def test_registrar_emprestimo_cria_registro_aberto(self):
        app.registrar_emprestimo(self.caminho, "Martelo", "João", "15/09/2023")
        self.assertEqual(app.carregar_dados(self.caminho),
                         [registro("Martelo", "João", "15/09/2023")])

    def test_emprestimo_duplicado_levanta(self):
        app.registrar_emprestimo(self.caminho, "Martelo", "João", "15/09/2023")
        with self.assertRaises(ValueError):
            app.registrar_emprestimo(
                self.caminho, "Martelo", "João", "16/09/2023")
        self.assertEqual(len(app.carregar_dados(self.caminho)), 1)

    def test_ferramenta_ou_pessoa_diferente_e_permitido(self):
        for ferramenta, pessoa in [("Martelo", "Ana"), ("Martelo", "Bia"),
                                   ("Serra", "Ana")]:
            app.registrar_emprestimo(
                self.caminho, ferramenta, pessoa, "15/09/2023")
        self.assertEqual(len(app.carregar_dados(self.caminho)), 3)

    def test_emprestimo_com_data_invalida_levanta(self):
        app.salvar_dados(self.caminho, [])
        for data in ["15-09-2023", "2023/09/15", "15/09/23", "abc", ""]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    app.registrar_emprestimo(
                        self.caminho, "Martelo", "João", data)
                self.assertEqual(app.carregar_dados(self.caminho), [])

    def test_devolucao_marca_data_somente_no_registro_certo(self):
        ana = registro("Martelo", "Ana", "10/09/2023")
        bia = registro("Martelo", "Bia", "11/09/2023")
        app.salvar_dados(self.caminho, [ana, bia])
        app.registrar_devolucao(self.caminho, "Martelo", "Bia", "20/09/2023")
        self.assertEqual(app.carregar_dados(self.caminho),
                         [ana, dict(bia, devolucao="20/09/2023")])

    def test_devolucao_sem_emprestimo_aberto_levanta(self):
        dados = [registro("Serra", "Maria", "01/09/2023", "05/09/2023")]
        app.salvar_dados(self.caminho, dados)
        for ferramenta, pessoa in [("Serra", "Maria"), ("Serra", "Ana"),
                                   ("Broca", "Maria")]:
            with self.subTest(ferramenta=ferramenta, pessoa=pessoa):
                with self.assertRaises(ValueError):
                    app.registrar_devolucao(
                        self.caminho, ferramenta, pessoa, "20/09/2023")
        self.assertEqual(app.carregar_dados(self.caminho), dados)

    def test_devolucao_com_data_invalida_mantem_aberto(self):
        dados = [registro("Serra", "Maria", "01/09/2023")]
        app.salvar_dados(self.caminho, dados)
        with self.assertRaises(ValueError):
            app.registrar_devolucao(
                self.caminho, "Serra", "Maria", "20-09-2023")
        self.assertEqual(app.carregar_dados(self.caminho), dados)

    def test_novo_emprestimo_apos_devolucao(self):
        app.registrar_emprestimo(self.caminho, "Serra", "Ana", "01/09/2023")
        app.registrar_devolucao(self.caminho, "Serra", "Ana", "02/09/2023")
        app.registrar_emprestimo(self.caminho, "Serra", "Ana", "03/09/2023")
        self.assertEqual(app.carregar_dados(self.caminho), [
            registro("Serra", "Ana", "01/09/2023", "02/09/2023"),
            registro("Serra", "Ana", "03/09/2023")])

    def test_listar_todos_mostra_campos_e_nao_devolvido(self):
        app.salvar_dados(self.caminho, [
            registro("Martelo", "João", "15/09/2023", "20/09/2023"),
            registro("Serra", "Maria", "01/09/2023")])
        texto = self.saida(app.listar_todos)
        for trecho in ["Martelo", "João", "15/09/2023", "20/09/2023",
                       "Serra", "Maria", "01/09/2023", "não devolvido"]:
            self.assertIn(trecho, texto)

    def test_atrasados_respeita_limite_de_sete_dias(self):
        app.salvar_dados(self.caminho, [
            registro("FerramentaHoje", "Ana", dias_atras(0)),
            registro("FerramentaSete", "Bia", dias_atras(7)),
            registro("FerramentaOito", "Caio", dias_atras(8))])
        texto = self.saida(app.listar_atrasados)
        self.assertIn("FerramentaOito", texto)
        self.assertNotIn("FerramentaSete", texto)
        self.assertNotIn("FerramentaHoje", texto)

    def test_atrasados_ignora_devolvidos(self):
        app.salvar_dados(self.caminho, [
            registro("FerramentaDevolvida", "Ana",
                     dias_atras(40), dias_atras(1)),
            registro("FerramentaAberta", "Bia", dias_atras(40))])
        texto = self.saida(app.listar_atrasados)
        self.assertIn("FerramentaAberta", texto)
        self.assertNotIn("FerramentaDevolvida", texto)


if __name__ == "__main__":
    unittest.main()
