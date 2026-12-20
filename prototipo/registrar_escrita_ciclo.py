import json
import os
from datetime import datetime
from typing import Dict, Any, List

class RegistrarEscritaCiclo:
    def __init__(self, caminho_registro: str = "prototipo/rodadas/registro_escrita.json"):
        self.caminho_registro = caminho_registro
        self._garantir_diretorio()
    
    def _garantir_diretorio(self) -> None:
        os.makedirs(os.path.dirname(self.caminho_registro), exist_ok=True)
    
    def registrar(self, tarefa: str, arquivos: List[str], diff: str) -> None:
        """Registra escrita no ciclo."""
        registro = {
            'tarefa': tarefa,
            'timestamp': datetime.now().isoformat(),
            'arquivos': arquivos,
            'diff_resumo': diff[:500] if diff else ''
        }
        registros = self._carregar()
        registros.append(registro)
        self._salvar(registros)
    
    def _carregar(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.caminho_registro):
            with open(self.caminho_registro, 'r') as f:
                return json.load(f)
        return []
    
    def _salvar(self, registros: List[Dict[str, Any]]) -> None:
        with open(self.caminho_registro, 'w') as f:
            json.dump(registros, f, indent=2, ensure_ascii=False)
    
    def conferir_escrita(self, tarefa: str, arquivo: str) -> bool:
        """Confere se arquivo foi escrito na tarefa."""
        registros = self._carregar()
        for reg in registros:
            if reg['tarefa'] == tarefa and arquivo in reg['arquivos']:
                return True
        return False
