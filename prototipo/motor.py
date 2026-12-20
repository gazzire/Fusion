import json
from typing import Dict, Any, Optional
from prototipo.biblioteca import Biblioteca
from prototipo.disputas import Disputa
from prototipo.juiz import Juiz

def carregar_semente(caminho: str) -> Dict[str, Any]:
    """Load seed from file."""
    with open(caminho, 'r') as f:
        return json.load(f)

def _validar_semente(semente: Dict[str, Any]) -> bool:
    """Validate seed structure."""
    required = ['ideia', 'invariantes', 'criterio_pronto']
    return all(k in semente for k in required)

def _preparar_ambiente(semente: Dict[str, Any]) -> Dict[str, Any]:
    """Prepare environment for round."""
    return {
        'biblioteca': Biblioteca(semente.get('caminho_biblioteca', 'dados/biblioteca.json')),
        'disputas': Disputa(),
        'juiz': Juiz()
    }

def _executar_rodada(ambiente: Dict[str, Any], rodada: int) -> Dict[str, Any]:
    """Execute a single round."""
    return {'rodada': rodada, 'status': 'executada'}

def rodar(semente: Dict[str, Any], max_rodadas: int = 100) -> Dict[str, Any]:
    """Run the fusion process."""
    if not _validar_semente(semente):
        raise ValueError("Semente invalida: faltam campos obrigatorios (ideia, invariantes, criterio_pronto)")
    ambiente = _preparar_ambiente(semente)
    resultados = []
    for i in range(max_rodadas):
        resultado = _executar_rodada(ambiente, i + 1)
        resultados.append(resultado)
        if _verificar_parada(resultado, semente):
            break
    return {'resultados': resultados, 'rodadas': len(resultados)}

def _verificar_parada(resultado: Dict[str, Any], semente: Dict[str, Any]) -> bool:
    """Check stopping criteria."""
    return resultado.get('status') == 'consenso'

def main() -> int:
    """Main entry point."""
    import sys
    if len(sys.argv) < 2:
        print("Uso: motor.py <semente.json>")
        return 1
    semente = carregar_semente(sys.argv[1])
    resultado = rodar(semente)
    print(json.dumps(resultado, indent=2))
    return 0

if __name__ == '__main__':
    exit(main())
