import json
import os
import tempfile
import unittest
from unittest import mock

import app

DATA = '15/09/2026'


def item(hora, cliente='Ana', servico='Corte'):
    return {'hora': hora, 'cliente': cliente, 'servico': servico}


class TestAgenda(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'agenda.json')
        self.gravar({})

    def gravar(self, agenda):
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(agenda, f)

    def test_carregar_devolve_dicionario(self):
        agenda = {DATA: [item('14:00')]}
        self.gravar(agenda)
        self.assertEqual(app.carregar_agenda(self.path), agenda)

    def test_carregar_corrompido(self):
        for texto in ('{"15/09/2026": [', 'isto nao e json'):
            with self.subTest(texto=texto):
                with open(self.path, 'w', encoding='utf-8') as f:
                    f.write(texto)
                with self.assertRaises(ValueError):
                    app.carregar_agenda(self.path)

    def test_salvar_sobrescreve_e_preserva_acentos(self):
        self.gravar({'01/01/2026': [item('08:00')]})
        nova = {DATA: [item('09:00', 'João', 'Coloração')]}
        self.assertIsNone(app.salvar_agenda(self.path, nova))
        self.assertEqual(app.carregar_agenda(self.path), nova)

    def test_salvar_nao_apaga_arquivo(self):
        with mock.patch('os.remove') as remove, \
                mock.patch('os.unlink') as unlink:
            app.salvar_agenda(self.path, {DATA: []})
        remove.assert_not_called()
        unlink.assert_not_called()

    def test_salvar_propaga_erro_de_io(self):
        with self.assertRaises(OSError):
            app.salvar_agenda(self.tmp.name, {DATA: []})

    def test_marcar_grava_compromisso(self):
        self.assertIsNone(app.marcar_servico(
            self.path, 'Bruno', 'Manicure', DATA, '10:30'))
        self.assertEqual(app.carregar_agenda(self.path),
                         {DATA: [item('10:30', 'Bruno', 'Manicure')]})

    def test_marcar_cria_arquivo_ausente(self):
        os.remove(self.path)
        app.marcar_servico(self.path, 'Ana', 'Corte', DATA, '10:30')
        self.assertEqual(app.agenda_do_dia(self.path, DATA),
                         [('10:30', 'Ana', 'Corte')])

    def test_marcar_conflito_nao_altera_agenda(self):
        app.marcar_servico(self.path, 'Ana', 'Corte', DATA, '10:30')
        with self.assertRaises(ValueError):
            app.marcar_servico(self.path, 'Bruno', 'Manicure', DATA, '10:30')
        self.assertEqual(app.agenda_do_dia(self.path, DATA),
                         [('10:30', 'Ana', 'Corte')])

    def test_marcar_mesma_hora_em_outra_data(self):
        app.marcar_servico(self.path, 'Ana', 'Corte', DATA, '10:30')
        app.marcar_servico(self.path, 'Bia', 'Escova', '16/09/2026', '10:30')
        self.assertEqual(app.agenda_do_dia(self.path, '16/09/2026'),
                         [('10:30', 'Bia', 'Escova')])

    def test_marcar_formato_invalido(self):
        for data, hora in (('31-09-2026', '10:30'), (DATA, '24:00')):
            with self.subTest(data=data, hora=hora):
                with self.assertRaises(ValueError):
                    app.marcar_servico(self.path, 'Ana', 'Corte', data, hora)
        self.assertEqual(app.carregar_agenda(self.path), {})

    def test_cancelar_remove_somente_o_informado(self):
        self.gravar({DATA: [item('09:00'), item('10:30', 'Bruno')]})
        self.assertIsNone(app.cancelar_servico(self.path, DATA, '09:00'))
        self.assertEqual(app.agenda_do_dia(self.path, DATA),
                         [('10:30', 'Bruno', 'Corte')])

    def test_cancelar_inexistente(self):
        self.gravar({DATA: [item('10:30')]})
        for data, hora in ((DATA, '09:00'), ('16/09/2026', '10:30')):
            with self.subTest(data=data, hora=hora):
                with self.assertRaises(ValueError):
                    app.cancelar_servico(self.path, data, hora)

    def test_cancelar_formato_invalido(self):
        for data, hora in (('2026/09/15', '10:30'), (DATA, '10h30')):
            with self.subTest(data=data, hora=hora):
                with self.assertRaises(ValueError):
                    app.cancelar_servico(self.path, data, hora)

    def test_agenda_do_dia_ordenada(self):
        self.gravar({DATA: [item('14:00', 'C'), item('09:00', 'A'),
                            item('10:30', 'B')]})
        self.assertEqual(app.agenda_do_dia(self.path, DATA),
                         [('09:00', 'A', 'Corte'), ('10:30', 'B', 'Corte'),
                          ('14:00', 'C', 'Corte')])

    def test_agenda_do_dia_vazia(self):
        self.gravar({DATA: [item('10:30')]})
        self.assertEqual(app.agenda_do_dia(self.path, '20/09/2026'), [])

    def test_validar_limites_validos(self):
        for hora in ('00:00', '23:59'):
            with self.subTest(hora=hora):
                self.assertIsNone(app.validar_data_hora(DATA, hora))

    def test_validar_data_invalida(self):
        for data in ('', '15-09-2026', '2026/09/15', '15/09/26',
                     '5/9/2026', '15/13/2026', 'aa/bb/cccc'):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    app.validar_data_hora(data, '10:30')

    def test_validar_hora_invalida(self):
        for hora in ('', '24:00', '25:00', '10:60', '9:00', '10h30',
                     '10:30 PM'):
            with self.subTest(hora=hora):
                with self.assertRaises(ValueError):
                    app.validar_data_hora(DATA, hora)

    def test_marcar_e_cancelar_usam_validar(self):
        with mock.patch('app.validar_data_hora',
                        wraps=app.validar_data_hora) as validar:
            app.marcar_servico(self.path, 'Ana', 'Corte', DATA, '10:30')
            self.assertTrue(validar.called)
            validar.reset_mock()
            app.cancelar_servico(self.path, DATA, '10:30')
            self.assertTrue(validar.called)


if __name__ == '__main__':
    unittest.main()
