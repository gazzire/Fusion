"""Conjunto escondido real da FUSION, fora da arvore de construcao.

Biblioteca padrao somente. O conjunto de julgamento vive fora da construcao:
o caminho vem da variavel de ambiente FUSION_CONJUNTO_ESCONDIDO ou de caminho
declarado na chamada. Conjunto ausente ou vazio recusa com motivo nomeado e
nunca nasce limpo: sem conjunto, o julgamento fecha SEM_PROVA com o motivo
conjunto_ausente. A impressao sha256 do conjunto acompanha cada julgamento
para proveniencia. O conteudo dos casos nunca aparece em recusa ou registro.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

VARIAVEL_AMBIENTE = "FUSION_CONJUNTO_ESCONDIDO"

STATUS_PASSOU = "PASSOU"
STATUS_FALHOU = "FALHOU"
STATUS_SEM_PROVA = "SEM_PROVA"

MOTIVO_CONJUNTO_AUSENTE = "conjunto_ausente"
MOTIVO_CONJUNTO_VAZIO = "conjunto_vazio"
MOTIVO_CONJUNTO_ILEGIVEL = "conjunto_ilegivel"
MOTIVO_CONJUNTO_DENTRO_DA_CONSTRUCAO = "conjunto_dentro_da_construcao"
MOTIVO_CASO_INVALIDO = "caso_invalido"
MOTIVO_CASO_REPROVADO = "caso_reprovado"
MOTIVO_SEM_RESULTADO = "sem_resultado"
MOTIVO_RESULTADO_INVALIDO = "resultado_invalido"
MOTIVO_RESULTADO_SEM_CASO = "resultado_sem_caso"


class RecusaConjunto(Exception):
    """Recusa nomeada do conjunto escondido. Nunca carrega o conteudo dos casos."""

    def __init__(self, motivo: str, detalhe: str = "") -> None:
        self.motivo = motivo
        super().__init__(f"{motivo} ({detalhe})" if detalhe else motivo)


@dataclass(frozen=True)
class ConjuntoEscondido:
    """Conjunto carregado de fora da construcao, com impressao de proveniencia."""

    caminho: str
    casos: tuple[dict, ...]
    sha256: str

    @property
    def total(self) -> int:
        return len(self.casos)

    @property
    def identificadores(self) -> tuple[str, ...]:
        return tuple(str(caso["id"]) for caso in self.casos)


def _canonico(valor: Any) -> bytes:
    return json.dumps(
        valor, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def impressao_sha256(casos: Any) -> str:
    """Impressao sha256 do conjunto sobre o conteudo canonico dos casos."""
    return hashlib.sha256(_canonico({"casos": list(casos)})).hexdigest()


def _validar_casos(casos: Any) -> list[dict]:
    if not isinstance(casos, list):
        raise RecusaConjunto(MOTIVO_CONJUNTO_ILEGIVEL, detalhe="casos deve ser lista")
    if not casos:
        raise RecusaConjunto(MOTIVO_CONJUNTO_VAZIO, detalhe="conjunto vazio nunca e limpo")
    vistos: set[str] = set()
    for indice, caso in enumerate(casos):
        if not isinstance(caso, dict):
            raise RecusaConjunto(MOTIVO_CASO_INVALIDO, detalhe=f"caso {indice} deve ser objeto")
        identificador = caso.get("id")
        if not isinstance(identificador, str) or not identificador.strip():
            raise RecusaConjunto(MOTIVO_CASO_INVALIDO, detalhe=f"caso {indice} sem identificador")
        if identificador in vistos:
            raise RecusaConjunto(MOTIVO_CASO_INVALIDO, detalhe=f"identificador repetido: {identificador}")
        vistos.add(identificador)
        try:
            _canonico(caso)
        except (TypeError, ValueError) as exc:
            raise RecusaConjunto(MOTIVO_CASO_INVALIDO, detalhe=f"caso {identificador} nao e JSON puro") from exc
    return casos


def resolver_caminho(
    caminho_declarado: Any = None,
    ambiente: Mapping[str, str] | None = None,
) -> Path | None:
    """Resolve o caminho do conjunto: declarado na chamada ou variavel de ambiente."""
    if isinstance(caminho_declarado, (str, Path)) and str(caminho_declarado).strip():
        return Path(caminho_declarado)
    fonte = os.environ if ambiente is None else ambiente
    da_variavel = fonte.get(VARIAVEL_AMBIENTE)
    if isinstance(da_variavel, str) and da_variavel.strip():
        return Path(da_variavel.strip())
    return None


def _ler_casos_do_arquivo(arquivo: Path) -> list[dict]:
    try:
        texto = arquivo.read_text(encoding="utf-8")
    except OSError as exc:
        raise RecusaConjunto(MOTIVO_CONJUNTO_ILEGIVEL, detalhe="arquivo do conjunto nao pode ser lido") from exc
    if not texto.strip():
        raise RecusaConjunto(MOTIVO_CONJUNTO_VAZIO, detalhe="arquivo do conjunto vazio")
    if arquivo.suffix.lower() == ".jsonl":
        casos: list[Any] = []
        for linha in texto.splitlines():
            if not linha.strip():
                continue
            try:
                casos.append(json.loads(linha))
            except ValueError as exc:
                raise RecusaConjunto(MOTIVO_CONJUNTO_ILEGIVEL, detalhe="linha do conjunto nao e JSON") from exc
        return _validar_casos(casos)
    try:
        dados = json.loads(texto)
    except ValueError as exc:
        raise RecusaConjunto(MOTIVO_CONJUNTO_ILEGIVEL, detalhe="arquivo do conjunto nao e JSON") from exc
    if isinstance(dados, dict) and isinstance(dados.get("casos"), list):
        dados = dados["casos"]
    return _validar_casos(dados)


def carregar_conjunto(
    caminho_declarado: Any = None,
    raiz_construcao: Any = None,
    ambiente: Mapping[str, str] | None = None,
) -> ConjuntoEscondido:
    """Carrega o conjunto de fora da arvore de construcao.

    Sem caminho resolvido, sem arquivo ou com arquivo vazio, recusa com motivo
    nomeado. Caminho dentro da raiz de construcao declarada tambem recusa:
    a construcao nunca le o proprio julgamento.
    """
    caminho = resolver_caminho(caminho_declarado, ambiente)
    if caminho is None:
        raise RecusaConjunto(
            MOTIVO_CONJUNTO_AUSENTE,
            detalhe=f"nenhum caminho declarado e variavel {VARIAVEL_AMBIENTE} ausente",
        )
    resolvido = caminho.resolve()
    if raiz_construcao is not None and str(raiz_construcao).strip():
        raiz = Path(raiz_construcao).resolve()
        try:
            resolvido.relative_to(raiz)
        except ValueError:
            pass
        else:
            raise RecusaConjunto(
                MOTIVO_CONJUNTO_DENTRO_DA_CONSTRUCAO,
                detalhe="o conjunto escondido nao pode ficar dentro da arvore de construcao",
            )
    if not resolvido.is_file():
        raise RecusaConjunto(MOTIVO_CONJUNTO_AUSENTE, detalhe="arquivo do conjunto nao existe")
    casos = _ler_casos_do_arquivo(resolvido)
    return ConjuntoEscondido(
        caminho=str(resolvido),
        casos=tuple(casos),
        sha256=impressao_sha256(casos),
    )


def julgar_com_conjunto(conjunto: Any, resultados: Any) -> dict:
    """Julga resultados contra o conjunto. Sem conjunto, fecha SEM_PROVA.

    PASSOU somente com conjunto presente e todos os casos aprovados. Caso sem
    resultado, resultado invalido ou resultado sem caso fecha FALHOU nomeado.
    O registro carrega a impressao sha256 do conjunto para proveniencia e
    nunca carrega o conteudo dos casos.
    """
    if conjunto is None:
        return {
            "status": STATUS_SEM_PROVA,
            "motivo": MOTIVO_CONJUNTO_AUSENTE,
            "sha256": None,
            "total": 0,
            "aprovados": 0,
            "falhas": [{"id": None, "motivo": MOTIVO_CONJUNTO_AUSENTE}],
        }
    if isinstance(conjunto, ConjuntoEscondido):
        casos = list(conjunto.casos)
        impressao = conjunto.sha256
    elif isinstance(conjunto, (list, tuple)):
        casos = list(conjunto)
        impressao = impressao_sha256(casos) if casos else None
    else:
        return {
            "status": STATUS_SEM_PROVA,
            "motivo": MOTIVO_CONJUNTO_AUSENTE,
            "sha256": None,
            "total": 0,
            "aprovados": 0,
            "falhas": [{"id": None, "motivo": MOTIVO_CONJUNTO_AUSENTE}],
        }
    if not casos:
        return {
            "status": STATUS_SEM_PROVA,
            "motivo": MOTIVO_CONJUNTO_VAZIO,
            "sha256": None,
            "total": 0,
            "aprovados": 0,
            "falhas": [{"id": None, "motivo": MOTIVO_CONJUNTO_VAZIO}],
        }
    casos = _validar_casos(casos)
    if not isinstance(resultados, dict):
        return {
            "status": STATUS_SEM_PROVA,
            "motivo": MOTIVO_SEM_RESULTADO,
            "sha256": impressao,
            "total": len(casos),
            "aprovados": 0,
            "falhas": [{"id": None, "motivo": MOTIVO_SEM_RESULTADO}],
        }
    falhas: list[dict] = []
    aprovados = 0
    for caso in casos:
        identificador = str(caso["id"])
        if identificador not in resultados or resultados[identificador] is None:
            falhas.append({"id": identificador, "motivo": MOTIVO_SEM_RESULTADO})
        elif not isinstance(resultados[identificador], bool):
            falhas.append({"id": identificador, "motivo": MOTIVO_RESULTADO_INVALIDO})
        elif resultados[identificador]:
            aprovados += 1
        else:
            falhas.append({"id": identificador, "motivo": MOTIVO_CASO_REPROVADO})
    conhecidos = {str(caso["id"]) for caso in casos}
    for identificador in sorted(map(str, set(resultados) - conhecidos)):
        falhas.append({"id": identificador, "motivo": MOTIVO_RESULTADO_SEM_CASO})
    if falhas:
        return {
            "status": STATUS_FALHOU,
            "motivo": falhas[0]["motivo"],
            "sha256": impressao,
            "total": len(casos),
            "aprovados": aprovados,
            "falhas": falhas,
        }
    return {
        "status": STATUS_PASSOU,
        "motivo": None,
        "sha256": impressao,
        "total": len(casos),
        "aprovados": aprovados,
        "falhas": [],
    }


def julgar_carregando(
    resultados: Any,
    caminho_declarado: Any = None,
    raiz_construcao: Any = None,
    ambiente: Mapping[str, str] | None = None,
) -> dict:
    """Carrega o conjunto e julga. Conjunto ausente fecha SEM_PROVA, nunca limpo."""
    try:
        conjunto = carregar_conjunto(caminho_declarado, raiz_construcao, ambiente)
    except RecusaConjunto as exc:
        return {
            "status": STATUS_SEM_PROVA,
            "motivo": exc.motivo,
            "sha256": None,
            "total": 0,
            "aprovados": 0,
            "falhas": [{"id": None, "motivo": exc.motivo}],
        }
    return julgar_com_conjunto(conjunto, resultados)
