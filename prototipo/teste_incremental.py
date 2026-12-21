"""Item 4: teste incremental.

Testa primeiro o que mudou. A suite inteira so roda no julgamento
final. A selecao usa o mapa arquivo de codigo -> arquivo de teste por
nome e por importacao declarada nos testes.
"""
from __future__ import annotations

import re
from pathlib import Path


def _modulo_do_caminho(caminho):
    partes = Path(caminho).with_suffix("").parts
    return ".".join(partes)


def testes_que_importam(raiz, modulo):
    achados = []
    padrao = re.compile(r"(?:from|import)\s+" + re.escape(modulo) + r"\b")
    for teste in sorted((Path(raiz) / "testes").glob("test_*.py")):
        if padrao.search(teste.read_text(encoding="utf-8", errors="ignore")):
            achados.append(teste.name)
    return achados


def selecionar_testes(raiz, arquivos_alterados, julgamento_final=False):
    """Devolve (testes_selecionados, suite_inteira).

    julgamento_final=True devolve a suite inteira. Sem arquivos de
    codigo alterados, devolve lista vazia com suite_inteira=False.
    Alteracao em arquivo de teste seleciona o proprio teste.
    Alteracao sem teste correspondente marca suite_inteira=True, para
    nao deixar codigo sem prova passar em silencio.
    """
    raiz = Path(raiz)
    todos = sorted(p.name for p in (raiz / "testes").glob("test_*.py"))
    if julgamento_final:
        return todos, True
    selecionados = set()
    sem_prova = False
    for caminho in arquivos_alterados:
        nome = Path(caminho).name
        if nome.startswith("test_") and nome.endswith(".py"):
            selecionados.add(nome)
            continue
        if not caminho.endswith(".py"):
            continue
        modulo = _modulo_do_caminho(caminho)
        achados = testes_que_importam(raiz, modulo)
        direto = "test_" + Path(caminho).stem + ".py"
        if direto in todos:
            achados.append(direto)
        if achados:
            selecionados.update(achados)
        else:
            sem_prova = True
    if sem_prova:
        return todos, True
    return sorted(selecionados), False
