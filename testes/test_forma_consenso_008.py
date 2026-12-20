import unittest
import tempfile
import os
from prototipo.juiz import Juiz
from prototipo.disputas import Disputa

class TestFormaConsenso008(unittest.TestCase):
    """Testes de forma de consenso - base restaurada com 15 testes."""
    
    def setUp(self):
        self.juiz = Juiz()
        self.disputa = Disputa()
    
    def test_juiz_inicializacao(self):
        self.assertEqual(self.juiz.historico, [])
    
    def test_juiz_registrar_rodada(self):
        self.juiz.registrar({'rodada': 1, 'status': 'em_andamento'})
        self.assertEqual(len(self.juiz.historico), 1)
    
    def test_juiz_consenso_nao_alcancado_inicial(self):
        self.assertFalse(self.juiz.consenso_alcancado())
    
    def test_juiz_consenso_nao_alcancado_uma_rodada(self):
        self.juiz.registrar({'rodada': 1, 'status': 'consenso'})
        self.assertFalse(self.juiz.consenso_alcancado())
    
    def test_juiz_consenso_alcancado_duas_rodadas(self):
        self.juiz.registrar({'rodada': 1, 'status': 'consenso'})
        self.juiz.registrar({'rodada': 2, 'status': 'consenso'})
        self.assertTrue(self.juiz.consenso_alcancado())
    
    def test_juiz_consenso_interrompido(self):
        self.juiz.registrar({'rodada': 1, 'status': 'consenso'})
        self.juiz.registrar({'rodada': 2, 'status': 'divergencia'})
        self.assertFalse(self.juiz.consenso_alcancado())
    
    def test_disputa_aberta_inicial(self):
        self.assertEqual(self.disputa.estado, 'aberta')
    
    def test_disputa_adicionar_evidencia_valida(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('def f(): pass\n')
            temp_path = f.name
        try:
            self.assertTrue(self.disputa.adicionar_evidencia('parte1', f'{temp_path}:1'))
        finally:
            os.unlink(temp_path)
    
    def test_disputa_rejeita_evidencia_invalida(self):
        self.assertFalse(self.disputa.adicionar_evidencia('parte1', '/invalido:1'))
    
    def test_disputa_multiplas_partes(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('def f(): pass\n')
            temp_path = f.name
        try:
            self.assertTrue(self.disputa.adicionar_evidencia('parte1', f'{temp_path}:1'))
            self.assertTrue(self.disputa.adicionar_evidencia('parte2', f'{temp_path}:1'))
            self.assertEqual(len(self.disputa.evidencias), 2)
        finally:
            os.unlink(temp_path)
    
    def test_juiz_julgar_disputa_vazia(self):
        resultado = self.juiz.julgar(self.disputa)
        self.assertEqual(resultado['decisao'], 'pendente')
        self.assertEqual(resultado['evidencias_validadas'], 0)
    
    def test_juiz_julgar_com_evidencias(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('def f(): pass\n')
            temp_path = f.name
        try:
            self.disputa.adicionar_evidencia('parte1', f'{temp_path}:1')
            resultado = self.juiz.julgar(self.disputa)
            self.assertEqual(resultado['evidencias_validadas'], 1)
        finally:
            os.unlink(temp_path)
    
    def test_consenso_tres_rodadas(self):
        self.juiz.registrar({'rodada': 1, 'status': 'consenso'})
        self.juiz.registrar({'rodada': 2, 'status': 'consenso'})
        self.juiz.registrar({'rodada': 3, 'status': 'consenso'})
        self.assertTrue(self.juiz.consenso_alcancado())
    
    def test_consenso_apos_divergencia(self):
        self.juiz.registrar({'rodada': 1, 'status': 'divergencia'})
        self.juiz.registrar({'rodada': 2, 'status': 'consenso'})
        self.juiz.registrar({'rodada': 3, 'status': 'consenso'})
        self.assertTrue(self.juiz.consenso_alcancado())
    
    def test_juiz_historico_preserva_ordem(self):
        self.juiz.registrar({'rodada': 1, 'status': 'a'})
        self.juiz.registrar({'rodada': 2, 'status': 'b'})
        self.juiz.registrar({'rodada': 3, 'status': 'c'})
        self.assertEqual([r['rodada'] for r in self.juiz.historico], [1, 2, 3])
    
    def test_disputa_evidencias_por_parte(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('def f(): pass\n')
            temp_path = f.name
        try:
            self.disputa.adicionar_evidencia('parte1', f'{temp_path}:1')
            self.disputa.adicionar_evidencia('parte1', f'{temp_path}:1')
            self.assertEqual(len(self.disputa.evidencias['parte1']), 2)
        finally:
            os.unlink(temp_path)

if __name__ == '__main__':
    unittest.main()
