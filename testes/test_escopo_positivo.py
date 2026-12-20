import unittest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from prototipo.escopo_positivo import validar_escopo, listar_escopo, ESCOPO_POSITIVO_ARQUIVOS, CRITERIO_ACEITACAO

class TestEscopoPositivo(unittest.TestCase):
    def test_lista_escopo_nao_vazia(self):
        arquivos = listar_escopo()
        self.assertGreater(len(arquivos), 0)
    
    def test_arquivos_principais_no_escopo(self):
        self.assertIn('kernel/evidence.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('prototipo/biblioteca.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('prototipo/disputas.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('prototipo/motor.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('prototipo/juiz.py', ESCOPO_POSITIVO_ARQUIVOS)
    
    def test_testes_no_escopo(self):
        self.assertIn('testes/test_biblioteca.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('testes/test_disputas.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('testes/test_migracao_evidencia.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('testes/test_forma_consenso_008.py', ESCOPO_POSITIVO_ARQUIVOS)
        self.assertIn('testes/test_revisao_final_009.py', ESCOPO_POSITIVO_ARQUIVOS)
    
    def test_validar_escopo_true(self):
        self.assertTrue(validar_escopo('kernel/evidence.py'))
        self.assertTrue(validar_escopo('prototipo/biblioteca.py'))
    
    def test_validar_escopo_false(self):
        self.assertFalse(validar_escopo('arquivo_inexistente.py'))
        self.assertFalse(validar_escopo('kernel/nao_existe.py'))
    
    def test_criterio_aceitacao_presente(self):
        self.assertIn('E26', CRITERIO_ACEITACAO)
        self.assertIn('E30', CRITERIO_ACEITACAO)
        self.assertIn('testes existentes', CRITERIO_ACEITACAO)
        self.assertIn('testes novos', CRITERIO_ACEITACAO)

if __name__ == '__main__':
    unittest.main()
