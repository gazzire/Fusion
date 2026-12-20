# -*- coding: utf-8 -*-
"""Testes para prototipo/biblioteca.py"""
import json
import os
import tempfile
import shutil
import unittest
from unittest.mock import patch, mock_open

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'prototipo'))

from biblioteca import Biblioteca, _normalizar_texto
from erros import ErroBiblioteca


class TestNormalizacaoTexto(unittest.TestCase):
    """Testes para normalização de texto (surrogates)."""
    
    def test_surrogate_isolado_high(self):
        """High surrogate isolado vira U+FFFD."""
        resultado = _normalizar_texto('abc\ud800def')
        self.assertEqual(resultado, 'abc\ufffddef')
    
    def test_surrogate_isolado_low(self):
        """Low surrogate isolado vira U+FFFD."""
        resultado = _normalizar_texto('abc\udfffdef')
        self.assertEqual(resultado, 'abc\ufffddef')
    
    def test_par_surrogate_valido(self):
        """Par de surrogates válido (emoji) mantido."""
        emoji = '\ud83d\ude00'  # 😀
        resultado = _normalizar_texto(emoji)
        self.assertEqual(resultado, emoji)
    
    def test_misto_surrogates(self):
        """Mistura de surrogates válidos e isolados."""
        entrada = 'inicio\ud800meio\ud83d\ude00fim\udfff'
        esperado = 'inicio\ufffdmeio\ud83d\ude00fim\ufffd'
        resultado = _normalizar_texto(entrada)
        self.assertEqual(resultado, esperado)
    
    def test_texto_normal_sem_mudanca(self):
        """Texto normal sem surrogates não muda."""
        texto = 'Olá, mundo! 🎉'
        resultado = _normalizar_texto(texto)
        self.assertEqual(resultado, texto)
    
    def test_string_vazia(self):
        """String vazia retorna vazia."""
        self.assertEqual(_normalizar_texto(''), '')
    
    def test_nao_string(self):
        """Não-string retorna como está."""
        self.assertEqual(_normalizar_texto(123), 123)
        self.assertEqual(_normalizar_texto(None), None)


class TestBibliotecaPersistencia(unittest.TestCase):
    """Testes de persistência e erros."""
    
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.bib = Biblioteca(self.tempdir)
    
    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)
    
    def test_registrar_ficha_surrogate_isolado_normaliza(self):
        """registrar_ficha com surrogate isolado normaliza (não levanta UnicodeEncodeError)."""
        # Não deve levantar UnicodeEncodeError
        self.bib.registrar_ficha('VID-1', 'codigo\ud800', categoria='teste')
        ficha = self.bib.obter_ficha('VID-1')
        self.assertIn('\ufffd', ficha['codigo'])
        self.assertNotIn('\ud800', ficha['codigo'])
    
    def test_registrar_ficha_surrogate_par_mantem(self):
        """registrar_ficha com par de surrogates válido mantém o emoji."""
        emoji = '\ud83d\ude00'
        self.bib.registrar_ficha('VID-2', f'codigo{emoji}', categoria='teste')
        ficha = self.bib.obter_ficha('VID-2')
        self.assertEqual(ficha['codigo'], f'codigo{emoji}')
    
    def test_registrar_ficha_todos_campos_normalizados(self):
        """Todos os campos de texto são normalizados."""
        self.bib.registrar_ficha(
            'VID-3',
            'codigo\ud800',
            categoria='cat\ud800',
            origem='orig\ud800',
            licenca='lic\ud800',
            executora='exec\ud800',
            aplicacao='app\ud800',
            evidencia='prototipo/biblioteca.py:1'
        )
        ficha = self.bib.obter_ficha('VID-3')
        for campo in ['codigo', 'categoria', 'origem', 'licenca', 'executora', 'aplicacao']:
            self.assertIn('\ufffd', ficha[campo])
            self.assertNotIn('\ud800', ficha[campo])
    
    def test_emprestar_surrogate_isolado_normaliza(self):
        """emprestar com surrogate isolado normaliza."""
        self.bib.registrar_ficha('VID-4', 'original')
        ficha = self.bib.emprestar('VID-4', 'novo\ud800', 2)
        self.assertIn('\ufffd', ficha['codigo'])
        self.assertNotIn('\ud800', ficha['codigo'])
    
    def test_json_dump_value_error_vira_errobiblioteca(self):
        """json.dump forçado a levantar ValueError vira ErroBiblioteca."""
        # Cria objeto não serializável
        class NaoSerializavel:
            pass
        
        # Mock json.dump para levantar ValueError
        with patch('json.dump', side_effect=ValueError('valor inválido')):
            with self.assertRaises(ErroBiblioteca) as cm:
                self.bib.registrar_ficha('VID-5', 'codigo')
            self.assertIn('Falha ao persistir', str(cm.exception))
            self.assertIsInstance(cm.exception.__cause__, ValueError)
    
    def test_json_dump_type_error_vira_errobiblioteca(self):
        """json.dump forçado a levantar TypeError vira ErroBiblioteca."""
        with patch('json.dump', side_effect=TypeError('tipo inválido')):
            with self.assertRaises(ErroBiblioteca) as cm:
                self.bib.registrar_ficha('VID-6', 'codigo')
            self.assertIn('Falha ao persistir', str(cm.exception))
            self.assertIsInstance(cm.exception.__cause__, TypeError)
    
    def test_os_error_vira_errobiblioteca(self):
        """OSError na persistência vira ErroBiblioteca encadeado."""
        with patch('builtins.open', side_effect=OSError('disco cheio')):
            with self.assertRaises(ErroBiblioteca) as cm:
                self.bib.registrar_ficha('VID-7', 'codigo')
            self.assertIn('Falha ao persistir', str(cm.exception))
            self.assertIsInstance(cm.exception.__cause__, OSError)
    
    def test_unicode_error_vira_errobiblioteca(self):
        """UnicodeError na persistência vira ErroBiblioteca encadeado."""
        with patch('builtins.open', side_effect=UnicodeEncodeError('utf-8', '', 0, 1, 'razão')):
            with self.assertRaises(ErroBiblioteca) as cm:
                self.bib.registrar_ficha('VID-8', 'codigo')
            self.assertIn('Falha ao persistir', str(cm.exception))
            self.assertIsInstance(cm.exception.__cause__, UnicodeError)
    
    def test_temporario_nao_sobra_em_erro(self):
        """Nenhum arquivo temporário sobra em caso de erro."""
        with patch('json.dump', side_effect=ValueError('erro')):
            try:
                self.bib.registrar_ficha('VID-9', 'codigo')
            except ErroBiblioteca:
                pass
        # Verifica que não há .tmp_* no diretório
        tmp_files = [f for f in os.listdir(self.tempdir) if f.startswith('.tmp_')]
        self.assertEqual(len(tmp_files), 0)
    
    def test_disco_intacto_apos_erro(self):
        """Arquivo original permanece intacto após erro de persistência."""
        self.bib.registrar_ficha('VID-10', 'original')
        with patch('json.dump', side_effect=ValueError('erro')):
            try:
                self.bib.registrar_ficha('VID-10', 'novo')
            except ErroBiblioteca:
                pass
        # Arquivo original deve ter 'original'
        ficha = self.bib.obter_ficha('VID-10')
        self.assertEqual(ficha['codigo'], 'original')


class TestBibliotecaEvidencias(unittest.TestCase):
    """Testes de validação de evidências."""
    
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.bib = Biblioteca(self.tempdir)
        # Cria arquivo de teste
        self.arquivo_teste = os.path.join(self.tempdir, 'teste.py')
        with open(self.arquivo_teste, 'w') as f:
            f.write('linha1\nlinha2\nlinha3\n')
    
    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)
    
    def test_evidencia_valida_aceita(self):
        """Evidência válida dentro da raiz com linha existente é aceita."""
        self.bib.registrar_ficha('VID-11', 'codigo', evidencia='teste.py:2')
        ficha = self.bib.obter_ficha('VID-11')
        self.assertEqual(ficha['evidencia'], 'teste.py:2')
    
    def test_evidencia_fora_raiz_recusada(self):
        """Evidência fora da raiz (/etc/hostname) é recusada."""
        with self.assertRaises(ErroBiblioteca) as cm:
            self.bib.registrar_ficha('VID-12', 'codigo', evidencia='/etc/hostname:1')
        self.assertIn('fora da raiz', str(cm.exception))
    
    def test_evidencia_linha_zero_recusada(self):
        """Evidência com linha 0 é recusada."""
        with self.assertRaises(ErroBiblioteca) as cm:
            self.bib.registrar_ficha('VID-13', 'codigo', evidencia='teste.py:0')
        self.assertIn('fora do intervalo', str(cm.exception))
    
    def test_evidencia_linha_inexistente_recusada(self):
        """Evidência com linha além do arquivo é recusada."""
        with self.assertRaises(ErroBiblioteca) as cm:
            self.bib.registrar_ficha('VID-14', 'codigo', evidencia='teste.py:99999')
        self.assertIn('fora do intervalo', str(cm.exception))
    
    def test_evidencia_arquivo_inexistente_recusada(self):
        """Evidência para arquivo que não existe é recusada."""
        with self.assertRaises(ErroBiblioteca) as cm:
            self.bib.registrar_ficha('VID-15', 'codigo', evidencia='inexistente.py:1')
        self.assertIn('não existe', str(cm.exception))
    
    def test_evidencia_symlink_fora_recusada(self):
        """Symlink para fora da raiz é recusado."""
        # Cria symlink para /etc/passwd
        link = os.path.join(self.tempdir, 'link_fora.py')
        try:
            os.symlink('/etc/passwd', link)
            with self.assertRaises(ErroBiblioteca) as cm:
                self.bib.registrar_ficha('VID-16', 'codigo', evidencia='link_fora.py:1')
            self.assertIn('fora da raiz', str(cm.exception))
        except (OSError, NotImplementedError):
            # Symlinks podem não ser suportados no ambiente de teste
            self.skipTest('Symlinks não suportados')
    
    def test_evidencia_com_pontos_recusada(self):
        """Evidência com '..' para escapar da raiz é recusada."""
        with self.assertRaises(ErroBiblioteca) as cm:
            self.bib.registrar_ficha('VID-17', 'codigo', evidencia='../fora.py:1')
        self.assertIn('fora da raiz', str(cm.exception))


class TestBibliotecaIntegracao(unittest.TestCase):
    """Testes de integração."""
    
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.bib = Biblioteca(self.tempdir)
    
    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)
    
    def test_fluxo_completo_com_surrogates(self):
        """Fluxo completo: registrar, emprestar, devolver com surrogates."""
        # Registra com surrogate isolado (normaliza)
        self.bib.registrar_ficha('VID-18', 'codigo\ud800')
        # Empresta com par válido (mantém)
        emoji = '\ud83d\ude00'
        ficha = self.bib.emprestar('VID-18', f'editado{emoji}', 2)
        self.assertIn('\ufffd', ficha['codigo'])  # original normalizado
        # Devolve
        self.bib.devolver('VID-18', ficha)
        ficha_final = self.bib.obter_ficha('VID-18')
        self.assertIn(emoji, ficha_final['codigo'])
        self.assertIn('\ufffd', ficha_final['codigo'])


if __name__ == '__main__':
    unittest.main()
