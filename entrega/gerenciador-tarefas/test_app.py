import datetime
import json
import os
import tempfile
import unittest

import app


def tarefa(descricao="T", responsavel="Ana", prazo="2023-12-01",
           prioridade="alta", concluida=False):
    return {"descricao": descricao, "responsavel": responsavel,
            "prazo": prazo, "prioridade": prioridade, "concluida": concluida}


class TestArquivos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.caminho = os.path.join(self.tmp.name, "tarefas.json")

    def test_carregar_inexistente(self):
        self.assertEqual(app.carregar_arquivo(self.caminho), [])

    def test_carregar_json_invalido(self):
        for conteudo in ["", "{nao e json", "[1, 2,"]:
            with self.subTest(conteudo=conteudo):
                with open(self.caminho, "w", encoding="utf-8") as f:
                    f.write(conteudo)
                self.assertEqual(app.carregar_arquivo(self.caminho), [])

    def test_salvar_e_carregar_com_acentos(self):
        tarefas = [tarefa("Revisão de ação", "João"),
                   tarefa("B", concluida=True)]
        app.salvar_arquivo(tarefas, self.caminho)
        self.assertEqual(app.carregar_arquivo(self.caminho), tarefas)

    def test_salvar_usa_indent_2(self):
        app.salvar_arquivo([tarefa()], self.caminho)
        with open(self.caminho, encoding="utf-8") as f:
            linhas = f.read().splitlines()
        self.assertEqual(linhas[0], "[")
        self.assertEqual(linhas[1], "  {")
        self.assertTrue(linhas[2].startswith('    "'))

    def test_salvar_sobrescreve(self):
        app.salvar_arquivo([tarefa("A"), tarefa("B")], self.caminho)
        app.salvar_arquivo([], self.caminho)
        with open(self.caminho, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [])


class TestAdicionar(unittest.TestCase):
    def test_cria_dicionario_completo(self):
        tarefas = []
        app.adicionar_tarefa(tarefas, "Revisar", "Carlos",
                             "2023-12-15", "media")
        self.assertEqual(tarefas, [tarefa("Revisar", "Carlos",
                                          "2023-12-15", "media")])

    def test_acrescenta_no_fim(self):
        tarefas = [tarefa("A")]
        app.adicionar_tarefa(tarefas, "B", "Bob", "2024-02-29", "baixa")
        self.assertEqual(len(tarefas), 2)
        self.assertEqual(tarefas[0], tarefa("A"))
        self.assertEqual(tarefas[1]["descricao"], "B")

    def test_prioridade_sem_diferenciar_maiusculas(self):
        for entrada, esperado in [("ALTA", "alta"), ("Media", "media"),
                                  ("bAiXa", "baixa")]:
            with self.subTest(entrada=entrada):
                tarefas = []
                app.adicionar_tarefa(tarefas, "A", "Ana",
                                     "2023-12-15", entrada)
                self.assertEqual(tarefas[0]["prioridade"], esperado)

    def test_prioridade_invalida(self):
        for prioridade in ["", "urgente", "alt", "altaa"]:
            with self.subTest(prioridade=prioridade):
                tarefas = []
                with self.assertRaises(ValueError):
                    app.adicionar_tarefa(tarefas, "A", "Ana",
                                         "2023-12-15", prioridade)
                self.assertEqual(tarefas, [])

    def test_prazo_invalido(self):
        for prazo in ["", "amanha", "15/12/2023", "2023-13-01",
                      "2023-02-29", "20231215", "2023-1-5",
                      "2023-12-15T10:00:00"]:
            with self.subTest(prazo=prazo):
                tarefas = []
                with self.assertRaises(ValueError):
                    app.adicionar_tarefa(tarefas, "A", "Ana", prazo, "alta")
                self.assertEqual(tarefas, [])


class TestConcluir(unittest.TestCase):
    def test_marca_somente_o_indice(self):
        tarefas = [tarefa("A"), tarefa("B"), tarefa("C")]
        app.marcar_concluida(tarefas, 1)
        self.assertEqual([t["concluida"] for t in tarefas],
                         [False, True, False])

    def test_indice_fora_do_intervalo(self):
        for indice in [-1, -2, 2, 100]:
            with self.subTest(indice=indice):
                tarefas = [tarefa("A"), tarefa("B")]
                with self.assertRaises(IndexError):
                    app.marcar_concluida(tarefas, indice)
                self.assertEqual(tarefas, [tarefa("A"), tarefa("B")])

    def test_lista_vazia(self):
        with self.assertRaises(IndexError):
            app.marcar_concluida([], 0)


class TestConsultas(unittest.TestCase):
    def test_atrasadas_limite_de_data(self):
        hoje = datetime.date.today()
        um_dia = datetime.timedelta(days=1)
        ontem = tarefa("ontem", prazo=(hoje - um_dia).isoformat())
        tarefas = [
            ontem,
            tarefa("hoje", prazo=hoje.isoformat()),
            tarefa("amanha", prazo=(hoje + um_dia).isoformat()),
            tarefa("feita", prazo="2000-01-01", concluida=True),
        ]
        self.assertEqual(app.listar_atrasadas(tarefas), [ontem])

    def test_atrasadas_lista_vazia(self):
        self.assertEqual(app.listar_atrasadas([]), [])

    def test_relatorio_conta_concluidas(self):
        tarefas = [
            tarefa(responsavel="Ana", concluida=True),
            tarefa(responsavel="Ana", concluida=True),
            tarefa(responsavel="Ana", concluida=False),
            tarefa(responsavel="Bob", concluida=True),
            tarefa(responsavel="Caio", concluida=False),
        ]
        resultado = app.relatorio_conclusoes(tarefas)
        self.assertEqual(resultado["Ana"], 2)
        self.assertEqual(resultado["Bob"], 1)
        self.assertEqual(resultado.get("Caio", 0), 0)

    def test_relatorio_lista_vazia(self):
        self.assertEqual(app.relatorio_conclusoes([]), {})


if __name__ == "__main__":
    unittest.main()
