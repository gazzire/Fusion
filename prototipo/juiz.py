from typing import Dict, Any, List
from kernel.evidence import verify_evidence

class Juiz:
    def __init__(self):
        self.historico: List[Dict[str, Any]] = []
    
    def julgar(self, disputa: 'Disputa') -> Dict[str, Any]:
        """Judge a dispute."""
        return {
            'decisao': 'pendente',
            'evidencias_validadas': sum(1 for e in disputa.evidencias.values() for ev in e if verify_evidence(ev))
        }
    
    def registrar(self, rodada: Dict[str, Any]) -> None:
        """Register round result."""
        self.historico.append(rodada)
    
    def consenso_alcancado(self) -> bool:
        """Check if consensus reached."""
        if len(self.historico) < 2:
            return False
        return self.historico[-1].get('status') == 'consenso' and self.historico[-2].get('status') == 'consenso'
