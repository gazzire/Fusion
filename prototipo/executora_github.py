import json
import os
import subprocess
from typing import Dict, Any, Optional

class ExecutoraGitHub:
    def __init__(self, repo: str, token: Optional[str] = None):
        self.repo = repo
        self.token = token or os.environ.get('GITHUB_TOKEN')
    
    def gravar_resultado_e_registrar(self, tarefa: str, resultado: Dict[str, Any]) -> bool:
        """Grava resultado e registra - E36: verifica resultado['tarefa'] == tarefa."""
        if resultado.get('tarefa') != tarefa:
            raise ValueError(f"Tarefa no resultado ({resultado.get('tarefa')}) difere da esperada ({tarefa})")
        caminho = f"prototipo/rodadas/resultado-muse-{tarefa}.json"
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, 'w') as f:
            json.dump(resultado, f, indent=2, ensure_ascii=False)
        return True
    
    def empurrar(self, branch: str, mensagem: str) -> bool:
        """Push to GitHub."""
        try:
            subprocess.run(['git', 'add', '.'], check=True)
            subprocess.run(['git', 'commit', '-m', mensagem], check=True)
            subprocess.run(['git', 'push', 'origin', branch], check=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    def pacote_pendente(self, tarefa: str) -> Optional[Dict[str, Any]]:
        """Check for pending package - resolves by filename."""
        caminho = f"prototipo/rodadas/pacote-{tarefa}.json"
        if os.path.exists(caminho):
            with open(caminho, 'r') as f:
                return json.load(f)
        return None
