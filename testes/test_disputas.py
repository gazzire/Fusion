#!/usr/bin/env python3
# testes/test_disputas.py
# FUSION | Testes de disputas

import unittest
import tempfile
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "prototipo"))
from disputas import Disputas, ErroDisputa, ErroValidacao, ErroPersistencia, criar_disputas


class TestDisputasBasico(unittest.TestCase):
    """Testes básicos de disputas."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.disp = criar_disputas(self.tmp.name)
        # Cria arquivo de teste
        self.test_file = Path(self.tmp.name) / "teste.py"
        self.test_file.write_text("def foo():\n    pass\nclass Bar:\n    def baz(self):\n        pass\nLIMITE = 100\n", encoding="utf-8")
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def test_abrir_fechar_formato_antigo(self):
        d = self.disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        self.assertEqual(d.estado, "aberta")
        self.assertEqual(d.evidencia, "teste.py:1")
        
        d = self.disp.fechar("DISP-1", "Resolvido", "reproducao")
        self.assertEqual(d.estado, "fechada")
        self.assertEqual(d.resolucao, "Resolvido")
    
    def test_abrir_formato_novo(self):
        # Usa kernel para gerar evidência nova
        sys.path.insert(0, str(Path(__file__).parent.parent / "kernel"))
        from evidence import coletar_simbolos, impressao_simbolo
        
        simbolos = coletar_simbolos(str(self.test_file))
        foo = next(s for s in simbolos if s.nome == "foo")
        imp = impressao_simbolo(foo)
        
        d = self.disp.abrir("DISP-2", "Teste novo", f"foo::{imp}", "muse")
        self.assertEqual(d.estado, "aberta")
        self.assertIn("::", d.evidencia)
    
    def test_duplicata(self):
        self.disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        with self.assertRaises(ErroDisputa):
            self.disp.abrir("DISP-1", "Teste 2", "teste.py:2", "claude")
    
    def test_fechar_inexistente(self):
        with self.assertRaises(ErroDisputa):
            self.disp.fechar("NAO-EXISTE", "Resolvido")
    
    def test_estacionar(self):
        self.disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        d = self.disp.estacionar("DISP-1", "Fora do escopo")
        self.assertEqual(d.estado, "estacionada")
    
    def test_registrar_dissenso(self):
        self.disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        self.disp.fechar("DISP-1", "Resolvido")
        d = self.disp.registrar_dissenso("DISP-1", "Discordo")
        self.assertEqual(d.dissenso, "Discordo")


class TestDisputasValidacaoEvidencia(unittest.TestCase):
    """Testes de validação de evidência (E27)."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.disp = criar_disputas(self.tmp.name)
        self.test_file = Path(self.tmp.name) / "teste.py"
        self.test_file.write_text("def foo():\n    pass\n", encoding="utf-8")
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def test_evidencia_fora_da_raiz_recusada(self):
        """Evidência fora da raiz (/etc/hostname:1) deve ser recusada."""
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "/etc/hostname:1", "muse")
    
    def test_evidencia_com_pontos_pontos_recusada(self):
        """Evidência com .. deve ser recusada."""
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "../x.py:1", "muse")
    
    def test_evidencia_symlink_para_fora_recusada(self):
        """Symlink para fora da raiz deve ser recusado."""
        # Cria symlink para /etc/hostname
        link = Path(self.tmp.name) / "link.py"
        try:
            link.symlink_to("/etc/hostname")
            with self.assertRaises(ErroValidacao):
                self.disp.abrir("DISP-1", "Teste", "link.py:1", "muse")
        except OSError:
            # Se não pode criar symlink, pula o teste
            self.skipTest("Não foi possível criar symlink")
    
    def test_evidencia_linha_zero_recusada(self):
        """Linha 0 deve ser recusada."""
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "teste.py:0", "muse")
    
    def test_evidencia_linha_inexistente_recusada(self):
        """Linha além do fim do arquivo deve ser recusada."""
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "teste.py:99999", "muse")
    
    def test_evidencia_linha_valida_aceita(self):
        """Linha existente deve ser aceita."""
        d = self.disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        self.assertEqual(d.evidencia, "teste.py:1")
    
    def test_evidencia_formato_invalido(self):
        """Formato inválido (sem dois pontos) deve ser recusado."""
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "arquivo_sem_dois_pontos", "muse")
    
    def test_evidencia_nova_impressao_invalida(self):
        """Evidência nova com impressão inválida deve ser recusada."""
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "foo::zzz", "muse")
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "foo::", "muse")
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-1", "Teste", "::abc", "muse")


class TestDisputasNormalizacao(unittest.TestCase):
    """Testes de normalização (E26)."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.disp = criar_disputas(self.tmp.name)
        self.test_file = Path(self.tmp.name) / "teste.py"
        self.test_file.write_text("def foo():\n    pass\n", encoding="utf-8")
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def test_surrogate_normalizado(self):
        """Surrogates em evidência devem ser normalizados."""
        d = self.disp.abrir("DISP-1", "Teste\ud800", "teste.py:1", "muse")
        self.assertIn('\ufffd', d.titulo)
        self.assertNotIn('\ud800', d.titulo)
    
    def test_temporario_nao_sobra(self):
        """Temporário não sobra em erro de escrita."""
        import disputas
        import json
        original_dump = json.dump
        
        def dump_falha(*args, **kwargs):
            raise OSError("Simulated error")
        
        try:
            json.dump = dump_falha
            with self.assertRaises(ErroPersistencia):
                self.disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        finally:
            json.dump = original_dump
        
        tmp_files = list(Path(self.tmp.name).glob("*.tmp"))
        self.assertEqual(len(tmp_files), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
