"""Fecha o ciclo sem esperar a vigia: depois do ataque, diz se ha pacote novo a construir.

Sai com a decisao em texto: "construir" ou o motivo de nao construir. Nunca manda
construir de novo um pacote que ja tem resultado: isso criaria um laco."""
from __future__ import annotations

import json
from pathlib import Path

PREFIXOS = ("resultado-governanta-", "resultado-muse-")


def _ler(caminho):
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def decidir(raiz):
    raiz = Path(raiz)
    pasta = raiz / "prototipo/rodadas"
    estado = _ler(pasta / "estado.json")
    tarefa = _ler(pasta / "pacote-muse.json").get("tarefa")
    limite = (_ler(raiz / "prototipo/sementes/semente-001-fusion.json")
              .get("variaveis") or {}).get("max_rodadas")
    if estado.get("estado") != "aguardando_correcao_muse":
        return "parado: estado %s" % estado.get("estado")
    if not isinstance(tarefa, str) or not tarefa.strip():
        return "parado: pacote sem tarefa"
    if isinstance(limite, int) and isinstance(estado.get("rodadas"), int) \
            and estado["rodadas"] >= limite:
        return "parado: teto de %d rodadas" % limite
    if any((pasta / ("%s%s.json" % (p, tarefa))).exists() for p in PREFIXOS):
        return "parado: pacote %s ja tem resultado" % tarefa
    return "construir"


if __name__ == "__main__":
    print(decidir(Path(__file__).resolve().parents[1]))
