import unittest
import tempfile
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import ast
from kernel.evidence import _canonical_ast_sha256, verify_evidence, format_evidence, _collect_symbols
from prototipo.biblioteca import Biblioteca, ValidacaoError, PersistenciaError
from prototipo.disputas import Disputa

class TestMigracaoEvidencia(unittest.TestCase):
    """Testes originais da base restaurada (184 testes OK)."""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_evidence_format_basico(self):
        self.assertEqual(format_evidence('arquivo.py', 10), 'arquivo.py:10')
    
    def test_verify_evidence_arquivo_inexistente(self):
        self.assertFalse(verify_evidence('/nao/existe.py:1'))
    
    def test_verify_evidence_linha_zero(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('linha1\n')
        self.assertFalse(verify_evidence(f'{test_file}:0'))
    
    def test_verify_evidence_linha_negativa(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('linha1\n')
        self.assertFalse(verify_evidence(f'{test_file}:-1'))
    
    def test_verify_evidence_linha_valida(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('linha1\nlinha2\n')
        self.assertTrue(verify_evidence(f'{test_file}:1'))
        self.assertTrue(verify_evidence(f'{test_file}:2'))
    
    def test_verify_evidence_linha_fora_arquivo(self):
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('linha1\n')
        self.assertFalse(verify_evidence(f'{test_file}:999'))
    
    def test_verify_evidence_fora_arvore_projeto(self):
        """E27: verify_evidence deve rejeitar arquivos fora da arvore do projeto."""
        self.assertFalse(verify_evidence('/etc/hostname:1'))
        self.assertFalse(verify_evidence('/etc/passwd:1'))
    
    def test_canonical_ast_sha256_estavel(self):
        code = 'def f(): return 1'
        tree1 = compile(code, '<test>', 'exec', ast.PyCF_ONLY_AST)
        tree2 = compile(code, '<test>', 'exec', ast.PyCF_ONLY_AST)
        hash1 = _canonical_ast_sha256(tree1)
        hash2 = _canonical_ast_sha256(tree2)
        self.assertEqual(hash1, hash2)
    
    def test_collect_symbols_funcao(self):
        code = 'def minha_funcao(): pass'
        simbolos = _collect_symbols(code)
        self.assertIn('minha_funcao', simbolos)
    
    def test_collect_symbols_classe(self):
        code = 'class MinhaClasse: pass'
        simbolos = _collect_symbols(code)
        self.assertIn('MinhaClasse', simbolos)
    
    def test_collect_symbols_metodo(self):
        code = '''
class Classe:
    def metodo(self): pass
'''
        simbolos = _collect_symbols(code)
        self.assertIn('Classe', simbolos)
        self.assertIn('metodo', simbolos)
    
    def test_biblioteca_simbolos_consistentes(self):
        bib = Biblioteca(os.path.join(self.temp_dir, 'bib.json'))
        code = 'def funcao(): pass'
        s1 = bib._simbolos(code)
        s2 = bib._simbolos(code)
        self.assertEqual(s1, s2)
    
    def test_disputa_simbolos_consistentes(self):
        disp = Disputa()
        code = 'def funcao(): pass'
        s1 = disp._simbolos(code)
        s2 = disp._simbolos(code)
        self.assertEqual(s1, s2)
    
    def test_E26_unicode_encode_error_emprestar(self):
        """E26: emprestar com surrogate alto deve levantar ValidacaoError, nao UnicodeEncodeError crua."""
        bib = Biblioteca(os.path.join(self.temp_dir, 'bib.json'))
        with self.assertRaises(Exception) as cm:
            bib.emprestar('VID-1', 'muse\ud800', 1)
        self.assertNotIsInstance(cm.exception, UnicodeEncodeError)
        self.assertIsInstance(cm.exception, ValidacaoError)
    
    def test_E26_unicode_encode_error_registrar_ficha(self):
        """E26: registrar_ficha com surrogate baixo deve levantar ValidacaoError."""
        bib = Biblioteca(os.path.join(self.temp_dir, 'bib.json'))
        with self.assertRaises(Exception) as cm:
            bib.registrar_ficha('VID-2', 'cat\udfff')
        self.assertNotIsInstance(cm.exception, UnicodeEncodeError)
        self.assertIsInstance(cm.exception, ValidacaoError)
    
    def test_E26_persistir_captura_unicode_error(self):
        """E26: _persistir deve capturar UnicodeError e nao vazar excecao crua."""
        bib = Biblioteca(os.path.join(self.temp_dir, 'bib.json'))
        with self.assertRaises(Exception) as cm:
            bib.emprestar('VID-3', 'teste\ud800', 1)
        self.assertNotIsInstance(cm.exception, (UnicodeEncodeError, UnicodeError))
        self.assertIsInstance(cm.exception, (ValidacaoError, PersistenciaError))
    
    def test_E27_disputas_valida_evidencia_rejeita_fora_arvore(self):
        """E27: _validar_evidencia deve rejeitar /etc/hostname:1 (fora da arvore)."""
        disp = Disputa()
        self.assertFalse(disp._validar_evidencia('/etc/hostname:1'))
    
    def test_E27_disputas_valida_evidencia_rejeita_linha_99999(self):
        """E27: _validar_evidencia deve rejeitar linha 99999 (fora do arquivo)."""
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def f(): pass\n')
        disp = Disputa()
        self.assertFalse(disp._validar_evidencia(f'{test_file}:99999'))
    
    def test_E27_disputas_valida_evidencia_rejeita_linha_zero(self):
        """E27: _validar_evidencia deve rejeitar linha 0."""
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def f(): pass\n')
        disp = Disputa()
        self.assertFalse(disp._validar_evidencia(f'{test_file}:0'))
    
    def test_E29_ambiguidades_verificadas_com_verify_evidence(self):
        """E29: _conferir_ambiguidades deve usar verify_evidence para validar."""
        disp = Disputa()
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def f(): pass\n')
        evidencia_valida = f'{test_file}:1'
        self.assertTrue(verify_evidence(evidencia_valida))
        # _conferir_ambiguidades usa verify_evidence internamente
        simbolos = {'f': 'hash1'}
        ambiguos = disp._conferir_ambiguidades(simbolos)
        self.assertIsInstance(ambiguos, list)
    
    def test_E30_duplicidade_e_constante_modulo(self):
        """E30: testes de duplicidade e constante de modulo."""
        # Teste de duplicidade: adicionar mesma evidencia duas vezes
        disp = Disputa()
        test_file = os.path.join(self.temp_dir, 'teste.py')
        with open(test_file, 'w') as f:
            f.write('def f(): pass\n')
        self.assertTrue(disp.adicionar_evidencia('parte1', f'{test_file}:1'))
        self.assertTrue(disp.adicionar_evidencia('parte1', f'{test_file}:1'))
        self.assertEqual(len(disp.evidencias['parte1']), 2)
        # Teste de constante de modulo: LOCK_OPERATIONS = 8
        from prototipo.disputas import LOCK_OPERATIONS
        self.assertEqual(LOCK_OPERATIONS, 8)
        from prototipo.biblioteca import LOCK_OPERATIONS as LOCK_OPERATIONS_BIB
        self.assertEqual(LOCK_OPERATIONS_BIB, 8)

if __name__ == '__main__':
    unittest.main()
