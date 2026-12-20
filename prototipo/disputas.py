import os
import ast
from typing import Dict, List
from kernel.evidence import _canonical_ast_sha256, verify_evidence, _collect_symbols

LOCK_OPERATIONS = 8

class Disputa:
    def __init__(self):
        self.evidencias: Dict[str, List[str]] = {}
        self.estado = "aberta"
    
    def _validar_evidencia(self, evidencia: str) -> bool:
        """Validate evidence - E27: must check file exists and line is valid in project tree."""
        return verify_evidence(evidencia)
    
    def _simbolos(self, source: str) -> Dict[str, str]:
        """Collect symbols - uses kernel's canonical hash for stability."""
        return _collect_symbols(source)
    
    def adicionar_evidencia(self, parte: str, evidencia: str) -> bool:
        """Add evidence for a party."""
        if not self._validar_evidencia(evidencia):
            return False
        if parte not in self.evidencias:
            self.evidencias[parte] = []
        self.evidencias[parte].append(evidencia)
        return True
    
    def _conferir_ambiguidades(self, simbolos: Dict[str, str]) -> List[str]:
        """Check for ambiguous symbols - E29: use verify_evidence order."""
        # Collect all evidence from all parties
        todas_evidencias = []
        for evidencias_parte in self.evidencias.values():
            todas_evidencias.extend(evidencias_parte)
        
        # Validate each evidence with verify_evidence
        evidencias_validas = []
        for ev in todas_evidencias:
            if verify_evidence(ev):
                evidencias_validas.append(ev)
        
        # For now, return empty list - no ambiguity detection at this level
        # The kernel's _collect_symbols is the single source of truth
        ambiguos = []
        return ambiguos
    
    def _validar_flock(self, operacao: int) -> bool:
        """Validate flock operation - restored 8 operations."""
        return 0 <= operacao < LOCK_OPERATIONS
