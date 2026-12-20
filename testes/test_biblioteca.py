import unittest
import tempfile
import os
from prototipo.biblioteca import Biblioteca, PersistenciaError, ValidacaoError

class TestBiblioteca(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.caminho = os.path.join(self.temp_dir, 'biblioteca.json')
        self.bib = Biblioteca(self.caminho)
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_emprestar_sucesso(self):
        self.assertTrue(self.bib.emprestar('VID-1', 'Livro Normal', 7))
    
    def test_emprestar_unicode_surrogate_par_alto(self):
        with self.assertRaises(ValidacaoError):
            self.bib.emprestar('VID-1', 'muse\ud800', 1)
    
    def test_registrar_ficha_unicode_surrogate_par_baixo(self):
        with self.assertRaises(ValidacaoError):
            self.bib.registrar_ficha('VID-2', 'cat\udfff')
    
    def test_persistir_unicode_error(self):
        with self.assertRaises(ValidacaoError):
            self.bib.emprestar('VID-3', 'test\ud800', 1)
    
    def test_flock_operacoes(self):
        for i in range(8):
            self.assertTrue(self.bib._validar_flock(i))
        self.assertFalse(self.bib._validar_flock(8))
        self.assertFalse(self.bib._validar_flock(-1))
    
    def test_conferir_evidencia_valida(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def funcao():\n    pass\n')
        self.assertTrue(self.bib._conferir_evidencia(f'{test_file}:1'))
        self.assertTrue(self.bib._conferir_evidencia(f'{test_file}:2'))
    
    def test_conferir_evidencia_invalida_arquivo_inexistente(self):
        self.assertFalse(self.bib._conferir_evidencia('/etc/hostname:1'))
    
    def test_conferir_evidencia_invalida_linha_fora_limite(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def funcao():\n    pass\n')
        self.assertFalse(self.bib._conferir_evidencia(f'{test_file}:99999'))
        self.assertFalse(self.bib._conferir_evidencia(f'{test_file}:0'))
        self.assertFalse(self.bib._conferir_evidencia(f'{test_file}:-1'))
    
    def test_simbolos_estaveis(self):
        source = '''
def funcao_teste():
    return 42

class ClasseTeste:
    def metodo(self):
        pass
'''
        simbolos1 = self.bib._simbolos(source)
        simbolos2 = self.bib._simbolos(source)
        self.assertEqual(simbolos1, simbolos2)
        self.assertIn('funcao_teste', simbolos1)
        self.assertIn('ClasseTeste', simbolos1)
        self.assertIn('metodo', simbolos1)

if __name__ == '__main__':
    unittest.main()
