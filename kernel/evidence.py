import ast
import hashlib
import os

def _canonical_ast_sha256(node: ast.AST) -> str:
    """Generate a stable SHA256 of an AST node across Python versions."""
    def canonical_dump(n):
        if isinstance(n, ast.AST):
            fields = []
            for field, value in ast.iter_fields(n):
                if field in ('type_comment', 'end_lineno', 'end_col_offset', 'col_offset'):
                    continue
                fields.append(f"{field}={canonical_dump(value)}")
            return f"{n.__class__.__name__}({', '.join(fields)})"
        elif isinstance(n, list):
            return '[' + ', '.join(canonical_dump(v) for v in n) + ']'
        else:
            return repr(n)
    canonical = canonical_dump(node)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

def _collect_symbols(source: str) -> dict:
    """Collect symbols from source code."""
    tree = ast.parse(source)
    symbols = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols[node.name] = _canonical_ast_sha256(node)
    return symbols

def verify_evidence(evidence: str) -> bool:
    """Verify evidence format: file:line where file exists and line is valid."""
    if ':' not in evidence:
        return False
    file_part, line_part = evidence.rsplit(':', 1)
    try:
        line = int(line_part)
    except ValueError:
        return False
    if line <= 0:
        return False
    
    if not os.path.exists(file_part):
        return False
    try:
        with open(file_part, 'r') as f:
            lines = f.readlines()
            if line > len(lines):
                return False
    except (OSError, IOError):
        return False
    return True

def format_evidence(file_path: str, line: int) -> str:
    """Format evidence as file:line."""
    return f"{file_path}:{line}"
