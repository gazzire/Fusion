"""Plano de construção fechado da fase de Engenharia da FUSION.

Biblioteca padrão apenas. Quem planeja não constrói; quem constrói não julga.
O plano cita somente fichas devolvidas pela ponte da biblioteca e símbolos da
lista real recebida; nada é inventado. Recusa fechada: entrada inválida
levanta erro nomeado, e a conferência devolve recusas nomeadas, nunca
aprovação silenciosa.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
from typing import Any

VERSAO = 1
TIPOS = ("construcao", "correcao")
_ESCOPO = None


class PlanoErro(Exception):
    """Base de todas as recusas deste módulo."""


class EntradaInvalida(PlanoErro):
    pass


class PacoteInvalido(PlanoErro):
    pass


class PacoteSemTarefa(PlanoErro):
    pass


class PacoteSemFugas(PlanoErro):
    pass


class TarefaInvalida(PlanoErro):
    pass


class FichaInvalida(PlanoErro):
    pass


class SimboloInexistente(PlanoErro):
    pass


class PlanoInvalido(PlanoErro):
    pass


class PlanoSemArquivos(PlanoErro):
    pass


def _escopo():
    global _ESCOPO
    if _ESCOPO is None:
        spec = importlib.util.spec_from_file_location("_escopo_positivo_do_plano", Path(__file__).with_name("escopo_positivo.py"))
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _ESCOPO = modulo
    return _ESCOPO


def _cheio(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _lista_de_textos(valor: Any, nome: str, erro=EntradaInvalida) -> list[str]:
    if valor is None:
        return []
    if not isinstance(valor, list) or not all(_cheio(v) for v in valor):
        raise erro(f"{nome} deve ser lista de textos não vazios")
    return list(valor)


def _ids_de_fichas(fichas: Any) -> list[str]:
    if not isinstance(fichas, list):
        raise FichaInvalida("fichas deve ser lista (as devolvidas pela ponte)")
    ids = []
    for f in fichas:
        if not isinstance(f, dict) or not _cheio(f.get("id")):
            raise FichaInvalida("ficha sem identificador")
        if f["id"] in ids:
            raise FichaInvalida(f"ficha repetida: {f['id']!r}")
        ids.append(f["id"])
    return ids


def _validar_tarefas(tarefas: Any) -> list[dict]:
    if not isinstance(tarefas, list) or not tarefas:
        raise PacoteSemTarefa("pacote sem tarefa")
    vistos: set[str] = set()
    saida = []
    for i, t in enumerate(tarefas):
        if not isinstance(t, dict) or not _cheio(t.get("id")) or not _cheio(t.get("descricao")):
            raise TarefaInvalida(f"tarefa {i} precisa de id e descricao")
        if t["id"] in vistos:
            raise TarefaInvalida(f"tarefa repetida: {t['id']!r}")
        vistos.add(t["id"])
        arquivos = _lista_de_textos(t.get("arquivos"), f"arquivos da tarefa {t['id']!r}", TarefaInvalida)
        if not arquivos:
            raise TarefaInvalida(f"tarefa {t['id']!r} sem arquivos")
        saida.append({"id": t["id"], "descricao": t["descricao"].strip(), "arquivos": arquivos,
                      "simbolos": _lista_de_textos(t.get("simbolos"), f"simbolos da tarefa {t['id']!r}", TarefaInvalida),
                      "fichas": _lista_de_textos(t.get("fichas"), f"fichas da tarefa {t['id']!r}", TarefaInvalida),
                      "depende_de": _lista_de_textos(t.get("depende_de"), f"depende_de da tarefa {t['id']!r}", TarefaInvalida)})
    return saida


def _validar_fugas(fugas: Any) -> list[dict]:
    if fugas is None:
        return []
    if not isinstance(fugas, list):
        raise PacoteInvalido("fugas deve ser lista")
    vistos: set[str] = set()
    for f in fugas:
        if not isinstance(f, dict) or not _cheio(f.get("id")) or not _cheio(f.get("descricao")):
            raise PacoteInvalido("fuga precisa de id e descricao")
        if f["id"] in vistos:
            raise PacoteInvalido(f"fuga repetida: {f['id']!r}")
        vistos.add(f["id"])
    return [{"id": f["id"], "descricao": f["descricao"].strip()} for f in fugas]


def _ordem(tarefas: list[dict]) -> list[str] | None:
    """Ordem topológica estável; None se houver ciclo ou dependência desconhecida."""
    ids = [t["id"] for t in tarefas]
    deps = {t["id"]: list(t["depende_de"]) for t in tarefas}
    if any(d not in deps for lista in deps.values() for d in lista):
        return None
    pronta, feitas = [], set()
    while len(pronta) < len(ids):
        proxima = next((i for i in ids if i not in feitas and all(d in feitas for d in deps[i])), None)
        if proxima is None:
            return None
        pronta.append(proxima)
        feitas.add(proxima)
    return pronta


def montar_plano(pacote: Any, fichas: Any, simbolos_reais: Any, desenho: Any = None, retorno_rodadas: Any = None) -> dict:
    """Monta o plano fechado. Recusa pacote sem tarefa, correção sem fugas e símbolo fora da lista real."""
    if not isinstance(pacote, dict) or not _cheio(pacote.get("id")) or not _cheio(pacote.get("problema")):
        raise PacoteInvalido("pacote precisa de id e problema")
    tipo = pacote.get("tipo", "construcao")
    if tipo not in TIPOS:
        raise PacoteInvalido(f"tipo do pacote deve ser um de {TIPOS}")
    tarefas = _validar_tarefas(pacote.get("tarefas"))
    fugas = _validar_fugas(pacote.get("fugas"))
    if tipo == "correcao" and not fugas:
        raise PacoteSemFugas("pacote de correção sem fugas declaradas")
    # E52: o escopo positivo do pacote entra no plano como teto da escrita;
    # campo desconhecido dentro dele recusa nomeando o campo (E51).
    escopo_pacote = None
    escopo_bruto = pacote.get("escopo_positivo")
    if escopo_bruto is not None:
        if not isinstance(escopo_bruto, dict):
            raise PacoteInvalido("escopo_positivo deve ser objeto com arquivos e criterio_aceitacao")
        desconhecidos = sorted(set(escopo_bruto) - {"arquivos", "criterio_aceitacao", "nota"})
        if desconhecidos:
            raise PacoteInvalido("campo desconhecido no pacote: escopo_positivo.%s"
                                 % ", escopo_positivo.".join(desconhecidos))
        try:
            escopo_pacote = _escopo().validar_escopo(
                {"arquivos": escopo_bruto.get("arquivos"),
                 "criterio_aceitacao": escopo_bruto.get("criterio_aceitacao")})
        except _escopo().EscopoErro as exc:
            raise PacoteInvalido("escopo_positivo inválido: %s" % exc) from exc
    ids_fichas = _ids_de_fichas(fichas)
    reais = set(_lista_de_textos(simbolos_reais, "simbolos_reais"))
    simbolos = sorted({s for t in tarefas for s in t["simbolos"]})
    for s in simbolos:
        if s not in reais:
            raise SimboloInexistente(f"símbolo citado fora da lista real: {s!r}")
    retorno = _lista_de_textos(retorno_rodadas if retorno_rodadas is not None else pacote.get("retorno_rodadas"), "retorno_rodadas")
    testes = pacote.get("testes_aceitacao")
    if testes is None:
        arquivo_testes = pacote.get("arquivo_testes") if _cheio(pacote.get("arquivo_testes")) else f"testes/test_{pacote['id']}.py"
        testes = [{"id": f"test_aceitacao_{f['id']}", "fuga_id": f["id"], "descricao": f"reproduz a fuga: {f['descricao']}",
                   "arquivo": arquivo_testes} for f in fugas]
    elif not isinstance(testes, list) or not all(isinstance(t, dict) and _cheio(t.get("id")) and _cheio(t.get("fuga_id"))
                                                 and _cheio(t.get("arquivo")) for t in testes):
        raise PacoteInvalido("testes_aceitacao precisa de id, fuga_id e arquivo em cada teste")
    testes = [{"id": t["id"], "fuga_id": t["fuga_id"], "descricao": str(t.get("descricao", "")).strip(), "arquivo": t["arquivo"]}
              for t in testes]
    arquivos = sorted({a for t in tarefas for a in t["arquivos"]} | {t["arquivo"] for t in testes})
    ordem = _ordem(tarefas)
    fontes = ["pacote", "simbolos_reais"] + (["desenho"] if desenho else []) + (["fichas"] if ids_fichas else []) + \
             (["retorno_rodadas"] if retorno else [])
    lacunas = [] if ids_fichas else [{"problema": pacote["problema"].strip(), "motivo": "nenhuma_ficha_cobre"}]
    return {"versao": VERSAO, "pacote_id": pacote["id"], "tipo": tipo, "problema": pacote["problema"].strip(),
            "fontes": fontes, "fichas": sorted(ids_fichas), "simbolos": simbolos, "fugas": fugas, "testes_aceitacao": testes,
            "tarefas": tarefas, "dependencias": {t["id"]: list(t["depende_de"]) for t in tarefas},
            "ordem": ordem if ordem is not None else [t["id"] for t in tarefas],
            "arquivos": arquivos, "invariantes": _lista_de_textos(pacote.get("invariantes"), "invariantes"),
            "limites": _lista_de_textos(pacote.get("limites"), "limites"), "retorno_rodadas": retorno, "lacunas": lacunas,
            "escopo_positivo": escopo_pacote}


def _validar_plano(plano: Any) -> dict:
    campos = ("tarefas", "dependencias", "ordem", "arquivos", "invariantes", "fichas", "simbolos", "fugas", "testes_aceitacao", "lacunas")
    if not isinstance(plano, dict) or any(c not in plano for c in campos):
        raise PlanoInvalido("plano incompleto: faltam campos do plano fechado")
    if not isinstance(plano["tarefas"], list) or not all(isinstance(t, dict) and _cheio(t.get("id")) for t in plano["tarefas"]):
        raise PlanoInvalido("tarefas do plano inválidas")
    if not isinstance(plano["dependencias"], dict) or not isinstance(plano["ordem"], list):
        raise PlanoInvalido("dependências ou ordem do plano inválidas")
    for c in ("arquivos", "invariantes", "fichas", "simbolos", "fugas", "testes_aceitacao", "lacunas"):
        if not isinstance(plano[c], list):
            raise PlanoInvalido(f"{c} do plano deve ser lista")
    escopo_pacote = plano.get("escopo_positivo")
    if escopo_pacote is not None and not isinstance(escopo_pacote, dict):
        raise PlanoInvalido("escopo_positivo do plano deve ser objeto ou ausente")
    return plano


def _tem_ciclo(deps: dict) -> bool:
    estado: dict[str, int] = {}

    def visita(n: str) -> bool:
        if estado.get(n) == 1:
            return True
        if estado.get(n) == 2:
            return False
        estado[n] = 1
        achou = any(visita(d) for d in deps.get(n, []) if d in deps)
        estado[n] = 2
        return achou

    return any(visita(n) for n in deps)


def escopo_do_plano(plano: Any) -> dict:
    """Escopo positivo derivado: arquivos declarados e critério de aceitação. Recusa plano sem arquivos."""
    plano = _validar_plano(plano)
    if not plano["arquivos"]:
        raise PlanoSemArquivos("plano sem arquivos: não há escopo a derivar")
    ids = [t["id"] for t in plano["testes_aceitacao"] if isinstance(t, dict) and _cheio(t.get("id"))]
    criterio = ("os testes de aceitação do plano passam: " + ", ".join(ids)) if ids else \
               "as tarefas do plano estão construídas e conferidas contra o plano"
    return _escopo().validar_escopo({"arquivos": list(plano["arquivos"]), "criterio_aceitacao": criterio})


def escopo_do_pacote(plano: Any) -> dict | None:
    """E52: escopo positivo declarado pelo pacote e carregado no plano.
    Devolve o escopo validado, ou None quando o pacote não declarou escopo."""
    plano = _validar_plano(plano)
    escopo_pacote = plano.get("escopo_positivo")
    if not escopo_pacote:
        return None
    return _escopo().validar_escopo(escopo_pacote)


def conferir_plano(plano: Any, fichas_disponiveis: Any, simbolos_reais: Any) -> list[dict]:
    """Confere o plano antes da construção. Lista vazia significa plano limpo; cada recusa tem nome e detalhe."""
    plano = _validar_plano(plano)
    disponiveis = set(_ids_de_fichas(fichas_disponiveis))
    reais = set(_lista_de_textos(simbolos_reais, "simbolos_reais"))
    recusas: list[dict] = []

    def recusar(nome: str, detalhe: str) -> None:
        recusas.append({"recusa": nome, "detalhe": detalhe})

    citadas = set(plano["fichas"]) | {f for t in plano["tarefas"] for f in t.get("fichas", [])}
    for f in sorted(citadas - disponiveis):
        recusar("ficha_inexistente", f)
    citados = set(plano["simbolos"]) | {s for t in plano["tarefas"] for s in t.get("simbolos", [])}
    for s in sorted(citados - reais):
        recusar("simbolo_inexistente", s)
    cobertas = {t.get("fuga_id") for t in plano["testes_aceitacao"] if isinstance(t, dict)}
    for fuga in plano["fugas"]:
        if fuga.get("id") not in cobertas:
            recusar("fuga_sem_teste_de_aceitacao", str(fuga.get("id")))
    if not plano["invariantes"]:
        recusar("invariante_ausente", "plano sem invariantes")
    ids = {t["id"] for t in plano["tarefas"]}
    for t in plano["tarefas"]:
        for d in plano["dependencias"].get(t["id"], []):
            if d not in ids:
                recusar("dependencia_inexistente", f"{t['id']} depende de {d}")
    if _tem_ciclo(plano["dependencias"]):
        recusar("ordem_com_ciclo", "dependências formam um ciclo")
    else:
        ordem, posicao = plano["ordem"], {i: n for n, i in enumerate(plano["ordem"])}
        if sorted(ordem) != sorted(ids) or any(posicao.get(d, -1) > posicao.get(i, -1)
                                                for i, ds in plano["dependencias"].items() for d in ds if d in ids):
            recusar("ordem_invalida", "a ordem não lista cada tarefa uma vez respeitando as dependências")
    try:
        escopo = escopo_do_plano(plano)
    except PlanoSemArquivos:
        recusar("arquivo_fora_do_escopo", "plano sem arquivos")
    else:
        mod = _escopo()
        arquivos_do_plano = [a for t in plano["tarefas"] for a in t.get("arquivos", [])] + \
                            [t.get("arquivo") for t in plano["testes_aceitacao"] if isinstance(t, dict)]
        for a in arquivos_do_plano:
            try:
                dentro = mod.dentro_do_escopo(a, escopo)
            except mod.EscopoErro:
                dentro = False
            if not dentro:
                recusar("arquivo_fora_do_escopo", str(a))
    # E52: o teto é o escopo do pacote, não o derivado do plano. Arquivo do
    # plano fora do escopo do pacote recusa nomeando o arquivo, mesmo que o
    # escopo derivado do plano o permitisse.
    escopo_pacote = plano.get("escopo_positivo")
    if escopo_pacote:
        mod = _escopo()
        try:
            escopo_pacote = mod.validar_escopo(escopo_pacote)
        except mod.EscopoErro as exc:
            recusar("arquivo_fora_do_escopo_do_pacote", "escopo_positivo inválido: %s" % exc)
        else:
            arquivos_do_plano = [a for t in plano["tarefas"] for a in t.get("arquivos", [])] + \
                                [t.get("arquivo") for t in plano["testes_aceitacao"] if isinstance(t, dict)]
            for a in arquivos_do_plano:
                try:
                    dentro = mod.dentro_do_escopo(a, escopo_pacote)
                except mod.EscopoErro:
                    dentro = False
                if not dentro:
                    recusar("arquivo_fora_do_escopo_do_pacote", str(a))
    return recusas


def lacunas_do_plano(plano: Any) -> list[dict]:
    """Problemas sem ficha, marcados para virarem ficha depois da rodada."""
    plano = _validar_plano(plano)
    return copy.deepcopy(plano["lacunas"])
