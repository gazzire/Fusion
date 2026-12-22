import json
import os
import tempfile
import unittest

import app


class TestArquivos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.caminho = os.path.join(self.tmp.name, "agenda.json")

    def test_carregar_arquivo_inexistente(self):
        self.assertEqual(app.carregar_agenda(self.caminho), {})

    def test_carregar_arquivo_vazio(self):
        with open(self.caminho, "w", encoding="utf-8"):
            pass
        self.assertEqual(app.carregar_agenda(self.caminho), {})

    def test_carregar_arquivo_existente(self):
        dados = {"2023-10-05": {"14:00": {"cliente": "Ana", "servico": "Corte"}}}
        with open(self.caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f)
        self.assertEqual(app.carregar_agenda(self.caminho), dados)

    def test_salvar_cria_json_bem_formado(self):
        dados = {"2023-10-05": {"14:00": {"cliente": "João", "servico": "Coloração"}}}
        app.salvar_agenda(dados, self.caminho)
        with open(self.caminho, "rb") as f:
            self.assertEqual(json.loads(f.read()), dados)
        self.assertEqual(app.carregar_agenda(self.caminho), dados)

    def test_salvar_sobrescreve(self):
        grande = {"2023-10-05": {"14:00": {"cliente": "Ana" * 100, "servico": "Corte"}}}
        app.salvar_agenda(grande, self.caminho)
        app.salvar_agenda({}, self.caminho)
        self.assertEqual(app.carregar_agenda(self.caminho), {})


class TestAgenda(unittest.TestCase):
    def setUp(self):
        self.agenda = {}
        app.marcar_cliente(self.agenda, "Ana", "Corte", "2023-10-05", "14:00")

    def ver(self, data="2023-10-05"):
        return app.ver_agenda_dia(self.agenda, data)

    def test_marcar_e_ver(self):
        self.assertEqual(self.ver(), [("14:00", "Ana", "Corte")])

    def test_ver_ordenado_por_hora(self):
        app.marcar_cliente(self.agenda, "Zeca", "Barba", "2023-10-05", "23:59")
        app.marcar_cliente(self.agenda, "Bruno", "Manicure", "2023-10-05", "00:00")
        app.marcar_cliente(self.agenda, "Caio", "Escova", "2023-10-05", "09:30")
        self.assertEqual(self.ver(), [
            ("00:00", "Bruno", "Manicure"),
            ("09:30", "Caio", "Escova"),
            ("14:00", "Ana", "Corte"),
            ("23:59", "Zeca", "Barba"),
        ])

    def test_ver_dia_sem_marcacoes(self):
        self.assertEqual(self.ver("2023-12-01"), [])

    def test_conflito_de_horario(self):
        with self.assertRaises(ValueError) as ctx:
            app.marcar_cliente(self.agenda, "Clara", "Escova", "2023-10-05", "14:00")
        self.assertEqual(str(ctx.exception), "Horário já ocupado")
        self.assertEqual(self.ver(), [("14:00", "Ana", "Corte")])

    def test_mesmo_cliente_e_mesma_hora_em_outro_dia(self):
        app.marcar_cliente(self.agenda, "Ana", "Escova", "2023-10-05", "15:00")
        app.marcar_cliente(self.agenda, "Ana", "Corte", "2023-10-06", "14:00")
        self.assertEqual(self.ver(), [
            ("14:00", "Ana", "Corte"),
            ("15:00", "Ana", "Escova"),
        ])
        self.assertEqual(self.ver("2023-10-06"), [("14:00", "Ana", "Corte")])

    def test_data_invalida(self):
        for data in ("05-10-2023", "2023/10/05", "2023-1-5", "20231005", "abc", ""):
            with self.subTest(data=data):
                with self.assertRaises(ValueError) as ctx:
                    app.marcar_cliente(self.agenda, "Bia", "Corte", data, "10:00")
                self.assertEqual(str(ctx.exception), "Data inválida")

    def test_hora_invalida(self):
        for hora in ("24:00", "12:60", "9:00", "1400", "14h00", "14:00:00", ""):
            with self.subTest(hora=hora):
                with self.assertRaises(ValueError) as ctx:
                    app.marcar_cliente(self.agenda, "Bia", "Corte", "2023-10-07", hora)
                self.assertEqual(str(ctx.exception), "Hora inválida")

    def test_cancelar_libera_horario(self):
        app.cancelar_marcacao(self.agenda, "Ana", "2023-10-05", "14:00")
        self.assertEqual(self.ver(), [])
        app.marcar_cliente(self.agenda, "Clara", "Escova", "2023-10-05", "14:00")
        self.assertEqual(self.ver(), [("14:00", "Clara", "Escova")])

    def test_cancelar_inexistente(self):
        casos = (
            ("Ana", "2023-10-06", "14:00"),
            ("Ana", "2023-10-05", "15:00"),
            ("Pedro", "2023-10-05", "14:00"),
        )
        for caso in casos:
            with self.subTest(caso=caso):
                with self.assertRaises(KeyError) as ctx:
                    app.cancelar_marcacao(self.agenda, *caso)
                self.assertEqual(ctx.exception.args[0], "Marcação não encontrada")
                self.assertEqual(self.ver(), [("14:00", "Ana", "Corte")])


if __name__ == "__main__":
    unittest.main()
