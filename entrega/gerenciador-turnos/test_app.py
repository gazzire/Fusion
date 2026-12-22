import os
import tempfile
import unittest

import app

DIA = '15/09/2026'


class TestTurnos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.caminho = os.path.join(self.tmp.name, 'dados.json')
        self.dados = {'turnos': []}

    def add(self, inicio, fim, nome='Ana', dia=DIA):
        return app.adicionar_turno(self.dados, dia, inicio, fim, nome)

    def test_carregar_inexistente(self):
        self.assertEqual(app.carregar_dados(self.caminho), {'turnos': []})

    def test_salvar_e_carregar(self):
        self.assertIs(self.add('08:00', '12:00'), True)
        self.assertIsNone(app.salvar_dados(self.dados, self.caminho))
        self.assertEqual(app.carregar_dados(self.caminho), self.dados)

    def test_json_corrompido_nao_altera_arquivo(self):
        conteudo = b'{"turnos": ['
        with open(self.caminho, 'wb') as f:
            f.write(conteudo)
        with self.assertRaises(ValueError):
            app.carregar_dados(self.caminho)
        with open(self.caminho, 'rb') as f:
            self.assertEqual(f.read(), conteudo)

    def test_erro_ao_salvar_preserva_conteudo(self):
        self.add('08:00', '12:00')
        app.salvar_dados(self.dados, self.caminho)
        with open(self.caminho, 'rb') as f:
            antes = f.read()
        try:
            app.salvar_dados({'turnos': [{'x': 'y'}, object()]}, self.caminho)
        except Exception:
            pass
        with open(self.caminho, 'rb') as f:
            self.assertEqual(f.read(), antes)

    def test_sobreposicoes_recusadas_sem_alterar_horas(self):
        self.assertIs(self.add('08:00', '12:00'), True)
        casos = [('11:00', '15:00'), ('07:00', '09:00'), ('09:00', '10:00'),
                 ('07:00', '13:00'), ('08:00', '12:00'), ('11:59', '13:00')]
        for inicio, fim in casos:
            with self.subTest(inicio=inicio, fim=fim):
                self.assertIs(self.add(inicio, fim), False)
        self.assertEqual(app.calcular_horas(self.dados), {'Ana': 4.0})

    def test_turnos_encostados_sao_aceitos(self):
        self.assertIs(self.add('08:00', '12:00'), True)
        self.assertIs(self.add('12:00', '14:00'), True)
        self.assertIs(self.add('06:00', '08:00'), True)

    def test_outro_funcionario_ou_outro_dia(self):
        self.assertIs(self.add('08:00', '12:00'), True)
        self.assertIs(self.add('08:00', '12:00', nome='Bruno'), True)
        self.assertIs(self.add('08:00', '12:00', dia='16/09/2026'), True)

    def test_validar_turno(self):
        self.assertIs(app.validar_turno(
            self.dados, DIA, '08:00', '12:00', 'Ana'), True)
        self.add('08:00', '12:00')
        self.assertIs(app.validar_turno(
            self.dados, DIA, '11:00', '13:00', 'Ana'), False)

    def test_validar_fim_antes_do_inicio(self):
        # A especificação admite False (exemplo) ou ValueError (critério)
        for fim in ('10:00', '12:00'):
            with self.subTest(fim=fim):
                try:
                    res = app.validar_turno(
                        self.dados, DIA, '12:00', fim, 'Ana')
                except ValueError:
                    continue
                self.assertIs(res, False)

    def test_adicionar_fim_nao_posterior(self):
        for fim in ('10:00', '12:00'):
            with self.subTest(fim=fim):
                with self.assertRaises(ValueError):
                    self.add('12:00', fim)
        self.assertEqual(self.dados, {'turnos': []})

    def test_data_invalida(self):
        for dia in ('2026-09-15', '15-09-2026', '15/09/26', '5/9/2026',
                    '32/09/2026', '15/13/2026', 'abc', ''):
            with self.subTest(dia=dia):
                with self.assertRaises(ValueError):
                    self.add('08:00', '12:00', dia=dia)
        self.assertEqual(self.dados, {'turnos': []})

    def test_horario_invalido(self):
        for hora in ('24:00', '12:60', '8:00', '0800', '08h00',
                     '08:00:00', 'ab:cd', ''):
            with self.subTest(hora=hora):
                with self.assertRaises(ValueError):
                    self.add(hora, '23:00')
                with self.assertRaises(ValueError):
                    self.add('00:00', hora)
        self.assertEqual(self.dados, {'turnos': []})

    def test_calcular_horas_fracionadas_e_somadas(self):
        self.add('08:30', '12:45')
        self.add('13:00', '13:30', dia='16/09/2026')
        self.add('09:15', '17:00', nome='Bruno')
        self.assertEqual(app.calcular_horas(self.dados),
                         {'Ana': 4.75, 'Bruno': 7.75})

    def test_calcular_horas_vazio(self):
        self.assertEqual(app.calcular_horas(self.dados), {})

    def test_listar_ordena_por_data_e_horario(self):
        self.add('08:00', '12:00', nome='Carla', dia='01/10/2026')
        self.add('13:00', '17:00', nome='Bruno', dia='30/09/2026')
        self.add('08:00', '12:00', nome='Ana', dia='30/09/2026')
        texto = app.listar_turnos(self.dados)
        self.assertIsInstance(texto, str)
        for parte in ('30/09/2026', '01/10/2026', '13:00', '17:00'):
            self.assertIn(parte, texto)
        self.assertLess(texto.index('Ana'), texto.index('Bruno'))
        self.assertLess(texto.index('Bruno'), texto.index('Carla'))


if __name__ == '__main__':
    unittest.main()
