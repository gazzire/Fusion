import unittest
import tempfile
import os
from prototipo.disputas import Disputa

class TestDisputas(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.disputa = Disputa()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_validar_evidencia_arquivo_inexistente(self):
        self.assertFalse(self.disputa._validar_evidencia('/etc/hostname:1'))
    
    def test_validar_evidencia_linha_fora_limite(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def funcao():\n    pass\n')
        self.assertFalse(self.disputa._validar_evidencia(f'{test_file}:99999'))
        self.assertFalse(self.disputa._validar_evidencia(f'{test_file}:0'))
        self.assertFalse(self.disputa._validar_evidencia(f'{test_file}:-1'))
    
    def test_validar_evidencia_valida(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def funcao():\n    pass\n')
        self.assertTrue(self.disputa._validar_evidencia(f'{test_file}:1'))
        self.assertTrue(self.disputa._validar_evidencia(f'{test_file}:2'))
    
    def test_adicionar_evidencia_rejeita_invalida(self):
        self.assertFalse(self.disputa.adicionar_evidencia('parte1', '/etc/hostname:1'))
        self.assertEqual(len(self.disputa.evidencias.get('parte1', [])), 0)
    
    def test_adicionar_evidencia_aceita_valida(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def funcao():\n    pass\n')
        self.assertTrue(self.disputa.adicionar_evidencia('parte1', f'{test_file}:1'))
        self.assertEqual(len(self.disputa.evidencias['parte1']), 1)
    
    def test_flock_operacoes(self):
        for i in range(8):
            self.assertTrue(self.disputa._validar_flock(i))
        self.assertFalse(self.disputa._validar_flock(8))
        self.assertFalse(self.disputa._validar_flock(-1))
    
    def test_simbolos_estaveis(self):
        source = '''
def funcao_disputa():
    return 1

class DisputaClasse:
    def metodo(self):
        pass
'''
        simbolos1 = self.disputa._simbolos(source)
        simbolos2 = self.disputa._simbolos(source)
        self.assertEqual(simbolos1, simbolos2)
    
    def test_ambiguidades_simbolos(self):
        source = '''
def funcao_comum():
    return 1
'''
        simbolos = self.disputa._simbolos(source)
        ambiguos = self.disputa._conferir_ambiguidades(simbolos)
        self.assertEqual(len(ambiguos), 0)

if __name__ == '__main__':
    unittest.main()
