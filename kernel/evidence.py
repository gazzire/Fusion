# -*- coding: utf-8 -*-
"""
Coleta e verificação de evidências canônicas do FUSION.
Impressão estável entre Python 3.11, 3.12, 3.13 e 3.14.
"""
import ast
import hashlib
import os
import sys
from typing import Dict, List, Optional, Any, Set


def _canonical_ast_serialization(node: ast.AST) -> str:
    """
    Serialização canônica de um nó AST.
    Percurso recursivo por ast.iter_fields, nome da classe e campos em ordem,
    omitindo None e lista vazia, sem atributos de linha e coluna.
    Produz a mesma string em Python 3.11, 3.12, 3.13 e 3.14 para o mesmo código.
    """
    def serialize(n: Any) -> str:
        if isinstance(n, ast.AST):
            # Nome da classe
            parts = [n.__class__.__name__]
            # Campos em ordem alfabética para determinismo
            for field_name, field_value in sorted(ast.iter_fields(n)):
                # Omite None e listas vazias
                if field_value is None:
                    continue
                if isinstance(field_value, list) and len(field_value) == 0:
                    continue
                # Omite atributos de posição
                if field_name in ('lineno', 'col_offset', 'end_lineno', 'end_col_offset',
                                   'type_comment', 'type_ignores'):
                    continue
                serialized_value = serialize(field_value)
                if serialized_value:
                    parts.append(f'{field_name}={serialized_value}')
            return '(' + ','.join(parts) + ')'
        elif isinstance(n, list):
            items = [serialize(item) for item in n]
            return '[' + ','.join(items) + ']'
        elif isinstance(n, str):
            # Escape de aspas e barras
            escaped = n.replace('\\', '\\\\').replace('"', '\\"')
            return f'"{escaped}"'
        elif isinstance(n, (int, float, complex)):
            return repr(n)
        elif n is None:
            return 'None'
        elif isinstance(n, bool):
            return 'True' if n else 'False'
        else:
            return repr(n)
    
    return serialize(node)


def _canonical_ast_sha256(node: ast.AST) -> str:
    """Calcula SHA256 da serialização canônica do nó AST."""
    canonical = _canonical_ast_serialization(node)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def collect_symbols(caminho: str) -> Dict[str, str]:
    """
    Coleta símbolos (funções, classes, métodos) de um arquivo Python.
    Retorna dicionário {simbolo_qualificado: impressao_canonica}.
    """
    with open(caminho, 'r', encoding='utf-8') as f:
        source = f.read()
    
    tree = ast.parse(source, filename=caminho)
    simbolos = {}
    
    class SymbolVisitor(ast.NodeVisitor):
        def __init__(self):
            self.current_class = None
            self.current_function = None
        
        def visit_ClassDef(self, node: ast.ClassDef):
            old_class = self.current_class
            qualname = node.name if self.current_class is None else f'{self.current_class}.{node.name}'
            self.current_class = qualname
            
            # Impressão da classe
            simbolos[qualname] = _canonical_ast_sha256(node)
            
            # Visita métodos
            for item in node.body:
                self.visit(item)
            
            self.current_class = old_class
        
        def visit_FunctionDef(self, node: ast.FunctionDef):
            old_function = self.current_function
            qualname = node.name if self.current_class is None else f'{self.current_class}.{node.name}'
            self.current_function = qualname
            
            # Impressão da função/método
            simbolos[qualname] = _canonical_ast_sha256(node)
            
            # Visita funções aninhadas
            for item in node.body:
                self.visit(item)
            
            self.current_function = old_function
        
        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
            self.visit_FunctionDef(node)
    
    visitor = SymbolVisitor()
    visitor.visit(tree)
    
    # Também coleta funções no nível do módulo
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            visitor.visit_FunctionDef(node)
        elif isinstance(node, ast.ClassDef):
            visitor.visit_ClassDef(node)
    
    return simbolos


def format_evidence(simbolo: str, evidencia: str) -> str:
    """
    Formata evidência no novo formato: simbolo@hash:arquivo:linha
    """
    # evidencia esperada no formato 'arquivo:linha'
    if ':' not in evidencia:
        raise ValueError(f'Evidência inválida para formatar: {evidencia}')
    arquivo, linha = evidencia.rsplit(':', 1)
    # O hash será calculado no momento da verificação baseado no símbolo
    # Aqui apenas formatamos com placeholder; verify_evidence recalcula
    return f'{simbolo}@{{hash}}:{arquivo}:{linha}'


def verify_evidence(simbolo: str, evidencia_formatada: str) -> bool:
    """
    Verifica evidência formatada.
    Recalcula a impressão do símbolo no arquivo indicado e compara.
    """
    try:
        # Parse: simbolo@hash:arquivo:linha
        if '@' not in evidencia_formatada:
            return False
        simbolo_ev, resto = evidencia_formatada.split('@', 1)
        if simbolo_ev != simbolo:
            return False
        hash_ev, arquivo_rel, linha_str = resto.rsplit(':', 2)
        linha = int(linha_str)
        
        # Resolve caminho absoluto
        # Assume que o arquivo está relativo ao diretório de trabalho ou raiz do projeto
        # Para compatibilidade, tentamos vários locais
        caminhos_tentativa = [
            arquivo_rel,
            os.path.join(os.getcwd(), arquivo_rel),
            os.path.join(os.path.dirname(__file__), '..', '..', arquivo_rel),
        ]
        
        arquivo_abs = None
        for c in caminhos_tentativa:
            if os.path.isfile(c):
                arquivo_abs = os.path.realpath(c)
                break
        
        if arquivo_abs is None:
            return False
        
        # Coleta símbolos do arquivo
        simbolos_arquivo = collect_symbols(arquivo_abs)
        
        if simbolo not in simbolos_arquivo:
            return False
        
        # Compara hash
        hash_calculado = simbolos_arquivo[simbolo]
        return hash_calculado == hash_ev
    except Exception:
        return False


def _simbolos(caminho: str) -> Dict[str, str]:
    """Alias para collect_symbols (compatibilidade)."""
    return collect_symbols(caminho)


# Exportações públicas
__all__ = [
    'collect_symbols',
    'format_evidence',
    'verify_evidence',
    '_canonical_ast_serialization',
    '_canonical_ast_sha256',
    '_simbolos',
]
