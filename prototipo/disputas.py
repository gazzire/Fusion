# -*- coding: utf-8 -*-
"""
Resolução de disputas e validação de evidências do FUSION.
"""
import os
import json
import sys
from typing import Dict, List, Optional, Tuple, Any

from prototipo.erros import ErroDisputa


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


def _validar_evidencia(evidencia: str, raiz: str) -> Tuple[str, int]:
    """
    Valida evidência no formato 'arquivo:linha' ou formato novo.
    Retorna (caminho_absoluto, linha).
    Levanta ErroDisputa se inválida.
    Regras:
    - Caminho resolvido (os.path.realpath) deve ficar dentro da raiz
    - '..' e symlinks para fora são recusados
    - No formato antigo, linha deve estar entre 1 e número de linhas do arquivo
    """
    raiz_real = os.path.realpath(raiz)
    
    # Formato novo: simbolo@hash:arquivo:linha
    if '@' in evidencia and ':' in evidencia.split('@', 1)[1]:
        try:
            _, resto = evidencia.split('@', 1)
            hash_parte, arquivo_rel, linha_str = resto.rsplit(':', 2)
            linha = int(linha_str)
        except ValueError:
            raise ErroDisputa(f'Evidência formato novo inválida: {evidencia}')
        
        arquivo_abs = os.path.join(raiz, arquivo_rel)
        arquivo_real = os.path.realpath(arquivo_abs)
        
        if not arquivo_real.startswith(raiz_real + os.sep) and arquivo_real != raiz_real:
            raise ErroDisputa(f'Evidência fora da raiz: {evidencia}')
        
        if not os.path.isfile(arquivo_real):
            raise ErroDisputa(f'Arquivo de evidência não existe: {evidencia}')
        
        with open(arquivo_real, 'r', encoding='utf-8') as f:
            num_linhas = sum(1 for _ in f)
        
        if linha < 1 or linha > num_linhas:
            raise ErroDisputa(f'Linha fora do intervalo (1-{num_linhas}): {evidencia}')
        
        return arquivo_real, linha
    
    # Formato antigo: arquivo:linha
    if ':' not in evidencia:
        raise ErroDisputa(f'Evidência inválida (formato): {evidencia}')
    
    arquivo_rel, linha_str = evidencia.rsplit(':', 1)
    try:
        linha = int(linha_str)
    except ValueError:
        raise ErroDisputa(f'Evidência inválida (linha não numérica): {evidencia}')
    
    arquivo_abs = os.path.join(raiz, arquivo_rel)
    arquivo_real = os.path.realpath(arquivo_abs)
    
    if not arquivo_real.startswith(raiz_real + os.sep) and arquivo_real != raiz_real:
        raise ErroDisputa(f'Evidência fora da raiz: {evidencia}')
    
    if not os.path.isfile(arquivo_real):
        raise ErroDisputa(f'Arquivo de evidência não existe: {evidencia}')
    
    with open(arquivo_real, 'r', encoding='utf-8') as f:
        num_linhas = sum(1 for _ in f)
    
    if linha < 1 or linha > num_linhas:
        raise ErroDisputa(f'Linha fora do intervalo (1-{num_linhas}): {evidencia}')
    
    return arquivo_real, linha


def _simbolos(caminho: str) -> Dict[str, str]:
    """
    Coleta símbolos de um arquivo Python.
    DEPRECADO: use kernel.evidence.collect_symbols via import dinâmico.
    """
    kernel_path = os.path.join(os.path.dirname(__file__), '..', 'kernel')
    sys.path.insert(0, kernel_path)
    try:
        from evidence import collect_symbols
        return collect_symbols(caminho)
    finally:
        sys.path.remove(kernel_path)


def resolver_disputa(evidencias: List[str], raiz: str) -> Dict[str, Any]:
    """Resolve uma disputa validando todas as evidências."""
    resultados = {}
    for ev in evidencias:
        try:
            arquivo, linha = _validar_evidencia(ev, raiz)
            resultados[ev] = {'valida': True, 'arquivo': arquivo, 'linha': linha}
        except ErroDisputa as e:
            resultados[ev] = {'valida': False, 'erro': str(e)}
    return resultados


def format_evidence(simbolo: str, evidencia: str) -> str:
    """
    Formata evidência no novo formato.
    DEPRECADO: use kernel.evidence.format_evidence via import dinâmico.
    """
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
    kernel_path = os.path.join(os.path.dirname(__file__), '..', 'kernel')
    sys.path.insert(0, kernel_path)
    try:
        from evidence import verify_evidence as kernel_verify
        return kernel_verify(simbolo, evidencia_formatada)
    finally:
        sys.path.remove(kernel_path)


# Aliases para compatibilidade
normalizar_texto = _normalizar_texto
validar_evidencia = _validar_evidencia
simbolos = _simbolos
