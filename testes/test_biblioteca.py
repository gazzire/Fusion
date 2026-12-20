#!/usr/bin/env python3
# testes/test_biblioteca.py
# FUSION | Testes da biblioteca

import unittest
import tempfile
import json
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "prototipo"))
from biblioteca import Biblioteca, ErroBiblioteca, ErroValidacao, ErroPersistencia, criar_biblioteca


class TestBibliotecaBasico(unittest.TestCase):
    """Testes básicos da biblioteca."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bib = criar_biblioteca(self.tmp.name)
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def test_emprestar_devolver(self):
        emp = self.bib.emprestar("LIV-1", "João", 7)
        self.assertEqual(emp["id_item"], "LIV-1")
        self.assertEqual(emp["usuario"], "João")
        self.assertTrue(emp["ativo"])
        
        dev = self.bib.devolver("LIV-1")
        self.assertFalse(dev["ativo"])
        self.assertIn("data_devolucao", dev)
    
    def test_emprestar_duplicado(self):
        self.bib.emprestar("LIV-1", "João", 7)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("LIV-1", "Maria", 5)
    
    def test_devolver_inexistente(self):
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("LIV-999")
    
    def test_registrar_consultar_ficha(self):
        ficha = self.bib.registrar_ficha(
            "FIC-1", "Título", "Categoria", "Origem",
            "MIT", "Executora", "Aplicação", "arquivo.py:10"
        )
        self.assertEqual(ficha.id, "FIC-1")
        self.assertEqual(ficha.titulo, "Título")
        
        consultada = self.bib.consultar_ficha("FIC-1")
        self.assertIsNotNone(consultada)
        self.assertEqual(consultada.titulo, "Título")
    
    def test_ficha_duplicada(self):
        self.bib.registrar_ficha("FIC-1", "T1", "C", "O", "L", "E", "A", "e")
        with self.assertRaises(ErroBiblioteca):
            self.bib.registrar_ficha("FIC-1", "T2", "C", "O", "L", "E", "A", "e")


class TestBibliotecaNormalizacao(unittest.TestCase):
    """Testes de normalização de surrogates (E26)."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bib = criar_biblioteca(self.tmp.name)
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def test_emprestar_surrogate_high_isolado(self):
        """High surrogate isolado (U+D800) deve ser normalizado ou recusado."""
        # Não deve levantar UnicodeEncodeError crua
        try:
            resultado = self.bib.emprestar("VID-1", "muse\ud800", 1)
            # Se aceitou, verifica que foi normalizado (U+FFFD)
            self.assertIn('\ufffd', resultado["usuario"])
        except ErroBiblioteca as e:
            # Se recusou, deve ser ErroBiblioteca controlado
            self.assertIsInstance(e, ErroBiblioteca)
        except UnicodeEncodeError:
            self.fail("UnicodeEncodeError crua vazou (E26)")
    
    def test_registrar_ficha_surrogate_low_isolado(self):
        """Low surrogate isolado (U+DFFF) deve ser normalizado ou recusado."""
        try:
            ficha = self.bib.registrar_ficha(
                "VID-2", "cat\udfff", "Cat", "Origem", "MIT", "Exec", "App", "arquivo.py:10"
            )
            self.assertIn('\ufffd', ficha.titulo)
        except ErroBiblioteca as e:
            self.assertIsInstance(e, ErroBiblioteca)
        except UnicodeEncodeError:
            self.fail("UnicodeEncodeError crua vazou (E26)")
    
    def test_todos_campos_normalizados(self):
        """Todos os campos de texto devem ser normalizados."""
        ficha = self.bib.registrar_ficha(
            "ID\ud800", "Tit\ud800ulo", "Cat\ud800", "Orig\ud800m",
            "Lic\ud800", "Exec\ud800", "App\ud800", "Evid\ud800"
        )
        for campo in ['id', 'titulo', 'categoria', 'origem', 'licenca', 'executora', 'aplicacao', 'evidencia']:
            valor = getattr(ficha, campo)
            self.assertNotIn('\ud800', valor, f"Surrogate não normalizado em {campo}")
            self.assertIn('\ufffd', valor, f"U+FFFD não presente em {campo}")
    
    def test_surrogate_par_valido_mantido(self):
        """Par de surrogates válido (emoji) deve ser mantido."""
        # 🎵 = U+1F3B5 = surrogate pair U+D83C U+DFB5
        emoji = "\ud83c\udfb5"
        ficha = self.bib.registrar_ficha(
            "ID1", f"Titulo{emoji}", "Cat", "Orig", "Lic", "Exec", "App", "Evid"
        )
        self.assertIn(emoji, ficha.titulo)
    
    def test_json_dump_valueerror(self):
        """Forçar json.dump a levantar ValueError."""
        # Cria um objeto que não serializa
        class NaoSerializavel:
            pass
        
        # Monkey patch temporário para simular falha no json.dump
        import biblioteca
        original_dump = json.dump
        
        def dump_falha(*args, **kwargs):
            raise ValueError("Simulated serialization error")
        
        try:
            json.dump = dump_falha
            with self.assertRaises(ErroPersistencia) as cm:
                self.bib.registrar_ficha("FIC-1", "T", "C", "O", "L", "E", "A", "E")
            self.assertIsInstance(cm.exception.causa, ValueError)
        finally:
            json.dump = original_dump
    
    def test_json_dump_typeerror(self):
        """Forçar json.dump a levantar TypeError."""
        import biblioteca
        original_dump = json.dump
        
        def dump_falha(*args, **kwargs):
            raise TypeError("Simulated type error")
        
        try:
            json.dump = dump_falha
            with self.assertRaises(ErroPersistencia) as cm:
                self.bib.registrar_ficha("FIC-1", "T", "C", "O", "L", "E", "A", "E")
            self.assertIsInstance(cm.exception.causa, TypeError)
        finally:
            json.dump = original_dump
    
    def test_oserror_encadeado(self):
        """OSError na escrita deve virar ErroPersistencia encadeado."""
        # Torna o diretório somente leitura
        os.chmod(self.tmp.name, 0o555)
        try:
            with self.assertRaises(ErroPersistencia) as cm:
                self.bib.registrar_ficha("FIC-1", "T", "C", "O", "L", "E", "A", "E")
            self.assertIsInstance(cm.exception.causa, OSError)
        finally:
            os.chmod(self.tmp.name, 0o755)
    
    def test_temporario_nao_sobra(self):
        """Arquivo temporário não deve sobrar em caso de erro."""
        import biblioteca
        original_dump = json.dump
        
        def dump_falha(*args, **kwargs):
            raise OSError("Simulated disk full")
        
        try:
            json.dump = dump_falha
            with self.assertRaises(ErroPersistencia):
                self.bib.registrar_ficha("FIC-1", "T", "C", "O", "L", "E", "A", "E")
        finally:
            json.dump = original_dump
        
        # Verifica que não sobrou .tmp
        tmp_files = list(Path(self.tmp.name).glob("*.tmp"))
        self.assertEqual(len(tmp_files), 0, f"Temporários sobraram: {tmp_files}")
    
    def test_disco_intacto_apos_erro(self):
        """Arquivos existentes devem permanecer intactos após erro."""
        # Cria ficha válida primeiro
        self.bib.registrar_ficha("FIC-1", "Original", "C", "O", "L", "E", "A", "E")
        
        # Força erro na segunda escrita
        import biblioteca
        original_dump = json.dump
        
        def dump_falha(*args, **kwargs):
            raise OSError("Simulated error")
        
        try:
            json.dump = dump_falha
            with self.assertRaises(ErroPersistencia):
                self.bib.registrar_ficha("FIC-2", "Nova", "C", "O", "L", "E", "A", "E")
        finally:
            json.dump = original_dump
        
        # Verifica que a primeira ficha ainda está lá e intacta
        ficha = self.bib.consultar_ficha("FIC-1")
        self.assertIsNotNone(ficha)
        self.assertEqual(ficha.titulo, "Original")


class TestBibliotecaValidacao(unittest.TestCase):
    """Testes de validação."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bib = criar_biblioteca(self.tmp.name)
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def test_campos_obrigatorios(self):
        with self.assertRaises(ErroValidacao):
            self.bib.emprestar("", "João", 7)
        with self.assertRaises(ErroValidacao):
            self.bib.emprestar("LIV-1", "", 7)
        with self.assertRaises(ErroValidacao):
            self.bib.registrar_ficha("", "T", "C", "O", "L", "E", "A", "E")
    
    def test_dias_positivo(self):
        with self.assertRaises(ErroValidacao):
            self.bib.emprestar("LIV-1", "João", 0)
        with self.assertRaises(ErroValidacao):
            self.bib.emprestar("LIV-1", "João", -1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
