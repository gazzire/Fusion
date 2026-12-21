import ast
import hashlib
import sys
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


_POSICAO_E_RUIDO = ("lineno", "col_offset", "end_lineno", "end_col_offset",
                    "type_comment", "type_ignores")


def _canonical_ast_serialization(node: ast.AST) -> str:
    """E28: serializacao propria do no, no formato gravado na prova da rodada 021:
    percurso por ast.iter_fields com os campos em ordem alfabetica, sem posicao
    (linha e coluna), sem campo None nem lista vazia, texto entre aspas com escape.
    Nao usa ast.dump, cuja forma de escrita muda entre versoes do Python."""
    def serialize(n):
        if isinstance(n, ast.AST):
            partes = [n.__class__.__name__]
            for nome, valor in sorted(ast.iter_fields(n), key=lambda campo: campo[0]):
                if valor is None:
                    continue
                if isinstance(valor, list) and len(valor) == 0:
                    continue
                if nome in _POSICAO_E_RUIDO:
                    continue
                texto = serialize(valor)
                if texto:
                    partes.append(f"{nome}={texto}")
            return "(" + ",".join(partes) + ")"
        if isinstance(n, list):
            return "[" + ",".join(serialize(item) for item in n) + "]"
        if isinstance(n, str):
            escapado = n.replace("\\", "\\\\").replace('"', '\\"')
            return f'"{escapado}"'
        if isinstance(n, bool):
            return "True" if n else "False"
        if isinstance(n, (int, float, complex)):
            return repr(n)
        if n is None:
            return "None"
        return repr(n)

    return serialize(node)


def _canonical_ast_sha256(node: ast.AST) -> str:
    return hashlib.sha256(_canonical_ast_serialization(node).encode("utf-8")).hexdigest()


def _legacy_ast_dump_sha256(node: ast.AST) -> str:
    """Impressao antiga (ast.dump, forma do 3.12). So para o modo duplo legado:
    evidencia gravada antes do E28 continua aceita, marcada para recalibrar."""
    if sys.version_info >= (3, 13):
        dumped = ast.dump(node, include_attributes=False, show_empty=True)
    else:
        dumped = ast.dump(node, include_attributes=False)
    return hashlib.sha256(dumped.encode("utf-8")).hexdigest()


def collect_symbols(caminho) -> dict[str, list[tuple[int, str]]]:
    """E29: o coletor unico. Recebe o caminho (texto ou objeto de caminho) e devolve
    {simbolo: [(linha, impressao), ...]}. Simbolo repetido devolve todas as linhas,
    para a recusa por ambiguidade nomear onde estao. Biblioteca e disputas chamam
    esta funcao; nenhuma delas coleta por conta propria."""
    arquivo = Path(caminho)
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
    return {
        nome: [(no.lineno, _canonical_ast_sha256(no)) for no in nos]
        for nome, nos in _collect_symbols(arvore).items()
    }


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

    if expected_sha256 == _legacy_ast_dump_sha256(node):
        return (
            True,
            f"OK (LEGADO impressao antiga): {file_path.name}::{symbol} "
            f"[hash novo={actual_sha[:12]}..., recalibrar a evidencia]",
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
