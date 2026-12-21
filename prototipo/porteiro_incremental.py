"""
Porteiro — escrita incremental, checkpoint (ponto de salvamento) e evento de fechamento.
Biblioteca padrão somente. Dono único do estado e da escrita em disco.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


def _sha256_bytes(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


class PorteiroIncremental:
    """
    Centraliza 100% da escrita e do estado do pacote.
    - Gravação atômica (arquivo temporário + os.replace) de cada arquivo assim que fica pronto.
    - Checkpoint incremental (ponto_de_salvamento.json) atualizado a cada gravação.
    - Evento imediato (callbacks inscritos) no instante em que todos os arquivos esperados estão gravados.
    """

    def __init__(self, raiz_pacote: Path, rodada_id: str, arquivos_esperados: List[str]):
        self.raiz_pacote = Path(raiz_pacote)
        self.rodada_id = rodada_id
        self.arquivos_esperados = list(dict.fromkeys(arquivos_esperados))
        self.dir_saida = self.raiz_pacote / rodada_id
        self.arquivo_estado = self.dir_saida / ".ponto_de_salvamento.json"
        self.arquivo_fechamento = self.dir_saida / ".fechamento_rodada.json"

        self._lock = threading.RLock()
        self._listeners_fechamento: List[Callable[[Dict[str, Any]], None]] = []
        self._fechamento_disparado = False
        self._evento_fechado = threading.Event()

        self.dir_saida.mkdir(parents=True, exist_ok=True)
        self._estado = self._carregar_estado_inicial()

    def _carregar_estado_inicial(self) -> Dict[str, Any]:
        if self.arquivo_estado.exists():
            try:
                dados = json.loads(self.arquivo_estado.read_text(encoding="utf-8"))
                if dados.get("rodada_id") == self.rodada_id:
                    return dados
            except (json.JSONDecodeError, OSError):
                pass
        return {
            "rodada_id": self.rodada_id,
            "arquivos_esperados": self.arquivos_esperados,
            "arquivos_gravados": {},
            "etapas_concluidas": [],
            "fechada": False,
            "fechada_em": None,
            "atualizado_em": time.time(),
        }

    def _escrever_atomico(self, destino: Path, conteudo: bytes) -> None:
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_name(f".{destino.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        with open(tmp, "wb") as f:
            f.write(conteudo)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, destino)

    def _persistir_estado(self) -> None:
        self._estado["atualizado_em"] = time.time()
        payload = json.dumps(self._estado, indent=2, ensure_ascii=False).encode("utf-8")
        self._escrever_atomico(self.arquivo_estado, payload)

    def registrar_fechamento(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Inscreve o fechamento da rodada para disparar por evento assim que a gravação concluir."""
        with self._lock:
            self._listeners_fechamento.append(callback)

    def ja_gravado(self, nome_relativo: str) -> bool:
        with self._lock:
            info = self._estado["arquivos_gravados"].get(nome_relativo)
            if not info:
                return False
            caminho = self.dir_saida / nome_relativo
            return caminho.exists()

    def gravar_arquivo(self, nome_relativo: str, conteudo: str, modelo_usado: str, duracao_s: float) -> Dict[str, Any]:
        """Grava imediatamente um arquivo construído e atualiza o ponto de salvamento."""
        return self.gravar_binario(
            nome_relativo, conteudo.encode("utf-8"), modelo_usado, duracao_s)

    def gravar_binario(self, nome_relativo: str, dados: bytes, modelo_usado: str, duracao_s: float) -> Dict[str, Any]:
        """Grava bytes com o mesmo registro de estado da escrita de texto."""
        digest = _sha256_bytes(dados)
        destino = self.dir_saida / nome_relativo

        with self._lock:
            self._escrever_atomico(destino, dados)
            registro = {
                "caminho": str(destino),
                "sha256": digest,
                "bytes": len(dados),
                "modelo": modelo_usado,
                "duracao_s": round(duracao_s, 4),
                "gravado_em": time.time(),
            }
            self._estado["arquivos_gravados"][nome_relativo] = registro
            self._persistir_estado()

            self._verificar_e_disparar_fechamento()
            return dict(registro)

    def marcar_etapa(self, etapa: str) -> None:
        with self._lock:
            if etapa not in self._estado["etapas_concluidas"]:
                self._estado["etapas_concluidas"].append(etapa)
                self._persistir_estado()

    def estado_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self._estado))

    def pendentes(self) -> List[str]:
        with self._lock:
            return [a for a in self.arquivos_esperados if not self.ja_gravado(a)]

    def aguardar_fechamento(self, timeout_s: float) -> bool:
        return self._evento_fechado.wait(timeout=timeout_s)

    def _verificar_e_disparar_fechamento(self) -> None:
        if self._fechamento_disparado:
            return
        if all(a in self._estado["arquivos_gravados"] for a in self.arquivos_esperados):
            self._fechamento_disparado = True
            self._estado["fechada"] = True
            self._estado["fechada_em"] = time.time()
            self._persistir_estado()

            recibo = {
                "rodada_id": self.rodada_id,
                "total_arquivos": len(self.arquivos_esperados),
                "arquivos": dict(self._estado["arquivos_gravados"]),
                "fechada_em": self._estado["fechada_em"],
            }
            self._escrever_atomico(
                self.arquivo_fechamento,
                json.dumps(recibo, indent=2, ensure_ascii=False).encode("utf-8"),
            )
            self._evento_fechado.set()
            listeners = list(self._listeners_fechamento)
            for cb in listeners:
                cb(recibo)
