import json
import os
import tempfile
import unittest

import app


def tarefa(id_, responsavel="Ana", prazo="15/09/2024", concluida=False):
    return {"id": id_, "descricao": "Tarefa", "responsavel": responsavel,
            "prazo": prazo, "prioridade": 2, "concluida": concluida}


class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.caminho = os.path.join(self.tmp.name, "tarefas.json")

    def escrever(self, texto):
        with open(self.caminho, "w", encoding="utf-8") as f:
            f.write(texto)

    def gravar(self, dados):
        self.escrever(json.dumps(dados))

    def ler(self):
        with open(self.caminho, encoding="utf-8") as f:
            return f.read()

    def test_carregar_arquivo_inexistente(self):
        self.assertEqual(app.carregar_dados(self.caminho), [])

    def test_carregar_json_invalido(self):
        self.escrever("{isto não é json")
        with self.assertRaises(ValueError):
            app.carregar_dados(self.caminho)

    def test_carregar_estrutura_invalida(self):
        for conteudo in ({"id": 1}, [1, 2], [tarefa(1), "x"], "texto", 5, None):
            with self.subTest(conteudo=conteudo):
                self.gravar(conteudo)
                with self.assertRaises(ValueError):
                    app.carregar_dados(self.caminho)

    def test_salvar_e_carregar_com_indentacao(self):
        dados = [tarefa(1, responsavel="João")]
        dados[0]["descricao"] = "Revisar relatório"
        self.assertIsNone(app.salvar_dados(self.caminho, dados))
        self.assertEqual(app.carregar_dados(self.caminho), dados)
        self.assertIn("\n", self.ler().strip())

    def test_salvar_falha_preserva_original(self):
        self.gravar([tarefa(1)])
        original = self.ler()
        with self.assertRaises(Exception):
            app.salvar_dados(self.caminho, [tarefa(2), {"x": object()}])
        self.assertEqual(self.ler(), original)

    def test_adicionar_ids_e_campos(self):
        primeiro = app.adicionar_tarefa(
            self.caminho, "Revisar", "Ana", "15/09/2024", 2)
        segundo = app.adicionar_tarefa(
            self.caminho, "Enviar", "Bruno", "10/09/2024", 3)
        self.assertEqual((primeiro, segundo), (1, 2))
        self.assertEqual(app.carregar_dados(self.caminho)[1], {
            "id": 2, "descricao": "Enviar", "responsavel": "Bruno",
            "prazo": "10/09/2024", "prioridade": 3, "concluida": False})

    def test_adicionar_usa_maior_id(self):
        self.gravar([tarefa(10), tarefa(3)])
        novo = app.adicionar_tarefa(
            self.caminho, "Nova", "Ana", "15/09/2024", 1)
        self.assertEqual(novo, 11)

    def test_prioridade_nos_limites(self):
        for prioridade in (1, 5):
            app.adicionar_tarefa(
                self.caminho, "T", "Ana", "15/09/2024", prioridade)
        self.assertEqual(
            [t["prioridade"] for t in app.carregar_dados(self.caminho)], [1, 5])

    def test_prioridade_fora_do_intervalo(self):
        for prioridade in (0, 6, -1):
            with self.subTest(prioridade=prioridade):
                with self.assertRaises(ValueError):
                    app.adicionar_tarefa(
                        self.caminho, "T", "Ana", "15/09/2024", prioridade)

    def test_adicionar_data_formato_invalido(self):
        for prazo in ("2024-09-15", "15-09-2024", "1/9/2024",
                      "15/09/24", "abc", ""):
            with self.subTest(prazo=prazo):
                with self.assertRaises(ValueError):
                    app.adicionar_tarefa(self.caminho, "T", "Ana", prazo, 2)

    def test_adicionar_tipos_invalidos(self):
        validos = [self.caminho, "T", "Ana", "15/09/2024", 2]
        invalidos = [None, 10, ["Ana"], 20240915, "2"]
        for posicao, valor in enumerate(invalidos):
            with self.subTest(posicao=posicao):
                argumentos = list(validos)
                argumentos[posicao] = valor
                with self.assertRaises(TypeError):
                    app.adicionar_tarefa(*argumentos)

    def test_marcar_concluida_somente_a_indicada(self):
        self.gravar([tarefa(1), tarefa(2)])
        self.assertIsNone(app.marcar_concluida(self.caminho, 2))
        self.assertEqual(app.carregar_dados(self.caminho),
                         [tarefa(1), tarefa(2, concluida=True)])

    def test_marcar_id_inexistente(self):
        self.gravar([tarefa(1)])
        with self.assertRaises(KeyError):
            app.marcar_concluida(self.caminho, 99)

    def test_atrasadas_compara_datas_e_nao_texto(self):
        self.gravar([
            tarefa(1, prazo="30/08/2024"),
            tarefa(2, prazo="31/12/2023"),
            tarefa(3, prazo="01/10/2024"),
            tarefa(4, prazo="01/01/2025"),
        ])
        atrasadas = app.listar_atrasadas(self.caminho, "20/09/2024")
        self.assertEqual(sorted(t["id"] for t in atrasadas), [1, 2])

    def test_atrasadas_ignora_concluidas_e_prazo_do_dia(self):
        self.gravar([
            tarefa(1, prazo="19/09/2024"),
            tarefa(2, prazo="20/09/2024"),
            tarefa(3, prazo="10/09/2024", concluida=True),
        ])
        self.assertEqual(app.listar_atrasadas(self.caminho, "20/09/2024"),
                         [tarefa(1, prazo="19/09/2024")])

    def test_atrasadas_data_invalida(self):
        self.gravar([tarefa(1)])
        for data in ("2024-09-20", "20/9/2024", "hoje"):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    app.listar_atrasadas(self.caminho, data)

    def test_contar_inclui_zero(self):
        self.gravar([
            tarefa(1, "Ana", concluida=True),
            tarefa(2, "Ana", concluida=True),
            tarefa(3, "Ana"),
            tarefa(4, "Bruno"),
        ])
        self.assertEqual(app.contar_concluidas_por_pessoa(self.caminho),
                         {"Ana": 2, "Bruno": 0})

    def test_contar_sem_arquivo(self):
        self.assertEqual(app.contar_concluidas_por_pessoa(self.caminho), {})

    def test_tipos_invalidos_nas_demais_funcoes(self):
        self.gravar([tarefa(1)])
        chamadas = [
            (app.carregar_dados, (None,)),
            (app.salvar_dados, (None, [])),
            (app.salvar_dados, (self.caminho, "texto")),
            (app.marcar_concluida, (self.caminho, "1")),
            (app.marcar_concluida, (None, 1)),
            (app.listar_atrasadas, (self.caminho, None)),
            (app.listar_atrasadas, (None, "20/09/2024")),
            (app.contar_concluidas_por_pessoa, (None,)),
        ]
        for funcao, argumentos in chamadas:
            with self.subTest(funcao=funcao.__name__, argumentos=argumentos):
                with self.assertRaises(TypeError):
                    funcao(*argumentos)


if __name__ == "__main__":
    unittest.main()
