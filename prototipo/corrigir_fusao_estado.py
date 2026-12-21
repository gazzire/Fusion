"""
Correção da Falha 1 (PR #28): fusão determinística e válida de estado.json.
Biblioteca padrão somente.

- Une os campos de semente-001 e main sem perder `reapreciacoes` nem `papel_obrigatorio_desde`.
- Garante `cabeca_base_zero_cartao` igual à cabeça da subida.
- Escreve JSON estrito e válido (allow_nan=False) de forma atômica (.tmp + os.replace).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict


def carregar_json_estrito(path: Path) -> Dict[str, Any]:
    dados = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(dados, dict):
        raise ValueError(f"{path} deve conter um objeto JSON no topo.")
    return dados


def fundir_estados(
    estado_semente: Dict[str, Any],
    estado_main: Dict[str, Any],
    cabeca_subida: str,
) -> Dict[str, Any]:
    """
    Regras de fusão:
    - Base: campos de `estado_semente` (estado mais novo do ramo de trabalho).
    - Preserva obrigatoriamente de `estado_main` (quando presentes):
      `reapreciacoes` e `papel_obrigatorio_desde`, além de qualquer campo exclusivo de main.
    - Define `cabeca_base_zero_cartao` para `cabeca_subida`.
    """
    cabeca = str(cabeca_subida or "").strip()
    if not cabeca:
        raise ValueError("cabeca_subida obrigatória e não vazia.")

    fundido: Dict[str, Any] = dict(estado_main)
    fundido.update(estado_semente)

    for campo_main in ("reapreciacoes", "papel_obrigatorio_desde"):
        if campo_main in estado_main:
            fundido[campo_main] = estado_main[campo_main]

    fundido["cabeca_base_zero_cartao"] = cabeca
    return fundido


def salvar_json_atomico(path: Path, payload: Dict[str, Any]) -> None:
    texto = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    # Valida releitura imediata antes de substituir o destino
    json.loads(texto)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, path)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print("Uso: python corrigir_fusao_estado.py <estado_semente.json> <estado_main.json> <cabeca_sha> <saida.json>")
        raise SystemExit(1)
    est_sem = carregar_json_estrito(Path(sys.argv[1]))
    est_main = carregar_json_estrito(Path(sys.argv[2]))
    resultado = fundir_estados(est_sem, est_main, sys.argv[3])
    salvar_json_atomico(Path(sys.argv[4]), resultado)
    print(f"[OK] Estado fundido salvo em {sys.argv[4]} (cabeca_base_zero_cartao={sys.argv[3]}).")
