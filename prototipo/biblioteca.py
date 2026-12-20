# -*- coding: utf-8 -*-
"""
Biblioteca do FUSION - gerenciamento de fichas, empréstimos e evidências.
"""
import json
import os
import tempfile
import shutil
from typing import Any, Dict, List, Optional, Tuple

from prototipo.erros import ErroBiblioteca


def _normalizar_texto(texto: str) -> str:
    """
    Normaliza texto substituindo surrogates isolados por U+FFFD.
    Pares de surrogates válidos (emojis, etc.) são preservados.
    """
    if not isinstance(texto, str):
        return texto
    resultado = []
    i = 0
    while i < len(texto):
        cp = ord(texto[i])
        # High surrogate
        if 0xD800 <= cp <= 0xDBFF:
            if i + 1 < len(texto):
                next_cp = ord(texto[i + 1])
                if 0xDC00 <= next_cp <= 0xDFFF:
                    # Par válido - preserva ambos
                    resultado.append(texto[i])
                    resultado.append(texto[i + 1])
                    i += 2
                    continue
            # High surrogate isolado
            resultado.append('\ufffd')
            i += 1
        # Low surrogate isolado
        elif 0xDC00 <= cp <= 0xDFFF:
            resultado.append('\ufffd')
            i += 1
        else:
            resultado.append(texto[i])
            i += 1
    return ''.join(resultado)


class Biblioteca:
    """Biblioteca com persistência atômica e validação de evidências."""

    def __init__(self, raiz: str):
        self.raiz = os.path.abspath(raiz)
        self._arquivo_dados = os.path.join(self.raiz, 'biblioteca.json')
        self._arquivo_evidencias = os.path.join(self.raiz, 'evidencias.json')
        self._dados: Dict[str, Any] = {}
        self._evidencias: Dict[str, Any] = {}
        self._carregar()

    def _carregar(self) -> None:
        """Carrega dados e evidências do disco."""
        for arquivo, alvo in [(self._arquivo_dados, '_dados'), (self._arquivo_evidencias, '_evidencias')]:
            if os.path.exists(arquivo):
                try:
                    with open(arquivo, 'r', encoding='utf-8') as f:
                        setattr(self, alvo, json.load(f))
                except (json.JSONDecodeError, OSError):
                    setattr(self, alvo, {})
            else:
                setattr(self, alvo, {})

    def _persistir(self, dados: Dict[str, Any], arquivo: str) -> None:
        """
        Persiste dados atomicamente.
        Captura OSError, UnicodeError, TypeError, ValueError e converte para ErroBiblioteca.
        Garante que nenhum temporário sobra e disco fica intacto em caso de erro.
        """
        dirname = os.path.dirname(arquivo)
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                dir=dirname,
                delete=False,
                prefix='.tmp_',
                suffix='.json'
            ) as tmp:
                tmp_path = tmp.name
                json.dump(dados, tmp, ensure_ascii=False, separators=(',', ':'))
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_path, arquivo)
        except (OSError, UnicodeError, TypeError, ValueError) as e:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            raise ErroBiblioteca(f'Falha ao persistir {arquivo}: {e}') from e

    def _salvar_tudo(self) -> None:
        """Salva dados e evidências."""
        self._persistir(self._dados, self._arquivo_dados)
        self._persistir(self._evidencias, self._arquivo_evidencias)

    def _conferir_evidencia(self, evidencia: str) -> Tuple[str, int]:
        """
        Valida evidência no formato 'arquivo:linha'.
        Retorna (caminho_absoluto, linha).
        Levanta ErroBiblioteca se inválida.
        """
        if ':' not in evidencia:
            raise ErroBiblioteca(f'Evidência inválida (formato): {evidencia}')
        arquivo_rel, linha_str = evidencia.rsplit(':', 1)
        try:
            linha = int(linha_str)
        except ValueError:
            raise ErroBiblioteca(f'Evidência inválida (linha não numérica): {evidencia}')
        
        arquivo_abs = os.path.join(self.raiz, arquivo_rel)
        arquivo_real = os.path.realpath(arquivo_abs)
        raiz_real = os.path.realpath(self.raiz)
        
        if not arquivo_real.startswith(raiz_real + os.sep) and arquivo_real != raiz_real:
            raise ErroBiblioteca(f'Evidência fora da raiz: {evidencia}')
        
        if not os.path.isfile(arquivo_real):
            raise ErroBiblioteca(f'Arquivo de evidência não existe: {evidencia}')
        
        with open(arquivo_real, 'r', encoding='utf-8') as f:
            num_linhas = sum(1 for _ in f)
        
        if linha < 1 or linha > num_linhas:
            raise ErroBiblioteca(f'Linha fora do intervalo (1-{num_linhas}): {evidencia}')
        
        return arquivo_real, linha

    def registrar_ficha(self, vid: str, codigo: str, categoria: str = '',
                         origem: str = '', licenca: str = '',
                         executora: str = '', aplicacao: str = '',
                         evidencia: str = '') -> None:
        """Registra uma ficha com validação e normalização."""
        # Normaliza todos os campos de texto
        codigo = _normalizar_texto(codigo)
        categoria = _normalizar_texto(categoria)
        origem = _normalizar_texto(origem)
        licenca = _normalizar_texto(licenca)
        executora = _normalizar_texto(executora)
        aplicacao = _normalizar_texto(aplicacao)
        
        if evidencia:
            self._conferir_evidencia(evidencia)
            evidencia = _normalizar_texto(evidencia)
        
        self._dados[vid] = {
            'codigo': codigo,
            'categoria': categoria,
            'origem': origem,
            'licenca': licenca,
            'executora': executora,
            'aplicacao': aplicacao,
            'evidencia': evidencia
        }
        self._salvar_tudo()

    def emprestar(self, vid: str, codigo: str, versao: int) -> Dict[str, Any]:
        """Empresta uma ficha para edição."""
        if vid not in self._dados:
            raise ErroBiblioteca(f'Ficha não encontrada: {vid}')
        
        codigo = _normalizar_texto(codigo)
        
        ficha = self._dados[vid].copy()
        ficha['codigo'] = codigo
        ficha['versao'] = versao
        return ficha

    def devolver(self, vid: str, ficha: Dict[str, Any]) -> None:
        """Devolve uma ficha editada."""
        if vid not in self._dados:
            raise ErroBiblioteca(f'Ficha não encontrada: {vid}')
        
        codigo = _normalizar_texto(ficha.get('codigo', ''))
        ficha['codigo'] = codigo
        
        self._dados[vid] = ficha
        self._salvar_tudo()

    def registrar_evidencia(self, simbolo: str, evidencia: str) -> None:
        """Registra evidência para um símbolo."""
        arquivo_real, linha = self._conferir_evidencia(evidencia)
        evidencia_norm = _normalizar_texto(evidencia)
        self._evidencias[simbolo] = evidencia_norm
        self._salvar_tudo()

    def obter_evidencia(self, simbolo: str) -> Optional[str]:
        """Obtém evidência registrada para um símbolo."""
        return self._evidencias.get(simbolo)

    def listar_fichas(self) -> List[str]:
        """Lista IDs de todas as fichas."""
        return list(self._dados.keys())

    def obter_ficha(self, vid: str) -> Optional[Dict[str, Any]]:
        """Obtém uma ficha pelo ID."""
        return self._dados.get(vid)


def _simbolos(caminho: str) -> Dict[str, str]:
    """
    Coleta símbolos de um arquivo Python.
    DEPRECADO: use kernel.evidence.collect_symbols via import dinâmico.
    """
    import sys
    kernel_path = os.path.join(os.path.dirname(__file__), '..', 'kernel')
    sys.path.insert(0, kernel_path)
    try:
        from evidence import collect_symbols
        return collect_symbols(caminho)
    finally:
        sys.path.remove(kernel_path)


def format_evidence(simbolo: str, evidencia: str) -> str:
    """
    Formata evidência no novo formato.
    DEPRECADO: use kernel.evidence.format_evidence via import dinâmico.
    """
    import sys
    kernel_path = os.path.join(os.path.dirname(__file__), '..', 'kernel')
    sys.path.insert(0, kernel_path)
    try:
        from evidence import format_evidence as kernel_format
        return kernel_format(simbolo, evidencia)
    finally:
        sys.path.remove(kernel_path)


def verify_evidence(simbolo: str, evidencia_formatada: str) -> bool:
    """
    Verifica evidência formatada.
    DEPRECADO: use kernel.evidence.verify_evidence via import dinâmico.
    """
    import sys
    kernel_path = os.path.join(os.path.dirname(__file__), '..', 'kernel')
    sys.path.insert(0, kernel_path)
    try:
        from evidence import verify_evidence as kernel_verify
        return kernel_verify(simbolo, evidencia_formatada)
    finally:
        sys.path.remove(kernel_path)


# Aliases para compatibilidade
normalizar_texto = _normalizar_texto
simbolos = _simbolos
