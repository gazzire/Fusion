"""
Correção da Falha 2 (PR #28): garantir papel conferível na entrada do ponto de salvamento
(commit 172a90b, ator governanta-github) em prototipo/rodadas/registro-escritas.jsonl.
Biblioteca padrão somente.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List


def ler_jsonl(path: Path) -> List[Dict[str, Any]]:
    linhas: List[Dict[str, Any]] = []
    for idx, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        limpa = raw.strip()
        if not limpa:
            continue
        obj = json.loads(limpa)
        if not isinstance(obj, dict):
            raise ValueError(f"Linha {idx} de {path} não é objeto JSON.")
        linhas.append(obj)
    return linhas


def garantir_papel_ponto_salvamento(
    entradas: List[Dict[str, Any]],
    *,
    commit_alvo: str = "172a90b",
    ator_alvo: str = "governanta-github",
    papel_padrao: str = "ciclo",
) -> tuple[List[Dict[str, Any]], int]:
    """
    Percorre as entradas do registro-escritas.jsonl.
    Quando encontra a entrada do ponto de salvamento (commit 172a90b / ator governanta-github)
    sem `papel`, preenche `papel` conferível.
    Retorna (entradas_atualizadas, quantidade_atualizada).
    """
    atualizadas: List[Dict[str, Any]] = []
    corrigidas = 0

    for item in entradas:
        copia = dict(item)
        eh_ponto = (
            str(copia.get("commit", "")).startswith(commit_alvo)
            or str(copia.get("ator", "")).strip() == ator_alvo
        )
        if eh_ponto and not str(copia.get("papel") or "").strip():
            copia["papel"] = papel_padrao
            corrigidas += 1
        atualizadas.append(copia)

    return atualizadas, corrigidas


PAPEIS_CONFERIVEIS = ("dono", "ciclo", "reparo")


def contar_com_papel(entradas: List[Dict[str, Any]]) -> int:
    return sum(1 for item in entradas if str(item.get("papel") or "").strip())


def contar_classificadas(entradas: List[Dict[str, Any]]) -> int:
    """Entradas classificadas: com papel conferível ou sem papel (transição
    histórica legível). Papel fora do conjunto conferível não classifica."""
    total = 0
    for item in entradas:
        papel = str(item.get("papel") or "").strip()
        if not papel or papel in PAPEIS_CONFERIVEIS:
            total += 1
    return total


def salvar_jsonl_atomico(path: Path, entradas: List[Dict[str, Any]]) -> None:
    linhas = [json.dumps(e, ensure_ascii=False, allow_nan=False) for e in entradas]
    texto = "\n".join(linhas) + ("\n" if linhas else "")
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python reparar_registro_papel.py <prototipo/rodadas/registro-escritas.jsonl>")
        raise SystemExit(1)
    alvo = Path(sys.argv[1])
    itens = ler_jsonl(alvo)
    atualizados, n = garantir_papel_ponto_salvamento(itens)
    classificadas = contar_classificadas(atualizados)
    if classificadas != len(atualizados):
        raise SystemExit(
            f"[FALHA] Contagem ainda divergente após reparo: classificadas={classificadas} != total={len(atualizados)}"
        )
    salvar_jsonl_atomico(alvo, atualizados)
    print(f"[OK] {n} entrada(s) atualizada(s). Contagem fechada: {classificadas}/{len(atualizados)} classificadas, {contar_com_papel(atualizados)} com papel.")
