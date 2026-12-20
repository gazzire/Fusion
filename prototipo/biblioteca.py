#!/usr/bin/env python3
# prototipo/biblioteca.py
# FUSION | Biblioteca de empréstimos e fichas
# Regras 14, 16, 19: nenhuma exceção crua, temporário não sobra, disco intacto

import os
import json
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime


class ErroBiblioteca(Exception):
    """Erro controlado da biblioteca."""
    pass


class ErroValidacao(ErroBiblioteca):
    """Erro de validação de entrada."""
    pass


class ErroPersistencia(ErroBiblioteca):
    """Erro de persistência encadeado."""
    def __init__(self, mensagem: str, causa: Exception):
        super().__init__(f"{mensagem}: {causa}")
        self.causa = causa


@dataclass
class Ficha:
    """Ficha de registro."""
    id: str
    titulo: str
    categoria: str
    origem: str
    licenca: str
    executora: str
    aplicacao: str
    evidencia: str
    criado_em: str
    atualizado_em: str

    def para_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @staticmethod
    def de_dict(d: Dict[str, Any]) -> 'Ficha':
        return Ficha(**d)


class Biblioteca:
    """Biblioteca de empréstimos e fichas."""
    
    def __init__(self, raiz: str):
        self.raiz = Path(raiz).resolve()
        self.emprestimos_arquivo = self.raiz / "emprestimos.json"
        self.fichas_arquivo = self.raiz / "fichas.json"
        self._inicializar()
    
    def _inicializar(self):
        """Cria arquivos se não existem."""
        self.raiz.mkdir(parents=True, exist_ok=True)
        for arquivo in [self.emprestimos_arquivo, self.fichas_arquivo]:
            if not arquivo.exists():
                arquivo.write_text("[]", encoding="utf-8")
    
    def _normalizar_texto(self, texto: str) -> str:
        """Normaliza texto substituindo surrogates isolados por U+FFFD."""
        if not isinstance(texto, str):
            raise ErroValidacao(f"Texto deve ser string, recebeu {type(texto).__name__}")
        # Substitui surrogates isolados (U+D800 a U+DFFF) por U+FFFD
        resultado = []
        i = 0
        while i < len(texto):
            char = texto[i]
            code = ord(char)
            if 0xD800 <= code <= 0xDBFF:  # High surrogate
                if i + 1 < len(texto):
                    next_char = texto[i + 1]
                    next_code = ord(next_char)
                    if 0xDC00 <= next_code <= 0xDFFF:  # Low surrogate - par válido
                        resultado.append(char)
                        resultado.append(next_char)
                        i += 2
                        continue
                # High surrogate isolado
                resultado.append('\ufffd')
            elif 0xDC00 <= code <= 0xDFFF:  # Low surrogate isolado
                resultado.append('\ufffd')
            else:
                resultado.append(char)
            i += 1
        return ''.join(resultado)
    
    def _validar_campos_obrigatorios(self, dados: Dict[str, Any], campos: List[str]):
        """Valida campos obrigatórios."""
        for campo in campos:
            if campo not in dados or not dados[campo]:
                raise ErroValidacao(f"Campo obrigatório ausente ou vazio: {campo}")
    
    def _carregar_json(self, arquivo: Path) -> List[Dict[str, Any]]:
        """Carrega JSON com tratamento de erro."""
        try:
            conteudo = arquivo.read_text(encoding="utf-8")
            return json.loads(conteudo) if conteudo.strip() else []
        except (json.JSONDecodeError, OSError) as e:
            raise ErroPersistencia(f"Falha ao ler {arquivo}", e)
    
    def _persistir(self, arquivo: Path, dados: List[Dict[str, Any]]):
        """Persiste dados em JSON atômico com normalização."""
        # Normaliza todos os valores string nos dados
        dados_normalizados = []
        for item in dados:
            item_norm = {}
            for k, v in item.items():
                if isinstance(v, str):
                    item_norm[k] = self._normalizar_texto(v)
                else:
                    item_norm[k] = v
            dados_normalizados.append(item_norm)
        
        # Escrita atômica via arquivo temporário
        temp_arquivo = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                dir=arquivo.parent,
                delete=False,
                suffix='.tmp'
            ) as f:
                temp_arquivo = Path(f.name)
                json.dump(dados_normalizados, f, ensure_ascii=False, indent=2)
            # Atomic rename
            temp_arquivo.replace(arquivo)
        except (OSError, UnicodeError, TypeError, ValueError) as e:
            # Limpa temporário se sobrou
            if temp_arquivo and temp_arquivo.exists():
                try:
                    temp_arquivo.unlink()
                except OSError:
                    pass
            raise ErroPersistencia(f"Falha ao gravar {arquivo}", e)
    
    def emprestar(self, id_item: str, usuario: str, dias: int) -> Dict[str, Any]:
        """Registra empréstimo."""
        self._validar_campos_obrigatorios({"id_item": id_item, "usuario": usuario}, ["id_item", "usuario"])
        if not isinstance(dias, int) or dias <= 0:
            raise ErroValidacao("Dias deve ser inteiro positivo")
        
        usuario = self._normalizar_texto(usuario)
        id_item = self._normalizar_texto(id_item)
        
        emprestimos = self._carregar_json(self.emprestimos_arquivo)
        
        # Verifica se já emprestado
        for emp in emprestimos:
            if emp["id_item"] == id_item and emp["ativo"]:
                raise ErroBiblioteca(f"Item {id_item} já emprestado")
        
        emprestimo = {
            "id_item": id_item,
            "usuario": usuario,
            "dias": dias,
            "data_emprestimo": datetime.now().isoformat(),
            "ativo": True
        }
        emprestimos.append(emprestimo)
        self._persistir(self.emprestimos_arquivo, emprestimos)
        return emprestimo
    
    def devolver(self, id_item: str) -> Dict[str, Any]:
        """Registra devolução."""
        id_item = self._normalizar_texto(id_item)
        emprestimos = self._carregar_json(self.emprestimos_arquivo)
        
        for emp in emprestimos:
            if emp["id_item"] == id_item and emp["ativo"]:
                emp["ativo"] = False
                emp["data_devolucao"] = datetime.now().isoformat()
                self._persistir(self.emprestimos_arquivo, emprestimos)
                return emp
        
        raise ErroBiblioteca(f"Empréstimo ativo não encontrado para {id_item}")
    
    def registrar_ficha(self, id_ficha: str, titulo: str, categoria: str,
                        origem: str, licenca: str, executora: str,
                        aplicacao: str, evidencia: str) -> Ficha:
        """Registra nova ficha."""
        campos = {
            "id_ficha": id_ficha, "titulo": titulo, "categoria": categoria,
            "origem": origem, "licenca": licenca, "executora": executora,
            "aplicacao": aplicacao, "evidencia": evidencia
        }
        self._validar_campos_obrigatorios(campos, list(campos.keys()))
        
        # Normaliza todos os campos de texto
        id_ficha = self._normalizar_texto(id_ficha)
        titulo = self._normalizar_texto(titulo)
        categoria = self._normalizar_texto(categoria)
        origem = self._normalizar_texto(origem)
        licenca = self._normalizar_texto(licenca)
        executora = self._normalizar_texto(executora)
        aplicacao = self._normalizar_texto(aplicacao)
        evidencia = self._normalizar_texto(evidencia)
        
        fichas = self._carregar_json(self.fichas_arquivo)
        
        # Verifica duplicata
        for f in fichas:
            if f["id"] == id_ficha:
                raise ErroBiblioteca(f"Ficha {id_ficha} já existe")
        
        agora = datetime.now().isoformat()
        ficha = Ficha(
            id=id_ficha,
            titulo=titulo,
            categoria=categoria,
            origem=origem,
            licenca=licenca,
            executora=executora,
            aplicacao=aplicacao,
            evidencia=evidencia,
            criado_em=agora,
            atualizado_em=agora
        )
        fichas.append(ficha.para_dict())
        self._persistir(self.fichas_arquivo, fichas)
        return ficha
    
    def consultar_ficha(self, id_ficha: str) -> Optional[Ficha]:
        """Consulta ficha por ID."""
        id_ficha = self._normalizar_texto(id_ficha)
        fichas = self._carregar_json(self.fichas_arquivo)
        for f in fichas:
            if f["id"] == id_ficha:
                return Ficha.de_dict(f)
        return None
    
    def listar_fichas(self) -> List[Ficha]:
        """Lista todas as fichas."""
        fichas = self._carregar_json(self.fichas_arquivo)
        return [Ficha.de_dict(f) for f in fichas]
    
    def _conferir_evidencia(self, evidencia: str) -> bool:
        """Confere se evidência aponta para arquivo e linha existentes na árvore."""
        if not evidencia or ':' not in evidencia:
            return False
        
        try:
            caminho_str, linha_str = evidencia.rsplit(':', 1)
            linha = int(linha_str)
        except ValueError:
            return False
        
        caminho = Path(caminho_str)
        if not caminho.is_absolute():
            caminho = (self.raiz / caminho).resolve()
        else:
            caminho = caminho.resolve()
        
        # Verifica se está dentro da raiz
        try:
            caminho.relative_to(self.raiz)
        except ValueError:
            return False
        
        if not caminho.exists() or not caminho.is_file():
            return False
        
        # Verifica linha
        try:
            linhas = caminho.read_text(encoding='utf-8').splitlines()
            if linha < 1 or linha > len(linhas):
                return False
        except (OSError, UnicodeError):
            return False
        
        return True


def criar_biblioteca(raiz: str) -> Biblioteca:
    """Factory para criar biblioteca."""
    return Biblioteca(raiz)


if __name__ == "__main__":
    # Teste rápido
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        bib = criar_biblioteca(tmp)
        # Teste normal
        bib.emprestar("LIV-1", "João", 7)
        bib.registrar_ficha("FIC-1", "Título", "Cat", "Origem", "MIT", "Exec", "App", "arquivo.py:10")
        print("OK")
        # Teste surrogate
        try:
            bib.emprestar("VID-1", "muse\ud800", 1)
            print("Surrogate aceito (normalizado)")
        except ErroBiblioteca as e:
            print(f"Surrogate recusado: {e}")
        try:
            bib.registrar_ficha("VID-2", "cat\udfff", "Cat", "Origem", "MIT", "Exec", "App", "arquivo.py:10")
            print("Surrogate aceito (normalizado)")
        except ErroBiblioteca as e:
            print(f"Surrogate recusado: {e}")
