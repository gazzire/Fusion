#!/usr/bin/env python3
# kernel/evidence.py
# FUSION | Coletor de símbolos e impressão canônica estável
# Única fonte de verdade para símbolos e evidências

import ast
import hashlib
import sys
from pathlib import Path
from typing import List, Dict, Set, Optional, Any
from dataclasses import dataclass


@dataclass
class Simbolo:
    """Símbolo coletado."""
    nome: str
    tipo: str  # function, class, method, constant
    arquivo: str
    linha: int
    coluna: int
    codigo_fonte: str
    qualificador: str  # ex: Classe.metodo, modulo.constante
    
    def __hash__(self):
        return hash((self.arquivo, self.linha, self.coluna, self.nome, self.tipo))
    
    def __eq__(self, other):
        if not isinstance(other, Simbolo):
            return False
        return (self.arquivo == other.arquivo and
                self.linha == other.linha and
                self.coluna == other.coluna and
                self.nome == other.nome and
                self.tipo == other.tipo)


def _serializar_no_canonico(no: ast.AST) -> str:
    """Serialização canônica de nó AST: percurso recursivo, ordem fixa, sem atributos de posição."""
    if isinstance(no, ast.AST):
        # Nome da classe
        partes = [no.__class__.__name__]
        # Campos em ordem alfabética para determinismo
        for campo, valor in sorted(ast.iter_fields(no)):
            # Omite None e listas vazias
            if valor is None:
                continue
            if isinstance(valor, list) and len(valor) == 0:
                continue
            # Omite atributos de linha/coluna
            if campo in ('lineno', 'col_offset', 'end_lineno', 'end_col_offset',
                         'lineno', 'col_offset'):
                continue
            partes.append(f"{campo}={_serializar_no_canonico(valor)}")
        return f"{partes[0]}({','.join(partes[1:])})"
    elif isinstance(no, list):
        return f"[{','.join(_serializar_no_canonico(v) for v in no)}]"
    elif isinstance(no, str):
        # Escapa aspas e barras
        return f"'{no.replace('\\', '\\\\').replace("'", "\\'")}'"
    elif isinstance(no, (int, float, complex)):
        return str(no)
    elif no is None:
        return "None"
    else:
        # Fallback para outros tipos (bool, etc.)
        return repr(no)


def _calcular_impressao(no: ast.AST) -> str:
    """Calcula SHA256 da serialização canônica."""
    serializado = _serializar_no_canonico(no)
    return hashlib.sha256(serializado.encode('utf-8')).hexdigest()


def coletar_simbolos(caminho_arquivo: str) -> List[Simbolo]:
    """Coleta símbolos de um arquivo Python."""
    caminho = Path(caminho_arquivo).resolve()
    if not caminho.exists() or not caminho.is_file():
        return []
    
    try:
        codigo = caminho.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return []
    
    try:
        arvore = ast.parse(codigo, filename=str(caminho))
    except SyntaxError:
        return []
    
    simbolos = []
    linhas = codigo.splitlines()
    
    class ColetorVisitor(ast.NodeVisitor):
        def __init__(self):
            self.classe_atual = None
            self.funcao_atual = None
        
        def visit_ClassDef(self, no: ast.ClassDef):
            classe_anterior = self.classe_atual
            self.classe_atual = no.name
            
            # Classe como símbolo
            codigo_fonte = '\n'.join(linhas[no.lineno-1:no.end_lineno]) if hasattr(no, 'end_lineno') else no.name
            simbolos.append(Simbolo(
                nome=no.name,
                tipo="class",
                arquivo=str(caminho),
                linha=no.lineno,
                coluna=no.col_offset,
                codigo_fonte=codigo_fonte,
                qualificador=no.name
            ))
            
            self.generic_visit(no)
            self.classe_atual = classe_anterior
        
        def visit_FunctionDef(self, no: ast.FunctionDef):
            funcao_anterior = self.funcao_atual
            self.funcao_atual = no.name
            
            qualificador = f"{self.classe_atual}.{no.name}" if self.classe_atual else no.name
            tipo = "method" if self.classe_atual else "function"
            
            codigo_fonte = '\n'.join(linhas[no.lineno-1:no.end_lineno]) if hasattr(no, 'end_lineno') else no.name
            simbolos.append(Simbolo(
                nome=no.name,
                tipo=tipo,
                arquivo=str(caminho),
                linha=no.lineno,
                coluna=no.col_offset,
                codigo_fonte=codigo_fonte,
                qualificador=qualificador
            ))
            
            self.generic_visit(no)
            self.funcao_atual = funcao_anterior
        
        def visit_AsyncFunctionDef(self, no: ast.AsyncFunctionDef):
            self.visit_FunctionDef(no)
        
        def visit_Assign(self, no: ast.Assign):
            # Constantes de módulo (atribuição simples no nível do módulo)
            if self.classe_atual is None and self.funcao_atual is None:
                for target in no.targets:
                    if isinstance(target, ast.Name):
                        # Verifica se é constante (maiúscula)
                        if target.id.isupper():
                            codigo_fonte = '\n'.join(linhas[no.lineno-1:no.end_lineno]) if hasattr(no, 'end_lineno') else target.id
                            simbolos.append(Simbolo(
                                nome=target.id,
                                tipo="constant",
                                arquivo=str(caminho),
                                linha=no.lineno,
                                coluna=no.col_offset,
                                codigo_fonte=codigo_fonte,
                                qualificador=f"{caminho.stem}.{target.id}"
                            ))
            self.generic_visit(no)
        
        def visit_AnnAssign(self, no: ast.AnnAssign):
            # Constantes anotadas no nível do módulo
            if self.classe_atual is None and self.funcao_atual is None:
                if isinstance(no.target, ast.Name) and no.target.id.isupper():
                    codigo_fonte = '\n'.join(linhas[no.lineno-1:no.end_lineno]) if hasattr(no, 'end_lineno') else no.target.id
                    simbolos.append(Simbolo(
                        nome=no.target.id,
                        tipo="constant",
                        arquivo=str(caminho),
                        linha=no.lineno,
                        coluna=no.col_offset,
                        codigo_fonte=codigo_fonte,
                        qualificador=f"{caminho.stem}.{no.target.id}"
                    ))
            self.generic_visit(no)
    
    visitor = ColetorVisitor()
    visitor.visit(arvore)
    
    return simbolos


def impressao_simbolo(simbolo: Simbolo) -> str:
    """Gera impressão canônica estável de um símbolo."""
    # Parseia o código fonte do símbolo para obter o nó AST correspondente
    try:
        arvore = ast.parse(simbolo.codigo_fonte, filename=simbolo.arquivo)
    except SyntaxError:
        # Fallback: hash do código fonte normalizado
        return hashlib.sha256(simbolo.codigo_fonte.encode('utf-8')).hexdigest()
    
    # Encontra o nó correspondente na árvore
    def encontrar_no(arvore: ast.AST, linha_alvo: int, coluna_alvo: int, nome_alvo: str) -> Optional[ast.AST]:
        for no in ast.walk(arvore):
            if hasattr(no, 'lineno') and hasattr(no, 'col_offset'):
                if no.lineno == linha_alvo and no.col_offset == coluna_alvo:
                    if hasattr(no, 'name') and no.name == nome_alvo:
                        return no
        return None
    
    no = encontrar_no(arvore, simbolo.linha, simbolo.coluna, simbolo.nome)
    if no is None:
        # Fallback
        return hashlib.sha256(simbolo.codigo_fonte.encode('utf-8')).hexdigest()
    
    return _calcular_impressao(no)


def verificar_evidencia(raiz: str, evidencia: str) -> bool:
    """Verifica evidência no formato novo: simbolo::impressao."""
    if '::' not in evidencia:
        return False
    
    simbolo_str, impressao_esperada = evidencia.split('::', 1)
    if not simbolo_str or not impressao_esperada:
        return False
    
    # Busca o símbolo na árvore
    raiz_path = Path(raiz).resolve()
    
    # Coleta todos os símbolos do projeto
    todos_simbolos = []
    for py_file in raiz_path.rglob("*.py"):
        try:
            simbolos = coletar_simbolos(str(py_file))
            todos_simbolos.extend(simbolos)
        except Exception:
            continue
    
    # Encontra símbolos com o nome/qualificador correspondente
    candidatos = [s for s in todos_simbolos if s.qualificador == simbolo_str or s.nome == simbolo_str]
    
    if not candidatos:
        return False
    
    if len(candidatos) > 1:
        # Ambiguidade: múltiplos símbolos com mesmo qualificador
        return False
    
    # Verifica impressão
    impressao_real = impressao_simbolo(candidatos[0])
    return impressao_real == impressao_esperada


def coletar_todos_simbolos(raiz: str) -> List[Simbolo]:
    """Coleta todos os símbolos de uma árvore."""
    raiz_path = Path(raiz).resolve()
    todos = []
    for py_file in raiz_path.rglob("*.py"):
        try:
            simbolos = coletar_simbolos(str(py_file))
            todos.extend(simbolos)
        except Exception:
            continue
    return todos


if __name__ == "__main__":
    # Teste rápido
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        test_file = Path(tmp) / "teste.py"
        test_file.write_text("""
# Comentário

def foo():
    pass

class Bar:
    def baz(self):
        pass

LIMITE = 100
""", encoding="utf-8")
        
        simbolos = coletar_simbolos(str(test_file))
        for s in simbolos:
            imp = impressao_simbolo(s)
            print(f"{s.qualificador} ({s.tipo}) @ {s.linha}:{s.coluna} -> {imp}")
        
        # Teste verificação
        if simbolos:
            s = simbolos[0]
            ev = f"{s.qualificador}::{impressao_simbolo(s)}"
            print(f"Verificar {ev}: {verificar_evidencia(tmp, ev)}")
            # Teste impressão errada
            ev_errado = f"{s.qualificador}::{'0'*64}"
            print(f"Verificar errado {ev_errado}: {verificar_evidencia(tmp, ev_errado)}")
