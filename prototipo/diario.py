#!/usr/bin/env python3
"""Diario de rodada do FUSION (fatia 1 da rodada 002).

Cada chamada a um papel do trio fica gravada no diario com a
chave da etapa e da entrada. Na retomada, o motor le o diario e
reaproveita o resultado gravado, sem chamar nem cobrar o papel
de novo. E isso que fecha a falha quatro da rodada 001: a ponte
de quem executa nao entra mais em laco pagando os outros papeis
a cada retomada.

O diario e um arquivo de linhas em JSON, somente acrescentavel:
linha gravada nunca e reescrita.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def chave_da_etapa(etapa: str, entrada) -> str:
    material = json.dumps(
        {"etapa": etapa, "entrada": entrada},
        ensure_ascii=False,
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


class DiarioRodada:
    def __init__(self, pasta_rodadas: Path):
        self.caminho = Path(pasta_rodadas) / "diario.jsonl"
        self._registros: dict[str, dict] = {}
        if self.caminho.exists():
            for linha in self.caminho.read_text(encoding="utf-8").splitlines():
                linha = linha.strip()
                if not linha:
                    continue
                registro = json.loads(linha)
                self._registros[registro["chave"]] = registro

    def buscar(self, etapa: str, entrada):
        registro = self._registros.get(chave_da_etapa(etapa, entrada))
        return None if registro is None else registro["resultado"]

    def registrar(self, etapa: str, entrada, resultado) -> None:
        chave = chave_da_etapa(etapa, entrada)
        if chave in self._registros:
            return
        registro = {
            "chave": chave,
            "etapa": etapa,
            "resultado": resultado,
            "gravado_em": datetime.now(timezone.utc).isoformat(),
        }
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with self.caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        self._registros[chave] = registro

    def chamada(self, etapa: str, entrada, funcao):
        """Reaproveita o resultado gravado ou executa e grava."""
        gravado = self.buscar(etapa, entrada)
        if gravado is not None:
            return gravado
        resultado = funcao()
        self.registrar(etapa, entrada, resultado)
        return resultado
