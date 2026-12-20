# -*- coding: utf-8 -*-
"""Testes para revisão final 009 - diário não guarda revisão inválida."""
import os
import sys
import tempfile
import shutil
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'prototipo'))

from motor import Motor


class TestRevisaoClaudeApi(unittest.TestCase):
    """Testes da revisão final do Claude (API)."""
    
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.motor = Motor(self.tempdir)
    
    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)
    
    @patch('prototipo.juiz._sentinela')
    def test_diario_nao_guarda_revisao_invalida(self, mock_sentinela):
        """Diário não guarda revisão inválida (mock Sentinela)."""
        # Mock da Sentinela que retorna erro
        mock_sentinela_instance = MagicMock()
        mock_sentinela_instance.auditar.return_value = {
            'escapes': ['E99: revisão inválida'],
            'limpa': False
        }
        mock_sentinela.return_value = mock_sentinela_instance
        
        pacote = {'tarefa': 'teste-revisao-invalida', 'dados': {}}
        veredito = self.motor.rodar(pacote)
        
        self.assertFalse(veredito.limpa)
        self.assertIn('E99', veredito.escapes[0])
        
        # Verifica que o diário registrou o erro
        diario_path = os.path.join(self.tempdir, 'prototipo', 'rodadas', 'diario.json')
        with open(diario_path, 'r') as f:
            diario = json.load(f)
        
        # Deve ter entrada de erro
        erros = [e for e in diario if e['passo'].startswith('erro_')]
        self.assertGreater(len(erros), 0)
    
    @patch('prototipo.juiz._sentinela')
    def test_diario_guarda_revisao_valida(self, mock_sentinela):
        """Diário guarda revisão válida."""
        mock_sentinela_instance = MagicMock()
        mock_sentinela_instance.auditar.return_value = {
            'escapes': [],
            'limpa': True
        }
        mock_sentinela.return_value = mock_sentinela_instance
        
        pacote = {'tarefa': 'teste-revisao-valida', 'dados': {}}
        veredito = self.motor.rodar(pacote)
        
        self.assertTrue(veredito.limpa)
        
        diario_path = os.path.join(self.tempdir, 'prototipo', 'rodadas', 'diario.json')
        with open(diario_path, 'r') as f:
            diario = json.load(f)
        
        fins = [e for e in diario if e['passo'].startswith('fim_')]
        self.assertGreater(len(fins), 0)


if __name__ == '__main__':
    unittest.main()
