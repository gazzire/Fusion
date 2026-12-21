"""Porteira do vazio da FUSION.

Biblioteca padrão apenas. Vazio nunca conta como aprovação: vazio é ausência
de prova, e ausência de prova é o estado sem_prova, nunca rodada limpa nem
falha de código. Recusa fechada: nada aprova por omissão.
"""
from __future__ import annotations

import math
from typing import Any

ORIGENS = ("governanta", "gemini", "claude")
APROVADO, REPROVADO, SEM_PROVA = "aprovado", "reprovado", "sem_prova"


class PorteiraErro(Exception):
    """Base de todas as recusas deste módulo."""


class VazioErro(PorteiraErro):
    """Ausência de prova: vazio ou ausente. Leva ao estado sem_prova."""


class MalformadoErro(PorteiraErro):
    """Dado presente mas inválido (tipo errado, negativo, origem fora da lista)."""


class ConstrucaoAusente(VazioErro):
    pass


class ConstrucaoVazia(VazioErro):
    pass


class ArquivoVazio(VazioErro):
    pass


class ConjuntoAusente(VazioErro):
    pass


class ConjuntoVazio(VazioErro):
    pass


class CasoSemIdentificador(VazioErro):
    pass


class CasoSemCriterio(VazioErro):
    pass


class MedicaoAusente(VazioErro):
    pass


class TempoAusente(VazioErro):
    pass


class OrigemAusente(VazioErro):
    pass


class TipoErrado(MalformadoErro):
    pass


class TempoNegativo(MalformadoErro):
    pass


class OrigemInvalida(MalformadoErro):
    pass


def _texto_cheio(valor: Any) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def conferir_construcao(arquivos_aplicados: Any) -> bool:
    """Recusa construção ausente, vazia, ou com arquivo de conteúdo vazio/só espaços."""
    if arquivos_aplicados is None:
        raise ConstrucaoAusente("lista de arquivos aplicados ausente")
    if not isinstance(arquivos_aplicados, dict):
        raise TipoErrado("arquivos_aplicados deve ser dict caminho -> conteúdo")
    if not arquivos_aplicados:
        raise ConstrucaoVazia("construção vazia: nenhum arquivo aplicado")
    for caminho, conteudo in arquivos_aplicados.items():
        if not isinstance(caminho, str) or not caminho.strip():
            raise TipoErrado("caminho de arquivo deve ser texto não vazio")
        if conteudo is None:
            raise ArquivoVazio(f"arquivo sem conteúdo: {caminho}")
        if isinstance(conteudo, bytes):
            vazio = not conteudo.strip()
        elif isinstance(conteudo, str):
            vazio = not conteudo.strip()
        else:
            raise TipoErrado(f"conteúdo de {caminho} deve ser texto ou bytes")
        if vazio:
            raise ArquivoVazio(f"arquivo vazio ou só com espaços: {caminho}")
    return True


def conferir_conjunto_escondido(casos: Any) -> bool:
    """Recusa conjunto ausente, vazio, ou caso sem identificador ou sem critério de aprovação."""
    if casos is None:
        raise ConjuntoAusente("conjunto escondido ausente")
    if not isinstance(casos, list):
        raise TipoErrado("casos deve ser lista")
    if not casos:
        raise ConjuntoVazio("conjunto escondido vazio não é limpo: é sem prova")
    vistos: set[str] = set()
    for i, caso in enumerate(casos):
        if not isinstance(caso, dict):
            raise TipoErrado(f"caso {i} deve ser dict")
        if not _texto_cheio(caso.get("id")):
            raise CasoSemIdentificador(f"caso {i} sem identificador")
        if caso["id"] in vistos:
            raise CasoSemIdentificador(f"identificador de caso repetido: {caso['id']!r}")
        vistos.add(caso["id"])
        if not _texto_cheio(caso.get("criterio_aprovacao")):
            raise CasoSemCriterio(f"caso {caso.get('id')!r} sem critério de aprovação declarado")
    return True


def conferir_medicao(medicao: Any) -> bool:
    """Recusa medição ausente, tempo ausente ou negativo, e origem fora de governanta/gemini/claude."""
    if medicao is None:
        raise MedicaoAusente("resultado sem medição registrada")
    if not isinstance(medicao, dict):
        raise TipoErrado("medicao deve ser dict")
    if not medicao:
        raise MedicaoAusente("medição vazia")
    tempo = medicao.get("tempo_ms")
    if tempo is None:
        raise TempoAusente("tempo_ms ausente na medição")
    if isinstance(tempo, bool) or not isinstance(tempo, int):
        raise TipoErrado("tempo_ms deve ser inteiro de milissegundos")
    if tempo < 0:
        raise TempoNegativo(f"tempo_ms negativo: {tempo}")
    origem = medicao.get("origem")
    if origem is None or (isinstance(origem, str) and not origem.strip()):
        raise OrigemAusente("origem da medição não declarada")
    if not isinstance(origem, str):
        raise TipoErrado("origem deve ser texto")
    if origem not in ORIGENS:
        raise OrigemInvalida(f"origem fora da lista {ORIGENS}: {origem!r}")
    return True


def veredito_da_porteira(construcao: Any, conjunto_escondido: Any, medicao: Any) -> dict:
    """Estado fechado: aprovado, reprovado ou sem_prova, com os motivos nomeados.

    Qualquer vazio ou ausência em qualquer dos três lados dá sem_prova. sem_prova
    não aprova, não reprova o código e não conta como rodada limpa. reprovado só
    ocorre quando os três lados têm conteúdo mas algum está malformado.
    """
    motivos = []
    for lado, conferir, valor in (
        ("construcao", conferir_construcao, construcao),
        ("conjunto_escondido", conferir_conjunto_escondido, conjunto_escondido),
        ("medicao", conferir_medicao, medicao),
    ):
        try:
            conferir(valor)
        except PorteiraErro as exc:
            motivos.append({"lado": lado, "erro": type(exc).__name__, "mensagem": str(exc),
                            "vazio": isinstance(exc, VazioErro)})
    if not motivos:
        estado = APROVADO
    elif any(m["vazio"] for m in motivos):
        estado = SEM_PROVA
    else:
        estado = REPROVADO
    return {"estado": estado, "motivos": motivos, "rodada_limpa": estado == APROVADO}
