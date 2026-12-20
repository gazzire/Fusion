import ast
import hashlib
from pathlib import Path


def _collect_symbols(tree: ast.Module) -> dict[str, list[ast.AST]]:
    """
    Mapeia todos os símbolos do arquivo:
    - Funções/classes de módulo e aninhadas (ex.: 'foo', 'Classe.metodo', 'externa.interna')
    - Constantes/atribuições de módulo (ex.: 'LIMITES_JOB_MIN')
    Preserva lista para detectar duplicidades.
    Limites declarados: constante definida dentro de condicional no módulo e
    atribuição múltipla em tupla não são coletadas.
    """
    symbols: dict[str, list[ast.AST]] = {}

    def add(key: str, node: ast.AST) -> None:
        symbols.setdefault(key, []).append(node)

    def walk_scope(nodes: list[ast.stmt], prefix: str = "") -> None:
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                qualname = f"{prefix}.{node.name}" if prefix else node.name
                add(qualname, node)
                walk_scope(node.body, qualname)
            elif not prefix:
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            add(target.id, node)
                elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                    add(node.target.id, node)

    walk_scope(tree.body)
    return symbols


def _canonical_ast_sha256(node: ast.AST) -> str:
    """Normalização estável entre versões do Python (AST sem atributos de linha/coluna)."""
    dumped = ast.dump(node, include_attributes=False)
    return hashlib.sha256(dumped.encode("utf-8")).hexdigest()


def verify_evidence(
    file_path: Path,
    symbol: str,
    expected_sha256: str,
    legacy_line: int | None = None,
) -> tuple[bool, str]:
    """
    Valida evidência por símbolo + SHA-256 da AST (estável entre versões).
    Modo duplo real: se o hash divergir, aceita legacy_line dentro do intervalo
    do símbolo durante a migração (citações antigas apontam para linhas dentro
    do corpo, não para a linha inicial).
    Recusa símbolos duplicados no mesmo arquivo.
    """
    if not file_path.exists():
        return False, f"Arquivo não encontrado: {file_path}"

    source = file_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(file_path))
    symbols = _collect_symbols(tree)

    matches = symbols.get(symbol, [])
    if not matches:
        return False, f"Símbolo '{symbol}' não encontrado em {file_path}"

    if len(matches) > 1:
        lines = [getattr(n, "lineno", "?") for n in matches]
        return False, f"AMBIGUIDADE: símbolo '{symbol}' duplicado em {file_path} (linhas {lines})"

    node = matches[0]
    actual_sha = _canonical_ast_sha256(node)

    if actual_sha == expected_sha256:
        return True, f"OK (AST): {file_path.name}::{symbol} (sha256={actual_sha[:12]}...)"

    inicio = getattr(node, "lineno", None)
    fim = getattr(node, "end_lineno", inicio)
    if legacy_line is not None and inicio is not None and fim is not None and inicio <= legacy_line <= fim:
        return (
            True,
            f"OK (LEGADO linha {legacy_line}): {file_path.name}::{symbol} "
            f"[hash novo={actual_sha[:12]}..., atualizar calibragem]",
        )

    return (
        False,
        f"DIVERGÊNCIA em {file_path.name}::{symbol}: "
        f"esperado={expected_sha256[:12]}... atual={actual_sha[:12]}... "
        f"(intervalo atual={inicio}-{fim}, legada={legacy_line})",
    )


def symbol_sha256(file_path: Path, symbol: str) -> tuple[bool, str]:
    if not file_path.exists():
        return False, f"Arquivo não encontrado: {file_path}"
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    matches = _collect_symbols(tree).get(symbol, [])
    if not matches:
        return False, f"Símbolo '{symbol}' não encontrado em {file_path}"
    if len(matches) > 1:
        lines = [getattr(n, "lineno", "?") for n in matches]
        return False, f"AMBIGUIDADE: símbolo '{symbol}' duplicado (linhas {lines})"
    return True, _canonical_ast_sha256(matches[0])


def format_evidence(file_path: Path, symbol: str) -> tuple[bool, str]:
    """Monta a evidência no formato novo: arquivo::simbolo#sha256."""
    ok, digest = symbol_sha256(file_path, symbol)
    if not ok:
        return False, digest
    return True, f"{file_path.as_posix()}::{symbol}#{digest}"


def parse_evidence(text: str) -> tuple[Path, str, str] | None:
    """Lê a evidência no formato novo. Retorna (arquivo, simbolo, sha256) ou None."""
    if "::" not in text or "#" not in text:
        return None
    caminho, resto = text.split("::", 1)
    simbolo, _, digest = resto.partition("#")
    if not caminho or not simbolo or len(digest) != 64:
        return None
    return Path(caminho), simbolo, digest
