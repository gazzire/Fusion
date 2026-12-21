"""Conjunto escondido da FUSION: casos de julgamento que a construção nunca vê.

Biblioteca padrão apenas. O conjunto vive fora da pasta da ideia, com impressão
digital de integridade sobre o conteúdo canônico, conferida antes de qualquer
julgamento. O conteúdo dos casos nunca aparece em erro: só o identificador.
Vazio nunca é limpo; caso sem resultado nunca aprova.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

APROVADO, REPROVADO = "aprovado", "reprovado"
VERSAO = 1


class ConjuntoErro(Exception):
    """Base de todas as recusas deste módulo."""


class ConjuntoVazio(ConjuntoErro):
    pass


class ConjuntoInvalido(ConjuntoErro):
    pass


class CasoInvalido(ConjuntoErro):
    pass


class CasoSemIdentificador(ConjuntoErro):
    pass


class CasoSemCriterio(ConjuntoErro):
    pass


class IdentificadorRepetido(ConjuntoErro):
    pass


class CaminhoDentroDaIdeia(ConjuntoErro):
    pass


class ConjuntoJaExiste(ConjuntoErro):
    pass


class ConjuntoAusente(ConjuntoErro):
    pass


class ConjuntoIlegivel(ConjuntoErro):
    pass


class ConjuntoAlterado(ConjuntoErro):
    pass


class EstadoInvalido(ConjuntoErro):
    pass


def _texto_cheio(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _canonico(valor: Any) -> bytes:
    return json.dumps(valor, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _impressao(casos: list) -> str:
    return hashlib.sha256(_canonico({"versao": VERSAO, "casos": casos})).hexdigest()


def _validar_casos(casos: Any) -> list[dict]:
    if not isinstance(casos, list):
        raise ConjuntoInvalido("casos deve ser lista")
    if not casos:
        raise ConjuntoVazio("conjunto escondido vazio: vazio nunca é limpo")
    vistos: set[str] = set()
    for i, caso in enumerate(casos):
        if not isinstance(caso, dict):
            raise CasoInvalido(f"caso {i} deve ser objeto")
        if not _texto_cheio(caso.get("id")):
            raise CasoSemIdentificador(f"caso {i} sem identificador")
        if caso["id"] in vistos:
            raise IdentificadorRepetido(f"identificador repetido: {caso['id']!r}")
        vistos.add(caso["id"])
        if not _texto_cheio(caso.get("criterio_aprovacao")):
            raise CasoSemCriterio(f"caso {caso['id']!r} sem critério de aprovação")
        try:
            _canonico(caso)
        except (TypeError, ValueError) as exc:
            raise CasoInvalido(f"caso {caso['id']!r} não é JSON puro e finito") from exc
    return casos


def criar_conjunto(caminho: Any, casos: Any, pasta_ideia: Any = None) -> str:
    """Grava o conjunto fora da pasta da ideia. Devolve a impressão digital. Nunca sobrescreve."""
    if not isinstance(caminho, (str, Path)) or not str(caminho).strip():
        raise ConjuntoInvalido("caminho do conjunto não declarado")
    casos = _validar_casos(casos)
    destino = Path(caminho).resolve()
    if pasta_ideia is not None:
        ideia = Path(pasta_ideia).resolve()
        try:
            destino.relative_to(ideia)
        except ValueError:
            pass
        else:
            raise CaminhoDentroDaIdeia("o conjunto escondido não pode ficar dentro da pasta da ideia")
    if destino.exists():
        raise ConjuntoJaExiste("já existe um conjunto nesse caminho; o conjunto não é sobrescrito")
    impressao = _impressao(casos)
    destino.parent.mkdir(parents=True, exist_ok=True)
    conteudo = {"versao": VERSAO, "casos": casos, "integridade_sha256": impressao}
    with open(destino, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(conteudo, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    return impressao


def ler_conjunto(caminho: Any, impressao_esperada: Any = None) -> list[dict]:
    """Devolve os casos só se a impressão digital conferir (e, se informada, bater com a esperada)."""
    if not isinstance(caminho, (str, Path)) or not str(caminho).strip():
        raise ConjuntoAusente("caminho do conjunto não declarado")
    arquivo = Path(caminho)
    if not arquivo.is_file():
        raise ConjuntoAusente("conjunto escondido ausente")
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConjuntoIlegivel("conjunto escondido ilegível") from exc
    if (not isinstance(dados, dict) or dados.get("versao") != VERSAO or not isinstance(dados.get("casos"), list)
            or not isinstance(dados.get("integridade_sha256"), str)):
        raise ConjuntoIlegivel("conjunto escondido com estrutura inesperada")
    try:
        calculada = _impressao(dados["casos"])
    except (TypeError, ValueError) as exc:
        raise ConjuntoIlegivel("conjunto escondido com conteúdo inválido") from exc
    if calculada != dados["integridade_sha256"]:
        raise ConjuntoAlterado("a impressão digital não confere: conteúdo alterado")
    if impressao_esperada is not None and impressao_esperada != calculada:
        raise ConjuntoAlterado("a impressão digital não é a esperada: conjunto trocado")
    return copy.deepcopy(_validar_casos(dados["casos"]))


def julgar_com_conjunto(casos: Any, resultados: Any) -> dict:
    """Aprovado somente com todos os casos aprovados. Sem resultado é falha nomeada; vazio reprova."""
    if not isinstance(casos, list):
        raise ConjuntoInvalido("casos deve ser lista")
    if not isinstance(resultados, dict):
        raise ConjuntoInvalido("resultados deve ser dict de identificador para booleano")
    if not casos:
        return {"veredito": REPROVADO, "total": 0, "aprovados": 0, "falhas": [{"id": None, "motivo": "conjunto_vazio"}]}
    casos = _validar_casos(casos)
    falhas, aprovados = [], 0
    for caso in casos:
        ident = caso["id"]
        if ident not in resultados or resultados[ident] is None:
            falhas.append({"id": ident, "motivo": "sem_resultado"})
        elif not isinstance(resultados[ident], bool):
            falhas.append({"id": ident, "motivo": "resultado_invalido"})
        elif resultados[ident]:
            aprovados += 1
        else:
            falhas.append({"id": ident, "motivo": "caso_reprovado"})
    conhecidos = {c["id"] for c in casos}
    for ident in sorted(map(str, set(resultados) - conhecidos)):
        falhas.append({"id": ident, "motivo": "resultado_sem_caso"})
    return {"veredito": APROVADO if not falhas else REPROVADO, "total": len(casos), "aprovados": aprovados, "falhas": falhas}


def avaliar_pronto(estado: Any) -> dict:
    """{'pronto': bool, 'motivo': nome ou None}. Pronto só com duas limpas seguidas e conjunto limpo na última."""
    if not isinstance(estado, dict) or not isinstance(estado.get("rodadas"), list):
        raise EstadoInvalido("estado deve ter a lista de rodadas")
    limpas = estado.get("limpas_seguidas")
    if isinstance(limpas, bool) or not isinstance(limpas, int) or limpas < 0:
        raise EstadoInvalido("limpas_seguidas deve ser inteiro não negativo")
    rodadas = estado["rodadas"]
    for r in rodadas:
        if not isinstance(r, dict):
            raise EstadoInvalido("rodada deve ser objeto")
    if len(rodadas) < 2:
        return {"pronto": False, "motivo": "menos_de_duas_rodadas"}
    ultima, anterior = rodadas[-1], rodadas[-2]
    if ultima.get("veredito") != APROVADO or ultima.get("limpa") is not True:
        return {"pronto": False, "motivo": "ultima_rodada_nao_limpa"}
    if anterior.get("veredito") != APROVADO or anterior.get("limpa") is not True:
        return {"pronto": False, "motivo": "penultima_rodada_nao_limpa"}
    if limpas < 2:
        return {"pronto": False, "motivo": "limpas_seguidas_menor_que_dois"}
    conjunto = ultima.get("conjunto_escondido")
    if not isinstance(conjunto, dict):
        return {"pronto": False, "motivo": "conjunto_escondido_ausente_na_ultima_rodada"}
    if conjunto.get("veredito") != APROVADO:
        return {"pronto": False, "motivo": "conjunto_escondido_sujo_na_ultima_rodada"}
    return {"pronto": True, "motivo": None}


def declarar_pronto(estado: Any) -> bool:
    """Verdadeiro somente com duas rodadas limpas seguidas e o conjunto limpo na última; senão falso."""
    return avaliar_pronto(estado)["pronto"] is True
