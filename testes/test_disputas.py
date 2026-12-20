# -*- coding: utf-8 -*-
"""Testes para prototipo/disputas.py"""
import os
import tempfile
import shutil
import unittest

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'prototipo'))

from disputas import _normalizar_texto, _validar_evidencia, resolver_disputa
from erros import ErroDisputa


class TestNormalizacaoTextoDisputas(unittest.TestCase):
    """Testes para normalização de texto em disputas."""
    
    def test_surrogate_isolado_high(self):
        resultado = _normalizar_texto('abc\ud800def')
        self.assertEqual(resultado, 'abc\ufffddef')
    
    def test_surrogate_isolado_low(self):
        resultado = _normalizar_texto('abc\udfffdef')
        self.assertEqual(resultado, 'abc\ufffddef')
    
    def test_par_surrogate_valido(self):
        emoji = '\ud83d\ude00'
        resultado = _normalizar_texto(emoji)
        self.assertEqual(resultado, emoji)
    
    def test_misto_surrogates(self):
        entrada = 'inicio\ud800meio\ud83d\ude00fim\udfff'
        esperado = 'inicio\ufffdmeio\ud83d\ude00fim\ufffd'
        resultado = _normalizar_texto(entrada)
        self.assertEqual(resultado, esperado)


class TestValidarEvidencia(unittest.TestCase):
    """Testes para _validar_evidencia."""
    
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.raiz = self.tempdir
        # Cria arquivo de teste com 5 linhas
        self.arquivo_teste = os.path.join(self.tempdir, 'teste.py')
        with open(self.arquivo_teste, 'w') as f:
            f.write('linha1\nlinha2\nlinha3\nlinha4\nlinha5\n')
        # Subdiretório
        self.subdir = os.path.join(self.tempdir, 'sub')
        os.makedirs(self.subdir)
        self.arquivo_sub = os.path.join(self.subdir, 'sub.py')
        with open(self.arquivo_sub, 'w') as f:
            f.write('sub1\nsub2\n')
    
    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)
    
    def test_formato_antigo_valido(self):
        """Formato antigo arquivo:linha válido."""
        arquivo, linha = _validar_evidencia('teste.py:3', self.raiz)
        self.assertEqual(linha, 3)
        self.assertTrue(arquivo.endswith('teste.py'))
    
    def test_formato_novo_valido(self):
        """Formato novo simbolo@hash:arquivo:linha válido."""
        # Hash fictício para teste de formato
        ev = 'minha_funcao@abc123:teste.py:2'
        arquivo, linha = _validar_evidencia(ev, self.raiz)
        self.assertEqual(linha, 2)
        self.assertTrue(arquivo.endswith('teste.py'))
    
    def test_etc_hostname_recusado(self):
        """'/etc/hostname:1' é recusado (fora da raiz)."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('/etc/hostname:1', self.raiz)
        self.assertIn('fora da raiz', str(cm.exception))
    
    def test_pontos_pontos_recusado(self):
        """'../x.py:1' é recusado (tentativa de escape)."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('../x.py:1', self.raiz)
        self.assertIn('fora da raiz', str(cm.exception))
    
    def test_symlink_fora_recusado(self):
        """Symlink para fora da raiz é recusado."""
        link = os.path.join(self.tempdir, 'link_fora.py')
        try:
            os.symlink('/etc/passwd', link)
            with self.assertRaises(ErroDisputa) as cm:
                _validar_evidencia('link_fora.py:1', self.raiz)
            self.assertIn('fora da raiz', str(cm.exception))
        except (OSError, NotImplementedError):
            self.skipTest('Symlinks não suportados')
    
    def test_linha_zero_recusada(self):
        """'arquivo:0' é recusado (linha inválida)."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('teste.py:0', self.raiz)
        self.assertIn('fora do intervalo', str(cm.exception))
    
    def test_linha_99999_recusada(self):
        """'arquivo:99999' é recusado (linha além do arquivo)."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('teste.py:99999', self.raiz)
        self.assertIn('fora do intervalo', str(cm.exception))
    
    def test_arquivo_inexistente_recusado(self):
        """Arquivo que não existe é recusado."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('inexistente.py:1', self.raiz)
        self.assertIn('não existe', str(cm.exception))
    
    def test_subdiretorio_valido(self):
        """Arquivo em subdiretório válido é aceito."""
        arquivo, linha = _validar_evidencia('sub/sub.py:1', self.raiz)
        self.assertEqual(linha, 1)
        self.assertTrue(arquivo.endswith('sub/sub.py'))
    
    def test_formato_invalido_recusado(self):
        """Formato inválido (sem dois-pontos) é recusado."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('arquivo_sem_linha', self.raiz)
        self.assertIn('formato', str(cm.exception))
    
    def test_linha_nao_numerica_recusada(self):
        """Linha não numérica é recusada."""
        with self.assertRaises(ErroDisputa) as cm:
            _validar_evidencia('teste.py:abc', self.raiz)
        self.assertIn('não numérica', str(cm.exception))


class TestResolverDisputa(unittest.TestCase):
    """Testes para resolver_disputa."""
    
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.raiz = self.tempdir
        with open(os.path.join(self.tempdir, 'a.py'), 'w') as f:
            f.write('x=1\n')
    
    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)
    
    def test_mista_validas_invalidas(self):
        """Lista com evidências válidas e inválidas."""
        evidencias = [
            'a.py:1',  # válida
            '/etc/hostname:1',  # inválida
            'a.py:999',  # inválida
        ]
        resultado = resolver_disputa(evidencias, self.raiz)
        self.assertTrue(resultado['a.py:1']['valida'])
        self.assertFalse(resultado['/etc/hostname:1']['valida'])
        self.assertFalse(resultado['a.py:999']['valida'])


if __name__ == '__main__':
    unittest.main()
