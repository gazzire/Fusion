# -*- coding: utf-8 -*-
"""Juiz do FUSION - integração com Auditoria Sentinela."""
import os
import sys
import json
import subprocess
from typing import Any, Dict, Optional


def _sentinela() -> Any:
    """Carrega a Sentinela via FUSION_SENTINELA ou pacote instalado."""
    sentinela_path = os.environ.get('FUSION_SENTINELA')
    if sentinela_path:
        sentinela_path = os.path.abspath(sentinela_path)
        if not os.path.isdir(sentinela_path):
            raise RuntimeError(f'FUSION_SENTINELA não é diretório: {sentinela_path}')
        sys.path.insert(0, sentinela_path)
    
    try:
        import sentinela
        return sentinela
    except ImportError as e:
        raise RuntimeError(
            'Auditoria Sentinela não encontrada. '
            'Defina FUSION_SENTINELA para a pasta que contém sentinela.py '
            'ou instale o pacote.'
        ) from e


def julgar(pacote: Dict[str, Any]) -> Dict[str, Any]:
    """Julga um pacote usando a Sentinela."""
    sentinela = _sentinela()
    resultado = sentinela.auditar(pacote)
    return resultado


def julgar_arquivo(caminho_pacote: str) -> Dict[str, Any]:
    """Julga um pacote a partir de arquivo JSON."""
    with open(caminho_pacote, 'r', encoding='utf-8') as f:
        pacote = json.load(f)
    return julgar(pacote)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('pacote', help='Arquivo JSON do pacote')
    args = parser.parse_args()
    resultado = julgar_arquivo(args.pacote)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
