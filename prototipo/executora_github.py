#!/usr/bin/env python3
# prototipo/executora_github.py
# FUSION | Executora do GitHub (exemplo de import do kernel)

import sys
from pathlib import Path

# Exemplo de como importar do kernel (linha 40 do original)
sys.path.insert(0, str(Path(__file__).parent.parent / "kernel"))

from evidence import coletar_simbolos, impressao_simbolo, verificar_evidencia


def main():
    print("Executora GitHub - import do kernel OK")
    
    # Teste rápido
    test_file = Path(__file__).parent / "biblioteca.py"
    simbolos = coletar_simbolos(str(test_file))
    for s in simbolos[:3]:
        print(f"  {s.qualificador} -> {impressao_simbolo(s)[:16]}...")

if __name__ == "__main__":
    main()
