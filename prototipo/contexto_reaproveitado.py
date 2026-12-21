"""Item 5: contexto reaproveitado.

Plano, fichas e resultados de testes reaproveitados entre tentativas,
chaveados pela impressao digital (sha256) do arquivo. Nada provado e
reconstruido: impressao igual devolve o registro; impressao diferente
recusa o reaproveitamento com motivo nomeado.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def impressao(conteudo):
    if isinstance(conteudo, str):
        conteudo = conteudo.encode("utf-8")
    return hashlib.sha256(conteudo).hexdigest()


class CofreDeContexto:
    """Guarda registros provados por impressao do arquivo de origem."""

    def __init__(self, caminho=None):
        self.caminho = Path(caminho) if caminho else None
        self._registros = {}
        if self.caminho and self.caminho.exists():
            self._registros = json.loads(self.caminho.read_text(encoding="utf-8"))

    def _persistir(self):
        if self.caminho:
            self.caminho.write_text(
                json.dumps(self._registros, ensure_ascii=False, sort_keys=True),
                encoding="utf-8",
            )

    def guardar(self, tipo, arquivo, conteudo, registro):
        chave = f"{tipo}:{arquivo}"
        self._registros[chave] = {
            "impressao": impressao(conteudo),
            "registro": registro,
        }
        self._persistir()

    def reaproveitar(self, tipo, arquivo, conteudo):
        """(registro ou None, motivo). Reaproveita so com impressao igual."""
        chave = f"{tipo}:{arquivo}"
        guardado = self._registros.get(chave)
        if guardado is None:
            return None, "sem_registro_guardado"
        if guardado["impressao"] != impressao(conteudo):
            return None, "impressao_diferente_reconstruir"
        return guardado["registro"], "reaproveitado_por_impressao_igual"
