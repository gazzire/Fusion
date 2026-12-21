"""Escopo positivo declarado por pacote da FUSION.

Biblioteca padrao somente. Cada pacote declara, antes da construcao, a lista
de arquivos e padroes permitidos. A conferencia recusa qualquer arquivo fora
do declarado, nomeando o arquivo recusado. Escopo vazio ou ausente recusa
tudo com o motivo escopo_nao_declarado: sem declaracao, nada esta permitido.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from typing import Any, Iterable, Sequence

MOTIVO_ESCOPO_NAO_DECLARADO = "escopo_nao_declarado"
MOTIVO_ARQUIVO_FORA_DO_ESCOPO = "arquivo_fora_do_escopo"
MOTIVO_CAMINHO_INVALIDO = "caminho_invalido"
MOTIVO_PACOTE_NAO_DECLARADO = "pacote_nao_declarado"

_UNIDADE = re.compile(r"^[A-Za-z]:")


class RecusaEscopo(Exception):
    """Recusa nomeada do escopo. Carrega o motivo e, quando houver, o arquivo."""

    def __init__(self, motivo: str, arquivo: str | None = None, detalhe: str = "") -> None:
        self.motivo = motivo
        self.arquivo = arquivo
        mensagem = motivo
        if arquivo:
            mensagem = f"{motivo}: {arquivo}"
        if detalhe:
            mensagem = f"{mensagem} ({detalhe})"
        super().__init__(mensagem)


@dataclass(frozen=True)
class EscopoDeclarado:
    """Escopo de um pacote, declarado antes da construcao."""

    pacote: str
    permitidos: tuple[str, ...]
    declarado_em: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


def _normalizar(caminho: Any) -> str:
    """Normaliza para caminho relativo posix. Recusa absoluto e subida de pasta."""
    if not isinstance(caminho, str) or not caminho.strip():
        raise RecusaEscopo(MOTIVO_CAMINHO_INVALIDO, detalhe="caminho deve ser texto nao vazio")
    texto = caminho.strip().replace("\\", "/")
    if texto.startswith("/") or _UNIDADE.match(texto):
        raise RecusaEscopo(MOTIVO_CAMINHO_INVALIDO, arquivo=caminho, detalhe="caminho absoluto recusado")
    partes = [parte for parte in texto.split("/") if parte not in ("", ".")]
    if any(parte == ".." for parte in partes):
        raise RecusaEscopo(MOTIVO_CAMINHO_INVALIDO, arquivo=caminho, detalhe="subida de pasta recusada")
    if not partes:
        raise RecusaEscopo(MOTIVO_CAMINHO_INVALIDO, arquivo=caminho, detalhe="caminho cobre a raiz")
    return "/".join(partes)


def declarar_escopo(pacote: Any, permitidos: Any) -> EscopoDeclarado:
    """Declara o escopo do pacote antes da construcao.

    Lista vazia, ausente ou sem nenhum padrao valido recusa com o motivo
    escopo_nao_declarado. Padroes repetidos sao unidos sem duplicar.
    """
    if not isinstance(pacote, str) or not pacote.strip():
        raise RecusaEscopo(MOTIVO_PACOTE_NAO_DECLARADO, detalhe="pacote deve ser texto nao vazio")
    if permitidos is None or isinstance(permitidos, (str, bytes)):
        raise RecusaEscopo(
            MOTIVO_ESCOPO_NAO_DECLARADO,
            detalhe="permitidos deve ser a lista de arquivos e padroes declarada antes da construcao",
        )
    try:
        itens = list(permitidos)
    except TypeError as exc:
        raise RecusaEscopo(MOTIVO_ESCOPO_NAO_DECLARADO, detalhe="permitidos nao e lista") from exc
    normalizados: list[str] = []
    vistos: set[str] = set()
    for item in itens:
        norm = _normalizar(item)
        if norm not in vistos:
            vistos.add(norm)
            normalizados.append(norm)
    if not normalizados:
        raise RecusaEscopo(
            MOTIVO_ESCOPO_NAO_DECLARADO,
            detalhe="lista de permitidos vazia: sem declaracao, nenhum arquivo esta permitido",
        )
    return EscopoDeclarado(pacote=pacote.strip(), permitidos=tuple(normalizados))


def _exigir_escopo(escopo: Any) -> EscopoDeclarado:
    if escopo is None:
        raise RecusaEscopo(MOTIVO_ESCOPO_NAO_DECLARADO, detalhe="nenhum escopo foi declarado")
    if isinstance(escopo, EscopoDeclarado):
        if not escopo.permitidos:
            raise RecusaEscopo(MOTIVO_ESCOPO_NAO_DECLARADO, detalhe="escopo declarado sem permitidos")
        return escopo
    if isinstance(escopo, dict):
        return declarar_escopo(escopo.get("pacote", "pacote"), escopo.get("permitidos"))
    if isinstance(escopo, (list, tuple)):
        return declarar_escopo("pacote", list(escopo))
    raise RecusaEscopo(MOTIVO_ESCOPO_NAO_DECLARADO, detalhe="escopo em formato nao reconhecido")


def _casa(partes_padrao: list[str], partes_caminho: list[str]) -> bool:
    """Casa padrao com caminho por segmento. O curinga de segmento nao atravessa pasta."""
    if not partes_padrao:
        return not partes_caminho
    padrao = partes_padrao[0]
    if padrao == "**":
        return any(
            _casa(partes_padrao[1:], partes_caminho[i:])
            for i in range(len(partes_caminho) + 1)
        )
    if not partes_caminho or not fnmatchcase(partes_caminho[0], padrao):
        return False
    return _casa(partes_padrao[1:], partes_caminho[1:])


def arquivo_permitido(escopo: Any, arquivo: Any) -> bool:
    """Verdadeiro somente se o arquivo estiver coberto pelo escopo declarado."""
    declarado = _exigir_escopo(escopo)
    norm = _normalizar(arquivo)
    partes = norm.split("/")
    return any(_casa(padrao.split("/"), partes) for padrao in declarado.permitidos)


def conferir_arquivo(escopo: Any, arquivo: Any) -> str:
    """Confere um arquivo. Fora do escopo, recusa nomeando o arquivo."""
    declarado = _exigir_escopo(escopo)
    norm = _normalizar(arquivo)
    if not arquivo_permitido(declarado, norm):
        raise RecusaEscopo(
            MOTIVO_ARQUIVO_FORA_DO_ESCOPO,
            arquivo=norm,
            detalhe=f"pacote {declarado.pacote}: arquivo nao consta do escopo declarado antes da construcao",
        )
    return norm


def conferir_arquivos(escopo: Any, arquivos: Iterable[Any]) -> list[str]:
    """Confere cada arquivo contra o escopo declarado.

    Devolve os caminhos normalizados quando todos estao permitidos. O primeiro
    arquivo fora do escopo recusa a conferencia inteira, nomeado na recusa.
    Escopo vazio ou ausente recusa tudo com escopo_nao_declarado.
    """
    declarado = _exigir_escopo(escopo)
    if arquivos is None or isinstance(arquivos, (str, bytes)):
        raise RecusaEscopo(MOTIVO_CAMINHO_INVALIDO, detalhe="arquivos deve ser lista de caminhos")
    conferidos: list[str] = []
    for arquivo in arquivos:
        conferidos.append(conferir_arquivo(declarado, arquivo))
    return conferidos


def arquivos_fora_do_escopo(escopo: Any, arquivos: Sequence[Any]) -> list[str]:
    """Lista os arquivos fora do escopo, sem recusar. Escopo vazio lista todos."""
    if escopo is None or (isinstance(escopo, EscopoDeclarado) and not escopo.permitidos):
        return [_normalizar(a) for a in arquivos]
    try:
        declarado = _exigir_escopo(escopo)
    except RecusaEscopo as exc:
        if exc.motivo == MOTIVO_ESCOPO_NAO_DECLARADO:
            return [_normalizar(a) for a in arquivos]
        raise
    return [norm for a in arquivos if not arquivo_permitido(declarado, (norm := _normalizar(a)))]
