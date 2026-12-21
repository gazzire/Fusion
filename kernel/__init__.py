# -*- coding: utf-8 -*-
"""Kernel do FUSION - evidência canônica."""

from .evidence import (
    collect_symbols,
    format_evidence,
    verify_evidence,
    _canonical_ast_serialization,
    _canonical_ast_sha256,
)

__all__ = [
    'collect_symbols',
    'format_evidence',
    'verify_evidence',
    '_canonical_ast_serialization',
    '_canonical_ast_sha256',
]
