#!/usr/bin/env python3
"""Área de chaves e acessos do FUSION: conferência sem vazamento.

Este programa diz somente presente ou faltando para cada chave,
pelo nome exato do segredo. O valor da chave nunca é impresso,
nunca é gravado e nunca sai daqui.

Uso:
  python3 configuracao.py           confere presença, sem chamar ninguém
  python3 configuracao.py --testar  faz uma chamada mínima por fornecedor
                                    presente, para provar o caminho
"""

import argparse
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "adaptadores"))

CHAVES = [
    ("Claude (Anthropic)", "ANTHROPIC_API_KEY"),
    ("Gemini (Google)", "GEMINI_API_KEY"),
]


def estado_das_chaves(ambiente: dict | None = None) -> list[dict]:
    ambiente = os.environ if ambiente is None else ambiente
    return [
        {"fornecedor": nome, "segredo": segredo, "presente": bool(ambiente.get(segredo))}
        for nome, segredo in CHAVES
    ]


def testar_fornecedor(segredo: str, transporte_claude=None, transporte_gemini=None) -> str:
    """Chamada mínima de prova. Só roda quando o dono pede --testar."""
    if segredo == "ANTHROPIC_API_KEY":
        import claude_api

        agente = claude_api.AgenteClaude(transporte=transporte_claude)
        agente.atacar({"texto": "prova de caminho da área de chaves e acessos"})
        return "Claude respondeu"
    if segredo == "GEMINI_API_KEY":
        import gemini_api

        agente = gemini_api.AgenteGemini(transporte=transporte_gemini)
        agente.interpelar({"ideia": "prova de caminho"}, {"fatias": []})
        return "Gemini respondeu"
    return "fornecedor desconhecido"


def main() -> int:
    parser = argparse.ArgumentParser(description="Área de chaves e acessos do FUSION")
    parser.add_argument("--testar", action="store_true", help="faz uma chamada mínima por fornecedor presente")
    args = parser.parse_args()

    estado = estado_das_chaves()
    for item in estado:
        situacao = "presente" if item["presente"] else "faltando"
        print(f"{item['fornecedor']}: segredo {item['segredo']} {situacao}")
    print("Muse: sem chave, trabalha pela ponte de estado")

    if args.testar:
        for item in estado:
            if item["presente"]:
                print(testar_fornecedor(item["segredo"]))

    faltando = [item for item in estado if not item["presente"]]
    if faltando:
        nomes = ", ".join(item["segredo"] for item in faltando)
        print(f"Interligação real aguardando: falta {nomes} nos segredos do repositório.")
        return 1
    print("Interligação real pronta: as duas chaves estão presentes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
