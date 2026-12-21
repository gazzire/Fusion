"""Escopo positivo da FUSION: o pacote declara os arquivos permitidos.

Biblioteca padrão apenas. Recusa fechada: entrada inválida levanta erro
nomeado; escopo vazio nunca significa tudo permitido; normalização nunca
amplia o escopo.
"""
from __future__ import annotations

import re
from datetime import datetime
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

_CURINGAS = set("*?[")
_UNIDADE = re.compile(r"^[A-Za-z]:")


class EscopoErro(Exception):
    """Base de todas as recusas deste módulo."""


class EscopoInvalido(EscopoErro):
    pass


class EscopoVazio(EscopoErro):
    pass


class CriterioAusente(EscopoErro):
    pass


class CaminhoAbsoluto(EscopoErro):
    pass


class SubidaDePasta(EscopoErro):
    pass


class CaminhoInvalido(EscopoErro):
    pass


class PadraoLargo(EscopoErro):
    pass


class CaminhoRepetido(EscopoErro):
    pass


class ForaDaRaiz(EscopoErro):
    pass


class EscopoRetroativo(EscopoErro):
    pass


class MomentoInvalido(EscopoErro):
    pass


def _normalizar(caminho: Any) -> str:
    """Normaliza para forma posix relativa. Recusa o que não for caminho relativo limpo."""
    if not isinstance(caminho, str) or not caminho.strip():
        raise CaminhoInvalido("caminho deve ser texto não vazio")
    c = caminho.strip().replace("\\", "/")
    if c.startswith("/") or _UNIDADE.match(c):
        raise CaminhoAbsoluto(f"caminho absoluto recusado: {caminho}")
    partes = [p for p in c.split("/") if p not in ("", ".")]
    if any(p == ".." for p in partes):
        raise SubidaDePasta(f"subida de pasta recusada: {caminho}")
    if not partes:
        raise PadraoLargo(f"caminho cobre a raiz do repositório: {caminho}")
    return "/".join(partes)


def _validar_padrao(norm: str, original: str) -> None:
    partes = norm.split("/")
    if all(set(p) <= {"*"} for p in partes):
        raise PadraoLargo(f"padrão cobre o repositório inteiro: {original}")
    if set(partes[0]) & _CURINGAS:
        raise PadraoLargo(f"padrão largo: a primeira pasta não pode ter curinga: {original}")
    if partes[-1] == "**":
        raise PadraoLargo(f"padrão termina em ** e cobre pasta inteira: {original}")


def validar_escopo(escopo: Any) -> dict:
    """Valida e devolve o escopo com os caminhos normalizados."""
    if not isinstance(escopo, dict):
        raise EscopoInvalido("escopo deve ser dict")
    desconhecidos = set(escopo) - {"arquivos", "criterio_aceitacao"}
    if desconhecidos:
        raise EscopoInvalido(f"campos desconhecidos no escopo: {sorted(desconhecidos)}")
    arquivos = escopo.get("arquivos")
    if not isinstance(arquivos, list):
        raise EscopoInvalido("escopo['arquivos'] deve ser lista")
    if not arquivos:
        raise EscopoVazio("lista de arquivos permitidos vazia: escopo vazio nunca permite tudo")
    criterio = escopo.get("criterio_aceitacao")
    if not isinstance(criterio, str) or not criterio.strip():
        raise CriterioAusente("critério de aceitação ausente ou vazio")
    vistos: set[str] = set()
    normalizados = []
    for original in arquivos:
        norm = _normalizar(original)
        _validar_padrao(norm, str(original))
        if norm in vistos:
            raise CaminhoRepetido(f"caminho repetido: {original}")
        vistos.add(norm)
        normalizados.append(norm)
    return {"arquivos": normalizados, "criterio_aceitacao": criterio.strip()}


def _casa(partes_padrao: list[str], partes_caminho: list[str]) -> bool:
    if not partes_padrao:
        return not partes_caminho
    p = partes_padrao[0]
    if p == "**":
        return any(_casa(partes_padrao[1:], partes_caminho[i:]) for i in range(len(partes_caminho) + 1))
    if not partes_caminho or not fnmatchcase(partes_caminho[0], p):
        return False
    return _casa(partes_padrao[1:], partes_caminho[1:])


def dentro_do_escopo(caminho: str, escopo: dict, raiz: Path | str | None = None) -> bool:
    """Verdadeiro somente se o caminho normalizado estiver declarado."""
    valido = validar_escopo(escopo)
    norm = _normalizar(caminho)
    if raiz is not None:
        base = Path(raiz).resolve()
        try:
            Path(base, norm).resolve().relative_to(base)
        except ValueError as exc:
            raise ForaDaRaiz(f"caminho aponta para fora da raiz: {caminho}") from exc
    partes = norm.split("/")
    return any(_casa(p.split("/"), partes) for p in valido["arquivos"])


def conferir_escrita(arquivos_escritos: Any, escopo: dict, raiz: Path | str | None = None) -> list[str]:
    """Devolve os arquivos fora do escopo; lista vazia significa escrita dentro do escopo."""
    validar_escopo(escopo)
    if isinstance(arquivos_escritos, (str, bytes)) or not isinstance(arquivos_escritos, (list, tuple)):
        raise EscopoInvalido("arquivos_escritos deve ser lista de caminhos")
    return [a for a in arquivos_escritos if not dentro_do_escopo(a, escopo, raiz)]


def _momento(valor: Any, nome: str) -> datetime:
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, str):
        try:
            return datetime.fromisoformat(valor.replace("Z", "+00:00"))
        except ValueError as exc:
            raise MomentoInvalido(f"{nome} não é data ISO: {valor!r}") from exc
    raise MomentoInvalido(f"{nome} deve ser datetime ou texto ISO")


def escopo_retroativo(escopo: dict, momento_declaracao: Any, momento_escrita: Any) -> bool:
    """Recusa escopo declarado depois da escrita que pretende cobrir. Devolve True se não for retroativo."""
    validar_escopo(escopo)
    d, e = _momento(momento_declaracao, "momento_declaracao"), _momento(momento_escrita, "momento_escrita")
    if (d.tzinfo is None) != (e.tzinfo is None):
        raise MomentoInvalido("momentos devem ser ambos com fuso ou ambos sem fuso")
    if d > e:
        raise EscopoRetroativo("escopo declarado depois da escrita: escopo novo só vale para escrita futura")
    return True
