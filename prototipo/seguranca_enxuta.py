"""Segurança enxuta da FUSION: varre antes da escrita e recusa exposição de segredo.

Biblioteca padrão apenas. A Segurança só confere e recusa: nunca escreve
arquivo, nunca corrige conteúdo. O valor de um segredo nunca aparece em achado,
erro ou registro. Dúvida sobre padrão conta como achado.
"""
from __future__ import annotations

import re
from typing import Any

MARCA = "[SEGREDO-MASCARADO]"
_EXT_CODIGO = (".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs", ".rb", ".php", ".c", ".h", ".cpp", ".cs", ".sh", ".ps1")
_CHAVE_KW = r"(?:password|passwd|pwd|senha|secret|segredo|token|api[_-]?key|access[_-]?code|codigo[_-]?de[_-]?acesso|c[oó]digo[_-]?de[_-]?acesso)"

_PADROES_SIMPLES = [
    ("chave_acesso_provedor", re.compile(
        r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
        r"|\bAIza[0-9A-Za-z_\-]{35}\b"
        r"|\bsk-[A-Za-z0-9_\-]{20,}"
        r"|\bgsk_[A-Za-z0-9]{20,}"
        r"|\bxai-[A-Za-z0-9]{20,}"
        r"|\bpplx-[A-Za-z0-9]{20,}"
        r"|\bhf_[A-Za-z0-9]{20,}"
        r"|\br8_[A-Za-z0-9]{20,}"
        r"|\b[sr]k_live_[0-9A-Za-z]{16,}"
        r"|\bxox[abprs]-[0-9A-Za-z\-]{10,}"
        r"|\bSG\.[0-9A-Za-z_\-]{16,}\.[0-9A-Za-z_\-]{16,}")),
    ("token_github", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{22,}")),
    ("cabecalho_chave_privada", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("correio_com_senha", re.compile(
        r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+:[^\s'\"<>]{3,}"
        r"|[\w.+-]+:[^\s@:/'\"<>]{3,}@[\w-]+(?:\.[\w-]+)+")),
]
_UNICO = re.compile(
    r"(?i)\b(?:c[oó]digo|code|otp|token|verifica[cç][aã]o|2fa|pin)\b[^\n\d]{0,30}?(?<!\d)(\d{6})(?!\d)")
_ATRIB = re.compile(
    r"(?i)(?<![\w])[\w.\-]*" + _CHAVE_KW + r"(?:[_-]?(?:key|value|string|code))?[\"']?[ \t]*(?::|=)(?!=)[ \t]*"
    r"(?:\"(?P<dq>[^\"\n]*)\"|'(?P<sq>[^'\n]*)'|(?P<nu>[^\s#,;)\]}\"']+))")
_TIPOS = {"str", "bytes", "int", "bool", "optional", "any", "string", "none"}
_NAO_LITERAL = re.compile(
    r"(?i)^(?:\$|<|\{\{|%\(|os\.|getenv|environ|null$|none$|true$|false$|input|getpass|secrets\.|self\.|env\b)")


class SegurancaErro(Exception):
    """Base de todas as recusas deste módulo."""


class EntradaInvalida(SegurancaErro):
    pass


class ConteudoNaoTextual(SegurancaErro):
    pass


class SegredoEncontrado(SegurancaErro):
    def __init__(self, achados: list[dict]) -> None:
        self.achados = achados
        resumo = "; ".join(f"{a['arquivo']}: {a['tipo']}" for a in achados)
        super().__init__(f"escrita recusada, padrão de segredo em: {resumo}")


def _valor_atribuicao(m: re.Match, origem: str) -> tuple[int, int] | None:
    """Intervalo do valor se a atribuição parecer segredo literal; None se parecer referência."""
    for grupo in ("dq", "sq"):
        v = m.group(grupo)
        if v is not None:
            if len(v) < 4 or _NAO_LITERAL.match(v):
                return None
            return m.span(grupo)
    v = m.group("nu")
    if v is None or len(v) < 4 or _NAO_LITERAL.match(v) or v.lower() in _TIPOS:
        return None
    if "(" in v or "[" in v:
        return None
    if origem.lower().endswith(_EXT_CODIGO) and re.fullmatch(r"[a-z_][a-z_.]*", v):
        return None  # em código, nome em minúsculas é referência a variável
    return m.span("nu")


def _achar(texto: str, origem: str) -> list[tuple[str, int, int]]:
    """Lista (tipo, inicio, fim) do valor. Uso interno: o intervalo nunca sai como texto."""
    achados: list[tuple[str, int, int]] = []
    for tipo, rx in _PADROES_SIMPLES:
        achados += [(tipo, m.start(), m.end()) for m in rx.finditer(texto)]
    achados += [("codigo_uso_unico", *m.span(1)) for m in _UNICO.finditer(texto)]
    for m in _ATRIB.finditer(texto):
        span = _valor_atribuicao(m, origem)
        if span:
            achados.append(("atribuicao_segredo", *span))
    return sorted(achados, key=lambda a: (a[1], a[2], a[0]))


def _posicao(texto: str, indice: int) -> tuple[int, int]:
    linha = texto.count("\n", 0, indice) + 1
    coluna = indice - (texto.rfind("\n", 0, indice) + 1) + 1
    return linha, coluna


def _validar_texto(texto: Any, origem: Any) -> None:
    if not isinstance(texto, str):
        raise ConteudoNaoTextual("texto deve ser str")
    if not isinstance(origem, str) or not origem.strip():
        raise EntradaInvalida("origem deve ser texto não vazio")


def varrer_texto(texto: str, origem: str) -> list[dict]:
    """Achados com tipo e posição (linha, coluna), nunca o valor."""
    _validar_texto(texto, origem)
    return [{"arquivo": origem, "tipo": tipo, "linha": l, "coluna": c}
            for tipo, ini, _ in _achar(texto, origem) for (l, c) in [_posicao(texto, ini)]]


def _como_texto(conteudo: Any, caminho: str) -> str:
    if isinstance(conteudo, str):
        return conteudo
    if isinstance(conteudo, (bytes, bytearray)):
        if b"\x00" in conteudo:
            raise ConteudoNaoTextual(f"conteúdo binário recusado: {caminho}")
        try:
            return bytes(conteudo).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ConteudoNaoTextual(f"conteúdo não é texto UTF-8: {caminho}") from exc
    raise ConteudoNaoTextual(f"conteúdo não textual recusado: {caminho}")


def varrer_arquivos(arquivos: Any) -> dict:
    """Achados por arquivo (só arquivos com achado). Dicionário vazio de entrada nunca é limpo: recusa."""
    if not isinstance(arquivos, dict) or not arquivos:
        raise EntradaInvalida("arquivos deve ser dict não vazio de caminho para conteúdo")
    resultado = {}
    for caminho, conteudo in arquivos.items():
        if not isinstance(caminho, str) or not caminho.strip():
            raise EntradaInvalida("caminho deve ser texto não vazio")
        achados = varrer_texto(_como_texto(conteudo, caminho), caminho)
        if achados:
            resultado[caminho] = achados
    return resultado


def conferir_escrita_segura(arquivos: Any) -> bool:
    """Levanta SegredoEncontrado nomeando arquivo e tipo; sem achado, devolve True."""
    achados = [a for lista in varrer_arquivos(arquivos).values() for a in lista]
    if achados:
        raise SegredoEncontrado(achados)
    return True


def mascarar(texto: str) -> str:
    """Troca o valor de cada padrão pela marca fixa; o resto do texto fica igual."""
    _validar_texto(texto, "mascarar")
    intervalos: list[list[int]] = []
    for _, ini, fim in _achar(texto, "mascarar.txt"):
        if intervalos and ini <= intervalos[-1][1]:
            intervalos[-1][1] = max(intervalos[-1][1], fim)
        else:
            intervalos.append([ini, fim])
    saida, cursor = [], 0
    for ini, fim in intervalos:
        saida += [texto[cursor:ini], MARCA]
        cursor = fim
    saida.append(texto[cursor:])
    return "".join(saida)
