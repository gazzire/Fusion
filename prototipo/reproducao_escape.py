"""Reproducao executavel dos escapes, conferida pelo juiz.

Cada escape confirmado carrega uma reproducao: {"comando": [argv...], "saida_esperada": "..."}.
O juiz roda a reproducao nas duas arvores, a anterior (com o defeito) e a corrigida:

- passa no corrigido e falha no anterior  -> item aprovado;
- passa no anterior (nao reproduz)        -> reprovado, "reproducao_nao_reproduz";
- falha no corrigido (nao corrige)        -> reprovado, "correcao_nao_corrige";
- reproducao ausente ou vazia             -> sem_prova, "reproducao_ausente";
- reproducao malformada                   -> reprovado, "reproducao_invalida";
- comando que nao executa (tempo, SO)     -> sem_prova, "reproducao_nao_executou".

"Passa" = codigo de saida 0 e saida padrao igual a saida esperada (fim de linha e espacos finais
ignorados). O comando e uma lista de argumentos, sem shell; "python" vira o interprete atual.
Biblioteca padrao apenas, sem rede no codigo. sem_prova nunca e rodada limpa nem falha de codigo.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

APROVADO, REPROVADO, SEM_PROVA = "aprovado", "reprovado", "sem_prova"
TEMPO_MAXIMO_S = 60


class ReproducaoErro(Exception):
    pass


def _normalizar(texto: str) -> str:
    return "\n".join(l.rstrip() for l in texto.replace("\r\n", "\n").replace("\r", "\n").strip().split("\n"))


def validar_reproducao(reproducao: Any) -> dict:
    """Devolve a reproducao validada ou levanta ReproducaoErro('ausente'|'invalida', motivo)."""
    if reproducao is None or reproducao == {} or reproducao == "":
        raise ReproducaoErro("reproducao_ausente")
    if not isinstance(reproducao, dict):
        raise ReproducaoErro("reproducao_invalida:nao_e_objeto")
    comando, saida = reproducao.get("comando"), reproducao.get("saida_esperada")
    if comando is None and saida is None:
        raise ReproducaoErro("reproducao_ausente")
    if (not isinstance(comando, list) or not comando
            or not all(isinstance(a, str) and a.strip() for a in comando)):
        raise ReproducaoErro("reproducao_invalida:comando_deve_ser_lista_de_textos")
    if not isinstance(saida, str):
        raise ReproducaoErro("reproducao_invalida:saida_esperada_deve_ser_texto")
    return {"comando": list(comando), "saida_esperada": saida}


def _rodar(comando: list, raiz: Path, executar: Callable | None) -> tuple[bool, str]:
    """(passou, detalhe). Levanta ReproducaoErro('reproducao_nao_executou') se nao rodou."""
    executar = subprocess.run if executar is None else executar
    argv = [sys.executable if comando[0] == "python" else comando[0]] + comando[1:]
    try:
        p = executar(argv, cwd=str(raiz), capture_output=True, text=True, timeout=TEMPO_MAXIMO_S,
                     env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReproducaoErro("reproducao_nao_executou:%s" % type(exc).__name__) from exc
    return p.returncode == 0, p.stdout or ""


def conferir_escape(escape: Any, raiz_corrigida: Any, raiz_anterior: Any, executar: Callable | None = None) -> dict:
    ident = escape.get("id", "?") if isinstance(escape, dict) else "?"
    base = {"id": ident, "estado": SEM_PROVA, "motivo": None}
    try:
        rep = validar_reproducao(escape.get("reproducao") if isinstance(escape, dict) else None)
    except ReproducaoErro as exc:
        motivo = str(exc)
        base.update(estado=SEM_PROVA if motivo == "reproducao_ausente" else REPROVADO, motivo=motivo)
        return base
    esperado = _normalizar(rep["saida_esperada"])
    try:
        ok_ant, saida_ant = _rodar(rep["comando"], Path(raiz_anterior), executar)
        ok_cor, saida_cor = _rodar(rep["comando"], Path(raiz_corrigida), executar)
    except ReproducaoErro as exc:
        base.update(estado=SEM_PROVA, motivo=str(exc))
        return base
    passa_anterior = ok_ant and _normalizar(saida_ant) == esperado
    passa_corrigido = ok_cor and _normalizar(saida_cor) == esperado
    if passa_anterior:
        base.update(estado=REPROVADO, motivo="reproducao_nao_reproduz")
    elif not passa_corrigido:
        base.update(estado=REPROVADO, motivo="correcao_nao_corrige")
    else:
        base.update(estado=APROVADO, motivo=None)
    return base


def conferir_escapes(escapes: Any, raiz_corrigida: Any, raiz_anterior: Any, executar: Callable | None = None) -> dict:
    """Aprovado so se todos aprovam. Reprovado vale mais que sem_prova. Lista vazia e sem_prova."""
    if not isinstance(escapes, (list, tuple)) or not escapes:
        return {"estado": SEM_PROVA, "itens": [], "motivos": ["reproducao_ausente:nenhum_escape_declarado"]}
    itens = [conferir_escape(e, raiz_corrigida, raiz_anterior, executar) for e in escapes]
    estados = {i["estado"] for i in itens}
    estado = REPROVADO if REPROVADO in estados else SEM_PROVA if SEM_PROVA in estados else APROVADO
    return {"estado": estado, "itens": itens,
            "motivos": ["%s:%s" % (i["id"], i["motivo"]) for i in itens if i["motivo"]]}
