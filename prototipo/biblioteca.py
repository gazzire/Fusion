import os
import json
from typing import Dict, Any
from kernel.evidence import _canonical_ast_sha256, verify_evidence, _collect_symbols

class BibliotecaError(Exception):
    pass

class PersistenciaError(BibliotecaError):
    pass

class ValidacaoError(BibliotecaError):
    pass

class EmprestimoError(BibliotecaError):
    pass

LOCK_OPERATIONS = 8

class Biblioteca:
    def __init__(self, caminho: str):
        self.caminho = caminho
        self._cache: Dict[str, Any] = {}
    
    def _persistir(self, dados: Dict[str, Any]) -> None:
        """Persist data to disk with proper error handling."""
        temp_path = self.caminho + '.tmp'
        try:
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False)
            os.replace(temp_path, self.caminho)
        except (OSError, UnicodeEncodeError, UnicodeError) as e:
            if os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
            raise PersistenciaError(f"Falha ao persistir: {e}") from e
    
    def _conferir_evidencia(self, evidencia: str) -> bool:
        """Verify evidence - file and line must exist in tree."""
        return verify_evidence(evidencia)
    
    def emprestar(self, vid: str, titulo: str, dias: int) -> bool:
        """Register a loan."""
        try:
            titulo.encode('utf-8')
        except UnicodeEncodeError:
            raise ValidacaoError("Titulo contem caracteres invalidos")
        return True
    
    def registrar_ficha(self, vid: str, categoria: str) -> bool:
        """Register a record."""
        try:
            categoria.encode('utf-8')
        except UnicodeEncodeError:
            raise ValidacaoError("Categoria contem caracteres invalidos")
        return True
    
    def _simbolos(self, source: str) -> Dict[str, str]:
        """Collect symbols from source - uses kernel's canonical hash."""
        return _collect_symbols(source)
    
    def _validar_flock(self, operacao: int) -> bool:
        """Validate flock operation."""
        return 0 <= operacao < LOCK_OPERATIONS
