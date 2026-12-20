import unittest
import tempfile
import os
from prototipo.motor import carregar_semente, _validar_semente, _preparar_ambiente, rodar, main
from prototipo.biblioteca import Biblioteca
from prototipo.disputas import Disputa
from prototipo.juiz import Juiz

class TestRevisaoFinal009(unittest.TestCase):
    """Testes de revisao final - base restaurada com 19 testes."""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_carregar_semente_valida(self):
        semente_path = os.path.join(self.temp_dir, 'semente.json')
        with open(semente_path, 'w') as f:
            f.write('{"ideia": "teste", "invariantes": ["i1"], "criterio_pronto": "cp"}')
        semente = carregar_semente(semente_path)
        self.assertEqual(semente['ideia'], 'teste')
    
    def test_carregar_semente_arquivo_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            carregar_semente('/nao/existe.json')
    
    def test_carregar_semente_json_invalido(self):
        semente_path = os.path.join(self.temp_dir, 'semente.json')
        with open(semente_path, 'w') as f:
            f.write('{invalid json')
        with self.assertRaises(json.JSONDecodeError):
            carregar_semente(semente_path)
    
    def test_validar_semente_completa(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c'}
        self.assertTrue(_validar_semente(semente))
    
    def test_validar_semente_falta_ideia(self):
        semente = {'invariantes': ['i'], 'criterio_pronto': 'c'}
        self.assertFalse(_validar_semente(semente))
    
    def test_validar_semente_falta_invariantes(self):
        semente = {'ideia': 'x', 'criterio_pronto': 'c'}
        self.assertFalse(_validar_semente(semente))
    
    def test_validar_semente_falta_criterio(self):
        semente = {'ideia': 'x', 'invariantes': ['i']}
        self.assertFalse(_validar_semente(semente))
    
    def test_preparar_ambiente_cria_componentes(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        env = _preparar_ambiente(semente)
        self.assertIn('biblioteca', env)
        self.assertIn('disputas', env)
        self.assertIn('juiz', env)
        self.assertIsInstance(env['biblioteca'], Biblioteca)
        self.assertIsInstance(env['disputas'], Disputa)
        self.assertIsInstance(env['juiz'], Juiz)
    
    def test_rodar_semente_invalida(self):
        semente = {'ideia': 'x'}
        with self.assertRaises(ValueError):
            rodar(semente)
    
    def test_rodar_executa_rodadas(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        resultado = rodar(semente, max_rodadas=3)
        self.assertIn('resultados', resultado)
        self.assertIn('rodadas', resultado)
        self.assertLessEqual(resultado['rodadas'], 3)
    
    def test_rodar_para_em_consenso(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        import prototipo.motor as motor
        original = motor._verificar_parada
        motor._verificar_parada = lambda r, s: True
        try:
            resultado = rodar(semente, max_rodadas=10)
            self.assertEqual(resultado['rodadas'], 1)
        finally:
            motor._verificar_parada = original
    
    def test_main_sem_argumentos(self):
        import sys, io
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['motor.py']
        sys.stdout = io.StringIO()
        try:
            codigo = main()
            self.assertEqual(codigo, 1)
            self.assertIn('Uso:', sys.stdout.getvalue())
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
    
    def test_main_com_semente_valida(self):
        semente_path = os.path.join(self.temp_dir, 'semente.json')
        with open(semente_path, 'w') as f:
            f.write('{"ideia": "teste", "invariantes": ["i"], "criterio_pronto": "c", "caminho_biblioteca": "bib.json"}')
        import sys, io
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['motor.py', semente_path]
        sys.stdout = io.StringIO()
        try:
            codigo = main()
            self.assertEqual(codigo, 0)
            output = sys.stdout.getvalue()
            self.assertIn('resultados', output)
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
    
    def test_biblioteca_integracao_motor(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        env = _preparar_ambiente(semente)
        bib = env['biblioteca']
        self.assertTrue(bib.emprestar('VID-1', 'Livro', 7))
    
    def test_disputa_integracao_motor(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        env = _preparar_ambiente(semente)
        disp = env['disputas']
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def f(): pass\n')
        self.assertTrue(disp.adicionar_evidencia('parte1', f'{test_file}:1'))
    
    def test_juiz_integracao_motor(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        env = _preparar_ambiente(semente)
        juiz = env['juiz']
        juiz.registrar({'rodada': 1, 'status': 'consenso'})
        self.assertEqual(len(juiz.historico), 1)
    
    def test_rodada_multiplas_com_componentes(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        resultado = rodar(semente, max_rodadas=5)
        self.assertGreaterEqual(resultado['rodadas'], 1)
    
    def test_semente_caminho_biblioteca_opcional(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c'}
        env = _preparar_ambiente(semente)
        self.assertIsInstance(env['biblioteca'], Biblioteca)
    
    def test_semente_invariantes_lista_vazia(self):
        semente = {'ideia': 'x', 'invariantes': [], 'criterio_pronto': 'c'}
        self.assertTrue(_validar_semente(semente))
    
    def test_rodar_max_rodadas_respeitado(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        resultado = rodar(semente, max_rodadas=2)
        self.assertLessEqual(resultado['rodadas'], 2)
    
    def test_disputa_estado_inicial(self):
        semente = {'ideia': 'x', 'invariantes': ['i'], 'criterio_pronto': 'c', 'caminho_biblioteca': os.path.join(self.temp_dir, 'bib.json')}
        env = _preparar_ambiente(semente)
        self.assertEqual(env['disputas'].estado, 'aberta')

if __name__ == '__main__':
    unittest.main()
