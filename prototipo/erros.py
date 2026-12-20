# -*- coding: utf-8 -*-
"""Exceções do protótipo FUSION."""


class ErroFusion(Exception):
    """Exceção base do FUSION."""
    pass


class ErroBiblioteca(ErroFusion):
    """Erro na biblioteca."""
    pass


class ErroDisputa(ErroFusion):
    """Erro em disputa."""
    pass


class ErroPorteiro(ErroFusion):
    """Erro no porteiro."""
    pass


class ErroJuiz(ErroFusion):
    """Erro no juiz."""
    pass


class ErroMotor(ErroFusion):
    """Erro no motor."""
    pass
