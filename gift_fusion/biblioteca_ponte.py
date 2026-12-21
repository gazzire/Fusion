"""Ponte da Biblioteca da FUSION: índice real de fichas, busca por problema e empréstimo.

Biblioteca padrão apenas. A ponte lê somente o índice público declarado (o
caminho vem do chamador; nenhum caminho pessoal mora aqui). Recusa fechada:
entrada inválida levanta erro nomeado; busca sem candidato devolve lista vazia,
nunca inventa ficha. Um empréstimo aberto por ficha; o histórico nunca é apagado.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

LICENCAS_LIVRES = ("livre", "cc0", "cc-by", "mit", "apache-2.0", "dominio-publico")
RESULTADOS = ("funcionou", "falhou")
LIMITE_MAXIMO = 50
_PARADAS = {"para", "como", "com", "sem", "uma", "uns", "umas", "que", "por", "dos", "das", "nos", "nas",
            "the", "and", "for", "with", "ser", "esta", "este", "isso", "mais", "muito", "quando"}


class PonteErro(Exception):
    """Base de todas as recusas deste módulo."""


class IndiceAusente(PonteErro):
    pass


class IndiceIlegivel(PonteErro):
    pass


class IndiceVazio(PonteErro):
    pass


class FichaSemIdentificador(PonteErro):
    pass


class FichaSemProblema(PonteErro):
    pass


class IdentificadorRepetido(PonteErro):
    pass


class FichaInvalida(PonteErro):
    pass


class ProblemaVazio(PonteErro):
    pass


class LimiteInvalido(PonteErro):
    pass


class RegistroInvalido(PonteErro):
    pass


class FichaInexistente(PonteErro):
    pass


class FichaJaEmprestada(PonteErro):
    pass


class PacoteSemIdentificador(PonteErro):
    pass


class ResultadoInvalido(PonteErro):
    pass


class EvidenciaAusente(PonteErro):
    pass


class SemEmprestimoAberto(PonteErro):
    pass


def _texto_cheio(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _validar_fichas(fichas: Any) -> list[dict]:
    if not isinstance(fichas, list) or not fichas:
        raise IndiceVazio("índice sem fichas")
    vistos: set[str] = set()
    saida = []
    for i, f in enumerate(fichas):
        if not isinstance(f, dict):
            raise FichaInvalida(f"ficha {i} deve ser objeto")
        if not _texto_cheio(f.get("id")):
            raise FichaSemIdentificador(f"ficha {i} sem identificador")
        if not _texto_cheio(f.get("problema")):
            raise FichaSemProblema(f"ficha {f['id']!r} sem problema declarado")
        if f["id"] in vistos:
            raise IdentificadorRepetido(f"identificador repetido: {f['id']!r}")
        vistos.add(f["id"])
        usos = f.get("usos_provados", 0)
        if isinstance(usos, bool) or not isinstance(usos, int) or usos < 0:
            raise FichaInvalida(f"ficha {f['id']!r}: usos_provados deve ser inteiro não negativo")
        lic = f.get("licenca")
        if lic is not None and not isinstance(lic, str):
            raise FichaInvalida(f"ficha {f['id']!r}: licenca deve ser texto")
        termos = f.get("termos", [])
        if not isinstance(termos, list) or not all(isinstance(t, str) for t in termos):
            raise FichaInvalida(f"ficha {f['id']!r}: termos deve ser lista de textos")
        saida.append(dict(f, usos_provados=usos))
    return saida


def carregar_indice(caminho_indice: Any) -> list[dict]:
    """Lê o índice público de fichas em JSON (lista, ou objeto com a chave 'fichas')."""
    if not isinstance(caminho_indice, (str, Path)) or not str(caminho_indice).strip():
        raise IndiceAusente("caminho do índice não declarado")
    caminho = Path(caminho_indice)
    if not caminho.is_file():
        raise IndiceAusente(f"índice ausente: {caminho.name}")
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise IndiceIlegivel(f"índice ilegível: {caminho.name}") from exc
    fichas = dados.get("fichas") if isinstance(dados, dict) else dados
    return _validar_fichas(fichas)


def _termos(texto: str) -> set[str]:
    base = unicodedata.normalize("NFD", texto.lower())
    base = "".join(c for c in base if unicodedata.category(c) != "Mn")
    return {t for t in re.findall(r"[a-z0-9]+", base) if len(t) >= 3 and t not in _PARADAS}


def _faixa(razao: float) -> int:
    return 3 if razao >= 2 / 3 else 2 if razao >= 1 / 3 else 1


def buscar_por_problema(indice: Any, problema: Any, limite: Any) -> list[dict]:
    """Candidatas na ordem fechada: uso provado, faixa de relevância, licença livre, depois encontros e id."""
    fichas = _validar_fichas(indice)
    if not _texto_cheio(problema):
        raise ProblemaVazio("problema vazio")
    termos_problema = _termos(problema)
    if not termos_problema:
        raise ProblemaVazio("problema sem termos úteis")
    if isinstance(limite, bool) or not isinstance(limite, int) or not 1 <= limite <= LIMITE_MAXIMO:
        raise LimiteInvalido(f"limite deve ser inteiro de 1 a {LIMITE_MAXIMO}")
    candidatas = []
    for f in fichas:
        texto = " ".join([f["problema"], str(f.get("titulo", "")), " ".join(f.get("termos", []))])
        encontros = len(termos_problema & _termos(texto))
        if encontros == 0:
            continue
        faixa = _faixa(encontros / len(termos_problema))
        livre = isinstance(f.get("licenca"), str) and f["licenca"].strip().lower() in LICENCAS_LIVRES
        candidatas.append({"id": f["id"], "faixa": faixa, "encontros": encontros, "uso_provado": f["usos_provados"] >= 1,
                           "licenca_livre": livre, "ficha": dict(f)})
    candidatas.sort(key=lambda c: (not c["uso_provado"], -c["faixa"], not c["licenca_livre"], -c["encontros"], c["id"]))
    return candidatas[:limite]


def criar_registro(indice: Any) -> dict:
    """Registro de empréstimos ligado às fichas do índice. O histórico só cresce."""
    fichas = _validar_fichas(indice)
    return {"fichas": sorted(f["id"] for f in fichas), "historico": []}


def _validar_registro(registro: Any) -> None:
    if (not isinstance(registro, dict) or not isinstance(registro.get("fichas"), list)
            or not isinstance(registro.get("historico"), list)):
        raise RegistroInvalido("registro deve vir de criar_registro")


def _aberto(registro: dict, ficha_id: str) -> dict | None:
    return next((e for e in registro["historico"] if e["ficha_id"] == ficha_id and e["estado"] == "aberto"), None)


def emprestar(registro: Any, ficha_id: Any, pacote_id: Any) -> dict:
    """Registra o empréstimo aberto. Recusa ficha inexistente, ficha já emprestada e pacote sem identificador."""
    _validar_registro(registro)
    if not _texto_cheio(ficha_id) or ficha_id not in registro["fichas"]:
        raise FichaInexistente(f"ficha inexistente no índice: {ficha_id!r}")
    if not _texto_cheio(pacote_id):
        raise PacoteSemIdentificador("pacote sem identificador")
    if _aberto(registro, ficha_id):
        raise FichaJaEmprestada(f"ficha {ficha_id!r} emprestada sem devolução")
    entrada = {"seq": len(registro["historico"]) + 1, "ficha_id": ficha_id, "pacote_id": pacote_id,
               "estado": "aberto", "resultado": None, "evidencia": None}
    registro["historico"].append(entrada)
    return entrada


def devolver(registro: Any, ficha_id: Any, resultado: Any, evidencia: Any) -> dict:
    """Fecha o empréstimo aberto, só com resultado funcionou/falhou e evidência textual não vazia."""
    _validar_registro(registro)
    if resultado not in RESULTADOS:
        raise ResultadoInvalido(f"resultado deve ser um de {RESULTADOS}")
    if not _texto_cheio(evidencia):
        raise EvidenciaAusente("devolução exige evidência textual não vazia")
    entrada = _aberto(registro, ficha_id) if _texto_cheio(ficha_id) else None
    if entrada is None:
        raise SemEmprestimoAberto(f"nenhum empréstimo aberto para a ficha {ficha_id!r}")
    entrada.update(estado="fechado", resultado=resultado, evidencia=evidencia.strip())
    return entrada
