"""Proposta minima do Seguranca da FUSION.

Biblioteca padrao somente. Duas conferencias, sem escrita e sem correcao de
conteudo:

1. Mascaramento de segredos antes de qualquer registro: padroes de chave,
   token e senha sao trocados pelo marcador fixo e o valor nunca aparece no
   texto mascarado, em achado ou em erro.
2. Auditoria de permissao minima de fluxos: le o YAML dos fluxos como texto
   e reprova fluxo com permissions write-all ou sem permissions declarada,
   nomeando o fluxo reprovado.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Mapping

MARCADOR = "[SEGREDO-MASCARADO]"

MOTIVO_WRITE_ALL = "permissoes_write_all"
MOTIVO_PERMISSOES_AUSENTES = "permissoes_ausentes"
MOTIVO_FLUXO_ILEGIVEL = "fluxo_ilegivel"

_PALAVRA_SEGREDO = (
    r"(?:password|passwd|pwd|senha|secret|segredo|token|api[_-]?key|"
    r"access[_-]?token|auth[_-]?token|private[_-]?key|chave[_-]?privada)"
)

_PADROES_VALOR = [
    ("chave_acesso_provedor", re.compile(
        r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
        r"|\bAIza[0-9A-Za-z_\-]{35}\b"
        r"|\bsk-[A-Za-z0-9_\-]{20,}"
        r"|\bgsk_[A-Za-z0-9]{20,}"
        r"|\bxai-[A-Za-z0-9]{20,}"
        r"|\bpplx-[A-Za-z0-9]{20,}"
        r"|\bhf_[A-Za-z0-9]{20,}"
        r"|\br8_[A-Za-z0-9]{20,}"
        r"|\b[sr]k_live_[0-9A-Za-z]{16,}"
        r"|\bxox[abprs]-[0-9A-Za-z\-]{10,}"
        r"|\bSG\.[0-9A-Za-z_\-]{16,}\.[0-9A-Za-z_\-]{16,}")),
    ("token_github", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{22,}")),
    ("token_portador", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{8,}")),
    ("senha_em_endereco", re.compile(
        r"(?<![\w.+-])[\w.+-]+:[^\s@:/'\"<>]{3,}@[\w-]+(?:\.[\w-]+)+")),
]

_BLOCO_CHAVE_PRIVADA = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"
    r"(?:.*?-----END (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----)?",
    re.DOTALL,
)

_ATRIBUICAO = re.compile(
    r"(?i)(?<![\w])[\w.\-]*" + _PALAVRA_SEGREDO + r"(?:[_-]?(?:key|value|string|code))?[\"']?[ \t]*(?::|=)(?!=)[ \t]*"
    r"(?:\"(?P<dq>[^\"\n]*)\"|'(?P<sq>[^'\n]*)'|(?P<nu>[^\s#,;)\]}\"']+))"
)

_REFERENCIA = re.compile(
    r"(?i)^(?:\$|<|\{\{|%\(|os\.|getenv|environ|null$|none$|true$|false$|input|getpass|secrets\.|self\.|env\b)"
)

_CHAVE_SECRETA = re.compile(r"(?i)" + _PALAVRA_SEGREDO)


class SegurancaMinimaErro(Exception):
    """Recusa nomeada da proposta minima do Seguranca."""


def _intervalos(texto: str) -> list[tuple[str, int, int]]:
    achados: list[tuple[str, int, int]] = []
    for casamento in _BLOCO_CHAVE_PRIVADA.finditer(texto):
        achados.append(("chave_privada", casamento.start(), casamento.end()))
    for tipo, padrao in _PADROES_VALOR:
        for casamento in padrao.finditer(texto):
            achados.append((tipo, casamento.start(), casamento.end()))
    for casamento in _ATRIBUICAO.finditer(texto):
        for grupo in ("dq", "sq", "nu"):
            valor = casamento.group(grupo)
            if valor is None:
                continue
            if len(valor) < 4 or _REFERENCIA.match(valor):
                break
            inicio, fim = casamento.span(grupo)
            achados.append(("atribuicao_segredo", inicio, fim))
            break
    return sorted(achados, key=lambda item: (item[1], item[2], item[0]))


def detectar_segredos(texto: Any) -> list[dict]:
    """Achados com tipo e posicao (linha, coluna). Nunca devolve o valor."""
    if not isinstance(texto, str):
        raise SegurancaMinimaErro("texto deve ser str")
    achados: list[dict] = []
    for tipo, inicio, _fim in _intervalos(texto):
        linha = texto.count("\n", 0, inicio) + 1
        coluna = inicio - (texto.rfind("\n", 0, inicio) + 1) + 1
        achados.append({"tipo": tipo, "linha": linha, "coluna": coluna})
    return achados


def mascarar_segredos(texto: Any) -> str:
    """Troca cada valor de segredo pelo marcador. O resto do texto fica igual."""
    if not isinstance(texto, str):
        raise SegurancaMinimaErro("texto deve ser str")
    intervalos: list[list[int]] = []
    for _tipo, inicio, fim in _intervalos(texto):
        if intervalos and inicio <= intervalos[-1][1]:
            intervalos[-1][1] = max(intervalos[-1][1], fim)
        else:
            intervalos.append([inicio, fim])
    saida: list[str] = []
    cursor = 0
    for inicio, fim in intervalos:
        saida.append(texto[cursor:inicio])
        saida.append(MARCADOR)
        cursor = fim
    saida.append(texto[cursor:])
    return "".join(saida)


def mascarar_registro(dados: Any) -> Any:
    """Mascaramento antes de qualquer registro, em texto ou estrutura.

    Em dicionarios, o valor de chave com nome de segredo e trocado inteiro
    pelo marcador. Textos passam pelo mascaramento de padroes. Listas e
    tuplas sao percorridas por dentro. O restante nao muda.
    """
    if isinstance(dados, str):
        return mascarar_segredos(dados)
    if isinstance(dados, dict):
        saida: dict[Any, Any] = {}
        for chave, valor in dados.items():
            if isinstance(chave, str) and _CHAVE_SECRETA.search(chave):
                saida[chave] = MARCADOR if valor is not None else None
            else:
                saida[chave] = mascarar_registro(valor)
        return saida
    if isinstance(dados, list):
        return [mascarar_registro(item) for item in dados]
    if isinstance(dados, tuple):
        return tuple(mascarar_registro(item) for item in dados)
    return dados


def preparar_para_registro(dados: Any) -> Any:
    """Porta de registro: nada entra em diario ou arquivo sem passar daqui."""
    return mascarar_registro(dados)


_LINHA_PERMISSOES = re.compile(r"^(?P<recuo>[ \t]*)permissions[ \t]*:[ \t]*(?P<valor>.*?)[ \t]*$")


def _valor_sem_comentario(valor: str) -> str:
    return valor.split("#", 1)[0].strip().strip("\"'")


def auditar_fluxo(nome: Any, texto_yaml: Any) -> dict:
    """Audita um fluxo lido como texto.

    Reprova, nomeando o fluxo, quando permissions esta ausente ou quando
    qualquer bloco de permissions declara write-all. Permissions declarada
    com escopos de leitura, ou bloco vazio, passa nesta auditoria minima.
    """
    fluxo = str(nome).strip() if nome is not None else ""
    if not fluxo:
        return {"fluxo": fluxo, "ok": False, "motivos": [MOTIVO_FLUXO_ILEGIVEL]}
    if not isinstance(texto_yaml, str) or not texto_yaml.strip():
        return {"fluxo": fluxo, "ok": False, "motivos": [MOTIVO_FLUXO_ILEGIVEL]}
    linhas = texto_yaml.splitlines()
    blocos: list[tuple[int, str, int]] = []
    for indice, linha in enumerate(linhas):
        casamento = _LINHA_PERMISSOES.match(linha)
        if casamento:
            blocos.append((indice, _valor_sem_comentario(casamento.group("valor")), len(casamento.group("recuo"))))
    if not blocos:
        return {"fluxo": fluxo, "ok": False, "motivos": [MOTIVO_PERMISSOES_AUSENTES]}
    motivos: list[str] = []
    for indice, valor, recuo in blocos:
        if valor.lower() == "write-all":
            motivos.append(MOTIVO_WRITE_ALL)
            continue
        if valor:
            continue
        for seguinte in linhas[indice + 1:]:
            if not seguinte.strip() or seguinte.lstrip().startswith("#"):
                continue
            recuo_seguinte = len(seguinte) - len(seguinte.lstrip(" \t"))
            if recuo_seguinte <= recuo:
                break
            conteudo = seguinte.strip().lower()
            if conteudo.startswith("- "):
                conteudo = conteudo[2:].strip()
            if conteudo == "write-all" or conteudo.endswith(": write-all"):
                motivos.append(MOTIVO_WRITE_ALL)
                break
    motivos_unicos = sorted(set(motivos))
    return {"fluxo": fluxo, "ok": not motivos_unicos, "motivos": motivos_unicos}


def auditar_fluxos(fluxos: Any) -> dict:
    """Audita varios fluxos. Devolve o veredito geral e cada fluxo nomeado.

    Aceita dicionario de nome para texto, ou lista de pares (nome, texto).
    Lista vazia reprova: sem fluxo auditado, nao ha permissao minima provada.
    """
    if isinstance(fluxos, Mapping):
        itens = list(fluxos.items())
    elif isinstance(fluxos, Iterable) and not isinstance(fluxos, (str, bytes)):
        itens = []
        for item in fluxos:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                itens.append((item[0], item[1]))
            elif isinstance(item, Mapping):
                itens.append((item.get("nome") or item.get("fluxo"), item.get("texto") or item.get("yaml") or ""))
            else:
                itens.append((None, None))
    else:
        itens = []
    detalhes = [auditar_fluxo(nome, texto) for nome, texto in itens]
    reprovados = [d for d in detalhes if not d["ok"]]
    if not detalhes:
        return {
            "ok": False,
            "motivo": MOTIVO_FLUXO_ILEGIVEL,
            "reprovados": [],
            "detalhes": [],
        }
    return {
        "ok": not reprovados,
        "motivo": None if not reprovados else reprovados[0]["motivos"][0],
        "reprovados": reprovados,
        "detalhes": detalhes,
    }
