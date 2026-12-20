# -*- coding: utf-8 -*-
"""Motor de rodadas do FUSION."""
import os
import json
import sys
import subprocess
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict

from prototipo.juiz import julgar


@dataclass
class Veredito:
    """Resultado de uma rodada."""
    limpa: bool
    escapes: List[str]
    detalhes: str


class Motor:
    """Motor que executa rodadas do FUSION."""
    
    def __init__(self, raiz: str):
        self.raiz = os.path.abspath(raiz)
        self.diario_path = os.path.join(self.raiz, 'prototipo', 'rodadas', 'diario.json')
        os.makedirs(os.path.dirname(self.diario_path), exist_ok=True)
        if not os.path.exists(self.diario_path):
            with open(self.diario_path, 'w') as f:
                json.dump([], f)
    
    def _carregar_diario(self) -> List[Dict]:
        with open(self.diario_path, 'r') as f:
            return json.load(f)
    
    def _salvar_diario(self, diario: List[Dict]) -> None:
        with open(self.diario_path, 'w') as f:
            json.dump(diario, f, ensure_ascii=False, indent=2)
    
    def _registrar_passo(self, passo: str, dados: Dict) -> None:
        diario = self._carregar_diario()
        # Evita duplicação
        for entry in diario:
            if entry.get('passo') == passo:
                return
        diario.append({'passo': passo, 'dados': dados})
        self._salvar_diario(diario)
    
    def rodar(self, pacote: Dict[str, Any]) -> Veredito:
        """Executa uma rodada completa."""
        tarefa = pacote.get('tarefa', 'desconhecida')
        
        # Registra início
        self._registrar_passo(f'inicio_{tarefa}', {'pacote': pacote})
        
        try:
            # Chama o juiz (Sentinela)
            resultado = julgar(pacote)
            
            # Analisa resultado
            escapes = resultado.get('escapes', [])
            limpa = len(escapes) == 0
            
            veredito = Veredito(
                limpa=limpa,
                escapes=escapes,
                detalhes=json.dumps(resultado, ensure_ascii=False)
            )
            
            self._registrar_passo(f'fim_{tarefa}', {'veredito': asdict(veredito)})
            return veredito
            
        except Exception as e:
            veredito = Veredito(
                limpa=False,
                escapes=[f'ERRO: {type(e).__name__}: {e}'],
                detalhes=str(e)
            )
            self._registrar_passo(f'erro_{tarefa}', {'erro': str(e)})
            return veredito


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('pacote', help='Arquivo JSON do pacote')
    args = parser.parse_args()
    
    with open(args.pacote, 'r') as f:
        pacote = json.load(f)
    
    motor = Motor('.')
    veredito = motor.rodar(pacote)
    print(json.dumps(asdict(veredito), ensure_ascii=False, indent=2))
