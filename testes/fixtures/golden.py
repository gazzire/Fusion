# -*- coding: utf-8 -*-
"""Fixture para teste de hash golden (E28)."""

def funcao_golden(x: int, y: int) -> int:
    """Função com assinatura e corpo estáveis."""
    return x + y


class ClasseGolden:
    """Classe para teste de hash."""
    
    def metodo_golden(self, valor: str) -> str:
        return f'valor: {valor}'
