"""
Preparação compartilhada do juiz em conteúdo portátil.
- Chave determinística: <nome>:<sha256_prefixo>
- Campo de integridade declarando o algoritmo: integrity_sha256
- Proíbe veredito e caminhos absolutos/temporários.
- Ajudante para materializar localmente em qualquer máquina.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List


def _validar_caminho_relativo(caminho: str) -> str:
    limpo = str(caminho).replace("\\", "/").strip()
    if (
        not limpo
        or limpo.startswith("/")
        or (len(limpo) >= 2 and limpo[1] == ":")
        or ".." in PurePosixPath(limpo).parts
    ):
        raise ValueError(f"Caminho inválido ou não portátil na preparação: {caminho!r}")
    return str(PurePosixPath(limpo))


def _validar_conteudo_portatil(arquivos: Dict[str, bytes]) -> Dict[str, str]:
    if not isinstance(arquivos, dict) or not arquivos:
        raise ValueError("Preparação deve conter ao menos um arquivo portátil.")
    if "veredito" in arquivos:
        raise ValueError("Preparação compartilhada nunca pode carregar veredito.")

    codificado: Dict[str, str] = {}
    for rel, raw in sorted(arquivos.items()):
        rel_norm = _validar_caminho_relativo(rel)
        if not isinstance(raw, (bytes, bytearray)):
            raise TypeError(f"Conteúdo de '{rel_norm}' deve ser bytes.")
        codificado[rel_norm] = base64.b64encode(bytes(raw)).decode("ascii")
    return codificado


def _digest_sha256(payload: Dict[str, Any]) -> str:
    canonical = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def criar_preparacao(nome: str, arquivos: Dict[str, bytes]) -> Dict[str, Any]:
    """Cria o pacote portátil de preparação com chave determinística e integrity_sha256."""
    nome_limpo = str(nome or "").strip()
    if not nome_limpo or "/" in nome_limpo or "\\" in nome_limpo or ":" in nome_limpo:
        raise ValueError(f"Nome de preparação inválido: {nome!r}")

    arquivos_b64 = _validar_conteudo_portatil(arquivos)
    conteudo_digest = _digest_sha256({"nome": nome_limpo, "arquivos_b64": arquivos_b64})
    chave = f"{nome_limpo}:{conteudo_digest[:16]}"

    nucleo = {
        "key": chave,
        "nome": nome_limpo,
        "arquivos_b64": arquivos_b64,
    }
    return {
        **nucleo,
        "integrity_sha256": _digest_sha256(nucleo),
    }


def validar_preparacao(pacote: Dict[str, Any], chave_esperada: str | None = None) -> Dict[str, Any]:
    """Confere estrutura, ausência de veredito, chave e integridade SHA-256."""
    if not isinstance(pacote, dict):
        raise ValueError("Preparação inválida: esperado dict.")
    if "veredito" in pacote:
        raise ValueError("Recusa fechada: preparação contém campo 'veredito'.")

    esperado = pacote.get("integrity_sha256")
    if not isinstance(esperado, str) or not esperado:
        raise RuntimeError("Recusa fechada: preparação sem 'integrity_sha256'.")

    chave = pacote.get("key")
    nome = pacote.get("nome")
    arquivos_b64 = pacote.get("arquivos_b64")
    if not isinstance(chave, str) or not isinstance(nome, str) or not isinstance(arquivos_b64, dict):
        raise RuntimeError("Recusa fechada: estrutura de preparação corrompida.")

    if chave_esperada is not None and chave != chave_esperada:
        raise RuntimeError(f"Recusa fechada: chave divergente (esperada={chave_esperada!r}, salva={chave!r}).")

    nucleo = {"key": chave, "nome": nome, "arquivos_b64": arquivos_b64}
    atual = _digest_sha256(nucleo)
    if atual != esperado:
        raise RuntimeError("Recusa fechada: impressão integrity_sha256 divergente (adulteração detectada).")

    conteudo_digest = _digest_sha256({"nome": nome, "arquivos_b64": arquivos_b64})
    chave_recalculada = f"{nome}:{conteudo_digest[:16]}"
    if chave != chave_recalculada:
        raise RuntimeError("Recusa fechada: chave não corresponde ao conteúdo da preparação.")

    return pacote


def materializar_preparacao(
    pacote: Dict[str, Any],
    destino: Path,
    chave_esperada: str | None = None,
) -> List[Path]:
    """Valida a preparação portátil e grava os arquivos localmente no destino."""
    validado = validar_preparacao(pacote, chave_esperada=chave_esperada)
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)

    criados: List[Path] = []
    for rel, b64 in validado["arquivos_b64"].items():
        rel_norm = _validar_caminho_relativo(rel)
        alvo = destino / rel_norm
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(base64.b64decode(b64.encode("ascii")))
        criados.append(alvo)
    return criados
